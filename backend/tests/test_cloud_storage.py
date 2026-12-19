import os
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import backend.app as app_module
from backend.db import validate_database_configuration
from backend.note_storage import (
    LocalNoteStorage,
    NoteStorageError,
    UpstashBlobNoteStorage,
    validate_note_storage_configuration,
)
from pypdf import PdfWriter


PROJECT_ROOT = Path(__file__).resolve().parents[2]
VALID_FILENAME = "a" * 32 + ".pdf"


def valid_pdf_bytes():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


class FakeBlobBucket:
    def __init__(self, public=False):
        self.objects = {}
        self.public = public
        self.deleted = []

    def put(self, key, content, **kwargs):
        self.objects[key] = bytes(content)
        return SimpleNamespace(url="https://public.invalid/file" if self.public else None)

    def public_url(self, key):
        return "https://public.invalid/" + key if self.public else None

    def exists(self, key):
        return key in self.objects

    def get(self, key):
        return SimpleNamespace(content=self.objects[key])

    def delete(self, key):
        self.deleted.append(key)
        self.objects.pop(key, None)


class StorageConfigurationTests(unittest.TestCase):
    def test_local_is_the_default_and_production_requires_blob(self):
        self.assertEqual(
            validate_note_storage_configuration(
                app_env="development", backend="local"
            ),
            "local",
        )
        with self.assertRaisesRegex(RuntimeError, "Production requires NOTE_STORAGE_BACKEND"):
            validate_note_storage_configuration(
                app_env="production", backend="local"
            )

    def test_blob_mode_requires_a_token_without_echoing_it(self):
        with self.assertRaisesRegex(RuntimeError, "UPSTASH_BLOB_TOKEN is required"):
            validate_note_storage_configuration(
                app_env="production", backend="upstash_blob", blob_token=""
            )

    def test_production_startup_rejects_missing_blob_token(self):
        environment = os.environ.copy()
        environment.update({
            "APP_ENV": "production",
            "SECRET_KEY": "test-only-secret-value-not-for-production",
            "RATELIMIT_STORAGE_URI": "rediss://redis.example.test:6379/0",
            "TRUSTED_HOSTS": "ilmora.onrender.com",
            "DB_HOST": "db.example.test",
            "DB_PORT": "5432",
            "DB_NAME": "ilmora_test",
            "DB_USER": "test_user",
            "DB_PASSWORD": "test-only-password",
            "DB_SSLMODE": "require",
            "DATABASE_URL": "",
            "NOTE_STORAGE_BACKEND": "upstash_blob",
            "UPSTASH_BLOB_TOKEN": "",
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
        self.assertIn("UPSTASH_BLOB_TOKEN is required", result.stderr)
        self.assertNotIn("test-only-password", result.stderr)
        self.assertNotIn("test-only-secret-value-not-for-production", result.stderr)

    def test_production_startup_accepts_blob_and_neon_settings_without_connecting(self):
        environment = os.environ.copy()
        environment.update({
            "APP_ENV": "production",
            "SECRET_KEY": "test-only-secret-value-not-for-production",
            "RATELIMIT_STORAGE_URI": "rediss://redis.example.test:6379/0",
            "TRUSTED_HOSTS": "ilmora.onrender.com",
            "DB_HOST": "db.example.test",
            "DB_PORT": "5432",
            "DB_NAME": "ilmora_test",
            "DB_USER": "test_user",
            "DB_PASSWORD": "test-only-password",
            "DB_SSLMODE": "require",
            "DATABASE_URL": "",
            "NOTE_STORAGE_BACKEND": "upstash_blob",
            "UPSTASH_BLOB_TOKEN": "test-only-blob-token",
        })
        result = subprocess.run(
            [sys.executable, "-c", "import backend.app"],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)



class StorageAdapterTests(unittest.TestCase):
    def test_local_upload_download_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = LocalNoteStorage(directory)
            content = valid_pdf_bytes()
            storage.save(VALID_FILENAME, content)
            self.assertEqual(storage.read(VALID_FILENAME), content)
            storage.delete(VALID_FILENAME)
            self.assertIsNone(storage.read(VALID_FILENAME))

    def test_local_adapter_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = LocalNoteStorage(directory)
            with self.assertRaises(NoteStorageError):
                storage.save("../" + VALID_FILENAME, b"not a pdf")

    def test_mocked_private_blob_upload_download_and_delete(self):
        bucket = FakeBlobBucket()
        storage = UpstashBlobNoteStorage(bucket)
        content = valid_pdf_bytes()
        storage.save(VALID_FILENAME, content)
        self.assertEqual(bucket.objects, {"notes/" + VALID_FILENAME: content})
        self.assertEqual(storage.read(VALID_FILENAME), content)
        storage.delete(VALID_FILENAME)
        self.assertNotIn("notes/" + VALID_FILENAME, bucket.objects)

    def test_public_bucket_is_rejected_before_attachment_bytes_are_written(self):
        bucket = FakeBlobBucket(public=True)
        storage = UpstashBlobNoteStorage(bucket)
        with self.assertRaisesRegex(NoteStorageError, "bucket must be private"):
            storage.save(VALID_FILENAME, valid_pdf_bytes())
        self.assertEqual(bucket.objects, {})
        self.assertEqual(bucket.deleted, [])

    def test_blob_service_failure_is_wrapped_without_provider_details(self):
        class FailedBucket(FakeBlobBucket):
            def get(self, key):
                raise RuntimeError("secret-token-and-provider-detail")

        bucket = FailedBucket()
        bucket.objects["notes/" + VALID_FILENAME] = b"content"
        with self.assertRaises(NoteStorageError) as caught:
            UpstashBlobNoteStorage(bucket).read(VALID_FILENAME)
        self.assertNotIn("secret-token", str(caught.exception))

    def test_blob_delete_failure_is_wrapped_without_provider_details(self):
        class FailedDeleteBucket(FakeBlobBucket):
            def delete(self, key):
                raise RuntimeError("secret-token-and-provider-detail")

        with self.assertRaises(NoteStorageError) as caught:
            UpstashBlobNoteStorage(FailedDeleteBucket()).delete(VALID_FILENAME)
        self.assertNotIn("secret-token", str(caught.exception))


class AttachmentRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        app_module.APP_LOGGER.disabled = True

    def test_published_blob_attachment_is_authorized_and_sent_as_download(self):
        bucket = FakeBlobBucket()
        storage = UpstashBlobNoteStorage(bucket)
        content = valid_pdf_bytes()
        storage.save(VALID_FILENAME, content)
        with patch.object(
            app_module,
            "get_db_connection",
            return_value=app_module_test_connection({"status": "published"}),
        ), patch.object(app_module, "get_note_storage", return_value=storage), patch.object(
            app_module, "NOTE_STORAGE_BACKEND", "upstash_blob"
        ):
            response = self.client.get(f"/attachments/notes/{VALID_FILENAME}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, content)
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertNotIn(b"blob.upstash", response.data)
        response.close()

    def test_blob_failure_returns_generic_service_error(self):
        class FailedStorage:
            def read(self, filename):
                raise NoteStorageError("provider credentials must not be shown")

        with patch.object(
            app_module,
            "get_db_connection",
            return_value=app_module_test_connection({"status": "published"}),
        ), patch.object(app_module, "get_note_storage", return_value=FailedStorage()):
            response = self.client.get(f"/attachments/notes/{VALID_FILENAME}")

        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"provider credentials", response.data)

    def test_draft_blob_is_not_read_before_admin_authorization(self):
        bucket = FakeBlobBucket()
        storage = UpstashBlobNoteStorage(bucket)
        with patch.object(
            app_module,
            "get_db_connection",
            return_value=app_module_test_connection({"status": "draft"}),
        ), patch.object(app_module, "get_note_storage", return_value=storage) as storage_factory, patch.object(
            app_module, "NOTE_STORAGE_BACKEND", "upstash_blob"
        ):
            response = self.client.get(f"/attachments/notes/{VALID_FILENAME}")

        self.assertEqual(response.status_code, 404)
        storage_factory.assert_not_called()
        self.assertEqual(bucket.objects, {})

    def test_blob_mode_keeps_existing_local_attachment_fallback(self):
        content = valid_pdf_bytes()
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / VALID_FILENAME).write_bytes(content)
            with patch.object(
                app_module,
                "get_db_connection",
                return_value=app_module_test_connection({"status": "published"}),
            ), patch.object(app_module, "get_note_storage", return_value=UpstashBlobNoteStorage(FakeBlobBucket())), patch.object(
                app_module, "NOTE_STORAGE_BACKEND", "upstash_blob"
            ), patch.object(app_module, "NOTE_UPLOAD_FOLDER", Path(directory)):
                response = self.client.get(f"/attachments/notes/{VALID_FILENAME}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, content)
        response.close()

    def test_blob_mode_keeps_existing_legacy_attachment_fallback(self):
        content = valid_pdf_bytes()
        with tempfile.TemporaryDirectory() as current_directory, tempfile.TemporaryDirectory() as legacy_directory:
            (Path(legacy_directory) / VALID_FILENAME).write_bytes(content)
            with patch.object(
                app_module,
                "get_db_connection",
                return_value=app_module_test_connection({"status": "published"}),
            ), patch.object(app_module, "get_note_storage", return_value=UpstashBlobNoteStorage(FakeBlobBucket())), patch.object(
                app_module, "NOTE_STORAGE_BACKEND", "upstash_blob"
            ), patch.object(app_module, "NOTE_UPLOAD_FOLDER", Path(current_directory)), patch.object(
                app_module, "LEGACY_NOTE_UPLOAD_FOLDER", Path(legacy_directory)
            ):
                response = self.client.get(f"/attachments/notes/{VALID_FILENAME}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, content)
        response.close()

    def test_database_insert_failure_rolls_back_and_removes_blob(self):
        class FailingCursor:
            def __init__(self):
                self.query = ""

            def execute(self, query, params=None):
                self.query = " ".join(query.split())
                if "INSERT INTO notes" in self.query:
                    raise RuntimeError("simulated insert failure")

            def fetchall(self):
                return [{"lesson_id": 5, "lesson_title": "Lesson", "subject_title": "Subject"}]

            def fetchone(self):
                return {"lesson_id": 5, "subject_id": 9}

            def close(self):
                pass

        class FailingConnection:
            def __init__(self):
                self.cursor_instance = FailingCursor()
                self.rollbacks = 0

            def cursor(self, **kwargs):
                return self.cursor_instance

            def rollback(self):
                self.rollbacks += 1

            def close(self):
                pass

        class TrackingBlobStorage:
            def __init__(self):
                self.saved = []
                self.deleted = []

            def save(self, filename, content):
                self.saved.append((filename, content))

            def delete(self, filename):
                self.deleted.append(filename)

        database = FailingConnection()
        storage = TrackingBlobStorage()
        with app_module.app.test_request_context(
            "/add-notes.html",
            method="POST",
            data={
                "note_title": "Test note",
                "lesson_id": "5",
                "description": "Description",
                "content": "Lesson text",
                "status": "draft",
                "note_file": (BytesIO(valid_pdf_bytes()), "lesson.pdf"),
            },
            content_type="multipart/form-data",
        ):
            from flask import session
            session.update(user_id=10, role="admin")
            with patch.object(app_module, "get_db_connection", return_value=database), patch.object(
                app_module, "get_note_storage", return_value=storage
            ):
                result = app_module.app.view_functions["add_notes"]()

        self.assertEqual(result.status_code, 302)
        self.assertEqual(database.rollbacks, 1)
        self.assertEqual(len(storage.saved), 1)
        self.assertEqual(storage.deleted, [storage.saved[0][0]])

    def test_database_insert_failure_remains_safe_if_blob_cleanup_fails(self):
        class FailingCursor:
            def __init__(self):
                self.query = ""

            def execute(self, query, params=None):
                self.query = " ".join(query.split())
                if "INSERT INTO notes" in self.query:
                    raise RuntimeError("simulated database failure")

            def fetchall(self):
                return [{"lesson_id": 5, "lesson_title": "Lesson", "subject_title": "Subject"}]

            def fetchone(self):
                return {"lesson_id": 5, "subject_id": 9}

            def close(self):
                pass

        class FailingConnection:
            def __init__(self):
                self.cursor_instance = FailingCursor()
                self.rollbacks = 0

            def cursor(self, **kwargs):
                return self.cursor_instance

            def rollback(self):
                self.rollbacks += 1

            def close(self):
                pass

        class CleanupFailureStorage:
            def __init__(self):
                self.saved = []

            def save(self, filename, content):
                self.saved.append(filename)

            def delete(self, filename):
                raise NoteStorageError("provider detail must not escape")

        database = FailingConnection()
        storage = CleanupFailureStorage()
        with app_module.app.test_request_context(
            "/add-notes.html",
            method="POST",
            data={
                "note_title": "Test note",
                "lesson_id": "5",
                "description": "Description",
                "content": "Lesson text",
                "status": "draft",
                "note_file": (BytesIO(valid_pdf_bytes()), "lesson.pdf"),
            },
            content_type="multipart/form-data",
        ):
            from flask import session
            session.update(user_id=10, role="admin")
            with patch.object(app_module, "get_db_connection", return_value=database), patch.object(
                app_module, "get_note_storage", return_value=storage
            ):
                result = app_module.app.view_functions["add_notes"]()

        self.assertEqual(result.status_code, 302)
        self.assertEqual(database.rollbacks, 1)
        self.assertEqual(len(storage.saved), 1)


def app_module_test_connection(row):
    class Cursor:
        def execute(self, query, params=None):
            pass

        def fetchone(self):
            return row

        def close(self):
            pass

    class Connection:
        def cursor(self, **kwargs):
            return Cursor()

        def rollback(self):
            pass

        def close(self):
            pass

    return Connection()


class NeonConfigurationTests(unittest.TestCase):
    def test_neon_url_is_supported_with_tls_and_timeout(self):
        environment = {
            "DATABASE_URL": "postgresql://test_user:test_password@ep-test-pooler.example.test:5432/ilmora?sslmode=require&channel_binding=require",
            "DB_CONNECT_TIMEOUT": "11",
            "DB_SSLMODE": "require",
        }
        with patch.dict(os.environ, environment, clear=True):
            config = validate_database_configuration(require_tls=True)

        self.assertEqual(config["dsn"], environment["DATABASE_URL"])
        self.assertEqual(config["connect_timeout"], 11)
        self.assertEqual(config["sslmode"], "require")
        self.assertNotIn("test_password", repr({k: v for k, v in config.items() if k != "dsn"}))

    def test_neon_url_must_have_tls_in_production(self):
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://test_user:test_password@db.example.test/ilmora"},
            clear=True,
        ):
            with self.assertRaisesRegex(RuntimeError, "Production requires DB_SSLMODE"):
                validate_database_configuration(require_tls=True)


if __name__ == "__main__":
    unittest.main()
