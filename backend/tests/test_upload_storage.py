import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import backend.app as app_module
from werkzeug.security import generate_password_hash


class AttachmentCursor:
    def __init__(self, row):
        self.row = row

    def execute(self, query, params=None):
        pass

    def fetchone(self):
        return self.row

    def close(self):
        pass


class AttachmentConnection:
    def __init__(self, row):
        self.cursor_instance = AttachmentCursor(row)

    def cursor(self, **kwargs):
        return self.cursor_instance

    def rollback(self):
        pass

    def close(self):
        pass


class UploadStorageTests(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        app_module.APP_LOGGER.disabled = True

    def test_default_upload_path_preserves_local_behavior(self):
        with patch.dict(os.environ, {"NOTE_UPLOAD_DIR": ""}):
            upload_path = app_module.resolve_note_upload_folder()

        expected = (Path(app_module.app.root_path) / "uploads" / "notes").resolve()
        self.assertEqual(upload_path, expected)
        self.assertNotEqual(upload_path, Path(app_module.app.static_folder).resolve())
        self.assertNotIn(Path(app_module.app.static_folder).resolve(), upload_path.parents)

    def test_upload_path_can_be_configured_absolute_or_repository_relative(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"NOTE_UPLOAD_DIR": directory}):
                configured = app_module.resolve_note_upload_folder()
            self.assertEqual(configured, Path(directory).resolve())

        with patch.dict(os.environ, {"NOTE_UPLOAD_DIR": "var/private-notes"}):
            configured = app_module.resolve_note_upload_folder()
        self.assertEqual(
            configured,
            (app_module.BASE_DIR / "var" / "private-notes").resolve(),
        )

    def test_upload_path_inside_public_static_is_rejected(self):
        public_static = Path(app_module.app.static_folder).resolve()
        for path in (public_static, public_static / "uploads" / "notes"):
            with self.subTest(path=path):
                with self.assertRaisesRegex(RuntimeError, "outside Flask's public static"):
                    app_module.resolve_note_upload_folder(path)

    def test_private_download_keeps_published_and_admin_draft_rules(self):
        filename = "b" * 32 + ".pdf"
        user = {
            "user_id": 43,
            "full_name": "Admin User",
            "email": "admin@example.test",
            "role": "admin",
            "is_active": True,
            "password_hash": generate_password_hash("test-only-password"),
        }

        with tempfile.TemporaryDirectory() as directory:
            attachment_path = Path(directory) / filename
            attachment_path.write_bytes(b"%PDF-1.4\nprivate-test-content\n")
            with patch.object(app_module, "NOTE_UPLOAD_FOLDER", Path(directory)):
                with patch.object(
                    app_module,
                    "get_db_connection",
                    return_value=AttachmentConnection({"status": "draft"}),
                ):
                    guest_response = self.client.get(f"/attachments/notes/{filename}")
                self.assertEqual(guest_response.status_code, 404)

                with self.client.session_transaction() as session:
                    session.update({
                        "user_id": user["user_id"],
                        "role": "admin",
                        "_password_verifier": app_module.password_session_verifier(
                            user["password_hash"]
                        ),
                    })

                connections = iter((
                    AttachmentConnection(user),
                    AttachmentConnection({"status": "draft"}),
                ))
                with patch.object(
                    app_module,
                    "get_db_connection",
                    side_effect=lambda: next(connections),
                ):
                    admin_response = self.client.get(
                        f"/attachments/notes/{filename}"
                    )

            self.assertEqual(admin_response.status_code, 200)
            self.assertIn("attachment", admin_response.headers["Content-Disposition"])
            admin_response.close()

    def test_legacy_static_upload_url_is_not_directly_public(self):
        filename = "c" * 32 + ".pdf"
        response = self.client.get(f"/static/uploads/notes/{filename}")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
