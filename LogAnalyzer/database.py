# Здесь пишется база данных для анализатора логов
import sqlite3

conn = sqlite3.connect ("logs.db")
conn.execute("PRAGMA foreign_keys = ON")

conn.execute ("""
    
    CREATE TABLE IF 
    NOT EXISTS analyses (
        id  INTEGER 
        PRIMARY KEY 
        AUTOINCREMENT,
        path TEXT NOT NULL,
        search_text TEXT NOT NULL,
        created_at TEXT
    )
    
    """)


conn.execute("""

    CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        analysis_id INTEGER NOT NULL,
        file TEXT,
        time TEXT,
        context TEXT,
        FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
    )

    """)