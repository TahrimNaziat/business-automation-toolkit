# Business Automation Toolkit

An original Python and SQLite portfolio demonstration of reliable event delivery for CRM and workflow integrations. No real CRM connection, credentials or network calls.

## Architecture

Business event → persistent outbox → duplicate/conflict detection → single-worker claim → injected receiver → delivered, scheduled retry, dead or uncertain.

A stable event identifier is the receiver idempotency key. An identical payload for an existing identifier is a duplicate; changed data under that identifier is a conflict. State is committed before delivery. Only explicit pre-effect rejection is retryable, with bounded exponential delay and three attempts. Unknown outcomes (including timeouts) are marked uncertain rather than blindly replayed. Interrupted in-flight events require human reconciliation.

## Reproduce

Python 3.10+ recommended; only standard library. From the project root:

```sh
python -m unittest discover -s tests -v
```

Tests use synthetic payloads, temporary SQLite files and injected fake receivers. Five tests cover deduplication and conflict handling, retry exhaustion, uncertain outcomes, persistent state across connections and a child process exiting after committing a delivery claim. The interruption fixture verifies the claim persists as in_flight and is not blindly replayed. It does not implement automatic reconciliation.

## Usage

```python
import sqlite3
from outbox import Outbox
box = Outbox(sqlite3.connect(":memory:"))
box.enqueue("demo-1", {"lead": 1}, now=0)
box.deliver_one(lambda event_id, payload: print(event_id, payload), now=0)
```

Use synthetic data only. The example uses caller-supplied time in seconds. A real adapter must support idempotency, authenticate requests, classify results accurately and keep credentials outside the code. Never treat an ambiguous remote failure as a definite rejection. Protect the SQLite file and directory; avoid storing personal information. This is a single-worker demo, not a distributed queue or a transactional outbox integrated with a business database. Production needs an authenticated intake, tenant isolation, secure retention, monitoring, operational crash reconciliation, multi-worker concurrency tests and live provider contract tests. No GoHighLevel, Zapier, HubSpot or Make integration has been executed.

New AI-assisted engineering sample, not historical client work. GPL-2.0-or-later.
