"""Dry-run or explicitly apply missing Ilmora schema tables, without data DML."""

import argparse
import json
import sys

from schema_support import SchemaSafetyError, apply_missing_tables, connect_from_environment


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--expected-database",
        required=True,
        help="DDL is refused unless current_database() matches this name.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply missing-table DDL. Without this flag the script is a dry run.",
    )
    args = parser.parse_args(argv)

    connection = None
    try:
        connection = connect_from_environment()
        report = apply_missing_tables(
            connection,
            expected_database=args.expected_database,
            apply=args.apply,
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        if report["incompatible_schema"] or not report["database_matches_expected"]:
            return 2
        if report["missing_tables"] and not args.apply:
            return 3
        return 0 if report["ready"] else 2
    except SchemaSafetyError as error:
        print(json.dumps({"error": str(error)}, indent=2))
        return 2
    except Exception as error:
        # Driver exception text can contain deployment details; expose only type.
        print(json.dumps({
            "error": f"Schema setup stopped ({type(error).__name__}); transaction rolled back."
        }, indent=2))
        return 2
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    sys.exit(main())
