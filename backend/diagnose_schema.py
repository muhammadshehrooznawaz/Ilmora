"""Read-only diagnostic for the Ilmora PostgreSQL application schema."""

import argparse
import json
import sys

from schema_support import SchemaSafetyError, connect_from_environment, inspect_schema


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--expected-database",
        required=True,
        help="Database name expected for this diagnostic run.",
    )
    args = parser.parse_args(argv)

    connection = None
    try:
        connection = connect_from_environment()
        connection.set_session(readonly=True, autocommit=False)
        with connection.cursor() as cursor:
            report = inspect_schema(cursor, args.expected_database)
        connection.rollback()
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ready"] else 2
    except SchemaSafetyError as error:
        print(json.dumps({"error": str(error)}, indent=2))
        return 2
    except Exception as error:
        print(json.dumps({
            "error": f"Schema diagnostic failed ({type(error).__name__}); details withheld."
        }, indent=2))
        return 2
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    sys.exit(main())
