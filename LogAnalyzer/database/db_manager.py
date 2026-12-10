import pyodbc
from .config import DB_CONFIG
from .models import SCHEMA_SQL


class DBManager:
    def __init__(self, config: dict = None):
        self.config = config or DB_CONFIG
        self._init_schema()

    def _connect(self):
        conn_str = (
            f"DRIVER={{{self.config['driver']}}};"
            f"SERVER={self.config['server']};"
            f"DATABASE={self.config['database']};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
        return pyodbc.connect(conn_str)

    def _init_schema(self):
        with self._connect() as conn:
            with conn.cursor() as cur:

                for statement in SCHEMA_SQL.split(";"):
                    if statement.strip():
                        try:
                            cur.execute(statement)
                        except pyodbc.ProgrammingError:
                            pass
                conn.commit()

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
            return True
        except Exception as e:
            print(f"Ошибка подключения: {e}")
            return False

    def save_results(self, path: str, search_text: str, results: list) -> int:
        with self._connect() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    "INSERT INTO search_sessions (search_text, path) "
                    "OUTPUT INSERTED.id "
                    "VALUES (?, ?);",
                    (search_text, path),
                )
                session_id = cur.fetchone()[0]

                for r in results:
                    cur.execute(
                        "INSERT INTO search_results "
                        "(session_id, file_name, log_time, context) "
                        "VALUES (?, ?, ?, ?);",
                        (session_id, r["file"], r["time"], r["context"]),
                    )
                conn.commit()
        return session_id

    def fetch_results(self, session_id: int) -> list:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT file_name, log_time, context "
                    "FROM search_results WHERE session_id = ? ORDER BY log_time;",
                    (session_id,),
                )
                columns = [column[0] for column in cur.description]
                return [dict(zip(columns, row)) for row in cur.fetchall()]

    def fetch_sessions(self) -> list:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, search_text, path, created_at "
                    "FROM search_sessions ORDER BY created_at DESC;"
                )
                columns = [column[0] for column in cur.description]
                return [dict(zip(columns, row)) for row in cur.fetchall()]