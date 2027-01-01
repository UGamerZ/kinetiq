# ADR 0009 — where to release an owned local delivery

## Motivation

At 16 KiB the [prior candidate](../acceptance-benchmarks.md) completed 260,489 deliveries/s, 24.6% below the older Reviewed engine. The per-process p99 median was 432.1 µs against 304.1 µs. Rolling back the fixes for cancellation and attempt accounting would change the contract. The [allocator investigation](0008-allocator-sensitivity.md) found measurable costs in allocation, lock wakeups and changes to the process heap. Changing the host allocator also affected the raw baseline.

## Decision

Keep the same copies, bounded queue, pending budget and blocking worker receive. Admission samples the publisher thread's cumulative allocated bytes before and after cloning. A delta from 1 KiB through 1 MiB sets a private hint on that copy. Counter rollback, a smaller allocation or a larger allocation leaves the ordinary path unchanged. No type inspection, environment setting, allocation pool or user callback is involved.

A worker finishes all handler attempts, observation, failure reporting and settlement first. It then makes at most one nonblocking offer of a marked copy to an engine-wide return channel. If full, the worker drops the returned error and its owned copy. A later publisher with a marked clone tries to remove and destroy one finished copy under the existing admission lock. The publisher may be on a different OS thread from the one that allocated it. Neither reuse nor same-thread destruction is guaranteed. A publisher cannot take a copy for redelivery. Shutdown joins the workers and drains the channel before reporting Stopped, including after cancellation.

The return channel holds at most `min(4, pending)` terminal copies per engine. These copies can stay live while idle. The allocation hint measures new allocation traffic during one clone. Shared storage, nested resources and allocator caches make this unsuitable as a hard byte limit. An expensive destructor can increase admission or stop latency just as an expensive clone can. Applications must size their payloads and queues accordingly.

## Comparison

A first [unconditional experiment](../../benchmarks/results/disposal/unconditional.csv) used 350 ms warm-up, 1.5 s measured and six rotations per size. Returning all copies through four slots improved the 16 KiB median from 199,594 to 437,625/s but reduced 64 B throughput from 893,232 to 758,752/s. The [size-filter experiment](../../benchmarks/results/disposal/selective.csv) used 250 ms warm-up, 1.1 s measured and five rotations per size. With aligned state the 16 KiB median reached 295,948/s with one slot and 492,363/s with four. The upper cutoff and pending clamp were added after this screen to bound retention. These short runs guided selection only.

The raw files identify the prior candidate as `base` and the historical engine as `reviewed`. `backN` uses N slots, `large` attaches a per-item allocation hint, `early` checks the preceding clone before allocation and `hint` uses one shared engine flag. `pad` aligns admission and progress state to 128 bytes. `direct` forces inlining and `track` counts takes under the progress mutex. All were native builds with the same single-worker workload, two runtime threads, CPUs 3 and 4 and no allocator overrides.

## Isolating the two changes

A [separate comparison](../../benchmarks/results/disposal/matrix.csv) ran all four combinations on the same host. Each build occupied each of the four positions once per size. Each row below gives the median of four delivery rates and the median of four end-to-end p99 values. The independent fresh processes used 600 ms warm-up and 3 s of measurement. The test did not vary the allocator, CPU affinity or queue limits.

| Payload | Core variant | Deliveries/s | p99 µs | Voluntary switches per 1,000 deliveries |
|---|---|---:|---:|---:|
| 64 B | Prior | 925,261.5 | 825.3 | 17.0 |
| 64 B | Alignment | 1,230,662.5 | 231.2 | 8.2 |
| 64 B | Return channel | 818,175.5 | 198.1 | 15.1 |
| 64 B | Both | 1,148,706.5 | 350.7 | 10.0 |
| 1 KiB | Prior | 419,888.5 | 1,814.5 | 114.9 |
| 1 KiB | Alignment | 418,085.5 | 929.3 | 117.6 |
| 1 KiB | Return channel | 808,612.5 | 1,099.8 | 16.5 |
| 1 KiB | Both | 868,059.5 | 909.3 | 14.5 |
| 16 KiB | Prior | 212,923.5 | 1,908.7 | 210.6 |
| 16 KiB | Alignment | 337,515.0 | 1,581.1 | 105.4 |
| 16 KiB | Return channel | 453,430.0 | 870.7 | 31.5 |
| 16 KiB | Both | 495,414.0 | 1,601.5 | 30.0 |

Switches include warm-up, with measured completions as denominator. They are evidence about scheduling. They cannot identify an allocator call or a specific cache miss.

To reconstruct the [four executables](../../benchmarks/results/disposal/executables.sha256), use the current sustained workload and Core from `e6e7dca` for Base. Add `@align(128)` above the private Progress and State structs in that version for Pad. Build the new implementation with the same two annotations for Both and without them for Return. Compile each with `blood --frozen build sustained.main --opt 3`. Run `BLOOD_THREADS=2 taskset -c 3,4 ./binary core 16384 600 3000` for each build, then repeat the four-build rotation at 1024 and 64. Start with Base, Pad, Return and Both, moving the first build to the end after each trial. The executable list also includes Reviewed and Original, used in the complete serial comparison.

Keep both changes. Together they improved the median over Prior on every size here. Alignment alone gave the highest 64 B rate. Returning copies without alignment gave a lower median p99 at 16 KiB, but reduced 64 B throughput by 11.6% relative to Prior. The spread and changes in p99 justify keeping a direct comparison with Prior in every full run. Correctness depends on ownership and bounded channels only. Alignment and allocation hints can be ineffective on another runtime.
