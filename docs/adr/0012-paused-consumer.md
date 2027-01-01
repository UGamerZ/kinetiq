# ADR 0012 — Cost of a short burst with consumption paused

## Decision

Retain the complete measurements, the 64-slot queue and the fail-fast admission contract. Use the sustained single-handler comparison for the §9.2 throughput reference. Report finite bursts separately, including the cases below 70%. Defer performance claims to the owner.

## Evidence

In the [15-pair matrix](../review-benchmarks.md#finite-bursts), the 64-byte single-worker burst reached 68.3% of raw. [100 additional pairs](../../benchmarks/results/review/repeat/samples.csv) reached 96.1%. The [earlier investigation](0010-burst-variance.md) also found substantial variation. All six sustained 64-byte pairs in the new series reached at least 82.4%.

With consumption paused, the queue accepts only the first 64 events. Both implementations must reject the rest and complete exactly 64 after intake closes. The throughput calculation counts those 64 and includes time spent handling refusals. All workloads use 64-byte payloads and the same four Blood threads. The extra [100 pairs per case](../../benchmarks/results/review/saturation/samples.csv) used the same binary and reversed process order on alternate trials.

| Offers | Full | Initial Core/raw | Repeat Core/raw | Repeat raw wall µs | Repeat Core wall µs |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 936 | 67.7% | 65.9% | 173.1 | 262.5 |
| 50,000 | 49,936 | 97.1% | 95.7% | 7,516.5 | 7,857.5 |

The short paused case stayed below the reference. For 1,000 offers the median publisher allocation counts were 1,064 Core and 1,000 raw. Core allocated 68,608 bytes on that thread and raw allocated 72,000. A fixed number of extra allocations alone does not explain elapsed time.

## Timing the phases

The [diagnostic patch](../../benchmarks/results/review/profiles/phases.patch) records the start and end of publication and the timestamp of the last accepted offer. Each process warms up once, then runs 1,000 independent engine lifecycles and keeps the existing checks. These diagnostic runs use a separate binary. They are excluded from the throughput comparisons.

| Process in execution order | Setup µs | Fill 64 µs | Refuse 936 µs | Shutdown, drain and release µs | Total µs |
|---|---:|---:|---:|---:|---:|
| [Raw 1](../../benchmarks/results/review/profiles/phases-raw-1.csv) | 6.1 | 7.0 | 113.2 | 20.4 | 160.4 |
| [Core 1](../../benchmarks/results/review/profiles/phases-core-1.csv) | 7.8 | 11.0 | 118.3 | 65.7 | 218.0 |
| [Core 2](../../benchmarks/results/review/profiles/phases-core-2.csv) | 8.0 | 14.3 | 152.3 | 70.2 | 261.2 |
| [Raw 2](../../benchmarks/results/review/profiles/phases-raw-2.csv) | 6.6 | 9.9 | 139.4 | 21.8 | 184.4 |

Each column is a separate median. Per-cycle phase times sum to the recorded total. The largest difference in both comparisons came after publication, when Core closes intake, runs the worker group and shutdown alarm, accounts for completion and releases resources. The two final-phase differences were 45.3 and 48.4 µs. The refusal loop took longer on both paths as the offer count rose, reducing the relative impact of fixed costs. No lifecycle checks were removed.

### CPU sampling

The [profile logs](../../benchmarks/results/review/profiles) use the [Blood SIGPROF helper](0008-allocator-sensitivity.md) at 1,000 µs with up to 200 symbols. For each of raw and Core we ran 24 fresh symbol-enabled processes per profile, using `64 50000 1 1 0 normal`, `64 1000 1 1 0 saturation` and `64 50000 1 1 0 saturation` after the engine argument. Single64 captured 385 raw and 455 Core samples. The short paused runs yielded only zero raw and three Core samples.

A separate run of the 1,000-cycle diagnostic executable captured 52 raw and 94 Core samples. Core recorded 22 clock reads, 19 libc syscall samples, 15 in the local harness, eight in offer and five in mutex locking. The profiler includes setup, validation and printing and misses sleeping threads. These sparse samples cannot assign the elapsed-time difference to a single operation.

## Reproduction

Run the [primary procedure](../review-benchmarks.md#reproduce) first. For the phase timings use a disposable copy and the current Linux toolchain.

```sh
work=$(mktemp -d)
mkdir -p "$work/pkg"
cp -R pkg/core "$work/pkg/"
mkdir "$work/benchmarks"
cp benchmarks/*.blood "$work/benchmarks/"
cp benchmarks/results/review/profiles/phases.patch "$work/"
(
  cd "$work"
  patch -p1 < phases.patch
  echo 'Workspace { members: ["pkg/core", "benchmarks"], toolchain: "0.0.30" }' > workspace.blood
  blood pkg lock
  blood --frozen build benchmarks.main --opt 3 --symbols -o diag
  for run in raw-1 core-1 core-2 raw-2; do
    echo 'iteration,setup_ns,fill_ns,reject_ns,drain_ns,elapsed_ns,clock_ns,copy_ns,threads' > "phases-$run.csv"
    BLOOD_THREADS=4 ./diag "${run%-*}" 64 1000 1 1 0 saturation >> "phases-$run.csv"
  done
)
python3 scripts/verify-results.py --phases "$work"
```
