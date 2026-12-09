
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

# Load .env from the main Ilmora folder
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def get_db_connection():
    try:
        connection = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )
        return connection

    except psycopg2.Error as error:
        print("Database connection error:", error)
        return None
