import io
import json
import logging
import os
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import backend.app as app_module


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ReadyCursor:
    def __init__(self, should_fail=False):
        self.should_fail = should_fail
        self.queries = []
        self.closed = False

    def execute(self, query):
        self.queries.append(query)
        if self.should_fail:
            raise RuntimeError("diagnostic must stay private")

    def fetchone(self):
        return (1,)

    def close(self):
        self.closed = True


class ReadyConnection:
    def __init__(self, should_fail=False):
        self.cursor_instance = ReadyCursor(should_fail=should_fail)
        self.rollbacks = 0
        self.closed = False

    def cursor(self):
        return self.cursor_instance

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


class FakeRedis:
    def __init__(self, result=True, should_fail=False):
        self.result = result
        self.should_fail = should_fail
        self.closed = False

    def ping(self):
        if self.should_fail:
            raise RuntimeError("redis credentials must stay private")
        return self.result

    def close(self):
        self.closed = True


class PlatformOperationsTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        app_module.APP_LOGGER.disabled = True

    def test_health_is_minimal_and_does_not_contact_dependencies(self):
        with patch.object(app_module, "get_db_connection", side_effect=AssertionError):
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

        with self.client.session_transaction() as session:
            session["user_id"] = 999
        with patch.object(app_module, "get_db_connection", side_effect=AssertionError):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)

    def test_readiness_checks_database_and_returns_generic_failure(self):
        connection = ReadyConnection()
        with patch.object(app_module, "get_db_connection", return_value=connection):
            with patch.object(app_module, "rate_limit_store_is_ready", return_value=True):
                response = self.client.get("/ready")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ready"})
        self.assertEqual(connection.cursor_instance.queries, ["SELECT 1;"])
        self.assertEqual(connection.rollbacks, 1)
        self.assertTrue(connection.closed)

        with patch.object(app_module, "get_db_connection", return_value=None):
            response = self.client.get("/ready")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {"status": "not_ready"})
        self.assertNotIn(b"diagnostic", response.data)

    def test_readiness_does_not_expose_database_exception(self):
        connection = ReadyConnection(should_fail=True)
        with patch.object(app_module, "get_db_connection", return_value=connection):
            response = self.client.get("/ready")

        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"diagnostic must stay private", response.data)

    def test_readiness_pings_configured_redis_without_logging_uri(self):
        redis_client = FakeRedis()
        with patch.object(app_module, "RATE_LIMIT_STORAGE_URI", "redis://user:secret@localhost:6379/0"):
            with patch.object(app_module.Redis, "from_url", return_value=redis_client) as from_url:
                self.assertTrue(app_module.rate_limit_store_is_ready())
        self.assertTrue(redis_client.closed)
        self.assertEqual(from_url.call_count, 1)

        failed_client = FakeRedis(should_fail=True)
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(app_module.StructuredJsonFormatter())
        previous_handlers = app_module.APP_LOGGER.handlers[:]
        previous_disabled = app_module.APP_LOGGER.disabled
        app_module.APP_LOGGER.handlers[:] = [handler]
        app_module.APP_LOGGER.disabled = False
        try:
            with patch.object(app_module, "RATE_LIMIT_STORAGE_URI", "redis://user:secret@localhost:6379/0"):
                with patch.object(app_module.Redis, "from_url", return_value=failed_client):
                    with patch.object(
                        app_module,
                        "get_db_connection",
                        return_value=ReadyConnection(),
                    ):
                        response = self.client.get("/ready")
        finally:
            app_module.APP_LOGGER.handlers[:] = previous_handlers
            app_module.APP_LOGGER.disabled = previous_disabled

        self.assertEqual(response.status_code, 503)
        self.assertNotIn("secret", stream.getvalue())

    def test_request_correlation_is_generated_and_logged(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(app_module.StructuredJsonFormatter())
        previous_handlers = app_module.APP_LOGGER.handlers[:]
        previous_disabled = app_module.APP_LOGGER.disabled
        app_module.APP_LOGGER.handlers[:] = [handler]
        app_module.APP_LOGGER.disabled = False
        try:
            response = self.client.get("/health", headers={"X-Request-ID": "attacker-value"})
        finally:
            app_module.APP_LOGGER.handlers[:] = previous_handlers
            app_module.APP_LOGGER.disabled = previous_disabled

        request_id = response.headers.get("X-Request-ID")
        self.assertRegex(request_id, r"^[0-9a-f]{32}$")
        self.assertNotEqual(request_id, "attacker-value")
        event = json.loads(stream.getvalue().strip())
        self.assertEqual(event["request_id"], request_id)
        self.assertEqual(event["endpoint"], "health")
        self.assertEqual(event["status_code"], 200)

    def test_untrusted_forwarded_ip_is_not_used_by_default(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(app_module.StructuredJsonFormatter())
        previous_handlers = app_module.APP_LOGGER.handlers[:]
        previous_disabled = app_module.APP_LOGGER.disabled
        app_module.APP_LOGGER.handlers[:] = [handler]
        app_module.APP_LOGGER.disabled = False
        try:
            response = self.client.get(
                "/health",
                headers={"X-Forwarded-For": "198.51.100.25"},
                environ_overrides={"REMOTE_ADDR": "127.0.0.1"},
            )
        finally:
            app_module.APP_LOGGER.handlers[:] = previous_handlers
            app_module.APP_LOGGER.disabled = previous_disabled

        self.assertEqual(response.status_code, 200)
        event = json.loads(stream.getvalue().strip())
        self.assertEqual(event["client_ip"], "127.0.0.1")
        self.assertNotEqual(event["client_ip"], "198.51.100.25")

    def test_failure_logger_records_type_but_not_exception_text(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(app_module.StructuredJsonFormatter())
        previous_handlers = app_module.APP_LOGGER.handlers[:]
        previous_disabled = app_module.APP_LOGGER.disabled
        app_module.APP_LOGGER.handlers[:] = [handler]
        app_module.APP_LOGGER.disabled = False
        try:
            app_module.log_failure(
                "database_operation_failed",
                RuntimeError("submitted message and password are sensitive"),
            )
        finally:
            app_module.APP_LOGGER.handlers[:] = previous_handlers
            app_module.APP_LOGGER.disabled = previous_disabled

        output = stream.getvalue()
        event = json.loads(output.strip())
        self.assertEqual(event["error_type"], "RuntimeError")
        self.assertNotIn("submitted message", output)
        self.assertNotIn("password", output)

    def test_database_failure_logs_safe_sqlstate_and_relation_metadata(self):
        class FakeUndefinedTable(Exception):
            pgcode = "42P01"
            diag = SimpleNamespace(schema_name="public", table_name="subjects")

        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(app_module.StructuredJsonFormatter())
        previous_handlers = app_module.APP_LOGGER.handlers[:]
        previous_disabled = app_module.APP_LOGGER.disabled
        app_module.APP_LOGGER.handlers[:] = [handler]
        app_module.APP_LOGGER.disabled = False
        try:
            app_module.log_failure(
                "notes_load_failed",
                FakeUndefinedTable("connection password and submitted content"),
            )
        finally:
            app_module.APP_LOGGER.handlers[:] = previous_handlers
            app_module.APP_LOGGER.disabled = previous_disabled

        output = stream.getvalue()
        event = json.loads(output.strip())
        self.assertEqual(event["sqlstate"], "42P01")
        self.assertEqual(event["database_schema"], "public")
        self.assertEqual(event["database_relation"], "subjects")
        self.assertNotIn("connection password", output)
        self.assertNotIn("submitted content", output)

    def test_structured_formatter_ignores_sensitive_messages_and_fields(self):
        record = logging.LogRecord(
            "ilmora", logging.ERROR, __file__, 1,
            "password=session-token-and-user-content", (), None,
        )
        record.event = "safe_test_event"
        record.password = "password-secret"
        record.session_token = "session-token"
        record.secret_key = "secret-key-value"
        record.database_password = "database-password"
        rendered = app_module.StructuredJsonFormatter().format(record)

        self.assertEqual(json.loads(rendered)["event"], "safe_test_event")
        for secret in (
            "password-secret", "session-token", "secret-key-value",
            "database-password", "user-content",
        ):
            self.assertNotIn(secret, rendered)

    def test_proxy_headers_are_untrusted_by_default(self):
        self.assertFalse(app_module.TRUST_PROXY_HEADERS)
        self.assertEqual(app_module.TRUSTED_PROXY_COUNT, 0)
        self.assertIsNone(app_module.app.config.get("TRUSTED_HOSTS"))

    def test_explicit_proxy_configuration_uses_forwarded_client_ip(self):
        environment = os.environ.copy()
        environment.update({
            "APP_ENV": "development",
            "TRUST_PROXY_HEADERS": "true",
            "TRUSTED_PROXY_COUNT": "1",
        })
        result = subprocess.run(
            [sys.executable, "-c", (
                "import backend.app as m; "
                "from flask_limiter.util import get_remote_address; "
                "m.app.add_url_rule('/proxy-ip-test', 'proxy_ip_test', "
                "lambda: get_remote_address()); "
                "r=m.app.test_client().get('/proxy-ip-test', "
                "environ_overrides={'REMOTE_ADDR':'10.0.0.2'}, "
                "headers={'X-Forwarded-For':'198.51.100.25'}); "
                "print(r.get_data(as_text=True))"
            )],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "198.51.100.25")

    def test_proxy_configuration_requires_a_valid_hop_count(self):
        environment = os.environ.copy()
        environment.update({
            "APP_ENV": "development",
            "TRUST_PROXY_HEADERS": "true",
            "TRUSTED_PROXY_COUNT": "0",
        })
        result = subprocess.run(
            [sys.executable, "-c", "import backend.app"],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TRUSTED_PROXY_COUNT must be between 1 and 10", result.stderr)

    def test_trusted_host_validation_rejects_unlisted_host(self):
        original = app_module.app.config.get("TRUSTED_HOSTS")
        app_module.app.config["TRUSTED_HOSTS"] = ["ilmora.example.test"]
        try:
            response = self.client.get(
                "/health",
                headers={"Host": "attacker.invalid"},
            )
        finally:
            app_module.app.config["TRUSTED_HOSTS"] = original

        self.assertEqual(response.status_code, 400)

    def test_db_test_remains_hidden_in_production(self):
        with patch.object(app_module, "IS_PRODUCTION", True):
            response = self.client.get("/db-test")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
