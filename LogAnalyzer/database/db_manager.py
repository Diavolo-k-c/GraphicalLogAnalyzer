import sqlite3
from datetime import datetime, timedelta


class DBManager:
    def __init__(self, db_path: str = "logs.db"):
        self.db_path = db_path
        self._init_schema()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT NOT NULL,
                    search_text TEXT NOT NULL,
                    created_at TEXT,
                    files_hash TEXT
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

            # если база старая и в ней нет столбца files_hash, добавляем его
            columns = [row["name"] for row in conn.execute("PRAGMA table_info(analyses)")]
            if "files_hash" not in columns:
                conn.execute("ALTER TABLE analyses ADD COLUMN files_hash TEXT")

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception:
            return False

    def save_results(self, path: str, search_text: str, results: list, files_hash: str = "") -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO analyses (path, search_text, created_at, files_hash) VALUES (?, ?, ?, ?)",
                (path, search_text, datetime.now().isoformat(sep=" ", timespec="seconds"), files_hash),
            )
            analysis_id = cur.lastrowid

            for r in results:
                conn.execute(
                    "INSERT INTO results (analysis_id, file, time, context) VALUES (?, ?, ?, ?)",
                    (analysis_id, r["file"], str(r["time"]), r["context"]),
                )
        return analysis_id

    def fetch_results(self, analysis_id: int) -> list:
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT file, time, context FROM results WHERE analysis_id = ? ORDER BY time",
                (analysis_id,),
            )

            return [dict(row) for row in cur.fetchall()]

    def fetch_sessions(self) -> list:
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT id, search_text, path, created_at FROM analyses ORDER BY created_at DESC"
            )
            return [dict(row) for row in cur.fetchall()]

    # достаём один поиск по его номеру
    def fetch_session(self, analysis_id: int) -> dict:
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT id, search_text, path, created_at FROM analyses WHERE id = ?",
                (analysis_id,),
            )
            return dict(cur.fetchone())

    # ищем такой же поиск по тем же файлам, возвращаем его номер или None
    def find_same_session(self, path: str, search_text: str, files_hash: str):
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT id FROM analyses WHERE path = ? AND search_text = ? AND files_hash = ?",
                (path, search_text, files_hash),
            )
            row = cur.fetchone()
            if row is None:
                return None
            return row["id"]

    # удаляем поиск, его находки удалятся сами (ON DELETE CASCADE)
    def delete_session(self, analysis_id: int):
        with self._connect() as conn:
            conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))

    # достаём поиски, которые старше указанного числа дней
    def fetch_old_sessions(self, days: int) -> list:
        border = datetime.now() - timedelta(days=days)
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT id, search_text, path, created_at FROM analyses WHERE created_at < ?",
                (border.isoformat(sep=" ", timespec="seconds"),),
            )
            return [dict(row) for row in cur.fetchall()]
