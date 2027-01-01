# Local dispatch bursts

For the fixed-capacity 5 s warm-up and six 20 s trials, see [sustained dispatch](sustained.md). This page covers finite bursts, including the worker-count, fan-out, saturation and retry matrix.

From the repository root with the pinned toolchain and Python 3.10+ available, run either command. The second writes to a new directory. Omitting `--output` selects a fresh temporary directory and prints its path.

```sh
scripts/bench.sh --smoke
scripts/bench.sh --output ./measurements
```

The smoke test runs all 24 native cases once with 200 offers and checks the outcomes. Discard its timing. The full run builds `benchmarks.main` with `blood --frozen build --opt 3` and executes 15 independently warmed pairs for each profile. The program needs scoped tasks and a clock. Blood's `bench_*` harness only accepts functions without service requirements in this release, so Python launches the real Blood executable, checks counts and saves CSV.

## Workloads

Each pair uses the same envelope, one publisher, one bounded FIFO per subscription and the same number of competing PoolTasks workers. The raw program calls `std.sync.Channel.try_send`, closes inputs, drains and joins. Core calls `try_publish`, stops admission and awaits `serve`. Both clone a payload for each accepted route. The byte size refers to the byte vector. Each sample also carries a sequence number and monotonic timestamp for measurement, plus the common envelope.

- **Single** tests 50,000 × 64 bytes, 30,000 × 1 KiB and 4,000 × 16 KiB. The smaller counts cap offered bytes for large events.
- **Workers** varies the 64-byte case from one worker to two, four and eight workers per subscription with 20,000 events in each multi-worker case. One worker is the single-64 reference.
- **Fan-out** reuses that one-route reference and sends 20,000 events to two subscriptions or 10,000 to four, one worker each. These rows distinguish events/s from deliveries/s. Each route gets an independent copy.
- **Retry** injects one retryable error on the first invocation for 1% or 10% of 20,000 events. Both paths repeat only the selected deliveries in the worker with no artificial sleep.
- **Saturation** halts the consumer, offers 1,000 or 50,000 events to a queue of 64, then drains. Only the first 64 may succeed. The timing covers rejected offers too.

Except for saturation, capacity equals offered event count per queue, and Core's pending budget equals capacity times subscription count. The workload is finite and all accepted deliveries must succeed. No default changes to the engine are implied. The harness fails on unexpected rejections, missing or duplicate completions, wrong retry totals or unreconciled shutdown. It uses one atomic latency slot per expected delivery in both paths.

## Reading the results

Each process warms up with 1,000 events, then measures one fixed burst. [ADR 0005](adr/0005-benchmark-method.md) explains the finite alternative to sustained 5 s warm-up and 20 s samples. Execution order alternates by trial. Throughput includes publishing, processing and drain through join and release, excluding sample sorting, standalone probes and warm-up. VM timings are excluded.

- `wall_ns` covers the burst. `events_s` counts fully delivered publications. `deliveries_s` counts all successful subscriber completions. Rejected routes and injected retries are separate.
- `enqueue_p*_ns` covers successful publication calls including all targeted admissions. `e2e_p*_ns` measures from the same start to the successful handler's final sample, including queueing and retries. Percentiles use nearest rank. No clock cost is subtracted.
- `clock_ns` and `clone_ns` are separate 10,000-iteration mean costs for a monotonic read and one deep byte-vector copy including allocation, access and release. Multiply the latter by route count for a rough isolated copy budget. It excludes envelope metadata and contention.
- `publisher_allocs` and `publisher_bytes` count allocations on the publishing thread during the offer loop. Other workers' allocations are outside this counter. User and system CPU milliseconds and peak RSS bytes cover the entire child process, including probes and warm-up. RSS includes runtime and measurement storage. Zero peak RSS means unavailable.
- The summary uses medians per column, with minimum and maximum delivery rates. The raw CSV preserves every observation. One short cloud run is sensitive to scheduling and machine contention. A ratio exceeding 100% does not establish a speed advantage.

## Acceptance run

See [the current comparison](review-benchmarks.md#finite-bursts) for all 12 profiles and [the supplemental runs](adr/0010-burst-variance.md) for the two cases previously below the reference. The [earlier acceptance series](acceptance-benchmarks.md#finite-bursts) retains the 360 samples at `1b1ed80`.

## Serial Linux x86-64 run

[Environment](../benchmarks/results/serial/bursts/environment.json) · [360 independent processes](../benchmarks/results/serial/bursts/samples.csv) · [24 summaries](../benchmarks/results/serial/bursts/summary.csv)

This matrix ran after all 75 live processes finished and before the RabbitMQ benchmark began. Use `BLOOD_THREADS=4 scripts/bench.sh --output measurements/bursts` for this phase alone. The same host had five logical CPUs available and a four-CPU quota. Compiler and flags are recorded with the raw data.

| Case | Raw deliveries/s | Core deliveries/s | Core range | Core/raw | Core p95 end-to-end (ms) |
|---|---|---|---|---|---|
| single64 | 1,330,495 | 1,243,833 | 682,934–2,813,963 | 93.5% | 1.741 |
| single1k | 865,548 | 720,727 | 436,212–1,426,843 | 83.3% | 11.110 |
| single16k | 520,939 | 545,220 | 326,273–1,552,470 | 104.7% | 0.139 |
| workers2 | 536,289 | 573,549 | 306,730–1,100,849 | 106.9% | 0.069 |
| workers4 | 204,875 | 250,419 | 128,816–510,072 | 122.2% | 0.144 |
| workers8 | 163,718 | 158,042 | 133,127–213,066 | 96.5% | 0.045 |
| fanout2 | 1,071,754 | 1,247,137 | 995,452–1,822,342 | 116.4% | 0.141 |
| fanout4 | 423,249 | 394,408 | 161,297–1,629,994 | 93.2% | 0.276 |
| saturation1k | 278,030 | 239,284 | 184,247–279,497 | 86.1% | 0.207 |
| saturation | 9,058 | 8,925 | 6,006–9,747 | 98.5% | 7.108 |
| retry1 | 1,274,331 | 1,043,793 | 231,857–2,637,577 | 81.9% | 1.331 |
| retry10 | 1,419,006 | 1,092,463 | 902,855–2,321,540 | 77.0% | 4.907 |

The single-worker results exceed the 70% planning target on this machine. The eight-worker case completes fewer deliveries per second than the two-worker case. These short overlapping worker tasks share a four-thread pool. The large ranges are another reason to report the [live data](sustained.md) separately.

## Historical Linux x86-64 run after the first review

[Host and input digests](../benchmarks/results/review-bursts/environment.json) · [360 samples](../benchmarks/results/review-bursts/samples.csv) · [24 summaries](../benchmarks/results/review-bursts/summary.csv)

The same finite workloads ran again after the [accounting change](adr/0006-admission-and-measurements.md). Compare Core to the raw baseline in its own run. Absolute rates also move with host load. The original table below remains as a historical record.

| Case | Raw deliveries/s | Core deliveries/s | Core range | Core/raw | Core p95 end-to-end (ms) |
|---|---:|---:|---:|---:|---:|
| single64 | 1,262,279 | 1,037,435 | 684,160–2,282,298 | 82.2% | 6.250 |
| single1k | 908,831 | 684,292 | 510,379–2,326,055 | 75.3% | 11.409 |
| single16k | 447,465 | 449,584 | 143,515–1,414,266 | 100.5% | 0.348 |
| workers2 | 590,350 | 663,256 | 373,200–1,132,720 | 112.3% | 0.730 |
| workers4 | 314,118 | 233,098 | 103,472–559,938 | 74.2% | 0.156 |
| workers8 | 198,933 | 199,747 | 79,774–555,496 | 100.4% | 0.290 |
| fanout2 | 1,218,508 | 1,287,841 | 962,336–1,786,916 | 105.7% | 3.468 |
| fanout4 | 626,842 | 495,045 | 240,276–1,507,626 | 79.0% | 1.319 |
| saturation1k | 341,382 | 265,967 | 50,334–354,966 | 77.9% | 0.179 |
| saturation | 8,344 | 7,888 | 5,722–8,979 | 94.5% | 7.811 |
| retry1 | 1,124,149 | 1,138,612 | 668,271–2,335,499 | 101.3% | 3.486 |
| retry10 | 1,408,111 | 1,072,110 | 635,603–1,204,674 | 76.1% | 5.220 |

With 1,000 and 50,000 offers into a halted queue, Core again completed exactly 64 deliveries and refused 936 and 49,936 respectively. Median process peak RSS was 1,581,056 and 1,585,152 bytes. The rejection path still creates a receipt for each call. Cumulative allocated bytes increase with calls even when the live queue is bounded.

The 16 KiB burst had a median Core p95 of 0.348 ms after the change, compared with 27.854 ms in the first experiment. The matching raw rate also rose between runs. The very wide ranges and the lower absolute rate for four competing workers are reasons to avoid extrapolating the single-worker result to production or scaling.

## Original Linux x86-64 run before review

[Environment and source hashes](../benchmarks/results/linux-x86_64/environment.json) · [360 individual measurements](../benchmarks/results/linux-x86_64/samples.csv) · [Medians and ranges](../benchmarks/results/linux-x86_64/summary.csv)

Blood 0.0.28 and Clang 19.1.7 ran on an Intel Xeon Platinum 8573C with five visible logical CPUs, a four-CPU quota and reported PoolTasks width four. This checkout had no commit yet, so the metadata records a null revision and SHA-256 file digests. All 360 processes reconciled their deliveries. The broad ranges warrant a dedicated host for any regression threshold.

| Case | Raw deliveries/s | Core deliveries/s | Core range | Core/raw | Core p95 end-to-end (ms) |
|---|---:|---:|---:|---:|---:|
| single64 | 873,870 | 660,300 | 293,049–1,081,680 | 75.6% | 33.001 |
| single1k | 659,688 | 492,548 | 153,574–676,385 | 74.7% | 25.874 |
| single16k | 314,643 | 88,516 | 21,361–390,747 | 28.1% | 27.854 |
| workers2 | 629,514 | 573,193 | 204,071–753,503 | 91.1% | 9.945 |
| workers4 | 276,947 | 448,721 | 164,849–798,293 | 162.0% | 7.262 |
| workers8 | 240,709 | 257,875 | 89,421–612,032 | 107.1% | 8.779 |
| fanout2 | 726,692 | 685,905 | 285,580–867,215 | 94.4% | 28.313 |
| fanout4 | 605,536 | 438,773 | 232,988–1,049,755 | 72.5% | 15.651 |
| saturation1k | 292,849 | 206,742 | 14,034–426,652 | 70.6% | 0.181 |
| saturation | 6,016 | 7,497 | 1,585–11,376 | 124.6% | 8.449 |
| retry1 | 1,104,119 | 797,500 | 320,731–1,332,695 | 72.2% | 12.839 |
| retry10 | 862,000 | 594,119 | 300,131–1,314,686 | 68.9% | 16.443 |

With 1,000 offers, Core rejected 936 and drained 64. Median process peak RSS was 1,576,960 bytes. With 50,000 offers, Core rejected 49,936 and drained 64. Median process peak RSS was 1,576,960 bytes. This covers two bounded bursts and does not establish a general process memory bound.

The 64-byte and 1 KiB single-worker medians exceeded the 70% planning target on this run. The 16 KiB case fell well short. The multi-worker cases use the same pool width and differ in task count, so their ratios do not predict scaling on a larger machine. See [the allocation profile and decision](adr/0005-benchmark-method.md).
