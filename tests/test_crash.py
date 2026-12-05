"""Exercise a real child process interruption after its delivery claim."""
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from outbox import Outbox


class CrashTests(unittest.TestCase):
    def test_interrupted_claim_requires_reconciliation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.sqlite'
            with sqlite3.connect(path) as db:
                box = Outbox(db)
                self.assertEqual(box.enqueue('fixture-event', {'demo': True}, 0), 'created')
            db.close()
            # The child exits from inside the injected receiver after the claim was committed.
            script = '''import os, sqlite3, sys
from outbox import Outbox
box = Outbox(sqlite3.connect(sys.argv[1]))
box.deliver_one(lambda *_: os._exit(23), 0)
'''
            result = subprocess.run([sys.executable, '-c', script, str(path)], cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 23, result.stderr.decode())
            with sqlite3.connect(path) as db:
                box = Outbox(db)
                self.assertEqual(db.execute('SELECT status,attempts FROM events').fetchone(), ('in_flight', 1))
                self.assertEqual(box.deliver_one(lambda *_: self.fail('ambiguous claim replayed'), 100), 'idle')
                self.assertEqual(box.enqueue('fixture-event', {'demo': True}, 100), 'duplicate')
            db.close()
