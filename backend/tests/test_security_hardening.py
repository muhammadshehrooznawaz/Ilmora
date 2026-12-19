import re
import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from pypdf import PdfWriter
from werkzeug.datastructures import FileStorage
from werkzeug.security import generate_password_hash

import backend.app as app_module
from backend.reset_student_password import (
    MAX_PASSWORD_LENGTH as RESET_MAX_PASSWORD_LENGTH,
    valid_password_length,
)


class FakeCursor:
    def __init__(self, row=None):
        self.row = row
        self.rowcount = 0
        self.queries = []

    def execute(self, query, params=None):
        self.queries.append((" ".join(query.split()), params))

    def fetchone(self):
        return self.row

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, row=None):
        self.cursor_instance = FakeCursor(row)
        self.commits = 0
        self.rollbacks = 0

    def cursor(self, **kwargs):
        return self.cursor_instance

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        pass


def make_user(role="student", password="old password"):
    return {
        "user_id": 17,
        "full_name": "Test User",
        "email": "test@example.test",
        "role": role,
        "is_active": True,
        "password_hash": generate_password_hash(password),
    }


def csrf_token(client, path="/login.html"):
    response = client.get(path)
    match = re.search(
        r'name="csrf_token" value="([^"]+)"',
        response.get_data(as_text=True),
    )
    if match is None:
        raise AssertionError(f"No CSRF token rendered by {path}")
    return match.group(1)


def valid_pdf_bytes():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


class SecurityHardeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app_module.app.config.update(TESTING=True)

    def setUp(self):
        app_module.limiter.reset()
        app_module.APP_LOGGER.disabled = True

    def test_login_has_account_and_ip_limits(self):
        client = app_module.app.test_client()
        token = csrf_token(client)
        database_connection = FakeConnection(row=None)

        with patch.object(
            app_module,
            "get_db_connection",
            return_value=database_connection,
        ):
            responses = [
                client.post(
                    "/login.html",
                    data={
                        "csrf_token": token,
                        "email": "attempts@example.test",
                        "password": "incorrect password",
                    },
                )
                for _ in range(6)
            ]

        self.assertEqual([r.status_code for r in responses[:5]], [200] * 5)
        self.assertEqual(responses[5].status_code, 429)
        self.assertIn(b"Too many login attempts", responses[5].data)

        app_module.limiter.reset()
        other_client = app_module.app.test_client()
        other_token = csrf_token(other_client)
        with patch.object(
            app_module,
            "get_db_connection",
            return_value=FakeConnection(row=None),
        ):
            ip_responses = [
                other_client.post(
                    "/login.html",
                    data={
                        "csrf_token": other_token,
                        "email": f"account-{index}@example.test",
                        "password": "incorrect password",
                    },
                )
                for index in range(31)
            ]

        self.assertTrue(all(r.status_code == 200 for r in ip_responses[:30]))
        self.assertEqual(ip_responses[30].status_code, 429)

    def test_password_change_revokes_existing_session(self):
        old_hash = generate_password_hash("old password")
        changed_user = make_user(password="new password")
        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session.update(
                user_id=changed_user["user_id"],
                role="student",
                full_name="Test User",
                email="test@example.test",
                _password_verifier=app_module.password_session_verifier(old_hash),
            )

        with patch.object(
            app_module,
            "get_db_connection",
            return_value=FakeConnection(changed_user),
        ):
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        with client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_unchanged_password_keeps_valid_session(self):
        user = make_user(password="unchanged password")
        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session.update(
                user_id=user["user_id"],
                role="student",
                full_name="Test User",
                email="test@example.test",
                _password_verifier=app_module.password_session_verifier(
                    user["password_hash"]
                ),
            )

        with patch.object(
            app_module,
            "get_db_connection",
            return_value=FakeConnection(user),
        ):
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        with client.session_transaction() as session:
            self.assertEqual(session.get("user_id"), user["user_id"])

    def test_db_test_is_disabled_in_production(self):
        client = app_module.app.test_client()
        with patch.object(app_module, "IS_PRODUCTION", True), patch.object(
            app_module,
            "get_db_connection",
            side_effect=AssertionError("Database must not be called"),
        ):
            response = client.get("/db-test")
        self.assertEqual(response.status_code, 404)

    def test_note_pdf_requires_valid_structure_and_size(self):
        good = FileStorage(
            stream=BytesIO(valid_pdf_bytes()),
            filename="lesson.pdf",
        )
        generated_name, error = app_module.validate_note_pdf(good)
        self.assertIsNone(error)
        self.assertRegex(generated_name, r"^[0-9a-f]{32}\.pdf$")

        fake_pdf = FileStorage(
            stream=BytesIO(b"%PDF- not actually a PDF"),
            filename="spoof.pdf",
        )
        self.assertIsNotNone(app_module.validate_note_pdf(fake_pdf)[1])

        wrong_extension = FileStorage(
            stream=BytesIO(valid_pdf_bytes()),
            filename="lesson.txt",
        )
        self.assertIsNotNone(app_module.validate_note_pdf(wrong_extension)[1])

        oversized = FileStorage(
            stream=BytesIO(b"x" * (app_module.MAX_NOTE_PDF_SIZE + 1)),
            filename="large.pdf",
        )
        self.assertIsNotNone(app_module.validate_note_pdf(oversized)[1])

    def test_attachments_are_validated_and_served_as_downloads(self):
        filename = "a" * 32 + ".pdf"
        with app_module.app.test_request_context():
            self.assertEqual(
                app_module.note_attachment_url(
                    f"/attachments/notes/{filename}"
                ),
                f"/attachments/notes/{filename}",
            )
            self.assertEqual(
                app_module.note_attachment_url(
                    f"/static/uploads/notes/{filename}"
                ),
                f"/attachments/notes/{filename}",
            )
            for unsafe_url in (
                "javascript:alert(1)",
                "https://outside.example/file.pdf",
                "/static/uploads/notes/../../secret.pdf",
            ):
                self.assertIsNone(app_module.note_attachment_url(unsafe_url))

        client = app_module.app.test_client()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / filename
            path.write_bytes(valid_pdf_bytes())
            with patch.object(app_module, "NOTE_UPLOAD_FOLDER", Path(directory)), patch.object(
                app_module,
                "get_db_connection",
                return_value=FakeConnection({"status": "published"}),
            ):
                response = client.get(f"/attachments/notes/{filename}")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, "application/pdf")
            self.assertIn("attachment", response.headers["Content-Disposition"])
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            response.close()

            with patch.object(app_module, "NOTE_UPLOAD_FOLDER", Path(directory)), patch.object(
                app_module,
                "get_db_connection",
                return_value=FakeConnection({"status": "draft"}),
            ):
                denied = client.get(f"/attachments/notes/{filename}")
            self.assertEqual(denied.status_code, 404)

    def test_add_notes_stores_pdf_outside_public_static(self):
        user = make_user(role="admin")

        class NotesCursor(FakeCursor):
            def fetchone(self):
                if self.queries and "SELECT user_id, full_name" in self.queries[-1][0]:
                    return user
                if self.queries and "WHERE lesson_id = %s" in self.queries[-1][0]:
                    return {"lesson_id": 5, "subject_id": 2}
                if self.queries and "RETURNING note_id" in self.queries[-1][0]:
                    return {"note_id": 12}
                return None

            def fetchall(self):
                if self.queries and "FROM lessons l" in self.queries[-1][0]:
                    return [{
                        "lesson_id": 5,
                        "lesson_title": "Lesson",
                        "subject_title": "Subject",
                    }]
                return []

        class NotesConnection(FakeConnection):
            def __init__(self):
                super().__init__()
                self.cursor_instance = NotesCursor()

        connections = []

        def database_connection():
            connection = (
                FakeConnection(user)
                if len(connections) % 2 == 0
                else NotesConnection()
            )
            connections.append(connection)
            return connection

        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session.update(
                user_id=user["user_id"],
                role="admin",
                _password_verifier=app_module.password_session_verifier(
                    user["password_hash"]
                ),
            )

        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ,
            {"NOTE_UPLOAD_DIR": directory},
        ), patch.object(
            app_module,
            "NOTE_UPLOAD_FOLDER",
            app_module.resolve_note_upload_folder(),
        ), patch.object(app_module, "get_db_connection", side_effect=database_connection):
            html = client.get("/add-notes.html").get_data(as_text=True)
            token = re.search(
                r'name="csrf_token" value="([^"]+)"',
                html,
            ).group(1)
            response = client.post(
                "/add-notes.html",
                data={
                    "csrf_token": token,
                    "note_title": "Test note",
                    "lesson_id": "5",
                    "description": "Description",
                    "content": "Study material",
                    "status": "published",
                    "note_file": (BytesIO(valid_pdf_bytes()), "lesson.pdf"),
                },
                content_type="multipart/form-data",
            )

            self.assertEqual(response.status_code, 302)
            self.assertEqual(connections[3].commits, 1)
            insert = next(
                args for query, args in connections[3].cursor_instance.queries
                if "INSERT INTO notes" in query
            )
            self.assertRegex(insert[5], r"^/attachments/notes/[0-9a-f]{32}\.pdf$")
            self.assertTrue((Path(directory) / insert[5].rsplit("/", 1)[1]).is_file())
            self.assertNotEqual(Path(directory), Path(app_module.app.static_folder))

    def test_lesson_completion_requires_student_role(self):
        user = make_user(role="teacher")
        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session.update(
                user_id=user["user_id"],
                role="teacher",
                _password_verifier=app_module.password_session_verifier(
                    user["password_hash"]
                ),
            )

        with patch.object(
            app_module,
            "get_db_connection",
            return_value=FakeConnection(user),
        ):
            token = csrf_token(client)

        with patch.object(
            app_module,
            "get_db_connection",
            return_value=FakeConnection(user),
        ) as database_mock:
            response = client.post(
                "/complete-lesson/23",
                data={"csrf_token": token},
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(database_mock.call_count, 1)

    def test_password_limits_are_consistent(self):
        self.assertEqual(RESET_MAX_PASSWORD_LENGTH, 1024)
        self.assertTrue(valid_password_length("x" * 8))
        self.assertTrue(valid_password_length("x" * 1024))
        self.assertFalse(valid_password_length("x" * 7))
        self.assertFalse(valid_password_length("x" * 1025))

        client = app_module.app.test_client()
        token = csrf_token(client)
        with patch.object(
            app_module,
            "get_db_connection",
            side_effect=AssertionError("Database must not be called"),
        ):
            oversized_login = client.post(
                "/login.html",
                data={
                    "csrf_token": token,
                    "email": "large@example.test",
                    "password": "x" * 1025,
                },
            )
        self.assertEqual(oversized_login.status_code, 400)

        signup_token = csrf_token(client, "/signup.html")
        with patch.object(
            app_module,
            "get_db_connection",
            side_effect=AssertionError("Database must not be called"),
        ):
            oversized_signup = client.post(
                "/signup.html",
                data={
                    "csrf_token": signup_token,
                    "full_name": "Test Student",
                    "email": "large@example.test",
                    "phone": "1234567",
                    "password": "x" * 1025,
                    "confirm_password": "x" * 1025,
                },
            )
        self.assertEqual(oversized_signup.status_code, 400)

    def test_course_admin_actions_use_real_routes_without_simulation(self):
        source = Path("backend/static/js/script.js").read_text(encoding="utf-8")
        template = Path("backend/templates/admin-courses.html").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("const courseTable", source)
        self.assertNotIn("Course updated successfully!", source)
        self.assertNotIn('prompt("Enter Course Name:"', source)
        self.assertIn("url_for('edit_course', course_id=course.course_id)", template)
        self.assertIn("url_for('delete_course', course_id=course.course_id)", template)
        self.assertIn('method="POST"', template)
        self.assertIn('name="csrf_token"', template)

    def test_guest_cannot_open_generic_edit_course_page(self):
        response = app_module.app.test_client().get("/edit-course.html")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login.html"))

    def test_student_cannot_open_generic_or_id_based_course_edit_pages(self):
        user = make_user(role="student")
        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session.update(
                user_id=user["user_id"],
                role="student",
                _password_verifier=app_module.password_session_verifier(
                    user["password_hash"]
                ),
            )

        with patch.object(
            app_module,
            "get_db_connection",
            side_effect=[FakeConnection(user), FakeConnection(user)],
        ):
            generic_response = client.get("/edit-course.html")
            route_response = client.get("/edit-course/12")

        self.assertEqual(generic_response.status_code, 302)
        self.assertTrue(
            generic_response.headers["Location"].endswith("/dashboard.html")
        )
        self.assertEqual(route_response.status_code, 302)
        self.assertTrue(route_response.headers["Location"].endswith("/dashboard.html"))

    def test_admin_generic_edit_page_redirects_and_existing_edit_route_works(self):
        user = make_user(role="admin")
        course = {
            "course_id": 12,
            "title": "Existing Course",
            "category": "Programming",
            "difficulty_level": "Beginner",
            "price_label": "Free",
            "description": "Existing course description",
            "status": "published",
        }
        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session.update(
                user_id=user["user_id"],
                role="admin",
                _password_verifier=app_module.password_session_verifier(
                    user["password_hash"]
                ),
            )

        with patch.object(
            app_module,
            "get_db_connection",
            side_effect=[
                FakeConnection(user),
                FakeConnection(user),
                FakeConnection(course),
            ],
        ):
            generic_response = client.get("/edit-course.html")
            edit_response = client.get("/edit-course/12")

        self.assertEqual(generic_response.status_code, 302)
        self.assertTrue(
            generic_response.headers["Location"].endswith("/admin-courses.html")
        )
        self.assertEqual(edit_response.status_code, 200)
        self.assertIn(b"Existing Course", edit_response.data)

    def test_active_templates_compile(self):
        for template_name in app_module.app.jinja_env.list_templates():
            app_module.app.jinja_env.get_template(template_name)


if __name__ == "__main__":
    unittest.main()
