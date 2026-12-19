"""Create and verify a timestamped custom-format PostgreSQL backup."""

import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
REQUIRED_DATABASE_SETTINGS = (
    "DB_HOST",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
)


class BackupError(Exception):
    """An error safe to show without exposing connection details."""


def safe_diagnostic(result, config):
    """Return a short client diagnostic with configured secrets redacted."""
    raw = getattr(result, "stderr", b"") or b""
    if isinstance(raw, bytes):
        message = raw.decode("utf-8", errors="replace")
    else:
        message = str(raw)

    message = message.strip()
    for value in config.values():
        if value and len(value) >= 2:
            message = message.replace(value, "[redacted]")

    # Hide URI credentials and common libpq keyword forms even if they were not
    # supplied by this process (for example, from a server/client diagnostic).
    message = re.sub(
        r"(?i)(postgres(?:ql)?://)[^\s/@]+(?::[^\s/@]*)?@",
        r"\1[redacted]@",
        message,
    )
    message = re.sub(
        r"(?i)\b(password|passfile|sslkey)\s*=\s*('[^']*'|\"[^\"]*\"|[^\s]+)",
        r"\1=[redacted]",
        message,
    )
    message = re.sub(r"[\r\n\t]+", " ", message)
    message = re.sub(r"\s{2,}", " ", message)
    return message[:500] or "No diagnostic was provided by the PostgreSQL client."


def load_database_config():
    load_dotenv(BASE_DIR / ".env")
    config = {
        key: os.getenv(key)
        for key in (*REQUIRED_DATABASE_SETTINGS, "DB_PORT")
    }

    missing = [
        key
        for key in REQUIRED_DATABASE_SETTINGS
        if not config.get(key)
    ]
    if missing:
        raise BackupError(
            "Missing required database settings: " + ", ".join(missing)
        )

    config["DB_PORT"] = config.get("DB_PORT") or "5432"
    try:
        port = int(config["DB_PORT"])
    except (TypeError, ValueError):
        raise BackupError("DB_PORT must be a valid port number.") from None

    if not 1 <= port <= 65535:
        raise BackupError("DB_PORT must be between 1 and 65535.")

    config["DB_PORT"] = str(port)
    return config


def find_postgres_tool(tool_name):
    override_name = "PG_DUMP_PATH" if tool_name == "pg_dump" else "PG_RESTORE_PATH"
    override = os.getenv(override_name)
    if override:
        candidate = Path(override).expanduser()
        if candidate.is_file():
            return str(candidate)
        raise BackupError(f"{override_name} does not point to a file.")

    found = shutil.which(tool_name)
    if found:
        return found

    if os.name == "nt":
        program_files = Path(os.getenv("ProgramFiles", r"C:\Program Files"))
        postgres_root = program_files / "PostgreSQL"
        if postgres_root.is_dir():
            candidates = [
                version_dir / "bin" / f"{tool_name}.exe"
                for version_dir in postgres_root.iterdir()
            ]
            candidates.sort(key=lambda path: path.parts, reverse=True)
            for candidate in candidates:
                if candidate.is_file():
                    return str(candidate)

    raise BackupError(
        f"{tool_name} was not found. Install PostgreSQL client tools, add them to PATH, "
        f"or set {override_name}."
    )


def make_backup_path(backup_dir, database_name, timestamp=None):
    timestamp = timestamp or datetime.now(timezone.utc)
    stamp = timestamp.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_database_name = re.sub(
        r"[^A-Za-z0-9_.-]+",
        "_",
        database_name,
    ).strip("._") or "database"

    for attempt in range(10000):
        suffix = "" if attempt == 0 else f"_{attempt:02d}"
        candidate = backup_dir / f"ilmora_{safe_database_name}_{stamp}{suffix}.dump"
        try:
            descriptor = os.open(
                candidate,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )
            return candidate, descriptor
        except FileExistsError:
            continue

    raise BackupError("Could not allocate a unique backup filename.")


def create_backup(
    config,
    dump_executable,
    restore_executable,
    backup_dir=None,
    timestamp=None,
    runner=None,
):
    runner = runner or subprocess.run
    backup_dir = Path(backup_dir or BASE_DIR / "backups")
    if os.name == "nt":
        # Windows maps restrictive POSIX mode bits to an ACL that can deny the
        # current user access. Inherit the workspace's existing directory ACL.
        backup_dir.mkdir(parents=True, exist_ok=True)
    else:
        backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)

    backup_path, descriptor = make_backup_path(
        backup_dir,
        config["DB_NAME"],
        timestamp=timestamp,
    )
    verified = False
    process_environment = os.environ.copy()
    process_environment["PGPASSWORD"] = config["DB_PASSWORD"]

    dump_command = [
        dump_executable,
        "--no-password",
        "--format=custom",
        "--host", config["DB_HOST"],
        "--port", config["DB_PORT"],
        "--username", config["DB_USER"],
        "--dbname", config["DB_NAME"],
    ]

    try:
        with os.fdopen(descriptor, "wb") as backup_file:
            dump_result = runner(
                dump_command,
                stdout=backup_file,
                stderr=subprocess.PIPE,
                env=process_environment,
                check=False,
            )
            backup_file.flush()
            os.fsync(backup_file.fileno())

        if dump_result.returncode != 0 or backup_path.stat().st_size == 0:
            detail = safe_diagnostic(dump_result, config)
            raise BackupError(
                "pg_dump failed; no verified backup was retained. "
                f"PostgreSQL diagnostic: {detail}"
            )

        listing_result = runner(
            [restore_executable, "--list", str(backup_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if listing_result.returncode != 0 or not listing_result.stdout.strip():
            detail = safe_diagnostic(listing_result, config)
            raise BackupError(
                "pg_restore could not verify the archive; no backup was retained. "
                f"PostgreSQL diagnostic: {detail}"
            )

        verified = True
        return backup_path

    finally:
        process_environment.pop("PGPASSWORD", None)
        if not verified:
            backup_path.unlink(missing_ok=True)


def main():
    config = {}
    try:
        config = load_database_config()
        dump_executable = find_postgres_tool("pg_dump")
        restore_executable = find_postgres_tool("pg_restore")
        backup_path = create_backup(
            config,
            dump_executable,
            restore_executable,
        )

        print(
            "Backup created and verified: "
            f"{backup_path.name} ({backup_path.stat().st_size:,} bytes)"
        )
        return 0

    except KeyboardInterrupt:
        print("Backup cancelled; no verified backup was retained.")
        return 130

    except BackupError as error:
        print(str(error))
        return 1

    except Exception as error:
        diagnostic = safe_diagnostic(
            type("Diagnostic", (), {"stderr": str(error).encode("utf-8", errors="replace")})(),
            config,
        )
        print(
            "Backup failed; no verified backup was retained. "
            f"{type(error).__name__}: {diagnostic}"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
