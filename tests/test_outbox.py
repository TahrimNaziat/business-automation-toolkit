import sqlite3
import tempfile
import unittest
from pathlib import Path
from outbox import Outbox, Retryable


class OutboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "demo.sqlite"
        self.db = sqlite3.connect(self.path)
        self.box = Outbox(self.db)

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_duplicate_and_conflict(self):
        self.assertEqual(self.box.enqueue("event-1", {"lead": 1}, 0), "created")
        self.assertEqual(self.box.enqueue("event-1", {"lead": 1}, 0), "duplicate")
        self.assertEqual(self.box.enqueue("event-1", {"lead": 2}, 0), "conflict")
        seen = []
        self.assertEqual(self.box.deliver_one(lambda k, p: seen.append((k, p)), 0), "delivered")
        self.assertEqual(self.box.deliver_one(lambda k, p: self.fail("replay"), 1), "idle")
        self.assertEqual(seen, [("event-1", {"lead": 1})])

    def test_retry_and_dead_letter(self):
        self.box.enqueue("event-2", {}, 0)
        def fail(*_):
            raise Retryable()
        self.assertEqual(self.box.deliver_one(fail, 0), "pending")
        self.assertEqual(self.box.deliver_one(fail, 1), "idle")
        self.assertEqual(self.box.deliver_one(fail, 2), "pending")
        self.assertEqual(self.box.deliver_one(fail, 6), "dead")
        self.assertEqual(self.box.deliver_one(fail, 100), "idle")

    def test_uncertain_not_replayed(self):
        self.box.enqueue("event-3", {}, 0)
        def timeout(*_):
            raise TimeoutError()
        self.assertEqual(self.box.deliver_one(timeout, 0), "uncertain")
        self.assertEqual(self.box.deliver_one(lambda *_: self.fail("replay"), 100), "idle")

    def test_persists_across_connections(self):
        self.box.enqueue("event-4", {"lead": 4}, 0)
        self.db.close()
        self.db = sqlite3.connect(self.path)
        self.box = Outbox(self.db)
        self.assertEqual(self.box.deliver_one(lambda *_: None, 0), "delivered")
        self.assertEqual(self.box.enqueue("event-4", {"lead": 4}, 1), "duplicate")


if __name__ == "__main__":
    unittest.main()
