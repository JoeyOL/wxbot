import sqlite3
import threading
from datetime import datetime, timedelta


class MessageStore:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        self._init_schema()

    def _init_schema(self):
        with self.lock:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fingerprint TEXT UNIQUE,
                    context TEXT NOT NULL,
                    trigger_line TEXT,
                    status TEXT NOT NULL,
                    reply TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            self.conn.commit()

    def exists(self, fingerprint: str) -> bool:
        with self.lock:
            row = self.conn.execute(
                "SELECT 1 FROM messages WHERE fingerprint = ? LIMIT 1",
                (fingerprint,),
            ).fetchone()
            return row is not None

    def insert_pending(self, fingerprint: str, context: str, trigger_line: str):
        now = datetime.utcnow().isoformat()
        with self.lock:
            self.conn.execute(
                """
                INSERT INTO messages (fingerprint, context, trigger_line, status, reply, created_at, updated_at)
                VALUES (?, ?, ?, 'pending', NULL, ?, ?)
                """,
                (fingerprint, context, trigger_line, now, now),
            )
            self.conn.commit()

    def mark_replied(self, fingerprint: str, reply: str):
        now = datetime.utcnow().isoformat()
        with self.lock:
            self.conn.execute(
                """
                UPDATE messages
                SET status = 'replied', reply = ?, updated_at = ?
                WHERE fingerprint = ?
                """,
                (reply, now, fingerprint),
            )
            self.conn.commit()

    def mark_failed(self, fingerprint: str, reason: str):
        now = datetime.utcnow().isoformat()
        with self.lock:
            self.conn.execute(
                """
                UPDATE messages
                SET status = 'failed', reply = ?, updated_at = ?
                WHERE fingerprint = ?
                """,
                (reason[:1000], now, fingerprint),
            )
            self.conn.commit()

    def cleanup(self, retention_days: int) -> int:
        cutoff = (datetime.utcnow() - timedelta(days=retention_days)).isoformat()
        with self.lock:
            cursor = self.conn.execute(
                """
                DELETE FROM messages
                WHERE updated_at < ? AND status IN ('replied', 'failed')
                """,
                (cutoff,),
            )
            self.conn.commit()
            return cursor.rowcount
