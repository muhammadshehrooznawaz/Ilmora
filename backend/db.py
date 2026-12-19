
import os
import logging
from pathlib import Path

import psycopg2
from psycopg2.extensions import parse_dsn
from dotenv import load_dotenv

# Load .env from the main Ilmora folder
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
LOGGER = logging.getLogger("ilmora.database")


def validate_database_configuration(require_tls=False):
    """Validate database settings without exposing their values."""
    timeout_value = os.getenv("DB_CONNECT_TIMEOUT", "5").strip()
    try:
        timeout = int(timeout_value)
    except ValueError:
        raise RuntimeError("DB_CONNECT_TIMEOUT must be a valid number of seconds.") from None
    if not 1 <= timeout <= 120:
        raise RuntimeError("DB_CONNECT_TIMEOUT must be between 1 and 120 seconds.")

    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        try:
            parsed_settings = parse_dsn(database_url)
        except (psycopg2.Error, TypeError, ValueError):
            raise RuntimeError("DATABASE_URL is not a valid PostgreSQL connection URL.") from None

        missing = [
            key
            for key in ("host", "dbname", "user", "password")
            if not parsed_settings.get(key, "").strip()
        ]
        if missing:
            raise RuntimeError(
                "DATABASE_URL is missing required PostgreSQL settings: "
                + ", ".join(missing)
            )

        port_value = parsed_settings.get("port", "5432")
        sslmode = os.getenv("DB_SSLMODE", parsed_settings.get("sslmode", ""))
        config = {
            "dsn": database_url,
            "connect_timeout": timeout,
        }
        if sslmode:
            config["sslmode"] = sslmode.strip().lower()
    else:
        missing = [
            name
            for name in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD")
            if not os.getenv(name, "").strip()
        ]
        if missing:
            raise RuntimeError(
                "Missing required PostgreSQL settings: " + ", ".join(missing)
            )

        port_value = os.getenv("DB_PORT", "5432").strip()
        sslmode = os.getenv("DB_SSLMODE", "").strip().lower()
        config = {
            "host": os.getenv("DB_HOST"),
            "port": None,
            "database": os.getenv("DB_NAME"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD"),
            "connect_timeout": timeout,
        }
        if sslmode:
            config["sslmode"] = sslmode

    try:
        port = int(port_value)
    except (TypeError, ValueError):
        raise RuntimeError("PostgreSQL port must be a valid TCP port.") from None
    if not 1 <= port <= 65535:
        raise RuntimeError("PostgreSQL port must be between 1 and 65535.")
    if not database_url:
        config["port"] = port

    supported_sslmodes = {
        "disable", "allow", "prefer", "require", "verify-ca", "verify-full"
    }
    if sslmode and sslmode not in supported_sslmodes:
        raise RuntimeError("DB_SSLMODE is not a supported PostgreSQL TLS mode.")
    if require_tls and sslmode not in {"require", "verify-ca", "verify-full"}:
        raise RuntimeError(
            "Production requires DB_SSLMODE=require, verify-ca, or verify-full."
        )

    for env_name, config_name in (
        ("DB_SSLROOTCERT", "sslrootcert"),
        ("DB_SSLCERT", "sslcert"),
        ("DB_SSLKEY", "sslkey"),
    ):
        value = os.getenv(env_name)
        if value:
            config[config_name] = value

    return config


def get_db_connection():
    try:
        return psycopg2.connect(**validate_database_configuration())

    except psycopg2.Error as error:
        LOGGER.error(
            "database_connection_failed",
            extra={
                "event": "database_connection_failed",
                "error_type": type(error).__name__,
            },
        )
        return None
    except RuntimeError as error:
        LOGGER.error(
            "database_configuration_invalid",
            extra={
                "event": "database_configuration_invalid",
                "error_type": type(error).__name__,
            },
        )
        return None
