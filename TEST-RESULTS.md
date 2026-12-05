Python 3.13.5
test_duplicate_and_conflict (test_outbox.OutboxTests.test_duplicate_and_conflict) ... ok
test_persists_across_connections (test_outbox.OutboxTests.test_persists_across_connections) ... ok
test_retry_and_dead_letter (test_outbox.OutboxTests.test_retry_and_dead_letter) ... ok
test_uncertain_not_replayed (test_outbox.OutboxTests.test_uncertain_not_replayed) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.046s

OK

## Interruption recovery (2026-12-05)

Python 3.13.5; a fresh full suite run:

```text
test_interrupted_claim_requires_reconciliation ... ok
test_duplicate_and_conflict ... ok
test_persists_across_connections ... ok
test_retry_and_dead_letter ... ok
test_uncertain_not_replayed ... ok
Ran 5 tests in 0.714s
OK
```

The child exits during the injected receiver call. The reopened SQLite database retains the in_flight claim and the worker does not replay it. Operator reconciliation remains necessary; no live CRM was contacted.
