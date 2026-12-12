import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "storage"
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = os.getenv(
    "DATABASE_PATH",
    str(DB_DIR / "novaflix.db")
)

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                language TEXT DEFAULT 'my',
                status TEXT DEFAULT 'created',
                progress INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS upload_sessions (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                total_chunks INTEGER NOT NULL,
                total_size INTEGER NOT NULL,
                received_chunks INTEGER DEFAULT 0,
                status TEXT DEFAULT 'uploading',
                file_path TEXT,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS recap_jobs (
                id TEXT PRIMARY KEY,
                upload_id TEXT,
                project_id TEXT,
                status TEXT DEFAULT 'queued',
                progress INTEGER DEFAULT 0,
                current_step TEXT DEFAULT 'queued',
                input_path TEXT,
                output_path TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_recap_jobs_status
            ON recap_jobs(status)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_projects_created_at
            ON projects(created_at)
        """)

if __name__ == "__main__":
    init_database()
    print("NOVAFLIX database initialized successfully")
