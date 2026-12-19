import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from backend import backup_database


class BackupDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.backup_dir = Path(self.temp_dir.name)
        self.config = {
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DB_NAME": "ilmora_test",
            "DB_USER": "test_user",
            "DB_PASSWORD": "test-only-secret",
        }
        self.timestamp = datetime(2026, 12, 19, tzinfo=timezone.utc)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_backup_is_verified_and_never_overwrites_existing_archive(self):
        commands = []

        def runner(command, **kwargs):
            recorded_kwargs = dict(kwargs)
            recorded_kwargs["env"] = kwargs.get("env", {}).copy()
            commands.append((command, recorded_kwargs))
            if command[0] == "fake-pg-dump":
                kwargs["stdout"].write(b"custom archive data")
                return type("Result", (), {"returncode": 0})()
            return type("Result", (), {"returncode": 0, "stdout": b"archive listing"})()

        first = backup_database.create_backup(
            self.config, "fake-pg-dump", "fake-pg-restore",
            self.backup_dir, self.timestamp, runner,
        )
        first_content = first.read_bytes()
        second = backup_database.create_backup(
            self.config, "fake-pg-dump", "fake-pg-restore",
            self.backup_dir, self.timestamp, runner,
        )

        self.assertEqual(first_content, b"custom archive data")
        self.assertNotEqual(first, second)
        self.assertTrue(second.name.endswith("_01.dump"))
        self.assertEqual(len(commands), 4)
        self.assertEqual(commands[1][0][1], "--list")
        self.assertNotIn(self.config["DB_PASSWORD"], commands[0][0])
        self.assertEqual(commands[0][1]["env"]["PGPASSWORD"], self.config["DB_PASSWORD"])

    def test_unverifiable_archive_is_removed(self):
        def runner(command, **kwargs):
            if command[0] == "fake-pg-dump":
                kwargs["stdout"].write(b"not a verified archive")
                return type("Result", (), {"returncode": 0})()
            return type("Result", (), {"returncode": 1, "stdout": b""})()

        with self.assertRaises(backup_database.BackupError):
            backup_database.create_backup(
                self.config, "fake-pg-dump", "fake-pg-restore",
                self.backup_dir, self.timestamp, runner,
            )

        self.assertEqual(list(self.backup_dir.iterdir()), [])

    def test_configuration_loader_does_not_print_credentials(self):
        with patch.object(backup_database, "load_dotenv") as load_dotenv:
            with patch.dict(os.environ, {
                "DB_HOST": "db.local",
                "DB_PORT": "5432",
                "DB_NAME": "ilmora_test",
                "DB_USER": "test_user",
                "DB_PASSWORD": "test-only-secret",
            }, clear=True):
                loaded = backup_database.load_database_config()

        load_dotenv.assert_called_once_with(backup_database.BASE_DIR / ".env")
        self.assertEqual(loaded["DB_NAME"], "ilmora_test")

    def test_postgres_diagnostic_redacts_connection_values(self):
        result = type("Result", (), {
            "stderr": b'password authentication failed for user "test_user" '
                      b'at host localhost, database ilmora_test'
        })()

        diagnostic = backup_database.safe_diagnostic(result, self.config)

        self.assertIn("password authentication failed", diagnostic)
        for secret in ("test-only-secret", "test_user", "localhost", "ilmora_test"):
            self.assertNotIn(secret, diagnostic)


if __name__ == "__main__":
    unittest.main()
