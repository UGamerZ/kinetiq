# ADR 0003 · Volatile delivery and scoped deadlines
Keep each retry on its original worker to avoid a delayed queue and unbounded task growth. A permanent error or exhaustion is terminal even when the failure sink refuses it. Persisting work, deduplicating IDs and rolling back external effects require application transactions.

Use a scoped alarm for waits and check elapsed time on return. A handler can occupy the only runnable thread. Track the monotonic budget by Blood job ID so `e.expired()` works before the alarm gets CPU time. A timed-out handler still owns its delivery until it returns. See the [deadline tests](../../pkg/testing/additional_tests.blood).
