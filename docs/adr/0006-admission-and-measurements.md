# ADR 0006 · Let workers progress during payload copies

## Evidence and decision

In the [first burst experiment](0005-benchmark-method.md), a 16 KiB copy ran under the same lock as the transition from queued to active, attempt accounting, handler timing and completion. The queue could hold every offer. The median Core sample lasted about 45 ms, including shutdown. That measurement was sensitive to scheduler delays and backlog. It did not answer how the engine behaves under continuous load with a short queue.

Keep one mutex for admission and close. Give worker progress a separate mutex. Check capacity using conservative cached counts and refresh exhausted limits before returning Full. Combine the first attempt with the transition to active. Accumulate handler time locally across retries and record it with completion. Allocate receipt space for one addressed route or up to four ordinary targets initially. Retain ordered per-route results, explicit copying and callbacks.

## Invariants

For a route, taken equals completed + failed + cancelled + in_flight. This value increases when a worker takes ownership and stays constant on completion. Settled is the total completed + failed + cancelled across the engine. A retry leaves both quantities unchanged.

- Queued equals accepted for the route minus taken. Pending equals total accepted minus settled.
- A cached lower bound for either subtrahend can only increase the estimated usage. Refresh both counts on exhaustion while still holding admission. No other publisher can consume the resulting space during this offer.
- A worker can start and finish after the channel send but before registration of that acceptance. Both snapshots and capacity checks hold admission before reading progress, so they never observe that intermediate state.
- Stop publishes a monotonic timestamp before signalling the close flag. Workers also check elapsed time when a handler returns. The old implementation could record success after an immediate deadline when the timer task was still waiting to run. The [regression](../../pkg/testing/additional_tests.blood) calls stop inside the handler to exercise this case.

## Trade-offs

A clone still serializes concurrent publishers. Moving it before the check would allocate on refused offers. Moving it after a reservation would require an additional protocol for ordering, close, rollback and cancellation. Neither change is needed for this design. Workers still share one progress mutex. No linear scaling claim follows from a single consumer.

The [sustained comparison](../sustained.md) keeps capacity fixed at 64 and includes time spent on refused attempts. The [bursts](../benchmarks.md) keep accepted counts fixed. These answer different questions. The previous and current builds differ in several related changes, so their difference cannot be attributed entirely to one lock. Use the same workload on both builds before drawing conclusions.

## Allocation follow-up

The [64 B live profiles](../../benchmarks/results/live/allocations.txt) were collected separately with 100 ms warm-up and 500 ms of instrumented work. Do not use them as rate samples. Raw allocated one owned byte vector per logical publication. Core also allocated a result vector on each call including Full responses. Its profile recorded 375,237 receipt allocations (22.9 MiB) and 314,213 payload copies (21.6 MiB) across warm-up and measurement. A one-target receipt now costs 64 bytes in this profile, down from about 136 in the earlier burst investigation. The payload copy is still required. Instrumentation, clock-driven event counts and refusal rates differ from the throughput experiment. PMU counters were unavailable.

A caller-owned reusable result vector could reduce allocation pressure for small events. The present design keeps the typed, owned receipt and its straightforward lifetime. Any new API would need to preserve route order, addressability and observability on refusal.
