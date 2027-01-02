# Runtime design

The composition root owns one typed engine per payload family. It selects the service layers and passes a borrowed handler to `serve`. Each immutable subscription specifies its route and worker count. The application dispatches by the registered subscription ID. Use separate typed engines or one closed enum for distinct payloads. When using separate engines, call `validate_topology` on the groups before opening them and partition the application's total budget explicitly. Never bind one schema identity to two payload interpretations.

```mermaid
flowchart LR
    Publisher --> Admission
    Admission -->|bounded copy| Billing
    Admission -->|bounded copy| Alerts
    Billing --> Worker1
    Billing --> Worker2
    Alerts --> Worker3
    Worker1 & Worker2 & Worker3 --> Handler
    Handler -->|transient| Backoff
    Backoff --> Handler
    Handler -->|final failure| Sink
    Handler --> Metrics
```

## Ownership and synchronization

The engine owns a bounded MPMC channel per subscription, one small return channel for already settled copies, a close flag, a monotonic stop timestamp and two mutexes. Validation finishes before allocation.

- Admission serializes publishers and stop. For each matched route it covers the capacity check, clone, optional reclamation of one settled copy, nonblocking send and registration of the accepted copy. Large payloads can still delay other publishers and stop.
- Progress serializes terminal updates, the shared count of settled work and diagnostic counters. Workers increment separate per-route atomics for takes and actual handler attempts. A worker releases the channel lock before recording the take. Its queue slot stays logically reserved through this transition. Workers need no admission lock to account for a delivery. Callbacks run outside both locks.
- When both locks are needed, take admission first. Snapshots hold both so that an immediate completion cannot appear without its corresponding admission. A snapshot reads the take count around the attempt count, repeating only if a new take intervened. A worker cannot finish while progress is locked, so at most one new take per worker can intervene. The publisher refreshes the cached settlement count on budget exhaustion and the cached take count on route exhaustion. Stale values can only overestimate use.

After settlement, a worker may transfer a clone to the return channel with one nonblocking send. This avoids some cross-thread deallocation costs for payloads that allocate 1 KiB to 1 MiB while cloning. A later publisher can dispose of one such copy. If the channel is full the worker drops the copy immediately. At most `min(4, pending)` settled copies can remain there while idle. These copies cannot be delivered again. This limit counts copies and gives no bound on retained bytes.

One scoped fork per worker drains its channel. A joined alarm observes close and cancels the worker scope on deadline. A separate alarm exists only for an invocation with an explicit timeout. The worker remains responsible until the handler returns. Every worker task is joined, and a final residual sweep accounts for queued items after cancellation. The worker group also empties the return channel before reporting Stopped. The caller consumes the engine once with `release`. An outstanding reservation at release is a programming error. No state lock spans handlers, sleeps, observer calls or I/O.

## Modules

- [Contracts](../pkg/core/contracts.blood) and [transport](../pkg/core/transport.blood) define typed identities, bounded policies, evidence and outcomes.
- [Admission](../pkg/core/local.blood), [execution](../pkg/core/execution.blood) and [hooks](../pkg/core/observer.blood) form the local runtime. One Core package keeps the external dependency graph empty.
- [Test utilities](../pkg/testing/recording.blood) and [diagnostics](../pkg/diagnostics/log.blood) provide optional layers.
- The [AMQP package](../pkg/rabbitmq) depends on Core, the pinned client and explicitly granted capabilities in a separate workspace. The [small model](../model) is independently locked.
