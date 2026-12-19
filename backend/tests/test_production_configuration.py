import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.db import get_db_connection, validate_database_configuration


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ProductionConfigurationTests(unittest.TestCase):
    def test_production_rejects_missing_database_settings_without_echoing_values(self):
        environment = os.environ.copy()
        environment.update({
            "APP_ENV": "production",
            "SECRET_KEY": "test-only-secret-value-that-is-not-real",
            "RATELIMIT_STORAGE_URI": "redis://localhost:6379/0",
            "TRUSTED_HOSTS": "ilmora.example.test",
            "DB_HOST": "",
            "DB_NAME": "",
            "DB_USER": "",
            "DB_PASSWORD": "",
            "DATABASE_URL": "",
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
        self.assertIn("Missing required PostgreSQL settings", result.stderr)
        self.assertNotIn("test-only-secret-value-that-is-not-real", result.stderr)

    def test_production_database_requires_tls_configuration(self):
        environment = {
            "DB_HOST": "db.example.test",
            "DB_PORT": "5432",
            "DB_NAME": "ilmora_test",
            "DB_USER": "test_user",
            "DB_PASSWORD": "test-only-secret",
        }
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(RuntimeError, "Production requires DB_SSLMODE"):
                validate_database_configuration(require_tls=True)

    def test_production_requires_a_trusted_host_allowlist(self):
        environment = os.environ.copy()
        environment.update({
            "APP_ENV": "production",
            "SECRET_KEY": "test-only-secret-value-that-is-not-real",
            "RATELIMIT_STORAGE_URI": "redis://localhost:6379/0",
            "TRUSTED_HOSTS": "",
            "DB_HOST": "",
            "DB_NAME": "",
            "DB_USER": "",
            "DB_PASSWORD": "",
            "DATABASE_URL": "",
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
        self.assertIn("Production requires a TRUSTED_HOSTS allowlist", result.stderr)
        self.assertNotIn("test-only-secret-value-that-is-not-real", result.stderr)

    def test_local_database_configuration_keeps_libpq_tls_default(self):
        environment = {
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DB_NAME": "ilmora_test",
            "DB_USER": "test_user",
            "DB_PASSWORD": "test-only-secret",
        }
        with patch.dict(os.environ, environment, clear=True):
            config = validate_database_configuration()

        self.assertEqual(config["connect_timeout"], 5)
        self.assertNotIn("sslmode", config)

    def test_configured_timeout_and_tls_are_passed_to_psycopg(self):
        environment = {
            "DB_HOST": "db.example.test",
            "DB_PORT": "5544",
            "DB_NAME": "ilmora_test",
            "DB_USER": "test_user",
            "DB_PASSWORD": "test-only-secret",
            "DB_CONNECT_TIMEOUT": "12",
            "DB_SSLMODE": "verify-full",
            "DB_SSLROOTCERT": "test-ca.pem",
        }
        with patch.dict(os.environ, environment, clear=True):
            with patch("backend.db.psycopg2.connect", return_value=object()) as connect:
                connection = get_db_connection()

        self.assertIsNotNone(connection)
        connect.assert_called_once_with(
            host="db.example.test",
            port=5544,
            database="ilmora_test",
            user="test_user",
            password="test-only-secret",
            connect_timeout=12,
            sslmode="verify-full",
            sslrootcert="test-ca.pem",
        )


if __name__ == "__main__":
    unittest.main()
