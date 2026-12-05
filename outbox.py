"""Durable single-worker delivery demo. No external credentials or network calls."""
import hashlib
import json
import sqlite3


class Retryable(Exception):
    """Receiver explicitly rejected the request before applying its effect."""


class Outbox:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.db.execute("""CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL,
            status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
            due INTEGER NOT NULL)""")
        self.db.commit()

    def enqueue(self, event_id: str, payload: dict, now: int) -> str:
        if not isinstance(event_id, str) or not 1 <= len(event_id) <= 128 or not isinstance(payload, dict):
            raise ValueError("invalid event")
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        if len(body.encode()) > 8192:
            raise ValueError("payload too large")
        digest = hashlib.sha256(body.encode()).hexdigest()
        with self.db:
            cur = self.db.execute("INSERT OR IGNORE INTO events(id,payload,digest,status,due) VALUES(?,?,?,'pending',?)", (event_id, body, digest, now))
            if cur.rowcount == 1:
                return "created"
            old = self.db.execute("SELECT digest FROM events WHERE id=?", (event_id,)).fetchone()[0]
            return "duplicate" if old == digest else "conflict"

    def deliver_one(self, send, now: int) -> str:
        # Commit the claim before delivery. An interrupted in-flight event requires reconciliation.
        with self.db:
            row = self.db.execute("SELECT id,payload,attempts FROM events WHERE status='pending' AND due<=? ORDER BY due,id LIMIT 1", (now,)).fetchone()
            if row is None:
                return "idle"
            event_id, body, attempts = row
            claimed = self.db.execute("UPDATE events SET status='in_flight',attempts=attempts+1 WHERE id=? AND status='pending'", (event_id,))
            if claimed.rowcount != 1:
                return "idle"
        attempt = attempts + 1
        due = now
        try:
            send(event_id, json.loads(body))  # Receiver must support idempotency using event_id.
            status = "delivered"
        except Retryable:
            status = "pending" if attempt < 3 else "dead"
            due = now + 2 ** attempt
        except Exception:
            # A timeout may mean the receiver already applied the event. Do not replay blindly.
            status = "uncertain"
        with self.db:
            self.db.execute("UPDATE events SET status=?,due=? WHERE id=? AND status='in_flight'", (status, due, event_id))
        return status
