# T11 — native lifetime stress

Run `scripts/stress.sh` from the workspace root on Linux. It sets `BLOOD_THREADS=4`, builds `stress.main` and launches three fresh processes. Each recreates an engine 1,024 times. Every cycle fills two eight-slot queues with owned 4 KiB buffers, checks the next two refusals, then closes intake and drains through two workers per queue. One delivery per queue retries once. The program asserts 16 completions, 18 attempts, two rejections, zero cancellations or failures and zero pending at each join. The deferred release consumes the engine, channels, close signal and both mutexes before the next cycle.

For independent heap checks the script also runs `blood --frozen --json profile stress.main --heap-live --runs 1 --warmup 0 -- N` with increasing workloads. It rejects the wrong target, failed execution, incomplete traces and nonzero live allocation counts or bytes. Each run is a fresh native executable invocation.

## Extended RSS measurement on Blood 0.0.30

Run the longer workload separately on Linux. Choose a new CSV file in an existing directory. The script refuses to overwrite an earlier recording.

```sh
work=$(mktemp -d)
scripts/stress.sh --extended "$work/stress.csv"
```

The extended mode builds the same executable with `BLOOD_THREADS=4` and runs three fresh processes in sequence without heap profiling. Each runs 9,984 cycles and must report exactly 159,744 completed deliveries. The script checks that all 78 RSS readings per process are positive byte counts in cycle order from 128 through 9,984 at intervals of 128. It rejects missing, repeated, extra or out-of-order rows and incorrect completion totals before writing the CSV.

The 234 readings cover 479,232 deliveries. The CSV has one row per cycle sampled and one RSS column per process. See the [recorded samples](../benchmarks/results/stress/blood-0.0.30.csv). RSS includes runtime caches and stacks, so interpret the series together with the independent heap profiles.

| Process | First RSS (bytes) | Maximum RSS (bytes) | First cycle at final plateau |
|---:|---:|---:|---:|
| 1 | 1,757,184 | 1,880,064 | 7,296 |
| 2 | 1,757,184 | 1,880,064 | 7,808 |
| 3 | 1,753,088 | 1,847,296 | 4,480 |

On Linux x86-64 with Blood 0.0.30 the independent heap profiles at 64, 256 and 1,024 cycles peaked at 74,050, 75,324 and 74,050 tracked bytes. All three ended with zero tracked live bytes, live allocations and dropped records.

## Historical development snapshot on Blood 0.0.28

The original measurements used Blood 0.0.28, Clang 19.1.7, Debian 13 x86-64, five visible CPUs, and an uncommitted development snapshot. The Core and stress sources were unchanged through this run. `LC_ALL=C sh -c "sha256sum pkg/core/*.blood stress/*.blood | sha256sum"` identified the measured snapshot (commit `70e4d1f`, before the manifest grants correction) as `2df3fd6c0b946493f4c0fba300106d0fb915838f3a790ccf7ba4c8627d730c2c`.

After the transport metadata fix, the three 1,024-cycle processes again completed 16,384 deliveries each. The 64, 256 and 1,024-cycle profiles reached 74,928, 74,050 and 75,602 live bytes at peak, respectively. Each had zero tracked allocations and bytes at exit with zero dropped events.

## Candidate with deferred destruction

On Blood 0.0.30, three runs again completed 49,152 deliveries. Final RSS was 1,798,144, 1,810,432 and 1,814,528 bytes. All three profiles were complete with zero tracked allocations at exit. Peaks were 75,288, 75,566 and 73,982 bytes.

On Blood 0.0.28 the new engine drained the return channel in each of three 1,024-cycle processes. All 49,152 deliveries completed. Final sampled RSS was 1,830,912, 1,826,816 and 1,835,008 bytes. The three independent profiles at 64, 256 and 1,024 cycles reached 75,358, 74,050 and 75,432 peak live bytes. Each reported zero tracked allocations at exit, zero retained bytes and zero dropped events. The [private lifetime tests](../pkg/core/reclaim_tests.blood) also check bounded idle retention, cancellation with a nonempty channel and the small and oversized bypasses.

## Historical RSS samples on Blood 0.0.28 (bytes)

| Cycle | Process 1 | Process 2 | Process 3 |
| ---: | ---: | ---: | ---: |
| 128 | 1732608 | 1753088 | 1753088 |
| 256 | 1761280 | 1810432 | 1785856 |
| 384 | 1798144 | 1810432 | 1806336 |
| 512 | 1798144 | 1810432 | 1806336 |
| 640 | 1802240 | 1810432 | 1806336 |
| 768 | 1806336 | 1814528 | 1806336 |
| 896 | 1810432 | 1818624 | 1806336 |
| 1024 | 1810432 | 1818624 | 1806336 |

All three processes completed 16,384 deliveries each. RSS includes stacks, runtime caches and allocator mappings. The last sample alone cannot distinguish caching from a leak. See the longer runs below and the separate live allocation counts. The script records RSS for diagnosis without assuming a constant memory footprint.

## Historical traced allocations on Blood 0.0.28

| Cycles | Peak live bytes | Live count at exit | Live bytes at exit | Dropped records |
| ---: | ---: | ---: | ---: | ---: |
| 64 | 75799 | 0 | 0 | 0 |
| 256 | 75531 | 0 | 0 | 0 |
| 1024 | 75496 | 0 | 0 | 0 |

No retained tracked allocations were reported for these workloads. This covers Blood's heap instrumentation on one platform. It cannot establish the absence of untracked allocations or guarantee memory safety under other interleavings.

## Historical extended RSS measurement on Blood 0.0.28

Each process completed 159,744 deliveries, for 479,232 total. [All 78 samples per process](../benchmarks/results/stress/extended.csv) are retained.

| Process | RSS at cycle 128 | Maximum RSS sampled | First sample after which RSS stayed unchanged |
|---:|---:|---:|---:|
| 1 | 1,740,800 | 1,818,624 | 6,400 |
| 2 | 1,748,992 | 1,867,776 | 7,168 |
| 3 | 1,736,704 | 1,863,680 | 9,088 |

These are process-level observations. The longer runs did not use heap instrumentation. Only the independent profiles above measure retained tracked allocations.
