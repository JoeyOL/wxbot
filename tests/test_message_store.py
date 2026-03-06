import os
import tempfile
import unittest
from datetime import datetime, timedelta

from wxbot.store import MessageStore


class MessageStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        self.store = MessageStore(self.temp_db.name)

    def tearDown(self):
        self.store.conn.close()
        os.unlink(self.temp_db.name)

    def test_insert_and_exists(self):
        fingerprint = "fp-1"
        self.assertFalse(self.store.exists(fingerprint))
        self.store.insert_pending(fingerprint, "ctx", "@agent hi")
        self.assertTrue(self.store.exists(fingerprint))

    def test_mark_replied(self):
        fingerprint = "fp-2"
        self.store.insert_pending(fingerprint, "ctx", "@agent hi")
        self.store.mark_replied(fingerprint, "ok")

        row = self.store.conn.execute(
            "SELECT status, reply FROM messages WHERE fingerprint = ?",
            (fingerprint,),
        ).fetchone()
        self.assertEqual(row["status"], "replied")
        self.assertEqual(row["reply"], "ok")

    def test_mark_failed_truncates_reason(self):
        fingerprint = "fp-3"
        self.store.insert_pending(fingerprint, "ctx", "@agent hi")
        reason = "x" * 1500
        self.store.mark_failed(fingerprint, reason)

        row = self.store.conn.execute(
            "SELECT status, reply FROM messages WHERE fingerprint = ?",
            (fingerprint,),
        ).fetchone()
        self.assertEqual(row["status"], "failed")
        self.assertEqual(len(row["reply"]), 1000)

    def test_cleanup_removes_only_old_finished(self):
        now = datetime.utcnow()
        old_time = (now - timedelta(days=30)).isoformat()
        new_time = now.isoformat()

        self.store.insert_pending("old-replied", "ctx", "@agent")
        self.store.mark_replied("old-replied", "done")
        self.store.conn.execute(
            "UPDATE messages SET updated_at = ? WHERE fingerprint = ?",
            (old_time, "old-replied"),
        )

        self.store.insert_pending("old-pending", "ctx", "@agent")
        self.store.conn.execute(
            "UPDATE messages SET updated_at = ? WHERE fingerprint = ?",
            (old_time, "old-pending"),
        )

        self.store.insert_pending("new-replied", "ctx", "@agent")
        self.store.mark_replied("new-replied", "done")
        self.store.conn.execute(
            "UPDATE messages SET updated_at = ? WHERE fingerprint = ?",
            (new_time, "new-replied"),
        )

        self.store.conn.commit()

        removed = self.store.cleanup(retention_days=7)
        self.assertEqual(removed, 1)

        remaining = self.store.conn.execute(
            "SELECT fingerprint FROM messages ORDER BY fingerprint"
        ).fetchall()
        remaining_fps = [row["fingerprint"] for row in remaining]
        self.assertEqual(remaining_fps, ["new-replied", "old-pending"])


if __name__ == "__main__":
    unittest.main()
