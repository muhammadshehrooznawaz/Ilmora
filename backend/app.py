
import os
import re
import hashlib
import hmac
import json
import logging
import secrets
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from functools import wraps
from urllib.parse import urlsplit

from dotenv import load_dotenv
import nh3
from flask import (
    Flask,
    render_template,
    abort,
    request,
    redirect,
    url_for,
    flash,
    session,
    send_file,
    g,
    has_request_context,
    jsonify,
)

from jinja2 import TemplateNotFound
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from redis import Redis
from pypdf import PdfReader
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import RequestEntityTooLarge
from markupsafe import Markup
import uuid
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix

# ==========================================
# ENVIRONMENT VARIABLES
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# ==========================================
# DATABASE CONNECTION
# ==========================================

try:
    from .db import get_db_connection, validate_database_configuration
    from .note_storage import (
        LocalNoteStorage,
        NoteStorageError,
        UpstashBlobNoteStorage,
        validate_note_storage_configuration,
    )
except ImportError:
    from db import get_db_connection, validate_database_configuration
    from note_storage import (
        LocalNoteStorage,
        NoteStorageError,
        UpstashBlobNoteStorage,
        validate_note_storage_configuration,
    )


# ==========================================
# FLASK APPLICATION
# ==========================================

app = Flask(__name__)

SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32 or SECRET_KEY.lower() in {
    "a" * 32,
    "0" * 32,
    "1" * 32,
    "change-me-change-me-change-me!!",
}:
    raise RuntimeError(
        "SECRET_KEY must be a non-placeholder value with at least 32 characters."
    )

APP_ENV = os.getenv(
    "APP_ENV",
    os.getenv("ENVIRONMENT", os.getenv("FLASK_ENV", "development"))
).strip().lower()
if APP_ENV not in {"development", "testing", "production"}:
    raise RuntimeError(
        "APP_ENV must be development, testing, or production."
    )
IS_PRODUCTION = APP_ENV == "production"
IS_VERCEL = (
    os.getenv("VERCEL", "").strip() == "1"
    or bool(os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "").strip())
)
RATE_LIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")


def parse_boolean_setting(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise RuntimeError(f"{name} must be set to true or false.")


TRUST_PROXY_HEADERS = parse_boolean_setting("TRUST_PROXY_HEADERS")
TRUSTED_PROXY_COUNT = 0
if TRUST_PROXY_HEADERS:
    try:
        TRUSTED_PROXY_COUNT = int(os.getenv("TRUSTED_PROXY_COUNT", ""))
    except ValueError:
        raise RuntimeError(
            "TRUSTED_PROXY_COUNT must be set when trusted proxy headers are enabled."
        ) from None
    if not 1 <= TRUSTED_PROXY_COUNT <= 10:
        raise RuntimeError("TRUSTED_PROXY_COUNT must be between 1 and 10.")

trusted_hosts_value = os.getenv("TRUSTED_HOSTS", "").strip()
TRUSTED_HOSTS = [
    host.strip()
    for host in trusted_hosts_value.split(",")
    if host.strip()
]
vercel_production_host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "").strip()
if vercel_production_host:
    # This Vercel system variable is the stable production domain. Do not add
    # VERCEL_URL here: it is unique to each deployment, including previews.
    TRUSTED_HOSTS.append(vercel_production_host)
TRUSTED_HOSTS = list(dict.fromkeys(TRUSTED_HOSTS))
if IS_PRODUCTION and not TRUSTED_HOSTS:
    raise RuntimeError(
        "Production requires TRUSTED_HOSTS or VERCEL_PROJECT_PRODUCTION_URL."
    )
if any(
    "*" in host or "/" in host or " " in host
    for host in TRUSTED_HOSTS
):
    raise RuntimeError("TRUSTED_HOSTS contains an invalid host entry.")

if IS_PRODUCTION:
    try:
        storage_uri = urlsplit(RATE_LIMIT_STORAGE_URI)
        storage_port = storage_uri.port
    except ValueError:
        raise RuntimeError(
            "Production RATELIMIT_STORAGE_URI must be a valid Redis URL."
        ) from None
    if (
        storage_uri.scheme != "rediss"
        or not storage_uri.hostname
        or not storage_uri.username
        or not storage_uri.password
        or (storage_port is not None and not 1 <= storage_port <= 65535)
    ):
        raise RuntimeError(
            "Production RATELIMIT_STORAGE_URI must be an authenticated TLS Redis TCP URL."
        )
    validate_database_configuration(require_tls=True)

NOTE_STORAGE_BACKEND = validate_note_storage_configuration(
    app_env=APP_ENV,
)

app.config.update(
    SECRET_KEY=SECRET_KEY,
    DEBUG=(
        not IS_PRODUCTION
        and os.getenv("FLASK_DEBUG", "").strip().lower() == "true"
    ),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=IS_PRODUCTION,
    TRUSTED_HOSTS=TRUSTED_HOSTS or None,
    MAX_CONTENT_LENGTH=6 * 1024 * 1024,
)


class StructuredJsonFormatter(logging.Formatter):
    """Serialize only an allowlist of operational fields, never log messages."""

    def format(self, record):
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        payload = {
            "timestamp": now,
            "severity": record.levelname,
            "event": getattr(record, "event", "application_event"),
        }

        request_id = getattr(record, "request_id", None)
        if has_request_context():
            request_id = request_id or getattr(g, "request_id", None)
            payload.update({
                "method": request.method,
                "endpoint": request.endpoint or "unmatched",
                "client_ip": request.remote_addr,
            })
        if request_id:
            payload["request_id"] = request_id

        for field in (
            "status_code",
            "error_type",
            "sqlstate",
            "database_schema",
            "database_relation",
            "login_stage",
        ):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value

        return json.dumps(payload, separators=(",", ":"))


def configure_structured_logging():
    logger = logging.getLogger("ilmora")
    logger.setLevel(logging.INFO if IS_PRODUCTION else logging.DEBUG)
    logger.propagate = False
    if not any(getattr(handler, "_ilmora_structured", False) for handler in logger.handlers):
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(StructuredJsonFormatter())
        handler._ilmora_structured = True
        logger.addHandler(handler)

    app_logger = app.logger
    app_logger.setLevel(logging.INFO if IS_PRODUCTION else logging.DEBUG)
    app_logger.propagate = False
    app_logger.handlers.clear()
    app_handler = logging.StreamHandler(sys.stderr)
    app_handler.setFormatter(StructuredJsonFormatter())
    app_logger.addHandler(app_handler)
    return logger


APP_LOGGER = configure_structured_logging()


def log_failure(event, error, **safe_context):
    fields = {
        "event": event,
        "error_type": type(error).__name__,
        **safe_context,
    }
    sqlstate = getattr(error, "pgcode", None)
    if isinstance(sqlstate, str) and re.fullmatch(r"[0-9A-Z]{5}", sqlstate):
        fields["sqlstate"] = sqlstate
    diagnostics = getattr(error, "diag", None)
    for source_name, target_name in (
        ("schema_name", "database_schema"),
        ("table_name", "database_relation"),
    ):
        value = getattr(diagnostics, source_name, None)
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]{0,62}", value):
            fields[target_name] = value
    APP_LOGGER.error(event, extra=fields)


if TRUST_PROXY_HEADERS:
    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_for=TRUSTED_PROXY_COUNT,
        x_proto=TRUSTED_PROXY_COUNT,
        x_host=0,
        x_port=0,
        x_prefix=0,
    )

csrf = CSRFProtect(app)
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    storage_uri=RATE_LIMIT_STORAGE_URI,
    strategy="fixed-window",
    headers_enabled=True,
)

MAX_PASSWORD_LENGTH = 1024
LEGACY_NOTE_UPLOAD_FOLDER = Path(app.static_folder) / "uploads" / "notes"
NOTE_ATTACHMENT_PATH = re.compile(
    r"/(?:attachments/notes|static/uploads/notes)/"
    r"([0-9a-f]{32}(?:_[A-Za-z0-9._-]+)?\.pdf)\Z"
)


def resolve_note_upload_folder(configured_path=None):
    """Resolve a private note storage path and reject anything under static."""
    configured_path = (
        os.getenv("NOTE_UPLOAD_DIR", "")
        if configured_path is None
        else str(configured_path)
    ).strip()

    if configured_path:
        upload_folder = Path(configured_path).expanduser()
        if not upload_folder.is_absolute():
            upload_folder = BASE_DIR / upload_folder
    else:
        upload_folder = Path(app.root_path) / "uploads" / "notes"

    upload_folder = upload_folder.resolve()
    static_folder = Path(app.static_folder).resolve()
    try:
        upload_folder.relative_to(static_folder)
    except ValueError:
        return upload_folder

    raise RuntimeError("NOTE_UPLOAD_DIR must be outside Flask's public static directory.")


NOTE_UPLOAD_FOLDER = resolve_note_upload_folder()
_BLOB_NOTE_STORAGE = None


def get_note_storage():
    """Return the configured storage backend, keeping local paths patchable."""
    global _BLOB_NOTE_STORAGE
    if NOTE_STORAGE_BACKEND == "upstash_blob":
        if _BLOB_NOTE_STORAGE is None:
            _BLOB_NOTE_STORAGE = UpstashBlobNoteStorage.from_environment()
        return _BLOB_NOTE_STORAGE
    return LocalNoteStorage(NOTE_UPLOAD_FOLDER)


def sanitize_trusted_html(value):
    """Keep the notes' formatting while removing executable markup."""
    cleaned = nh3.clean(
        value or "",
        tags={
            "a", "blockquote", "br", "code", "em", "h2", "h3", "h4",
            "li", "ol", "p", "pre", "strong", "ul"
        },
        attributes={"a": {"href", "title"}},
        url_schemes={"http", "https", "mailto"},
    )
    return Markup(cleaned)


app.jinja_env.filters["sanitize_html"] = sanitize_trusted_html

# Restrict incoming study-note PDFs and complete-request size.
MAX_NOTE_PDF_SIZE = 5 * 1024 * 1024


def validate_note_pdf(uploaded_file):
    safe_original_name = secure_filename(uploaded_file.filename or "")
    if not safe_original_name.lower().endswith(".pdf"):
        return None, "Please select a valid PDF file."

    uploaded_file.stream.seek(0, os.SEEK_END)
    upload_size = uploaded_file.stream.tell()
    uploaded_file.stream.seek(0)

    if upload_size > MAX_NOTE_PDF_SIZE:
        return None, "PDF uploads must be 5 MB or smaller."

    pdf_content = uploaded_file.stream.read(MAX_NOTE_PDF_SIZE + 1)
    uploaded_file.stream.seek(0)

    validation_error = validate_note_pdf_content(pdf_content)
    if validation_error:
        return None, validation_error

    return f"{uuid.uuid4().hex}.pdf", None


def validate_note_pdf_content(pdf_content):
    if not isinstance(pdf_content, (bytes, bytearray)):
        return "The uploaded file is not a valid PDF document."
    if len(pdf_content) > MAX_NOTE_PDF_SIZE:
        return "PDF uploads must be 5 MB or smaller."

    try:
        reader = PdfReader(BytesIO(pdf_content), strict=True)
        if len(reader.pages) < 1:
            return "The uploaded PDF must contain at least one page."
    except Exception:
        return "The uploaded file is not a valid PDF document."

    return None


def password_session_verifier(password_hash):
    secret = str(app.secret_key).encode("utf-8")
    key = hmac.new(
        secret,
        b"ilmora-password-session-verifier-v1",
        hashlib.sha256,
    ).digest()
    value = password_hash.encode("utf-8")
    return hmac.new(key, value, hashlib.sha256).hexdigest()


def note_attachment_url(file_url):
    if not isinstance(file_url, str):
        return None

    match = NOTE_ATTACHMENT_PATH.fullmatch(file_url)
    if match is None:
        return None

    return url_for("serve_note_attachment", filename=match.group(1))


def login_account_rate_key():
    email = request.form.get("email", "").strip().lower()
    if not email:
        return f"login-empty:{get_remote_address()}"

    email_key = hashlib.sha256(email.encode("utf-8")).hexdigest()
    return f"login-account:{email_key}"


@app.before_request
def assign_request_id():
    # Always generate locally; never accept a client-supplied correlation value.
    g.request_id = secrets.token_hex(16)


@app.after_request
def log_request_and_add_correlation_id(response):
    request_id = getattr(g, "request_id", None)
    if request_id:
        response.headers["X-Request-ID"] = request_id
        APP_LOGGER.info(
            "http_request",
            extra={
                "event": "http_request",
                "request_id": request_id,
                "status_code": response.status_code,
            },
        )
    return response


@app.before_request
def revalidate_user_session():
    user_id = session.get("user_id")

    if request.path.startswith("/static/uploads/notes/"):
        abort(404)

    if user_id is None or request.endpoint in {"static", "health", "readiness"}:
        return None

    connection = get_db_connection()
    if connection is None:
        return "Service temporarily unavailable.", 503

    cursor = None
    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT user_id, full_name, email, role, is_active, password_hash
            FROM users
            WHERE user_id = %s;
        """, (user_id,))
        user = cursor.fetchone()

        if user is None or not user["is_active"]:
            session.clear()
            flash("Your account is unavailable. Please log in again.", "error")
            return None

        session_verifier = session.get("_password_verifier")
        expected_verifier = password_session_verifier(user["password_hash"])
        if (
            not session_verifier
            or not hmac.compare_digest(session_verifier, expected_verifier)
        ):
            session.clear()
            flash("Your password changed. Please log in again.", "error")
            return None

        # Refresh session identity and role from the current database record.
        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]
        return None

    except Exception as error:
        connection.rollback()
        log_failure("session_validation_failed", error)
        return "Service temporarily unavailable.", 503

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


@app.errorhandler(RequestEntityTooLarge)
def request_too_large(error):
    if request.path == "/add-notes.html":
        flash("PDF uploads must be 5 MB or smaller.", "error")
        return redirect(url_for("add_notes"))
    return "Request is too large.", 413


@app.errorhandler(429)
def rate_limit_exceeded(error):
    if request.endpoint == "login":
        return render_template(
            "login.html",
            login_message="Too many login attempts. Please try again later."
        ), 429
    return "Too many requests. Please try again later.", 429

@app.errorhandler(500)
def handle_internal_error(error):
    original = getattr(error, "original_exception", None)
    if original is not None:
        log_failure("unhandled_500", original)
    return "Internal Server Error", 500

# Session settings
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# ==========================================
# ADMIN PAGE SECURITY
# ==========================================

ADMIN_ONLY_PAGES = {
    "admin.html",
    "admin-courses.html",
    "admin-enrollments.html",
    "admin-messages.html",
    "admin-notes.html",
    "students.html",
    "add-course.html",
    "add-notes.html",
    "edit-course.html"
}


def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash(
                "Please log in to access the Admin Panel.",
                "error"
            )
            return redirect(url_for("login"))

        if session.get("role") != "admin":
            flash(
                "You are not authorized to access the Admin Panel.",
                "error"
            )
            return redirect(url_for("dashboard"))

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health", methods=["GET"])
def health():
    """Process liveness only; does not contact backing services."""
    return jsonify(status="ok"), 200


def database_is_ready():
    connection = get_db_connection()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT 1;")
        return cursor.fetchone() is not None
    except Exception:
        return False
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Exception:
                pass
        try:
            connection.rollback()
        except Exception:
            pass
        try:
            connection.close()
        except Exception:
            pass


def rate_limit_store_is_ready():
    try:
        storage_scheme = urlsplit(RATE_LIMIT_STORAGE_URI).scheme
    except ValueError:
        return False
    if storage_scheme not in {"redis", "rediss"}:
        return True

    client = None
    try:
        client = Redis.from_url(
            RATE_LIMIT_STORAGE_URI,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        return bool(client.ping())
    except Exception:
        return False
    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass


@app.route("/ready", methods=["GET"])
def readiness():
    """Optional dependency readiness probe with intentionally generic output."""
    if database_is_ready() and rate_limit_store_is_ready():
        return jsonify(status="ready"), 200

    APP_LOGGER.warning(
        "readiness_failed",
        extra={"event": "readiness_failed"},
    )
    return jsonify(status="not_ready"), 503


# ==========================================
# CONTACT FORM
# ==========================================

@app.route(
    "/contact.html",
    methods=["GET", "POST"]
)
def contact():

    contact_values = {
        "name": "",
        "email": "",
        "subject": "",
        "message": ""
    }

    if request.method == "GET":
        return render_template(
            "contact.html",
            contact_values=contact_values
        )

    contact_values = {
        "name": request.form.get("name", "").strip(),
        "email": request.form.get("email", "").strip().lower(),
        "subject": request.form.get("subject", "").strip(),
        "message": request.form.get("message", "").strip()
    }

    name = contact_values["name"]
    email = contact_values["email"]
    subject = contact_values["subject"]
    message = contact_values["message"]

    if not all(contact_values.values()):
        return render_template(
            "contact.html",
            contact_values=contact_values,
            contact_error="Please fill in all contact fields."
        ), 400

    if len(name) > 150:
        contact_error = "Name must be 150 characters or fewer."

    elif len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        contact_error = "Please enter a valid email address."

    elif len(subject) > 200:
        contact_error = "Subject must be 200 characters or fewer."

    elif len(message) > 5000:
        contact_error = "Message must be 5000 characters or fewer."

    else:
        contact_error = None

    if contact_error:
        return render_template(
            "contact.html",
            contact_values=contact_values,
            contact_error=contact_error
        ), 400

    connection = get_db_connection()

    if connection is None:
        return render_template(
            "contact.html",
            contact_values=contact_values,
            contact_error=(
                "We could not save your message right now. Please try again."
            )
        ), 503

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO contact_messages (
                user_id,
                sender_name,
                sender_email,
                subject,
                message
            )
            VALUES (%s, %s, %s, %s, %s);
        """, (
            session.get("user_id"),
            name,
            email,
            subject,
            message
        ))

        connection.commit()
        flash(
            "Your message has been sent successfully.",
            "success"
        )

        return redirect(url_for("contact"))

    except Exception as error:
        connection.rollback()
        log_failure("contact_submission_failed", error)

        return render_template(
            "contact.html",
            contact_values=contact_values,
            contact_error=(
                "We could not save your message. Please try again."
            )
        ), 500

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


# ==========================================
# DATABASE CONNECTION TEST
# ==========================================

@app.route("/db-test")
def database_test():

    if IS_PRODUCTION:
        abort(404)

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT current_database();")

        database_name = cursor.fetchone()[0]

        cursor.close()

        return (
            f"Database Connected Successfully: {database_name}"
        )

    except Exception as error:
        log_failure("database_test_failed", error)
        return "Database test failed!", 500

    finally:
        connection.close()


@app.route("/notes/pdf-upload-url", methods=["POST"])
@admin_required
def create_note_pdf_upload_url():
    if not IS_VERCEL or NOTE_STORAGE_BACKEND != "upstash_blob":
        abort(404)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Invalid PDF upload request."), 400

    original_name = secure_filename(str(payload.get("filename", "")))
    size = payload.get("size")
    if not original_name.lower().endswith(".pdf"):
        return jsonify(error="Please select a valid PDF file."), 400
    if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= MAX_NOTE_PDF_SIZE:
        return jsonify(error="PDF uploads must be 5 MB or smaller."), 400

    filename = f"{uuid.uuid4().hex}.pdf"
    try:
        upload = get_note_storage().create_signed_upload(filename, size)
    except NoteStorageError as error:
        log_failure("note_attachment_upload_signing_failed", error)
        return jsonify(error="PDF upload is temporarily unavailable."), 503

    session["_pending_note_upload"] = filename
    response = jsonify(
        filename=filename,
        upload_url=upload["url"],
        headers=upload["headers"],
    )
    response.headers["Cache-Control"] = "private, no-store"
    return response


@app.route("/attachments/notes/<filename>")
def serve_note_attachment(filename):

    if re.fullmatch(
        r"[0-9a-f]{32}(?:_[A-Za-z0-9._-]+)?\.pdf",
        filename
    ) is None:
        abort(404)

    connection = get_db_connection()
    if connection is None:
        return "Service temporarily unavailable.", 503

    cursor = None
    attachment_status = None
    try:
        cursor = connection.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT status
            FROM notes
            WHERE file_url = %s
            OR file_url = %s
            LIMIT 1;
        """, (
            f"/attachments/notes/{filename}",
            f"/static/uploads/notes/{filename}"
        ))
        note = cursor.fetchone()
        if note is not None:
            attachment_status = note["status"]

    except Exception as error:
        connection.rollback()
        log_failure("note_attachment_lookup_failed", error)
        return "Unable to load this attachment.", 500

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()

    if attachment_status is None:
        abort(404)

    if attachment_status != "published" and session.get("role") != "admin":
        abort(404)

    if IS_VERCEL and NOTE_STORAGE_BACKEND == "upstash_blob":
        try:
            download_url = get_note_storage().create_signed_download(
                filename,
                download_name="study-material.pdf",
            )
        except NoteStorageError as error:
            log_failure("note_attachment_storage_failed", error)
            return "Attachment storage is temporarily unavailable.", 503

        if download_url is None:
            # Vercel deployments may still carry older packaged local files.
            # Keep the authorization route as the only path to those bytes.
            try:
                pdf_content = LocalNoteStorage(NOTE_UPLOAD_FOLDER).read(filename)
                if pdf_content is None:
                    pdf_content = LocalNoteStorage(LEGACY_NOTE_UPLOAD_FOLDER).read(filename)
            except NoteStorageError as error:
                log_failure("note_attachment_storage_failed", error)
                return "Attachment storage is temporarily unavailable.", 503

            if pdf_content is None:
                abort(404)

            response = send_file(
                BytesIO(pdf_content),
                mimetype="application/pdf",
                as_attachment=True,
                download_name="study-material.pdf",
            )
            response.headers["Cache-Control"] = "private, no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            return response

        response = redirect(download_url, code=302)
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    try:
        pdf_content = get_note_storage().read(filename)
        if pdf_content is None:
            # Keep attachments written by older local versions accessible,
            # including deployments that still have a mounted local directory.
            pdf_content = LocalNoteStorage(NOTE_UPLOAD_FOLDER).read(filename)
        if pdf_content is None:
            pdf_content = LocalNoteStorage(LEGACY_NOTE_UPLOAD_FOLDER).read(filename)
    except NoteStorageError as error:
        log_failure("note_attachment_storage_failed", error)
        return "Attachment storage is temporarily unavailable.", 503

    if pdf_content is None:
        abort(404)

    response = send_file(
        BytesIO(pdf_content),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="study-material.pdf",
        max_age=0,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


# ==========================================
# COURSES PAGE
# ==========================================

@app.route("/courses.html")
def courses():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                course_id,
                title,
                slug,
                description,
                category,
                difficulty_level,
                price_label
            FROM courses
            WHERE status = 'published'
            ORDER BY course_id;
        """)

        courses_data = cursor.fetchall()

        enrolled_course_ids = set()

        if "user_id" in session:

            cursor.execute("""
                SELECT course_id
                FROM enrollments
                WHERE user_id = %s
                AND status = 'active';
            """, (session["user_id"],))

            enrolled_course_ids = {
                row["course_id"]
                for row in cursor.fetchall()
            }

        cursor.close()

        return render_template(
            "courses.html",
            courses=courses_data,
            enrolled_course_ids=enrolled_course_ids
        )

    except Exception as error:
        log_failure("courses_load_failed", error)
        return "Unable to load courses!", 500

    finally:
        connection.close()


# ==========================================
# STUDY NOTES PAGE
# ==========================================

@app.route("/notes.html")
def notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                subject_id,
                title,
                slug,
                description
            FROM subjects
            ORDER BY subject_id;
        """)

        subjects_data = cursor.fetchall()

        cursor.close()

        return render_template(
            "notes.html",
            subjects=subjects_data
        )

    except Exception as error:
        log_failure("notes_load_failed", error)
        return "Unable to load study notes!", 500

    finally:
        connection.close()


# ==========================================
# SUBJECT LESSONS HELPER
# ==========================================

def load_subject_lessons(
    subject_id,
    template_name,
    error_label
):

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                lesson_id,
                subject_id,
                title,
                content,
                display_order
            FROM lessons
            WHERE subject_id = %s
            AND status = 'published'
            ORDER BY display_order;
        """, (subject_id,))

        lessons_data = cursor.fetchall()

        cursor.close()

        return render_template(
            template_name,
            lessons=lessons_data
        )

    except Exception as error:
        log_failure("subject_notes_load_failed", error, category=error_label)
        return f"Unable to load {error_label} notes!", 500

    finally:
        connection.close()


# ==========================================
# SUBJECT NOTES ROUTES
# ==========================================

@app.route("/computer-science-notes.html")
def computer_science_notes():

    return load_subject_lessons(
        1,
        "computer-science-notes.html",
        "Computer Science"
    )


@app.route("/mathematics-notes.html")
def mathematics_notes():

    return load_subject_lessons(
        2,
        "mathematics-notes.html",
        "Mathematics"
    )


@app.route("/english-notes.html")
def english_notes():

    return load_subject_lessons(
        3,
        "english-notes.html",
        "English"
    )


@app.route("/data-science-notes.html")
def data_science_notes():

    return load_subject_lessons(
        4,
        "data-science-notes.html",
        "Data Science"
    )


@app.route("/database-notes.html")
def database_notes():

    return load_subject_lessons(
        5,
        "database-notes.html",
        "Database"
    )


@app.route("/web-development-notes.html")
def web_development_notes():

    return load_subject_lessons(
        6,
        "web-development-notes.html",
        "Web Development"
    )


# ==========================================
# STUDY NOTES VIEWER
# ==========================================

@app.route("/view-notes.html")
def view_notes():

    lesson_id = request.args.get(
        "lesson_id",
        type=int
    )

    if lesson_id is None:
        abort(400)

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                l.lesson_id,
                l.subject_id,
                l.title,
                l.content,
                s.slug AS subject_slug
            FROM lessons l
            JOIN subjects s
                ON l.subject_id = s.subject_id
            WHERE l.lesson_id = %s
            AND l.status = 'published';
        """, (lesson_id,))

        lesson_data = cursor.fetchone()

        if lesson_data is None:
            cursor.close()
            return "Lesson not found!", 404

        back_pages = {
            "computer-science": (
                "/computer-science-notes.html",
                "Back to Computer Science Notes"
            ),

            "mathematics": (
                "/mathematics-notes.html",
                "Back to Mathematics Notes"
            ),

            "english": (
                "/english-notes.html",
                "Back to English Notes"
            ),

            "data-science": (
                "/data-science-notes.html",
                "Back to Data Science Notes"
            ),

            "database": (
                "/database-notes.html",
                "Back to Database Notes"
            ),

            "web-development": (
                "/web-development-notes.html",
                "Back to Web Development Notes"
            )
        }

        back_url, back_label = back_pages.get(
            lesson_data["subject_slug"],
            ("/notes.html", "Back to Study Notes")
        )

        # Load additional notes
        cursor.execute("""
            SELECT
                note_id,
                title,
                description,
                content,
                file_url
            FROM notes
            WHERE lesson_id = %s
            AND status = 'published'
            ORDER BY note_id;
        """, (lesson_id,))

        notes_data = cursor.fetchall()

        for note in notes_data:
            note["attachment_url"] = note_attachment_url(
                note.get("file_url")
            )

        # Check lesson completion
        is_completed = False

        if "user_id" in session:

            cursor.execute("""
                SELECT is_completed
                FROM lesson_progress
                WHERE user_id = %s
                AND lesson_id = %s;
            """, (
                session["user_id"],
                lesson_id
            ))

            progress_data = cursor.fetchone()

            if progress_data:
                is_completed = progress_data["is_completed"]

        cursor.close()

        return render_template(
            "view-notes.html",
            lesson=lesson_data,
            notes=notes_data,
            back_url=back_url,
            back_label=back_label,
            is_completed=is_completed
        )

    except Exception as error:
        log_failure("study_notes_view_failed", error)
        return "Unable to load study material!", 500

    finally:
        connection.close()


# ==========================================
# LESSON COMPLETION BACKEND
# ==========================================

@app.route(
    "/complete-lesson/<int:lesson_id>",
    methods=["POST"]
)
def complete_lesson(lesson_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "student":
        flash(
            "Only student accounts can mark lessons as completed.",
            "error"
        )
        return redirect(
            url_for("view_notes", lesson_id=lesson_id)
        )

    user_id = session["user_id"]

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        # Verify student enrollment
        cursor.execute("""
            SELECT l.lesson_id
            FROM lessons l

            JOIN course_subjects cs
                ON cs.subject_id = l.subject_id

            JOIN enrollments e
                ON e.course_id = cs.course_id

            JOIN courses c
                ON c.course_id = e.course_id

            WHERE l.lesson_id = %s
            AND l.status = 'published'
            AND c.status = 'published'
            AND e.user_id = %s
            AND e.status = 'active'

            LIMIT 1;
        """, (
            lesson_id,
            user_id
        ))

        lesson = cursor.fetchone()

        if lesson is None:
            cursor.close()

            return (
                "You are not enrolled in this lesson's course.",
                403
            )

        # Update existing progress
        cursor.execute("""
            UPDATE lesson_progress
            SET
                is_completed = TRUE,
                completed_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = %s
            AND lesson_id = %s;
        """, (
            user_id,
            lesson_id
        ))

        # Insert progress if it does not exist
        if cursor.rowcount == 0:

            cursor.execute("""
                INSERT INTO lesson_progress (
                    user_id,
                    lesson_id,
                    is_completed,
                    completed_at,
                    updated_at
                )
                VALUES (
                    %s,
                    %s,
                    TRUE,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                );
            """, (
                user_id,
                lesson_id
            ))

        connection.commit()
        cursor.close()

        flash(
            "Lesson marked as completed successfully!",
            "success"
        )

        return redirect(
            url_for(
                "view_notes",
                lesson_id=lesson_id
            )
        )

    except Exception as error:
        connection.rollback()

        log_failure("lesson_completion_failed", error)

        return "Unable to mark lesson as completed.", 500

    finally:
        connection.close()


# ==========================================
# LOGIN BACKEND
# ==========================================

@app.route(
    "/login.html",
    methods=["GET", "POST"]
)
@limiter.limit(
    "5 per 15 minutes",
    key_func=login_account_rate_key,
    methods=["POST"]
)
@limiter.limit(
    "30 per minute",
    key_func=get_remote_address,
    methods=["POST"]
)

def login():

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if len(email) > 254 or len(password) > MAX_PASSWORD_LENGTH:
        return render_template(
            "login.html",
            login_message="Invalid email or password."
        ), 400

    if not email or not password:
        return render_template(
            "login.html",
            login_message="Please enter your email and password."
        )

    stage = "database_connection"

    try:
        connection = get_db_connection()
    except Exception as error:
        log_failure(
            "login_database_connection_error",
            error,
            login_stage=stage
        )
        return render_template(
            "login.html",
            login_message="Unable to log in. Please try again."
        ), 500

    if connection is None:
        log_failure(
            "login_database_connection_failed",
            RuntimeError("Database connection unavailable"),
            login_stage=stage
        )
        return render_template(
            "login.html",
            login_message="Unable to connect to the database. Please try again."
        ), 503

    cursor = None
    stage = "database_cursor"

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        stage = "user_lookup"

        cursor.execute("""
            SELECT
                user_id,
                full_name,
                email,
                password_hash,
                is_active,
                role
            FROM users
            WHERE email = %s;
        """, (email,))

        user = cursor.fetchone()

        stage = "password_verification"

        if user is None or not check_password_hash(
            user["password_hash"],
            password
        ):
            return render_template(
                "login.html",
                login_message="Invalid email or password."
            )

        if not user["is_active"]:
            return render_template(
                "login.html",
                login_message="Your account is currently inactive."
            )

        stage = "session_creation"

        session.clear()

        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        session["_password_verifier"] = password_session_verifier(
            user["password_hash"]
        )

        if request.form.get("remember") == "on":
            session.permanent = True

        stage = "redirect"

        if user["role"] == "admin":
            return redirect(
                url_for("show_page", page="admin.html")
            )

        return redirect(url_for("home"))

    except Exception as error:
        log_failure(
            "login_failed",
            error,
            login_stage=stage
        )

        return render_template(
            "login.html",
            login_message="Unable to log in. Please try again."
        ), 500

    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Exception as error:
                log_failure(
                    "login_cursor_close_failed",
                    error
                )

        try:
            connection.close()
        except Exception as error:
            log_failure(
                "login_connection_close_failed",
                error
            )

# ==========================================
# LOGOUT BACKEND
# ==========================================

@app.route("/logout", methods=["GET"])
def reject_logout_get():
    abort(405)


@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("login"))


# ==========================================
# SIGNUP BACKEND
# ==========================================

@app.route(
    "/signup.html",
    methods=["GET", "POST"]
)
def signup():

    if request.method == "GET":
        return render_template("signup.html")

    full_name = request.form.get(
        "full_name",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    phone = request.form.get(
        "phone",
        ""
    ).strip()

    password = request.form.get(
        "password",
        ""
    )

    confirm_password = request.form.get(
        "confirm_password",
        ""
    )

    if not all([
        full_name,
        email,
        phone,
        password,
        confirm_password
    ]):

        return render_template(
            "signup.html",
            signup_message=(
                "Please fill in all required fields."
            )
        )

    if password != confirm_password:

        return render_template(
            "signup.html",
            signup_message="Passwords do not match."
        )

    if len(password) < 8:

        return render_template(
            "signup.html",
            signup_message=(
                "Password must be at least 8 characters long."
            )
        )

    if len(password) > MAX_PASSWORD_LENGTH:
        return render_template(
            "signup.html",
            signup_message=(
                "Password must be 1024 characters or fewer."
            )
        ), 400

    # Hash password before saving
    password_hash = generate_password_hash(password)

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor()

        # Public signup always creates a student account
        cursor.execute("""
            INSERT INTO users (
                full_name,
                email,
                phone,
                password_hash,
                role
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                'student'
            );
        """, (
            full_name,
            email,
            phone,
            password_hash
        ))

        connection.commit()
        cursor.close()

        return render_template(
            "signup.html",
            signup_message=(
                "Your account has been created successfully! "
                "You can now log in."
            )
        )

    except Exception as error:
        connection.rollback()

        log_failure("signup_failed", error)

        # Duplicate email error
        if getattr(error, "pgcode", None) == "23505":

            return render_template(
                "signup.html",
                signup_message=(
                    "This email address is already registered."
                )
            )

        return render_template(
            "signup.html",
            signup_message=(
                "Unable to create your account. Please try again."
            )
        )

    finally:
        connection.close()


# ==========================================
# ADD COURSE BACKEND - ADMIN ONLY
# ==========================================

@app.route(
    "/add-course",
    methods=["POST"]
)
@admin_required
def add_course():

    title = request.form.get(
        "title",
        ""
    ).strip()

    category = request.form.get(
        "category",
        ""
    ).strip()

    difficulty_level = request.form.get(
        "difficulty_level",
        ""
    ).strip()

    price_label = request.form.get(
        "price_label",
        ""
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    status = request.form.get(
        "status",
        ""
    ).strip().lower()

    if not all([
        title,
        category,
        difficulty_level,
        price_label,
        description,
        status
    ]):

        flash(
            "Please fill in all course fields.",
            "error"
        )

        return redirect(
            url_for(
                "show_page",
                page="add-course.html"
            )
        )

    if status not in ("published", "draft"):

        flash(
            "Invalid course status.",
            "error"
        )

        return redirect(
            url_for(
                "show_page",
                page="add-course.html"
            )
        )

    if difficulty_level not in (
        "Beginner",
        "Intermediate",
        "Advanced"
    ):

        flash(
            "Invalid course level.",
            "error"
        )

        return redirect(
            url_for(
                "show_page",
                page="add-course.html"
            )
        )

    # Generate course slug
    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        title.lower()
    ).strip("-")

    if not slug:

        flash(
            "Please enter a valid course title.",
            "error"
        )

        return redirect(
            url_for(
                "show_page",
                page="add-course.html"
            )
        )

    connection = get_db_connection()

    if connection is None:
        flash(
            "Unable to connect to the database. Please try again.",
            "error"
        )
        return redirect(
            url_for("show_page", page="add-course.html")
        )

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        base_slug = slug
        counter = 1

        # Make slug unique
        while True:

            cursor.execute("""
                SELECT course_id
                FROM courses
                WHERE slug = %s;
            """, (slug,))

            if cursor.fetchone() is None:
                break

            counter += 1
            slug = f"{base_slug}-{counter}"

        cursor.execute("""
            INSERT INTO courses (
                title,
                slug,
                description,
                category,
                difficulty_level,
                price_label,
                status,
                created_by
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s
            )
            RETURNING course_id;
        """, (
            title,
            slug,
            description,
            category,
            difficulty_level,
            price_label,
            status,
            session["user_id"]
        ))

        cursor.fetchone()

        connection.commit()
        cursor.close()

        flash(
            f"Course '{title}' added successfully!",
            "success"
        )

        return redirect(
            url_for("admin_courses")
        )

    except Exception as error:
        connection.rollback()

        log_failure("add_course_failed", error)

        flash(
            "Unable to add course. Please check the information and try again.",
            "error"
        )

        return redirect(
            url_for(
                "show_page",
                page="add-course.html"
            )
        )

    finally:
        connection.close()


# ==========================================
# ADMIN COURSES PAGE - DATABASE
# ==========================================

@app.route("/admin-courses.html")
@admin_required
def admin_courses():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                course_id,
                title,
                category,
                difficulty_level,
                price_label,
                status
            FROM courses
            ORDER BY course_id DESC;
        """)

        courses_data = cursor.fetchall()

        total_courses = len(courses_data)

        active_courses = sum(
            1
            for course in courses_data
            if course["status"] == "published"
        )

        draft_courses = sum(
            1
            for course in courses_data
            if course["status"] == "draft"
        )

        cursor.close()

        return render_template(
            "admin-courses.html",
            courses=courses_data,
            total_courses=total_courses,
            active_courses=active_courses,
            draft_courses=draft_courses
        )

    except Exception as error:
        log_failure("admin_courses_load_failed", error)

        return "Unable to load courses.", 500

    finally:
        connection.close()


# ==========================================
# DELETE COURSE - ADMIN ONLY
# ==========================================

@app.route(
    "/delete-course/<int:course_id>",
    methods=["POST"]
)
@admin_required
def delete_course(course_id):

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                course_id,
                title
            FROM courses
            WHERE course_id = %s;
        """, (course_id,))

        course = cursor.fetchone()

        if course is None:

            cursor.close()

            flash(
                "Course not found.",
                "error"
            )

            return redirect(
                url_for("admin_courses")
            )

        # Protect student enrollment records
        cursor.execute("""
            SELECT COUNT(*) AS enrollment_count
            FROM enrollments
            WHERE course_id = %s;
        """, (course_id,))

        enrollment_data = cursor.fetchone()

        if enrollment_data["enrollment_count"] > 0:

            cursor.close()

            flash(
                "This course has enrolled students and cannot be deleted.",
                "error"
            )

            return redirect(
                url_for("admin_courses")
            )

        cursor.execute("""
            DELETE FROM courses
            WHERE course_id = %s;
        """, (course_id,))

        connection.commit()
        cursor.close()

        flash(
            f"Course '{course['title']}' deleted successfully!",
            "success"
        )

        return redirect(
            url_for("admin_courses")
        )

    except Exception as error:
        connection.rollback()

        log_failure("delete_course_failed", error)

        flash(
            "Unable to delete course. Please try again.",
            "error"
        )

        return redirect(
            url_for("admin_courses")
        )

    finally:
        connection.close()


# ==========================================
# EDIT COURSE - ADMIN ONLY
# ==========================================

@app.route(
    "/edit-course/<int:course_id>",
    methods=["GET", "POST"]
)
@admin_required
def edit_course(course_id):

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        # Get course details
        cursor.execute("""
            SELECT
                course_id,
                title,
                category,
                difficulty_level,
                price_label,
                description,
                status
            FROM courses
            WHERE course_id = %s;
        """, (course_id,))

        course = cursor.fetchone()

        if course is None:

            cursor.close()

            flash(
                "Course not found.",
                "error"
            )

            return redirect(
                url_for("admin_courses")
            )

        # Update course
        if request.method == "POST":

            title = request.form.get(
                "title",
                ""
            ).strip()

            category = request.form.get(
                "category",
                ""
            ).strip()

            difficulty_level = request.form.get(
                "difficulty_level",
                ""
            ).strip()

            price_label = request.form.get(
                "price_label",
                ""
            ).strip()

            description = request.form.get(
                "description",
                ""
            ).strip()

            status = request.form.get(
                "status",
                ""
            ).strip().lower()

            if not all([
                title,
                category,
                difficulty_level,
                price_label,
                description,
                status
            ]):

                flash(
                    "Please fill in all course fields.",
                    "error"
                )

                return render_template(
                    "edit-course.html",
                    course=course
                )

            if difficulty_level not in (
                "Beginner",
                "Intermediate",
                "Advanced"
            ):

                flash(
                    "Invalid course level.",
                    "error"
                )

                return render_template(
                    "edit-course.html",
                    course=course
                )

            if status not in (
                "published",
                "draft"
            ):

                flash(
                    "Invalid course status.",
                    "error"
                )

                return render_template(
                    "edit-course.html",
                    course=course
                )

            cursor.execute("""
                UPDATE courses
                SET
                    title = %s,
                    category = %s,
                    difficulty_level = %s,
                    price_label = %s,
                    description = %s,
                    status = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE course_id = %s;
            """, (
                title,
                category,
                difficulty_level,
                price_label,
                description,
                status,
                course_id
            ))

            connection.commit()
            cursor.close()

            flash(
                f"Course '{title}' updated successfully!",
                "success"
            )

            return redirect(
                url_for("admin_courses")
            )

        cursor.close()

        return render_template(
            "edit-course.html",
            course=course
        )

    except Exception as error:
        connection.rollback()

        log_failure("edit_course_failed", error)

        flash(
            "Unable to edit course. Please try again.",
            "error"
        )

        return redirect(
            url_for("admin_courses")
        )

    finally:
        connection.close()


# ==========================================
# COURSE ENROLLMENT BACKEND
# ==========================================

@app.route("/enroll.html")
def enrollment_form():

    if "user_id" not in session:
        flash(
            "Please log in with a student account to enroll in a course.",
            "error"
        )
        return redirect(url_for("login"))

    if session.get("role") != "student":
        flash(
            "Only student accounts can enroll in courses.",
            "error"
        )
        return redirect(url_for("courses"))

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                course_id,
                title
            FROM courses
            WHERE status = 'published'
            ORDER BY title;
        """)

        courses_data = cursor.fetchall()
        cursor.close()

        return render_template(
            "enroll.html",
            courses=courses_data
        )

    except Exception as error:
        log_failure("enrollment_form_load_failed", error)
        return "Unable to load published courses.", 500

    finally:
        connection.close()


@app.route(
    "/enroll/<int:course_id>",
    methods=["POST"]
)
@app.route(
    "/enroll",
    defaults={"course_id": None},
    methods=["POST"]
)
def enroll_course(course_id):

    is_generic_form = course_id is None

    if is_generic_form:
        course_id = request.form.get(
            "course_id",
            type=int
        )

    if "user_id" not in session:
        flash(
            "Please log in with a student account to enroll in a course.",
            "error"
        )
        return redirect(url_for("login"))

    if session.get("role") != "student":

        flash(
            "Only student accounts can enroll in courses.",
            "error"
        )

        return redirect(
            url_for("courses")
        )

    if course_id is None or course_id <= 0:
        flash(
            "Please select a valid published course.",
            "error"
        )
        return redirect(
            url_for("enrollment_form")
        )

    user_id = session["user_id"]

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        # Check course availability
        cursor.execute("""
            SELECT course_id
            FROM courses
            WHERE course_id = %s
            AND status = 'published';
        """, (course_id,))

        course = cursor.fetchone()

        if course is None:

            cursor.close()

            return "Course not found!", 404

        # Insert once; the database uniqueness constraint handles races.
        cursor.execute("""
            INSERT INTO enrollments (
                user_id,
                course_id,
                enrolled_at,
                status
            )
            VALUES (
                %s,
                %s,
                CURRENT_TIMESTAMP,
                'active'
            )
            ON CONFLICT (user_id, course_id)
            DO NOTHING
            RETURNING enrollment_id;
        """, (
            user_id,
            course_id
        ))

        enrollment = cursor.fetchone()

        if enrollment is not None:
            connection.commit()
            cursor.close()

            flash(
                "You have successfully enrolled in this course!",
                "success"
            )

            return redirect(
                url_for("dashboard")
            )

        # No row was inserted because this student-course pair already exists.
        cursor.execute("""
            SELECT status
            FROM enrollments
            WHERE user_id = %s
            AND course_id = %s;
        """, (
            user_id,
            course_id
        ))

        existing_enrollment = cursor.fetchone()
        connection.commit()
        cursor.close()

        if existing_enrollment is None:
            flash(
                "Unable to confirm your enrollment. Please try again.",
                "error"
            )

        elif existing_enrollment["status"] == "active":
            flash(
                "You are already enrolled in this course.",
                "error"
            )

        elif existing_enrollment["status"] == "completed":
            flash(
                "You have already completed this course.",
                "error"
            )

        else:
            flash(
                "Your enrollment for this course was cancelled. "
                "Please contact support to reactivate it.",
                "error"
            )

        return redirect(
            url_for("enrollment_form")
            if is_generic_form
            else url_for("courses")
        )

    except Exception as error:
        connection.rollback()

        log_failure("enrollment_failed", error)

        return "Unable to enroll in this course.", 500

    finally:
        connection.close()


# ==========================================
# STUDENT DASHBOARD BACKEND
# ==========================================

@app.route("/dashboard.html")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") == "admin":

        return redirect(
            url_for(
                "show_page",
                page="admin.html"
            )
        )

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        user_id = session["user_id"]

        # Dashboard statistics
        cursor.execute("""
            WITH enrolled AS (

                SELECT DISTINCT course_id
                FROM enrollments
                WHERE user_id = %s
                AND status = 'active'

            ),

            course_lessons AS (

                SELECT DISTINCT
                    ec.course_id,
                    l.lesson_id

                FROM enrolled ec

                JOIN course_subjects cs
                    ON cs.course_id = ec.course_id

                JOIN lessons l
                    ON l.subject_id = cs.subject_id

                WHERE l.status = 'published'

            ),

            progress AS (

                SELECT
                    cl.course_id,
                    cl.lesson_id,

                    COALESCE(
                        lp.is_completed,
                        FALSE
                    ) AS is_completed

                FROM course_lessons cl

                LEFT JOIN lesson_progress lp
                    ON lp.lesson_id = cl.lesson_id
                    AND lp.user_id = %s

            )

            SELECT

                (
                    SELECT COUNT(*)
                    FROM courses
                    WHERE status = 'published'
                ) AS available_courses,

                (
                    SELECT COUNT(*)
                    FROM enrolled
                ) AS enrolled_courses,

                (
                    SELECT COUNT(*)
                    FROM (
                        SELECT course_id
                        FROM progress
                        GROUP BY course_id

                        HAVING COUNT(*) > 0
                        AND BOOL_AND(is_completed)

                    ) AS completed
                ) AS completed_courses,

                CASE

                    WHEN COUNT(*) = 0 THEN 0

                    ELSE ROUND(
                        100.0 *
                        COUNT(*) FILTER (
                            WHERE is_completed = TRUE
                        ) / COUNT(*)
                    )

                END AS learning_progress

            FROM progress;
        """, (
            user_id,
            user_id
        ))

        stats = cursor.fetchone()

        # Student enrolled courses
        cursor.execute("""
            SELECT

                c.course_id,
                c.title,
                c.slug,
                c.description,
                c.category,

                COUNT(
                    DISTINCT l.lesson_id
                ) AS total_lessons,

                COUNT(
                    DISTINCT l.lesson_id
                ) FILTER (
                    WHERE COALESCE(
                        lp.is_completed,
                        FALSE
                    ) = TRUE
                ) AS completed_lessons,

                CASE

                    WHEN COUNT(
                        DISTINCT l.lesson_id
                    ) = 0 THEN 0

                    ELSE ROUND(
                        100.0 *

                        COUNT(
                            DISTINCT l.lesson_id
                        ) FILTER (
                            WHERE COALESCE(
                                lp.is_completed,
                                FALSE
                            ) = TRUE
                        )

                        /

                        COUNT(
                            DISTINCT l.lesson_id
                        )
                    )

                END AS progress_percentage

            FROM enrollments e

            JOIN courses c
                ON c.course_id = e.course_id

            LEFT JOIN course_subjects cs
                ON cs.course_id = c.course_id

            LEFT JOIN lessons l
                ON l.subject_id = cs.subject_id
                AND l.status = 'published'

            LEFT JOIN lesson_progress lp
                ON lp.lesson_id = l.lesson_id
                AND lp.user_id = e.user_id

            WHERE e.user_id = %s
            AND e.status = 'active'
            AND c.status = 'published'

            GROUP BY
                c.course_id,
                c.title,
                c.slug,
                c.description,
                c.category

            ORDER BY c.title;
        """, (user_id,))

        my_courses = cursor.fetchall()

        cursor.close()

        return render_template(
            "dashboard.html",
            full_name=session.get("full_name"),
            stats=stats,
            my_courses=my_courses
        )

    except Exception as error:
        log_failure("student_dashboard_load_failed", error)

        return "Unable to load dashboard.", 500

    finally:
        connection.close()


# ==========================================
# ADMIN DASHBOARD - DATABASE STATISTICS
# ==========================================

@app.route("/admin.html")
@admin_required
def admin_dashboard():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM users
                 WHERE role = 'student') AS total_students,
                (SELECT COUNT(*) FROM courses) AS total_courses,
                (SELECT COUNT(*) FROM enrollments) AS total_enrollments,
                (SELECT COUNT(*) FROM contact_messages) AS total_messages;
        """)

        stats = cursor.fetchone()
        cursor.close()

        return render_template(
            "admin.html",
            stats=stats
        )

    except Exception as error:
        connection.rollback()
        log_failure("admin_dashboard_load_failed", error)
        return "Unable to load admin dashboard.", 500

    finally:
        connection.close()


# ==========================================
# STUDENT MANAGEMENT - DATABASE
# ==========================================

@app.route("/students.html")
@admin_required
def students():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                COUNT(*) AS total_students,
                COUNT(*) FILTER (
                    WHERE is_active = TRUE
                ) AS active_students,
                COUNT(*) FILTER (
                    WHERE is_active = FALSE
                ) AS inactive_students
            FROM users
            WHERE role = 'student';
        """)

        stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                user_id,
                full_name,
                email,
                created_at,
                is_active
            FROM users
            WHERE role = 'student'
            ORDER BY created_at DESC, user_id DESC;
        """)

        student_rows = cursor.fetchall()
        cursor.close()

        return render_template(
            "students.html",
            stats=stats,
            students=student_rows
        )

    except Exception as error:
        connection.rollback()
        log_failure("student_list_load_failed", error)
        return "Unable to load student accounts.", 500

    finally:
        connection.close()


# ==========================================
# STUDENT ACCOUNT STATUS - ADMIN ONLY
# ==========================================

@app.route(
    "/admin/students/<int:user_id>/<action>",
    methods=["POST"]
)
@admin_required
def update_student_status(user_id, action):

    if user_id <= 0:
        flash("Invalid student account.", "error")
        return redirect(url_for("students"))

    if action not in ("deactivate", "reactivate"):
        flash("Invalid student account action.", "error")
        return redirect(url_for("students"))

    if action == "deactivate" and user_id == session.get("user_id"):
        flash("You cannot deactivate your own account.", "error")
        return redirect(url_for("students"))

    connection = get_db_connection()

    if connection is None:
        flash(
            "Unable to update the student account right now.",
            "error"
        )
        return redirect(url_for("students"))

    cursor = None

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT is_active
            FROM users
            WHERE user_id = %s
            AND role = 'student'
            FOR UPDATE;
        """, (user_id,))

        student = cursor.fetchone()

        if student is None:
            connection.rollback()
            flash("Student account not found.", "error")
            return redirect(url_for("students"))

        new_status = action == "reactivate"

        if student["is_active"] == new_status:
            connection.rollback()
            flash(
                "Student account is already "
                f"{'active' if new_status else 'inactive'}.",
                "info"
            )
            return redirect(url_for("students"))

        cursor.execute("""
            UPDATE users
            SET
                is_active = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = %s
            AND role = 'student';
        """, (
            new_status,
            user_id
        ))

        if cursor.rowcount != 1:
            connection.rollback()
            flash("Student account could not be updated.", "error")
            return redirect(url_for("students"))

        connection.commit()
        flash(
            "Student account "
            f"{'reactivated' if new_status else 'deactivated'} "
            "successfully.",
            "success"
        )

        return redirect(url_for("students"))

    except Exception as error:
        connection.rollback()
        log_failure("student_status_update_failed", error)
        flash("Unable to update the student account.", "error")
        return redirect(url_for("students"))

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


# ==========================================
# ADMIN ENROLLMENT MANAGEMENT
# ==========================================

@app.route("/admin-enrollments.html")
@admin_required
def admin_enrollments():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                COUNT(*) AS total_enrollments,
                COUNT(*) FILTER (
                    WHERE status = 'active'
                ) AS active_enrollments,
                COUNT(*) FILTER (
                    WHERE status = 'completed'
                ) AS completed_enrollments,
                COUNT(*) FILTER (
                    WHERE status = 'cancelled'
                ) AS cancelled_enrollments
            FROM enrollments;
        """)

        stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                e.enrollment_id,
                u.full_name AS student_name,
                u.email AS student_email,
                c.title AS course_title,
                e.enrolled_at,
                e.status
            FROM enrollments e
            JOIN users u
                ON u.user_id = e.user_id
            JOIN courses c
                ON c.course_id = e.course_id
            ORDER BY e.enrolled_at DESC, e.enrollment_id DESC;
        """)

        enrollment_rows = cursor.fetchall()
        cursor.close()

        return render_template(
            "admin-enrollments.html",
            stats=stats,
            enrollments=enrollment_rows
        )

    except Exception as error:
        connection.rollback()
        log_failure("admin_enrollment_list_load_failed", error)
        return "Unable to load enrollment records.", 500

    finally:
        connection.close()


@app.route(
    "/admin/enrollments/<int:enrollment_id>/status",
    methods=["POST"]
)
@admin_required
def update_enrollment_status(enrollment_id):

    valid_statuses = ("active", "completed", "cancelled")
    status = request.form.get("status", "").strip().lower()

    if enrollment_id <= 0:
        flash("Invalid enrollment record.", "error")
        return redirect(url_for("admin_enrollments"))

    if status not in valid_statuses:
        flash("Invalid enrollment status.", "error")
        return redirect(url_for("admin_enrollments"))

    connection = get_db_connection()

    if connection is None:
        flash("Unable to update the enrollment right now.", "error")
        return redirect(url_for("admin_enrollments"))

    cursor = None

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT status
            FROM enrollments
            WHERE enrollment_id = %s
            FOR UPDATE;
        """, (enrollment_id,))

        enrollment = cursor.fetchone()

        if enrollment is None:
            connection.rollback()
            flash("Enrollment record not found.", "error")
            return redirect(url_for("admin_enrollments"))

        if enrollment["status"] == status:
            connection.rollback()
            flash("Enrollment already has that status.", "info")
            return redirect(url_for("admin_enrollments"))

        cursor.execute("""
            UPDATE enrollments
            SET status = %s
            WHERE enrollment_id = %s;
        """, (
            status,
            enrollment_id
        ))

        if cursor.rowcount != 1:
            connection.rollback()
            flash("Enrollment record could not be updated.", "error")
            return redirect(url_for("admin_enrollments"))

        connection.commit()
        flash("Enrollment status updated successfully.", "success")
        return redirect(url_for("admin_enrollments"))

    except Exception as error:
        connection.rollback()
        log_failure("enrollment_status_update_failed", error)
        flash("Unable to update the enrollment status.", "error")
        return redirect(url_for("admin_enrollments"))

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


# ==========================================
# ADMIN CONTACT MESSAGE MANAGEMENT
# ==========================================

@app.route("/admin-messages.html")
@admin_required
def admin_messages():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                COUNT(*) AS total_messages,
                COUNT(*) FILTER (
                    WHERE status = 'unread'
                ) AS unread_messages,
                COUNT(*) FILTER (
                    WHERE status = 'read'
                ) AS read_messages,
                COUNT(*) FILTER (
                    WHERE status = 'replied'
                ) AS replied_messages
            FROM contact_messages;
        """)

        stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                message_id,
                sender_name,
                sender_email,
                subject,
                message,
                status,
                created_at
            FROM contact_messages
            ORDER BY created_at DESC, message_id DESC;
        """)

        message_rows = cursor.fetchall()
        cursor.close()

        return render_template(
            "admin-messages.html",
            stats=stats,
            messages=message_rows
        )

    except Exception as error:
        connection.rollback()
        log_failure("admin_message_list_load_failed", error)
        return "Unable to load contact messages.", 500

    finally:
        connection.close()


@app.route(
    "/admin/messages/<int:message_id>/status",
    methods=["POST"]
)
@admin_required
def update_contact_message_status(message_id):

    valid_statuses = ("unread", "read", "replied")
    status = request.form.get("status", "").strip().lower()

    if message_id <= 0:
        flash("Invalid contact message.", "error")
        return redirect(url_for("admin_messages"))

    if status not in valid_statuses:
        flash("Invalid contact message status.", "error")
        return redirect(url_for("admin_messages"))

    connection = get_db_connection()

    if connection is None:
        flash("Unable to update the message right now.", "error")
        return redirect(url_for("admin_messages"))

    cursor = None

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT status
            FROM contact_messages
            WHERE message_id = %s
            FOR UPDATE;
        """, (message_id,))

        message = cursor.fetchone()

        if message is None:
            connection.rollback()
            flash("Contact message not found.", "error")
            return redirect(url_for("admin_messages"))

        if message["status"] == status:
            connection.rollback()
            flash("Message already has that status.", "info")
            return redirect(url_for("admin_messages"))

        cursor.execute("""
            UPDATE contact_messages
            SET status = %s
            WHERE message_id = %s;
        """, (
            status,
            message_id
        ))

        if cursor.rowcount != 1:
            connection.rollback()
            flash("Contact message could not be updated.", "error")
            return redirect(url_for("admin_messages"))

        connection.commit()
        flash("Contact message status updated successfully.", "success")
        return redirect(url_for("admin_messages"))

    except Exception as error:
        connection.rollback()
        log_failure("contact_message_status_update_failed", error)
        flash("Unable to update the contact message status.", "error")
        return redirect(url_for("admin_messages"))

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


@app.route(
    "/admin/messages/<int:message_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_contact_message(message_id):

    if message_id <= 0:
        flash("Invalid contact message.", "error")
        return redirect(url_for("admin_messages"))

    connection = get_db_connection()

    if connection is None:
        flash("Unable to delete the message right now.", "error")
        return redirect(url_for("admin_messages"))

    cursor = None

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            DELETE FROM contact_messages
            WHERE message_id = %s
            RETURNING message_id;
        """, (message_id,))

        deleted_message = cursor.fetchone()

        if deleted_message is None:
            connection.rollback()
            flash("Contact message not found.", "error")
            return redirect(url_for("admin_messages"))

        connection.commit()
        flash("Contact message deleted successfully.", "success")
        return redirect(url_for("admin_messages"))

    except Exception as error:
        connection.rollback()
        log_failure("contact_message_delete_failed", error)
        flash("Unable to delete the contact message.", "error")
        return redirect(url_for("admin_messages"))

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


# ==========================================
# ADMIN NOTES MANAGEMENT - DATABASE
# ==========================================

@app.route("/admin-notes.html")
@admin_required
def admin_notes():

    connection = get_db_connection()

    if connection is None:
        return "Database Connection Failed!", 500

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        cursor.execute("""
            SELECT
                n.note_id,
                n.title,
                n.description,
                n.status,
                n.file_url,
                l.title AS lesson_title,
                s.title AS subject_title
            FROM notes n
            JOIN lessons l
                ON l.lesson_id = n.lesson_id
            JOIN subjects s
                ON s.subject_id = l.subject_id
            ORDER BY n.note_id DESC;
        """)

        notes_data = cursor.fetchall()

        for note in notes_data:
            note["attachment_url"] = note_attachment_url(
                note.get("file_url")
            )

        cursor.execute("""
            SELECT
                COUNT(*) AS total_notes,
                COUNT(*) FILTER (
                    WHERE status = 'published'
                ) AS published_notes,
                COUNT(*) FILTER (
                    WHERE status = 'draft'
                ) AS draft_notes
            FROM notes;
        """)

        stats = cursor.fetchone()

        cursor.close()

        return render_template(
            "admin-notes.html",
            notes=notes_data,
            stats=stats
        )

    except Exception as error:
        log_failure("admin_notes_load_failed", error)
        return "Unable to load study notes!", 500

    finally:
        connection.close()


# ==========================================
# ADD STUDY NOTES - ADMIN ONLY
# ==========================================

@app.route(
    "/add-notes.html",
    methods=["GET", "POST"]
)
@admin_required
def add_notes():
    stored_attachment_name = None
    note_storage = None
    attachment_committed = False

    remote_attachment_name = request.form.get(
        "uploaded_note_filename", ""
    ).strip() if request.method == "POST" else ""
    if (
        remote_attachment_name
        and IS_VERCEL
        and NOTE_STORAGE_BACKEND == "upstash_blob"
        and session.get("_pending_note_upload") == remote_attachment_name
        and re.fullmatch(r"[0-9a-f]{32}\.pdf", remote_attachment_name)
    ):
        stored_attachment_name = remote_attachment_name
        try:
            note_storage = get_note_storage()
        except NoteStorageError as error:
            log_failure("note_attachment_storage_failed", error)
            session.pop("_pending_note_upload", None)
            flash("PDF storage is temporarily unavailable. Please try again.", "error")
            return redirect(url_for("add_notes")), 503

    connection = get_db_connection()

    if connection is None:
        if stored_attachment_name and note_storage is not None:
            try:
                note_storage.delete(stored_attachment_name)
            except NoteStorageError as cleanup_error:
                log_failure("note_attachment_cleanup_failed", cleanup_error)
            session.pop("_pending_note_upload", None)
        return "Database Connection Failed!", 503

    try:
        cursor = connection.cursor(
            cursor_factory=RealDictCursor
        )

        # Load actual lessons and subjects for the form
        cursor.execute("""
            SELECT
                l.lesson_id,
                l.title AS lesson_title,
                s.title AS subject_title
            FROM lessons l
            JOIN subjects s
                ON s.subject_id = l.subject_id
            ORDER BY s.subject_id, l.display_order;
        """)

        lessons_data = cursor.fetchall()

        if request.method == "GET":
            cursor.close()

            return render_template(
                "add-notes.html",
                lessons=lessons_data,
                vercel_direct_upload=IS_VERCEL,
            )

        # Receive form data
        title = request.form.get(
            "note_title", ""
        ).strip()

        lesson_id = request.form.get(
            "lesson_id", type=int
        )

        description = request.form.get(
            "description", ""
        ).strip()

        content = request.form.get(
            "content", ""
        ).strip()

        status = request.form.get(
            "status", "draft"
        ).strip().lower()

        if not all([
            title,
            lesson_id,
            description,
            content
        ]):
            flash(
                "Please fill in all required fields.",
                "error"
            )

            cursor.close()

            return render_template(
                "add-notes.html",
                lessons=lessons_data,
                vercel_direct_upload=IS_VERCEL,
            )

        if status not in ("published", "draft"):
            flash("Invalid publication status.", "error")

            cursor.close()

            return render_template(
                "add-notes.html",
                lessons=lessons_data
            )

        # Verify selected lesson
        cursor.execute("""
            SELECT
                lesson_id,
                subject_id
            FROM lessons
            WHERE lesson_id = %s;
        """, (lesson_id,))

        lesson = cursor.fetchone()

        if lesson is None:
            flash("Selected lesson does not exist.", "error")
            cursor.close()

            return render_template(
                "add-notes.html",
                lessons=lessons_data
            )

        # Optional PDF upload
        file_url = None
        uploaded_file = request.files.get("note_file")

        if remote_attachment_name:
            if (
                not IS_VERCEL
                or NOTE_STORAGE_BACKEND != "upstash_blob"
                or stored_attachment_name != remote_attachment_name
                or (uploaded_file and uploaded_file.filename)
            ):
                flash("The uploaded PDF is no longer valid. Please select it again.", "error")
                cursor.close()
                return render_template(
                    "add-notes.html",
                    lessons=lessons_data,
                    vercel_direct_upload=IS_VERCEL,
                ), 400

            pdf_content = note_storage.read(remote_attachment_name)
            if pdf_content is None:
                flash("The uploaded PDF could not be found. Please select it again.", "error")
                cursor.close()
                return render_template(
                    "add-notes.html",
                    lessons=lessons_data,
                    vercel_direct_upload=IS_VERCEL,
                ), 400

            upload_error = validate_note_pdf_content(pdf_content)
            if upload_error:
                flash(upload_error, "error")
                cursor.close()
                return render_template(
                    "add-notes.html",
                    lessons=lessons_data,
                    vercel_direct_upload=IS_VERCEL,
                ), 400

            file_url = f"/attachments/notes/{remote_attachment_name}"

        elif uploaded_file and uploaded_file.filename:
            unique_name, upload_error = validate_note_pdf(uploaded_file)

            if upload_error:
                flash(upload_error, "error")
                cursor.close()
                return render_template(
                    "add-notes.html",
                    lessons=lessons_data
                ), 400

            pdf_content = uploaded_file.stream.read(MAX_NOTE_PDF_SIZE + 1)
            note_storage = get_note_storage()
            note_storage.save(unique_name, pdf_content)
            stored_attachment_name = unique_name

            file_url = f"/attachments/notes/{unique_name}"

        # Save note in PostgreSQL
        cursor.execute("""
            INSERT INTO notes (
                subject_id,
                lesson_id,
                title,
                description,
                content,
                file_url,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING note_id;
        """, (
            lesson["subject_id"],
            lesson_id,
            title,
            description,
            content,
            file_url,
            status
        ))

        new_note = cursor.fetchone()

        connection.commit()
        attachment_committed = True
        if stored_attachment_name:
            session.pop("_pending_note_upload", None)
        cursor.close()

        flash(
            f"Study note '{title}' added successfully!",
            "success"
        )

        return redirect(url_for("admin_notes"))

    except Exception as error:
        connection.rollback()

        log_failure("add_study_notes_failed", error)

        flash(
            "Unable to save study notes. Please check the form and database.",
            "error"
        )

        return redirect(url_for("add_notes"))

    finally:
        if stored_attachment_name and note_storage is not None and not attachment_committed:
            try:
                note_storage.delete(stored_attachment_name)
            except NoteStorageError as cleanup_error:
                log_failure("note_attachment_cleanup_failed", cleanup_error)
            if session.get("_pending_note_upload") == stored_attachment_name:
                session.pop("_pending_note_upload", None)
        connection.close()


# ==========================================
# OTHER HTML PAGES - ADMIN SECURITY
# ==========================================

@app.route("/<page>")
def show_page(page):

    if not page.endswith(".html"):
        abort(404)

    # Protect admin pages
    if page in ADMIN_ONLY_PAGES:

        if "user_id" not in session:

            flash(
                "Please log in to access the Admin Panel.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        if session.get("role") != "admin":

            flash(
                "You are not authorized to access the Admin Panel.",
                "error"
            )

            return redirect(
                url_for("dashboard")
            )

        # The edit template needs a course_id and is only valid through the
        # dedicated admin-protected /edit-course/<course_id> route.
        if page == "edit-course.html":
            return redirect(url_for("admin_courses"))

    try:
        return render_template(page)

    except TemplateNotFound:
        abort(404)


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])


