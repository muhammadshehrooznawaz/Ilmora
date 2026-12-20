import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import schema_support
from backend.schema_support import (
    CREATE_TABLE_SQL,
    TABLE_COLUMNS,
    TABLE_ORDER,
    SchemaSafetyError,
    apply_missing_tables,
    inspect_schema,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class FakeSchemaCursor:
    def __init__(self, connection):
        self.connection = connection
        self.rows = []
        self.row = None
        self.closed = False

    def execute(self, query, params=None):
        normalized = " ".join(query.split())
        self.connection.statements.append(normalized)
        self.rows = []
        self.row = None

        if normalized.startswith("SELECT current_database()"):
            self.row = (
                self.connection.database_name,
                self.connection.current_schema,
                self.connection.search_path,
                self.connection.effective_schemas,
            )
        elif "SELECT table_type FROM information_schema.tables" in normalized:
            table = self.connection.tables.get(params[0])
            self.row = (table["table_type"],) if table else None
        elif "SELECT table_schema, table_type FROM information_schema.tables" in normalized:
            self.rows = self.connection.other_schema_objects.get(params[0], [])
        elif "FROM information_schema.columns" in normalized:
            table = self.connection.tables.get(params[0])
            if table:
                self.rows = [
                    (
                        name,
                        details["data_type"],
                        details["max_length"],
                        "YES" if details["nullable"] else "NO",
                        "YES" if details["identity"] else "NO",
                        "default" if details["has_default"] else None,
                    )
                    for name, details in table["columns"].items()
                ]
        elif "information_schema.table_constraints" in normalized:
            table = self.connection.tables.get(params[0])
            if table:
                self.rows = [(name,) for name in table["primary_key"]]
        elif "pg_advisory_xact_lock" in normalized:
            pass
        elif "FROM pg_catalog.pg_proc" in normalized:
            self.row = self.connection.update_function
        elif normalized.startswith("CREATE TABLE public."):
            match = re.search(r"CREATE TABLE public\.([a-z_]+)", normalized)
            table_name = match.group(1)
            self.connection.tables[table_name] = self.connection.make_table(table_name)
        elif normalized.startswith("CREATE FUNCTION public.update_updated_at"):
            body = schema_support._UPDATED_AT_FUNCTION_BODY
            self.connection.update_function = (body, "plpgsql", "trigger")
        elif normalized.startswith(("CREATE INDEX", "CREATE UNIQUE INDEX", "CREATE TRIGGER")):
            pass
        else:
            raise AssertionError(f"Unexpected SQL in schema helper test: {normalized}")

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows

    def close(self):
        self.closed = True


class FakeSchemaConnection:
    def __init__(self, database_name="ilmora_test", tables=None):
        self.database_name = database_name
        self.current_schema = "public"
        self.search_path = '"$user", public'
        self.effective_schemas = ["public"]
        self.tables = tables or {}
        self.other_schema_objects = {}
        self.update_function = None
        self.statements = []
        self.commits = 0
        self.rollbacks = 0
        self.closed = False

    @staticmethod
    def make_table(table_name, omit=()):
        columns = {}
        for column_name, spec in TABLE_COLUMNS[table_name].items():
            if column_name in omit:
                continue
            columns[column_name] = {
                "data_type": spec.data_type,
                "max_length": spec.max_length,
                "nullable": spec.nullable,
                "identity": spec.identity,
                "has_default": spec.default,
            }
        return {
            "table_type": "BASE TABLE",
            "columns": columns,
            "primary_key": schema_support.PRIMARY_KEYS[table_name],
        }

    def cursor(self):
        return FakeSchemaCursor(self)

    def set_session(self, **kwargs):
        self.session_options = kwargs

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


class SchemaDiagnosticTests(unittest.TestCase):
    def test_baseline_and_setup_cover_the_same_nine_tables(self):
        schema_sql = (PROJECT_ROOT / "backend/schema/ilmora_schema.sql").read_text(
            encoding="utf-8"
        )
        baseline_tables = set(re.findall(r"CREATE TABLE public\.([a-z_]+)", schema_sql))
        self.assertEqual(baseline_tables, set(TABLE_ORDER))
        self.assertEqual(set(CREATE_TABLE_SQL), set(TABLE_ORDER))
        for table_name, expected_columns in TABLE_COLUMNS.items():
            match = re.search(
                rf"CREATE TABLE public\.{table_name} \((.*?)\n\);",
                schema_sql,
                re.DOTALL,
            )
            self.assertIsNotNone(match, table_name)
            definitions = match.group(1)
            for column_name in expected_columns:
                self.assertRegex(
                    definitions,
                    rf"(?m)^\s*{re.escape(column_name)}\s+",
                    f"{table_name}.{column_name}",
                )

    def test_diagnostic_reports_database_identity_search_path_and_missing_tables(self):
        connection = FakeSchemaConnection(database_name="ilmora_test")
        report = inspect_schema(connection.cursor(), "ilmora_test")

        self.assertEqual(report["database_name"], "ilmora_test")
        self.assertEqual(report["current_schema"], "public")
        self.assertTrue(report["public_in_effective_search_path"])
        self.assertFalse(report["ready"])
        self.assertEqual(set(report["missing_tables"]), set(TABLE_ORDER))
        self.assertEqual(
            report["tables"]["subjects"]["missing_columns"],
            list(TABLE_COLUMNS["subjects"]),
        )

    def test_diagnostic_flags_wrong_database_and_search_path(self):
        connection = FakeSchemaConnection(database_name="other_database")
        connection.effective_schemas = ["app"]
        report = inspect_schema(connection.cursor(), "ilmora_production")

        self.assertFalse(report["database_matches_expected"])
        self.assertFalse(report["public_in_effective_search_path"])
        self.assertFalse(report["ready"])

    def test_migration_refuses_when_public_is_not_in_search_path(self):
        connection = FakeSchemaConnection()
        connection.effective_schemas = ["app"]

        with self.assertRaisesRegex(SchemaSafetyError, "not in the active search_path"):
            apply_missing_tables(connection, "ilmora_test", apply=True)

        self.assertFalse(any(sql.startswith("CREATE TABLE") for sql in connection.statements))
        self.assertEqual(connection.rollbacks, 1)

    def test_required_table_in_another_schema_is_not_duplicated(self):
        connection = FakeSchemaConnection()
        connection.other_schema_objects["subjects"] = [("app_data", "BASE TABLE")]
        report = inspect_schema(connection.cursor(), "ilmora_test")

        self.assertTrue(report["incompatible_schema"])
        self.assertEqual(
            report["tables"]["subjects"]["other_schema_objects"],
            [{"schema": "app_data", "object_type": "BASE TABLE"}],
        )
        with self.assertRaisesRegex(SchemaSafetyError, "incompatible structure"):
            apply_missing_tables(connection, "ilmora_test", apply=True)
        self.assertFalse(any(sql.startswith("CREATE TABLE public.subjects") for sql in connection.statements))

    def test_connection_helper_does_not_load_dotenv_or_attempt_guessing_a_target(self):
        with patch.dict(os.environ, {}, clear=True), patch(
            "backend.schema_support.psycopg2.connect"
        ) as connect:
            with self.assertRaisesRegex(SchemaSafetyError, "Set DATABASE_URL"):
                schema_support.connect_from_environment()
        connect.assert_not_called()

    def test_existing_table_with_missing_required_column_is_incompatible(self):
        connection = FakeSchemaConnection(tables={
            "subjects": connection_table("subjects", omit=("slug",)),
        })
        report = inspect_schema(connection.cursor(), "ilmora_test")

        self.assertTrue(report["incompatible_schema"])
        self.assertEqual(report["tables"]["subjects"]["missing_columns"], ["slug"])

    def test_existing_table_with_wrong_column_type_is_incompatible(self):
        table = connection_table("courses")
        table["columns"]["title"]["data_type"] = "text"
        connection = FakeSchemaConnection(tables={"courses": table})
        report = inspect_schema(connection.cursor(), "ilmora_test")

        self.assertEqual(report["tables"]["courses"]["incompatible_columns"]["title"], ["type"])

    def test_wrong_database_is_refused_before_any_ddl(self):
        connection = FakeSchemaConnection(database_name="other_database")

        with self.assertRaisesRegex(SchemaSafetyError, "does not match"):
            apply_missing_tables(connection, "ilmora_production", apply=True)

        self.assertFalse(any(sql.startswith("CREATE TABLE") for sql in connection.statements))
        self.assertEqual(connection.commits, 0)
        self.assertEqual(connection.rollbacks, 1)

    def test_incompatible_existing_table_rolls_back_without_ddl(self):
        connection = FakeSchemaConnection(tables={
            "courses": connection_table("courses", omit=("status",)),
        })

        with self.assertRaisesRegex(SchemaSafetyError, "incompatible structure"):
            apply_missing_tables(connection, "ilmora_test", apply=True)

        self.assertFalse(any(sql.startswith("CREATE TABLE") for sql in connection.statements))
        self.assertEqual(connection.commits, 0)
        self.assertEqual(connection.rollbacks, 1)

    def test_dry_run_plans_only_and_never_commits_or_executes_ddl(self):
        connection = FakeSchemaConnection()
        report = apply_missing_tables(connection, "ilmora_test", apply=False)

        self.assertEqual(report["planned_tables"], list(TABLE_ORDER))
        self.assertFalse(report["applied"])
        self.assertEqual(connection.commits, 0)
        self.assertEqual(connection.rollbacks, 1)
        self.assertFalse(any(sql.startswith("CREATE TABLE") for sql in connection.statements))

    def test_apply_creates_only_missing_tables_and_repeat_run_is_noop(self):
        existing = connection_table("courses")
        connection = FakeSchemaConnection(tables={"courses": existing})

        report = apply_missing_tables(connection, "ilmora_test", apply=True)
        created = [
            sql.split("CREATE TABLE public.", 1)[1].split(" ", 1)[0]
            for sql in connection.statements
            if sql.startswith("CREATE TABLE public.")
        ]
        self.assertTrue(report["ready"])
        self.assertTrue(report["applied"])
        self.assertNotIn("courses", created)
        self.assertEqual(set(created), set(TABLE_ORDER) - {"courses"})
        self.assertEqual(connection.commits, 1)

        previous_ddl_count = len(created)
        report_again = apply_missing_tables(connection, "ilmora_test", apply=True)
        later_ddl_count = sum(
            sql.startswith("CREATE TABLE public.")
            for sql in connection.statements
        )
        self.assertTrue(report_again["ready"])
        self.assertEqual(report_again["created_tables"], [])
        self.assertEqual(later_ddl_count, previous_ddl_count)
        self.assertEqual(connection.commits, 1)
        self.assertEqual(connection.rollbacks, 1)

    def test_migration_never_contains_data_mutation_or_destructive_sql(self):
        connection = FakeSchemaConnection()
        apply_missing_tables(connection, "ilmora_test", apply=True)
        forbidden = re.compile(r"^(DROP|TRUNCATE|INSERT|UPDATE|DELETE)\b", re.IGNORECASE)
        self.assertFalse(any(forbidden.match(sql) for sql in connection.statements))


def connection_table(table_name, omit=()):
    return FakeSchemaConnection.make_table(table_name, omit=omit)


if __name__ == "__main__":
    unittest.main()
