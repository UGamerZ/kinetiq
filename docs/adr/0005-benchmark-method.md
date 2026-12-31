# ADR 0005 · Measure complete bursts and preserve route receipts

This records the original implementation and measurements. For the follow-up with live queues and changed locking see [ADR 0006](0006-admission-and-measurements.md).

**Decision.** Compare identical finite bursts using raw bounded channels and Core. Use 15 independent native processes for each combination, alternating execution order within each pair. Measure from setup through worker joins, including close, drain and release. Report distributions and the individual runs.

A fixed-duration producer alone can make the faster sender look better by leaving more work queued at the bell. Waiting for drain fixes that, but unconstrained arrivals make the mix of accepted, rejected and retried work implementation-dependent. These short bursts fix that mix, bound memory and include lifecycle costs for both engines. The saturation rows deliberately hold consumers until publishing ends. They should never be interpreted as steady-state throughput. A separate sustained-load study on dedicated hardware would be appropriate before setting a performance budget.

**Allocation investigation.** A preliminary sweep fell short of the 70% goal at 1 KiB. The full run of the updated Core reached 74.7% at 1 KiB but only 28.1% at 16 KiB. We profiled the same sources in release mode on Linux with Blood 0.0.28. Every process includes a 1,000-event warm-up and a standalone 10,000-copy microbenchmark. The measured bursts contain 30,000 and 4,000 events respectively.

```sh
blood --frozen profile benchmarks.main --release --alloc --no-checksum -- raw 1024 30000 1 1 0 normal
blood --frozen profile benchmarks.main --release --alloc --no-checksum -- core 1024 30000 1 1 0 normal
blood --frozen profile benchmarks.main --release --alloc --no-checksum -- raw 16384 4000 1 1 0 normal
blood --frozen profile benchmarks.main --release --alloc --no-checksum -- core 16384 4000 1 1 0 normal
```

At 1 KiB, Blood reported 41.1k allocations (42.0 MiB) in raw and 72.1k (65.2 MiB) in Core. Both copied the payload 31,000 times outside the microbenchmark. The profiler attributed 31,000 extra allocations (4.0 MiB) to the target vector in `kinetiq.offer`. Channel buffer growth varied with backlog.

At 16 KiB, raw allocated 15.1k times (236.0 MiB) and Core allocated 20.1k times (238.4 MiB). Both include 156.3 MiB of isolated copy probes. Each engine copied the payload 5,000 times through its dispatch path. Core allocated 5,000 target vectors (664.1 KiB). Its median end-to-end p95 reached 27.9 ms versus 0.79 ms for raw. Median process peak RSS was 27.1 MB versus 8.0 MB. These observations suggest investigating backlog and the time spent under the admission lock during large copies.

[Profiler excerpts](../../benchmarks/results/linux-x86_64/allocations.txt) include allocation sites and totals. Hardware PMU counters were unavailable. The measurements isolate a source of additional allocations, but do not establish which cost dominates wall time. The profile's timing varies with instrumentation. The command omits only comparison of the changing timing output across runs. All native correctness checks still run.

**Consequences.** Keep explicit per-target admission information, accounting, cancellation checks and ownership boundaries. Test a reusable caller-provided receipt buffer in a future change only if profiling warrants the API complexity. Recheck the same workloads and the full routing and shutdown tests after any optimization. The 70% ratio is a planning goal. Require owner review before making a performance claim.
