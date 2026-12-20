"""Read-only schema inspection and guarded missing-table setup helpers.

These utilities intentionally do not load dotenv files. A caller must provide
the database connection through its process environment and name the database
it expects to inspect or change.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import psycopg2
from psycopg2.extensions import parse_dsn


@dataclass(frozen=True)
class ColumnSpec:
    data_type: str
    max_length: int | None = None
    nullable: bool = True
    identity: bool = False
    default: bool = False


def _col(data_type, max_length=None, nullable=True, identity=False, default=False):
    return ColumnSpec(data_type, max_length, nullable, identity, default)


TABLE_COLUMNS = {
    "users": {
        "user_id": _col("bigint", nullable=False, identity=True),
        "full_name": _col("character varying", 150, nullable=False),
        "email": _col("character varying", 255, nullable=False),
        "password_hash": _col("text", nullable=False),
        "role": _col("character varying", 20, nullable=False, default=True),
        "is_active": _col("boolean", nullable=False, default=True),
        "created_at": _col("timestamp without time zone", nullable=False, default=True),
        "updated_at": _col("timestamp without time zone", nullable=False, default=True),
        "phone": _col("character varying", 20),
    },
    "subjects": {
        "subject_id": _col("bigint", nullable=False, identity=True),
        "title": _col("character varying", 150, nullable=False),
        "slug": _col("character varying", 170, nullable=False),
        "description": _col("text"),
        "is_active": _col("boolean", nullable=False, default=True),
        "created_at": _col("timestamp without time zone", nullable=False, default=True),
        "updated_at": _col("timestamp without time zone", nullable=False, default=True),
    },
    "courses": {
        "course_id": _col("bigint", nullable=False, identity=True),
        "title": _col("character varying", 200, nullable=False),
        "slug": _col("character varying", 220, nullable=False),
        "description": _col("text"),
        "status": _col("character varying", 20, nullable=False, default=True),
        "created_by": _col("bigint"),
        "created_at": _col("timestamp without time zone", nullable=False, default=True),
        "updated_at": _col("timestamp without time zone", nullable=False, default=True),
        "category": _col("character varying", 100),
        "difficulty_level": _col("character varying", 30, default=True),
        "price_label": _col("character varying", 30, default=True),
    },
    "lessons": {
        "lesson_id": _col("bigint", nullable=False, identity=True),
        "subject_id": _col("bigint", nullable=False),
        "title": _col("character varying", 200, nullable=False),
        "content": _col("text"),
        "display_order": _col("integer", nullable=False, default=True),
        "status": _col("character varying", 20, nullable=False, default=True),
        "created_at": _col("timestamp without time zone", nullable=False, default=True),
        "updated_at": _col("timestamp without time zone", nullable=False, default=True),
    },
    "enrollments": {
        "enrollment_id": _col("bigint", nullable=False, identity=True),
        "user_id": _col("bigint", nullable=False),
        "course_id": _col("bigint", nullable=False),
        "enrolled_at": _col("timestamp without time zone", nullable=False, default=True),
        "status": _col("character varying", 20, nullable=False, default=True),
    },
    "course_subjects": {
        "course_id": _col("bigint", nullable=False),
        "subject_id": _col("bigint", nullable=False),
        "display_order": _col("integer", nullable=False, default=True),
    },
    "lesson_progress": {
        "progress_id": _col("bigint", nullable=False, identity=True),
        "user_id": _col("bigint", nullable=False),
        "lesson_id": _col("bigint", nullable=False),
        "is_completed": _col("boolean", nullable=False, default=True),
        "completed_at": _col("timestamp without time zone"),
        "updated_at": _col("timestamp without time zone", nullable=False, default=True),
    },
    "notes": {
        "note_id": _col("bigint", nullable=False, identity=True),
        "subject_id": _col("bigint", nullable=False),
        "title": _col("character varying", 200, nullable=False),
        "description": _col("text"),
        "content": _col("text"),
        "file_url": _col("text"),
        "status": _col("character varying", 20, nullable=False, default=True),
        "created_by": _col("bigint"),
        "created_at": _col("timestamp without time zone", nullable=False, default=True),
        "updated_at": _col("timestamp without time zone", nullable=False, default=True),
        "lesson_id": _col("bigint"),
    },
    "contact_messages": {
        "message_id": _col("bigint", nullable=False, identity=True),
        "user_id": _col("bigint"),
        "sender_name": _col("character varying", 150, nullable=False),
        "sender_email": _col("character varying", 255, nullable=False),
        "subject": _col("character varying", 200),
        "message": _col("text", nullable=False),
        "status": _col("character varying", 20, nullable=False, default=True),
        "created_at": _col("timestamp without time zone", nullable=False, default=True),
    },
}

PRIMARY_KEYS = {
    "users": ("user_id",),
    "subjects": ("subject_id",),
    "courses": ("course_id",),
    "lessons": ("lesson_id",),
    "enrollments": ("enrollment_id",),
    "course_subjects": ("course_id", "subject_id"),
    "lesson_progress": ("progress_id",),
    "notes": ("note_id",),
    "contact_messages": ("message_id",),
}

TABLE_ORDER = (
    "users",
    "subjects",
    "courses",
    "lessons",
    "enrollments",
    "course_subjects",
    "lesson_progress",
    "notes",
    "contact_messages",
)

_UPDATED_AT_FUNCTION_BODY = """BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;"""

CREATE_TABLE_SQL = {
    "users": """CREATE TABLE public.users (
        user_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        full_name character varying(150) NOT NULL,
        email character varying(255) NOT NULL UNIQUE,
        password_hash text NOT NULL,
        role character varying(20) DEFAULT 'student' NOT NULL
            CHECK (role IN ('student', 'admin')),
        is_active boolean DEFAULT true NOT NULL,
        created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        phone character varying(20)
    )""",
    "subjects": """CREATE TABLE public.subjects (
        subject_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        title character varying(150) NOT NULL,
        slug character varying(170) NOT NULL UNIQUE,
        description text,
        is_active boolean DEFAULT true NOT NULL,
        created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
    )""",
    "courses": """CREATE TABLE public.courses (
        course_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        title character varying(200) NOT NULL,
        slug character varying(220) NOT NULL UNIQUE,
        description text,
        status character varying(20) DEFAULT 'draft' NOT NULL
            CHECK (status IN ('draft', 'published', 'archived')),
        created_by bigint REFERENCES public.users(user_id) ON DELETE SET NULL,
        created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        category character varying(100),
        difficulty_level character varying(30) DEFAULT 'Beginner',
        price_label character varying(30) DEFAULT 'Free'
    )""",
    "lessons": """CREATE TABLE public.lessons (
        lesson_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        subject_id bigint NOT NULL REFERENCES public.subjects(subject_id) ON DELETE CASCADE,
        title character varying(200) NOT NULL,
        content text,
        display_order integer DEFAULT 0 NOT NULL,
        status character varying(20) DEFAULT 'draft' NOT NULL
            CHECK (status IN ('draft', 'published', 'archived')),
        created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
    )""",
    "enrollments": """CREATE TABLE public.enrollments (
        enrollment_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id bigint NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
        course_id bigint NOT NULL REFERENCES public.courses(course_id) ON DELETE CASCADE,
        enrolled_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        status character varying(20) DEFAULT 'active' NOT NULL
            CHECK (status IN ('active', 'completed', 'cancelled')),
        CONSTRAINT enrollments_user_id_course_id_key UNIQUE (user_id, course_id)
    )""",
    "course_subjects": """CREATE TABLE public.course_subjects (
        course_id bigint NOT NULL REFERENCES public.courses(course_id) ON DELETE CASCADE,
        subject_id bigint NOT NULL REFERENCES public.subjects(subject_id) ON DELETE CASCADE,
        display_order integer DEFAULT 0 NOT NULL,
        PRIMARY KEY (course_id, subject_id)
    )""",
    "lesson_progress": """CREATE TABLE public.lesson_progress (
        progress_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id bigint NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
        lesson_id bigint NOT NULL REFERENCES public.lessons(lesson_id) ON DELETE CASCADE,
        is_completed boolean DEFAULT false NOT NULL,
        completed_at timestamp without time zone,
        updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        CONSTRAINT lesson_progress_user_id_lesson_id_key UNIQUE (user_id, lesson_id)
    )""",
    "notes": """CREATE TABLE public.notes (
        note_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        subject_id bigint NOT NULL REFERENCES public.subjects(subject_id) ON DELETE CASCADE,
        title character varying(200) NOT NULL,
        description text,
        content text,
        file_url text,
        status character varying(20) DEFAULT 'draft' NOT NULL
            CHECK (status IN ('draft', 'published', 'archived')),
        created_by bigint REFERENCES public.users(user_id) ON DELETE SET NULL,
        created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
        lesson_id bigint REFERENCES public.lessons(lesson_id) ON DELETE CASCADE
    )""",
    "contact_messages": """CREATE TABLE public.contact_messages (
        message_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id bigint REFERENCES public.users(user_id) ON DELETE SET NULL,
        sender_name character varying(150) NOT NULL,
        sender_email character varying(255) NOT NULL,
        subject character varying(200),
        message text NOT NULL,
        status character varying(20) DEFAULT 'unread' NOT NULL
            CHECK (status IN ('unread', 'read', 'replied')),
        created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
    )""",
}

INDEX_SQL = {
    "users": ("CREATE UNIQUE INDEX idx_users_email_lower ON public.users (lower(email))",),
    "courses": ("CREATE INDEX idx_courses_created_by ON public.courses (created_by)",),
    "enrollments": ("CREATE INDEX idx_enrollments_course_id ON public.enrollments (course_id)",),
    "course_subjects": ("CREATE INDEX idx_course_subjects_subject_id ON public.course_subjects (subject_id)",),
    "lesson_progress": ("CREATE INDEX idx_lesson_progress_lesson_id ON public.lesson_progress (lesson_id)",),
    "lessons": ("CREATE INDEX idx_lessons_subject_id ON public.lessons (subject_id)",),
    "notes": (
        "CREATE INDEX idx_notes_created_by ON public.notes (created_by)",
        "CREATE INDEX idx_notes_subject_id ON public.notes (subject_id)",
    ),
    "contact_messages": ("CREATE INDEX idx_contact_messages_user_id ON public.contact_messages (user_id)",),
}

TRIGGER_TABLES = {"users", "subjects", "courses", "lessons", "lesson_progress", "notes"}


class SchemaSafetyError(RuntimeError):
    """A safe-stop condition for diagnostics or schema setup."""


def connect_from_environment():
    """Connect using process env only; never load or print a dotenv file."""
    timeout_text = os.getenv("DB_CONNECT_TIMEOUT", "5").strip()
    try:
        timeout = int(timeout_text)
    except ValueError:
        raise SchemaSafetyError("DB_CONNECT_TIMEOUT must be an integer.") from None
    if not 1 <= timeout <= 120:
        raise SchemaSafetyError("DB_CONNECT_TIMEOUT must be between 1 and 120.")

    dsn = os.getenv("DATABASE_URL", "").strip()
    if dsn:
        try:
            parsed = parse_dsn(dsn)
        except (psycopg2.Error, TypeError, ValueError):
            raise SchemaSafetyError("DATABASE_URL is not a valid PostgreSQL URL.") from None
        sslmode = os.getenv("DB_SSLMODE", parsed.get("sslmode", "")).strip().lower()
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            raise SchemaSafetyError("Set DB_SSLMODE or DATABASE_URL sslmode to require TLS.")
        kwargs = {"connect_timeout": timeout, "sslmode": sslmode}
        if os.getenv("DB_SSLROOTCERT"):
            kwargs["sslrootcert"] = os.environ["DB_SSLROOTCERT"]
        try:
            return psycopg2.connect(dsn, **kwargs)
        except psycopg2.Error as error:
            raise SchemaSafetyError(
                f"Database connection failed ({type(error).__name__}); details withheld."
            ) from None

    required = ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD")
    if any(not os.getenv(name, "").strip() for name in required):
        raise SchemaSafetyError(
            "Set DATABASE_URL or all required DB_* variables in the process environment."
        )
    sslmode = os.getenv("DB_SSLMODE", "").strip().lower()
    if sslmode not in {"require", "verify-ca", "verify-full"}:
        raise SchemaSafetyError("Set DB_SSLMODE to require TLS before connecting.")
    try:
        port = int(os.getenv("DB_PORT", "5432"))
    except ValueError:
        raise SchemaSafetyError("DB_PORT must be an integer.") from None
    if not 1 <= port <= 65535:
        raise SchemaSafetyError("DB_PORT must be between 1 and 65535.")

    kwargs = {
        "host": os.environ["DB_HOST"],
        "port": port,
        "dbname": os.environ["DB_NAME"],
        "user": os.environ["DB_USER"],
        "password": os.environ["DB_PASSWORD"],
        "connect_timeout": timeout,
        "sslmode": sslmode,
    }
    for name, key in (("DB_SSLROOTCERT", "sslrootcert"), ("DB_SSLCERT", "sslcert"), ("DB_SSLKEY", "sslkey")):
        if os.getenv(name):
            kwargs[key] = os.environ[name]
    try:
        return psycopg2.connect(**kwargs)
    except psycopg2.Error as error:
        raise SchemaSafetyError(
            f"Database connection failed ({type(error).__name__}); details withheld."
        ) from None


def inspect_schema(cursor, expected_database):
    cursor.execute(
        "SELECT current_database(), current_schema(), current_setting('search_path'), "
        "current_schemas(false)"
    )
    database_name, current_schema, search_path, effective_schemas = cursor.fetchone()

    table_reports = {}
    for table_name in TABLE_ORDER:
        cursor.execute(
            "SELECT table_type FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = %s",
            (table_name,),
        )
        table_row = cursor.fetchone()
        if table_row is None:
            cursor.execute(
                "SELECT table_schema, table_type FROM information_schema.tables "
                "WHERE table_name = %s AND table_schema NOT IN ('pg_catalog', 'information_schema') "
                "ORDER BY table_schema",
                (table_name,),
            )
            elsewhere = cursor.fetchall()
            table_reports[table_name] = {
                "present": False,
                "missing_columns": list(TABLE_COLUMNS[table_name]),
                "incompatible_columns": {},
                "primary_key_ok": False,
                "other_schema_objects": [
                    {"schema": row[0], "object_type": row[1]} for row in elsewhere
                ],
            }
            continue

        table_type = table_row[0]
        cursor.execute(
            "SELECT column_name, data_type, character_maximum_length, is_nullable, "
            "is_identity, column_default "
            "FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = %s",
            (table_name,),
        )
        actual_columns = {
            row[0]: {
                "data_type": row[1],
                "max_length": row[2],
                "nullable": row[3] == "YES",
                "identity": row[4] == "YES",
                "has_default": row[5] is not None,
            }
            for row in cursor.fetchall()
        }

        cursor.execute(
            "SELECT kcu.column_name "
            "FROM information_schema.table_constraints tc "
            "JOIN information_schema.key_column_usage kcu "
            "  ON tc.constraint_catalog = kcu.constraint_catalog "
            " AND tc.constraint_schema = kcu.constraint_schema "
            " AND tc.constraint_name = kcu.constraint_name "
            " AND tc.table_name = kcu.table_name "
            "WHERE tc.table_schema = 'public' AND tc.table_name = %s "
            "AND tc.constraint_type = 'PRIMARY KEY' "
            "ORDER BY kcu.ordinal_position",
            (table_name,),
        )
        primary_key = tuple(row[0] for row in cursor.fetchall())

        missing_columns = []
        incompatible_columns = {}
        for column_name, expected in TABLE_COLUMNS[table_name].items():
            actual = actual_columns.get(column_name)
            if actual is None:
                missing_columns.append(column_name)
                continue
            issues = []
            if actual["data_type"] != expected.data_type:
                issues.append("type")
            if actual["max_length"] != expected.max_length:
                issues.append("length")
            if actual["nullable"] != expected.nullable:
                issues.append("nullability")
            if actual["identity"] != expected.identity:
                issues.append("identity")
            if expected.default and not actual["has_default"]:
                issues.append("default")
            if issues:
                incompatible_columns[column_name] = issues

        table_reports[table_name] = {
            "present": table_type == "BASE TABLE",
            "object_type": table_type,
            "missing_columns": missing_columns,
            "incompatible_columns": incompatible_columns,
            "primary_key_ok": primary_key == PRIMARY_KEYS[table_name],
            "other_schema_objects": [],
        }

    db_matches = database_name == expected_database
    public_available = "public" in (effective_schemas or [])
    incompatible = any(
        row.get("object_type") not in (None, "BASE TABLE")
        or row["other_schema_objects"]
        or row["incompatible_columns"]
        or (row["present"] and (row["missing_columns"] or not row["primary_key_ok"]))
        for row in table_reports.values()
    )
    missing = [name for name, row in table_reports.items() if not row["present"]]
    return {
        "database_name": database_name,
        "expected_database_name": expected_database,
        "database_matches_expected": db_matches,
        "current_schema": current_schema,
        "search_path": search_path,
        "public_in_effective_search_path": public_available,
        "tables": table_reports,
        "missing_tables": missing,
        "incompatible_schema": incompatible,
        "ready": db_matches and public_available and not missing and not incompatible,
    }


def _ensure_update_function(cursor):
    cursor.execute(
        "SELECT p.prosrc, l.lanname, pg_catalog.format_type(p.prorettype, NULL) "
        "FROM pg_catalog.pg_proc p "
        "JOIN pg_catalog.pg_namespace n ON n.oid = p.pronamespace "
        "JOIN pg_catalog.pg_language l ON l.oid = p.prolang "
        "WHERE n.nspname = 'public' AND p.proname = 'update_updated_at' AND p.pronargs = 0"
    )
    existing = cursor.fetchone()
    if existing is None:
        cursor.execute(
            "CREATE FUNCTION public.update_updated_at() RETURNS trigger "
            "LANGUAGE plpgsql AS $$\n" + _UPDATED_AT_FUNCTION_BODY + "\n$$"
        )
        return
    body, language, return_type = existing
    normalize = lambda value: " ".join(value.lower().split())
    if (
        language != "plpgsql"
        or return_type != "trigger"
        or normalize(body) != normalize(_UPDATED_AT_FUNCTION_BODY)
    ):
        raise SchemaSafetyError(
            "Existing public.update_updated_at function is incompatible; no schema changes were kept."
        )


def apply_missing_tables(connection, expected_database, apply=False):
    """Create only missing compatible baseline tables in one transaction."""
    cursor = connection.cursor()
    try:
        if apply:
            cursor.execute(
                "SELECT pg_catalog.pg_advisory_xact_lock(hashtext(%s))",
                ("ilmora_schema_setup_v1",),
            )
        report = inspect_schema(cursor, expected_database)
        if not report["database_matches_expected"]:
            raise SchemaSafetyError("Connected database does not match --expected-database; stopped.")
        if not report["public_in_effective_search_path"]:
            raise SchemaSafetyError("Schema public is not in the active search_path; stopped.")
        if report["incompatible_schema"]:
            raise SchemaSafetyError("An existing Ilmora object has incompatible structure; stopped.")

        missing = list(report["missing_tables"])
        report["planned_tables"] = missing
        report["applied"] = False
        if not apply or not missing:
            if apply:
                report["created_tables"] = []
                report["applied"] = True
            connection.rollback()
            return report

        for table_name in TABLE_ORDER:
            if table_name not in missing:
                continue
            cursor.execute(CREATE_TABLE_SQL[table_name])
            for index_sql in INDEX_SQL.get(table_name, ()):
                cursor.execute(index_sql)
            if table_name in TRIGGER_TABLES:
                _ensure_update_function(cursor)
                cursor.execute(
                    f"CREATE TRIGGER trg_{table_name}_updated_at "
                    f"BEFORE UPDATE ON public.{table_name} "
                    "FOR EACH ROW EXECUTE FUNCTION public.update_updated_at()"
                )

        final_report = inspect_schema(cursor, expected_database)
        if not final_report["ready"]:
            raise SchemaSafetyError("Post-creation verification failed; transaction rolled back.")
        connection.commit()
        final_report["planned_tables"] = missing
        final_report["created_tables"] = missing
        final_report["applied"] = True
        return final_report
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
