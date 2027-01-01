# Tiny admission model

The model uses Blood 0.0.30. Its only dependency is the test-only [`verify` library](https://github.com/anomalyco/blood/tree/v0.0.30/pkg/verify), with no host grants. The [lockfile](package.lock) pins the Blood release tag `v0.0.30` to commit `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`. The package's own version is `0.1.0`.

Run `scripts/test.sh --model` from the repository root. An empty package cache requires access to the official Blood repository. The script fetches the dependency, checks that the lockfile remains byte-identical, then runs frozen checks and requires at least four successful tests per engine with no skips or refusals.

To run the individual commands from this directory, use the following.

```sh
blood pkg fetch
git diff --exit-code HEAD -- package.lock
blood --frozen check
blood --frozen lint
BLOOD_NO_VERDICT_CACHE=1 blood --frozen test --timeout 45 --engine vm
BLOOD_NO_VERDICT_CACHE=1 blood --frozen test --timeout 45 --engine native
```

## Ownership and shutdown

The [first model](admission_tests.blood) enumerates the interleavings of two one-shot publishers, two worker slots, one FIFO, stop, an optional expiry and join. Each transition represents one logical step. A worker occupies its slot through any retry. Expiry abstracts cancellation observed at a cooperative boundary. A final idle step is enabled only once both publishers have offered and the workers have joined. Every other action advances the finite protocol. Exploration fails on intermediate deadlocks or truncated searches.

The invariant checks that each accepted, unfinished ID is present in exactly one queue or worker slot, that all other IDs are absent and that the reservation count matches ownership without exceeding the budget. A deliberately faulty transition that clears the queue on close must violate the ownership invariant. These checks concern the model. Runtime wakeups, scheduling, ownership code generation, retries and real handler effects still need native tests.

| Capacity | Pending limit | Reachable states |
| ---: | ---: | ---: |
| 1 | 1 | 132 |
| 1 | 2 | 158 |
| 2 | 1 | 132 |
| 2 | 2 | 132 |

Both tests passed on Linux x86-64 in each engine. The extra states at capacity one and budget two arise because an offer can see a full queue or occupy a newly available slot while a worker holds the first event.

## Admission credits shared by two routes

The [second model](credits_tests.blood) follows the admission and progress counters in [Core](../pkg/core/local.blood). Each route has one publisher, one queue and one worker. Each publisher makes one more offer than its queue can hold. Both routes compete for a single pending budget. Rejections count as offers. The model checks all interleavings of these steps.

1. **Offer** holds the admission lock. Compare total accepted minus cached terminal count against the budget, and route accepted minus cached take count against queue capacity. If the estimated pending count reaches the budget, refresh the settlement count and check the budget again. Only if budget is available and the estimated queue size reaches capacity, refresh the addressed route's take count. A successful send puts a delivery into the queue, keeping the sender's lock until Post. A refusal releases the lock.
2. **Post** records the accepted delivery and releases the admission lock. No other offer can interleave between Offer and Post.
3. **Take** moves a delivery from a queue to its worker, freeing a queue slot while retaining pending credit. **Finish** settles it, returning pending credit. Both steps are allowed before Post, modeling a worker that receives or completes a delivery before the publisher records acceptance.
4. **Idle** is possible only when both producers are finished, all sends are posted and nothing remains queued or running.

Independent occupancy counts check the cached decision. No queue may overflow, pending work includes every running worker, and a refusal must correspond to a full logical queue or exhausted global budget. The cached counters may lag but must never decrease or exceed the real counts. Per-route posted acceptances plus any send awaiting Post must equal queued, running and finished deliveries combined.

| Capacity per route | Offers per route | Pending limit | Reachable states |
| ---: | ---: | ---: | ---: |
| 1 | 2 | 1 | 178 |
| 1 | 2 | 2 | 336 |
| 1 | 2 | 3 | 338 |
| 2 | 3 | 1 | 619 |
| 2 | 3 | 2 | 1,951 |
| 2 | 3 | 3 | 2,803 |

The mutation test uses one offer per route and one pending credit. Counting a take as a settlement lets the second route accept while the first worker is still active. The test requires a pending-budget violation specifically.

The model covers the running phase. It treats the capacity decision and successful channel insertion as one step. Once a publisher has found available global budget, concurrent workers can only make more budget available. The model abstracts this interval and combines dequeue and progress accounting into one logical take. Terminal outcomes are equivalent for returning credits. Retries retain the worker slot. The model omits actual channel behavior, multiple workers on one route, the gap between physical receive and progress accounting, shutdown, timing, and metrics reads during contention. The [native tests](../pkg/testing/additional_tests.blood) exercise these implementation details. Neither model proves the compiled implementation correct.

The second model exhausted all six state spaces (6,225 states summed across configurations) and detected the deliberately premature credit release. On Linux x86-64 with Blood 0.0.30, the combined suite passed 4/4 tests in the VM and 4/4 natively with verdict caching disabled. Both negative cases are expected counterexamples asserted by passing tests.
