# ADR 0003 · Volatile delivery and scoped deadlines
Keep each retry on its original worker to avoid a delayed queue and unbounded task growth. A permanent error or exhaustion is terminal even when the failure sink refuses it. Persisting work, deduplicating IDs and rolling back external effects require application transactions.

Blood 0.0.28 rejected forwarding an effectful binding through nested with_timeout inside a worker with worker_violation. Scoped forks with explicit joins worked. A timed invocation runs on the worker and a sibling alarm waits on a completion flag, cancelling the parent token on expiry. Every alarm is joined. Keep both handler and shutdown deadlines cooperative and reconsider with_timeout when the compiler accepts this binding pattern. Tests T08 and T09 exercise both scopes.

A joined timer alone cannot classify a fast return after the shutdown deadline. The worker also samples expiry immediately after each invocation. See [ADR 0006](0006-admission-and-measurements.md) and the [T09 regression](../../pkg/testing/additional_tests.blood).
