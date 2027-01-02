# Delivery and shutdown

## Admission

One engine routes by exact event key and version. The compiler checks the payload at publication and at the handler. A broadcast offers a separate owned copy to each matching subscription in declaration order. There is no rollback across queues. The result can mix Accepted, Full and Closed when capacity or shutdown intervenes. A failed offer never consumes the caller's original envelope. The publisher decides whether to retry a target. Sending to the whole topology again can duplicate work.

An unmatched key, version or subscription ID yields NoRoute while the engine is Running. Before start, during drain and after shutdown, the same offer yields Closed. The engine checks the phase and counts the rejection under the same lock as start and stop. The observer runs after the lock is released.

A reservation counts one delivery across queuing, execution and retry. Reservation and enqueue take place together under a mutex. Publishing may contend for this lock but never waits for queue space or a handler. The same API is safe for handler publication. Cycles require a finite application-level stopping rule. During drain downstream publications to that engine see Closed.

Each worker owns at most one dequeued item. FIFO refers to acceptance order within a single queue with one worker. With competition, completion order can differ. Different queues have no global ordering. Core performs no replay or deduplication.

## Attempts

1. Notify Started and invoke the typed binding. An unhandled trap can terminate the process. Normal errors require explicit classification.
2. Success ends the delivery. A retryable failure with attempts left emits Retrying and waits in the worker slot. Delay after failure n is the smaller of max_ms and initial_ms × 2^(n−1), clamped before doubling. No jitter. A scheduled retry can be cancelled before the next invocation.
3. A permanent or exhausted failure invokes the failure sink once with ID, subscription, attempts and reason. Refusal increments sink_errors in addition to failed. Observers see the terminal outcome even after sink refusal.
4. Cancellation ends the delivery without another attempt. A timeout is cooperative. A blocking side effect can finish before control returns. Outcomes classed as cancelled can therefore have external effects.

The synchronous observer may be called concurrently. Admission notifications run after releasing the mutex, so a fast worker can report a start before the enqueue notification reaches the observer. Keep callbacks short and nonblocking. A false observation increments observer_errors and leaves business processing unchanged.

## Lifecycle and accounting

`open` returns Configuring. A pre-start stop does nothing. Start opens intake once. A single `serve` owns the workers. It can start after stop to drain a batch. A call before start or a duplicate call returns a snapshot without spawning another group. A caller with a live runner must join its task to await completion.

Stop closes all inputs at the same admission boundary and sets a monotonic deadline. Subsequent stops do nothing. The group requests scope cancellation on expiry, joins even uncooperative handlers and accounts for any remaining queued items as cancelled. A worker checks elapsed time again when a handler returns. A late success counts as cancelled even when the alarm has yet to run. An explicit per-handler timeout cancels a nested scope. A CPU-bound handler can also poll `e.expired()` on the calling job before the timer gets a thread. The engine tracks one monotonic budget per active timed attempt, at most 64. It keys budgets by Blood job ID, removes them on scope exit and holds no progress lock while user code runs. Keep polling loops bounded and use cancellation-aware waits for blocking work. Neither timer is a hard real-time limit. Shutdown emits a notice per registered subscription and records elapsed milliseconds from the first stop to joined completion.

At a consistent snapshot, accepted equals queued + in_flight + completed + failed + cancelled. The shutdown report's not_drained counts outstanding reservations, including waits. After join it must be zero. Rejections are outside this identity. Concurrent publishers can still register further rejections after the runner exits. Join publishers before reading final rejection counters. `release` enforces zero outstanding reservations. The host owns process-level supervision.
