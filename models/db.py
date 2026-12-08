from contextlib import contextmanager
from typing import Any, Dict, Iterable, List, Optional, Sequence

try:
    import pyodbc
except ImportError:  # pragma: no cover - gives a friendlier runtime error
    pyodbc = None


class DatabaseError(RuntimeError):
    pass


class Database:
    def __init__(self, settings):
        self.settings = settings

    @contextmanager
    def connection(self):
        if pyodbc is None:
            raise DatabaseError(
                "pyodbc is not installed. Run: pip install -r requirements.txt"
            )
        conn = None
        try:
            conn = pyodbc.connect(
                self.settings.odbc_connection_string(), autocommit=False
            )
            yield conn
        except Exception as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
            if isinstance(exc, pyodbc.Error):
                raise DatabaseError("SQL Server operation failed.") from exc
            raise
        finally:
            if conn is not None:
                conn.close()

    @staticmethod
    def row_to_dict(cursor, row) -> Dict[str, Any]:
        columns = [column[0] for column in cursor.description]
        return {columns[index]: row[index] for index in range(len(columns))}

    @classmethod
    def rows_to_dicts(cls, cursor, rows: Iterable[Any]) -> List[Dict[str, Any]]:
        return [cls.row_to_dict(cursor, row) for row in rows]

    def fetch_all(
        self, sql: str, params: Optional[Sequence[Any]] = None
    ) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params or [])
            rows = cursor.fetchall()
            return self.rows_to_dicts(cursor, rows)

    def fetch_one(
        self, sql: str, params: Optional[Sequence[Any]] = None
    ) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params or [])
            row = cursor.fetchone()
            return self.row_to_dict(cursor, row) if row else None
