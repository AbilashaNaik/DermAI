import os
import sqlite3
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent

DB_PATH = Path(
    os.getenv("DERMAI_DB_PATH", str(PROJECT_DIR / "dermai.db"))
).resolve()

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_connection()

    try:
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT,
            email TEXT UNIQUE,
            role TEXT NOT NULL DEFAULT 'user'
                CHECK (role IN ('user', 'clinician', 'admin')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS cases (
            case_id TEXT PRIMARY KEY,
            owner_id TEXT,
            status TEXT NOT NULL DEFAULT 'uploaded',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (owner_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS uploaded_images (
            image_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            content_type TEXT,
            file_size INTEGER NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (case_id) REFERENCES cases(case_id)
        );

        CREATE TABLE IF NOT EXISTS prediction_history (
            prediction_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            image_id TEXT NOT NULL,
            predicted_label TEXT,
            confidence REAL,
            model_version TEXT,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'completed', 'failed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (image_id) REFERENCES uploaded_images(image_id)
        );

        CREATE TABLE IF NOT EXISTS processed_images (
            processed_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            image_id TEXT NOT NULL,
            processed_filename TEXT NOT NULL,
            normalized_array_filename TEXT NOT NULL,
            report_filename TEXT NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            channels INTEGER NOT NULL,
            preprocessing_version TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'completed'
                CHECK (status IN ('pending', 'completed', 'failed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (case_id) REFERENCES cases(case_id),
            FOREIGN KEY (image_id) REFERENCES uploaded_images(image_id)
        );
        """)

        columns = connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        if "password_hash" not in column_names:
            connection.execute(
                "ALTER TABLE users ADD COLUMN password_hash TEXT"
            )

        connection.commit()

    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
    print("DermAI database initialized successfully.")
    print(f"Database location: {DB_PATH}")

    connection = get_connection()

    try:
        tables = connection.execute("PRAGMA table_list").fetchall()
        print("\nDatabase tables:")

        for table in tables:
            if table["type"] == "table" and not table["name"].startswith("sqlite_"):
                print("-", table["name"])
    finally:
        connection.close()
