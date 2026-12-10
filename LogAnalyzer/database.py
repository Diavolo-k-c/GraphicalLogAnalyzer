import sqlite3
from datetime import datetime


def connect():
    conn = sqlite3.connect("logs.db")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL,
                search_text TEXT NOT NULL,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                file TEXT,
                time TEXT,
                context TEXT,
                FOREIGN KEY (analysis_id)
                    REFERENCES analyses(id) ON DELETE CASCADE
            );
        """)

def save_analysis(path, search_text, results):
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO analyses (path, search_text, created_at) VALUES (?, ?, ?)",
            (path, search_text, datetime.now().isoformat(sep=" ", timespec="seconds")),
        )
        analysis_id = cur.lastrowid
        for r in results:
            conn.execute(
                "INSERT INTO results (analysis_id, file, time, context) VALUES (?, ?, ?, ?)",
                (analysis_id, r["file"], str(r["time"]), r["context"]),
            )
    return analysis_id

