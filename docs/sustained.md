# Sustained dispatch on live queues

The [new acceptance series](acceptance-benchmarks.md) covers the revised shutdown behavior, both baseline builds and all three payload sizes. Its commit ID is `1b1ed80`. The following historical data document how the implementation and measurements evolved.

## Earlier serial Linux results

Each throughput cell is the median of five separate processes with 5 s warm-up and 20 s of measurement. Each worker completes its queue before the timer stops. The five modes run **one at a time** and rotate so each occupies every position once. We kept all 75 processes. No builds, stress tests, broker traffic or other project workloads overlapped the measured windows. This cloud VM shares its physical host with other users.

| Payload | Raw/s | Original/s | Reviewed/s | Core/s | Core/raw | Reuse/s | Reuse/raw |
|---|---|---|---|---|---|---|---|
| [64 B](../benchmarks/results/serial/live/64/samples.csv) | 1,717,469 | 493,732 | 1,016,192 | 1,334,963 | 77.7% | 1,310,032 | 76.3% |
| [1 KiB](../benchmarks/results/serial/live/1024/samples.csv) | 622,023 | 473,544 | 670,417 | 605,756 | 97.4% | 622,918 | 100.1% |
| [16 KiB](../benchmarks/results/serial/live/16384/samples.csv) | 377,324 | 72,420 | 416,406 | 319,715 | 84.7% | 288,497 | 76.5% |

**Reproducibility warning.** A later [allocator investigation](adr/0008-allocator-sensitivity.md) used the same executable, affinity and timing. The eight-run 16 KiB default ratio was **65.7%**, compared with 84.7% above. A higher heap trim threshold raised it to 74.0% at the cost of worse tail latency. Keep both default comparisons when evaluating the 70% reference.

**Original** uses the Core from the initial finite-burst measurements. **Reviewed** is the previous candidate with separate admission and worker locks. **Core** is the current ordinary `try_publish` path. **Reuse** uses `try_publish_into` with one caller-owned vector. Raw uses `std.sync.Channel` directly. Ratios divide throughput medians. The ordinary Core completed 227,685,549 measured deliveries across 15 windows with FIFO, payload and terminal accounting checks. The single-worker data say nothing about horizontal scaling. See [finite bursts](benchmarks.md) for the other workloads.

| Payload | Mode | Paired ratio to raw | Trials ≥70% |
|---|---|---|---|
| 64 B | Core | 63.2%–80.0% | 3 of 5 |
| 64 B | Reuse | 70.8%–76.3% | 5 of 5 |
| 1 KiB | Core | 94.0%–105.4% | 5 of 5 |
| 1 KiB | Reuse | 97.7%–107.1% | 5 of 5 |
| 16 KiB | Core | 64.1%–154.9% | 4 of 5 |
| 16 KiB | Reuse | 54.5%–150.2% | 3 of 5 |

Each paired ratio uses two separate processes within one rotation. On 64 B, Core's slowest and fastest observations differed by a factor of 1.08. Some pairs still missed 70%, in particular when raw was fastest. On 1 KiB and 16 KiB, ordinary Core medians fell 9.6% and 23.2% relative to Reviewed. The 16 KiB range is wide. See [ADR 0007](adr/0007-serial-qa.md) for the follow-up experiment and the choice to keep the blocking receive.

### Why 64 B varied

The slowest [previous 64 B process](../benchmarks/results/live/64/samples.csv) used 18.2 CPU-seconds over roughly 25 s, compared with 39.9 for the fastest. Its median admission time was lower (342 versus 461 ns) while p99 was much higher (70,655 versus 1,799 ns). This pattern points to occasional stalls. The original records cannot distinguish contention, backpressure and VM scheduling retrospectively.

A controlled diagnostic kept two Blood threads and the same binaries and changed CPU affinity from [two virtual CPUs](../benchmarks/results/serial/diagnostic-3,4/samples.csv) to [one](../benchmarks/results/serial/diagnostic-3/samples.csv). With three 2 s samples and 0.5 s warm-up, raw fell from 1,522,205 to 585,357/s. The intermediate Core fell from 805,853 to 507,277/s. With one CPU, raw spent about 54% of its measured time paused after Full. This reproduces sensitivity to scheduling without competing project load. It does not identify the sole cause of any historical run.

In the serial run, the same Reviewed code ranged from 868,303 to 1,438,397/s for 64 B. The new worker accounting narrowed that range to 1,253,283–1,349,090/s and raised its median 31.4%. Median end-to-end p99 fell from 155.1 to 108.5 µs. Reuse reduced measured publisher allocations from 2.023 to 1.000 per completion and bytes from 137.5 to 72.0, with slightly lower median throughput than ordinary Core.

| Payload | Mode | Blocked offers | Time in pauses | Mean pause µs | CPU equivalents | CPU steal | Voluntary switches/s |
|---|---|---|---|---|---|---|---|
| 64 B | Raw | 0.08% | 15.4% | 74.3 | 1.66 | 10.3% | 6,165 |
| 64 B | Original | 2.05% | 52.2% | 68.8 | 0.89 | 10.3% | 40,595 |
| 64 B | Reviewed | 3.84% | 13.7% | 73.2 | 1.67 | 9.4% | 7,772 |
| 64 B | Core | 0.09% | 13.2% | 73.7 | 1.69 | 9.3% | 6,570 |
| 64 B | Reuse | 0.10% | 14.8% | 73.4 | 1.67 | 9.8% | 7,871 |
| 1 KiB | Raw | 1.06% | 41.6% | 67.2 | 0.90 | 7.2% | 50,264 |
| 1 KiB | Original | 1.83% | 51.5% | 67.3 | 0.87 | 8.2% | 44,556 |
| 1 KiB | Reviewed | 1.84% | 27.6% | 67.8 | 1.32 | 7.9% | 29,855 |
| 1 KiB | Core | 0.96% | 31.3% | 66.5 | 1.09 | 7.4% | 49,427 |
| 1 KiB | Reuse | 0.67% | 25.5% | 67.2 | 1.11 | 7.2% | 55,634 |
| 16 KiB | Raw | 0.01% | 1.7% | 69.9 | 1.27 | 10.9% | 39,361 |
| 16 KiB | Original | 1.27% | 9.4% | 76.9 | 1.10 | 10.6% | 53,147 |
| 16 KiB | Reviewed | 0.01% | 1.4% | 76.4 | 1.38 | 12.1% | 27,155 |
| 16 KiB | Core | 0.01% | 0.8% | 66.7 | 1.32 | 9.6% | 36,443 |
| 16 KiB | Reuse | 0.02% | 2.2% | 70.7 | 1.28 | 11.0% | 39,719 |

Blocked offers count logical publications that hit Full at least once. Pause time covers the producer's requested 1 µs sleeps after streaks of 16 refusals, including time waiting to resume. A small share of blocked offers can still account for substantial time. On 1 KiB, ordinary Core spent more time in pauses and switched voluntarily more often than Reviewed. On 16 KiB, pauses accounted for less than 1% of the median window, while the slowest trial showed 229 voluntary switches per 1,000 measured deliveries versus 58 in the fastest. Switch counts include warm-up. They are a symptom, not a breakdown by call site.

CPU equivalents divide child user and system time by total child wall time, including warm-up. Steal is the hypervisor-reported share of CPU ticks on the two selected CPUs. It ranged from 6.1% to 16.2%. No cgroup quota throttling periods were recorded. `other_cpu_us` estimates cgroup usage outside the child using before/after snapshots, with accounting error clamped at zero. Median estimated background usage was 0.081 CPU-seconds per child. This measurement is isolated from other project workloads, not dedicated bare metal.

### Latency and allocations

| Payload | Mode | Delivery range/s | Admission p99 µs | End-to-end p99 µs | Allocations/delivery | Bytes/delivery |
|---|---|---|---|---|---|---|
| 64 B | Raw | 1,666,525–2,030,848 | 1.4 | 88.1 | 1.000 | 72.0 |
| 64 B | Original | 450,619–510,713 | 67.3 | 237.1 | 2.284 | 246.6 |
| 64 B | Reviewed | 868,303–1,438,397 | 2.4 | 155.1 | 2.086 | 141.5 |
| 64 B | Core | 1,253,283–1,349,090 | 1.6 | 108.5 | 2.023 | 137.5 |
| 64 B | Reuse | 1,194,669–1,513,427 | 1.5 | 112.4 | 1.000 | 72.0 |
| 1 KiB | Raw | 594,694–644,458 | 43.3 | 140.8 | 1.000 | 1,032.0 |
| 1 KiB | Original | 459,398–486,648 | 66.3 | 213.5 | 2.278 | 1,205.8 |
| 1 KiB | Reviewed | 633,206–694,218 | 9.9 | 171.5 | 2.125 | 1,104.0 |
| 1 KiB | Core | 585,239–626,774 | 20.0 | 163.3 | 2.137 | 1,104.7 |
| 1 KiB | Reuse | 612,423–647,358 | 19.8 | 148.5 | 1.000 | 1,032.0 |
| 16 KiB | Raw | 310,070–498,798 | 42.1 | 158.7 | 1.000 | 16,392.0 |
| 16 KiB | Original | 69,628–77,325 | 102.1 | 1,843.2 | 2.295 | 16,568.2 |
| 16 KiB | Reviewed | 347,120–450,793 | 35.7 | 155.1 | 2.006 | 16,456.4 |
| 16 KiB | Core | 234,632–488,730 | 41.5 | 176.1 | 2.006 | 16,456.4 |
| 16 KiB | Reuse | 219,767–473,790 | 42.6 | 256.5 | 1.000 | 16,392.0 |

Allocation counts and bytes use the producer thread. Ratios are computed per process and then aggregated by median. Percentile columns are medians of trial percentiles.

## Reproduce

From the repository root use Blood 0.0.28, Clang 19.1.7, Python 3.10+ and Bash. Smoke mode checks the three current modes at all sizes with 50 ms warm-up and 100 ms measurement. Discard its timings.

```sh
scripts/sustained.sh --smoke
scripts/sustained.sh --warmup 5 --seconds 20 --runs 5 --bytes 64 1024 16384 --output measurements/live
```

The second command runs 45 processes with no historical builds. For the **complete** Linux comparison, use the following command instead. It requires GNU patch, taskset and local Docker for the final RabbitMQ run. Pick two available CPUs on the host and an unused output directory. Allow at least 45 minutes for the live windows plus compilation, bursts and broker work.

```sh
KINETIQ_CPUS=3,4 scripts/serial.sh measurements/serial
```

[The runner](../scripts/serial.sh) builds three older Core versions in temporary workspaces. The [acceptance patch](../benchmarks/results/acceptance/restore.patch) recovers the prior candidate measured at `1b1ed80` and shipped in the `e6e7dca` candidate. Six trials per payload rotate Raw, Original, Reviewed, Prior, Core and Reuse so each occupies each position once. All 108 child processes get five seconds of warm-up and twenty measured seconds. The older series below used five modes and five trials. [The first patch](../benchmarks/results/serial/reviewed-core.patch) reconstructs Reviewed and removes the unavailable Reuse branch from the old executable. [The second patch](../benchmarks/results/live/previous-core.patch) reconstructs Original. The helper verifies the non-test Core file sets and SHA-256 digests against their historical metadata. The common workload and all checks remain the same. The first series used source digests in place of a commit ID because it preceded the first commit. The runner records executable hashes too.

The host was a Linux x86-64 Xeon Platinum 8573C with five visible logical CPUs and four CPUs of quota. All live processes used CPUs 3 and 4 with BLOOD_THREADS=2. The serial script then ran the burst matrix with BLOOD_THREADS=4 and the broker benchmark with the same client affinity as the live run. The raw files and environment metadata live under [serial](../benchmarks/results/serial).

Verify the recorded full comparison without repeating the experiment.

```sh
scripts/check-recordings.sh
```

### Source and binary identity

The [first restoration patch](../benchmarks/results/serial/pre-gate-fixes.patch) rolls back the unmatched-address fix, broker test additions and comparison helper in a private copy to audit the recordings at `64cc3de`. The measured sources for the earlier serial run were committed in `70e4d1f`. Fetched-package checks then exposed missing Clock and Scheduler grants, corrected in `20d7f66`. No executable Blood implementation changed. The [recording check](../scripts/check-recordings.sh) restores the measured manifests, transport helper, policy tests and previous-build script in a temporary copy, then verifies all source fingerprints and the raw data. Fresh runs use the current manifests and are verified directly by the runner.

Rebuilding before and after the grants change on the same Linux toolchain and comparing with `cmp` produced identical executables. A subsequent fix in transport dispatch changed the broker binary. Both local benchmarks and both historical builds were again byte-identical. The [comparison hashes](../benchmarks/results/serial/rebuild.sha256) identify all builds. The [broker report](rabbitmq.md) includes a separate full run with the fix. The historical results predate the first commit, so their recorded commit fields remain null.

The recording check compares the configured and observed pool widths, source digests, binary identity across payload sizes, trial rotation, counts and calculated summaries. It prints the paired ranges and counts above the 70% reference even when individual trials miss it. For each live size it sums the child process durations, adds this lower bound to the recorded UTC start, and checks that the next size did not start earlier. The check can detect inconsistent time records. It cannot establish host exclusivity or account for a wall-clock adjustment.

## Measurement contract

- A single producer publishes typed envelopes. Payload size counts the byte vector, excluding the shared envelope shape and three measurement fields. The one consumer checks every ordinal in FIFO order, verifies size and sequence-dependent boundary bytes, and records one success. Core additionally checks the subscription ID, attempt index, admission receipt and final shutdown counters. Missing, duplicate or cancelled deliveries fail the process.
- All modes have capacity 64, one consumer and one payload copy per logical publication. Core's pending limit is 65, covering a full queue and one active delivery. Raw calls `Channel.try_send` and recovers the moved copy from `Full`. Core uses `try_publish`, which checks available capacity before cloning. The producer retries the same message with the same ID after `Full`. Both use a requested 1 µs pause after every 16 consecutive refusals on that offer. The host may sleep longer. There are no handler retries.
- The producer finishes warm-up and waits for the accepted warm-up work to complete before opening the measurement window. It keeps the same worker and queue. At the time boundary it finishes the in-progress logical offer, closes admission, drains and joins. `elapsed_ns` includes these final steps. The rate uses completed measured deliveries divided by actual elapsed time. In this one-route experiment events/s equals deliveries/s.
- Every successful measured publication contributes one admission latency and one end-to-end latency, both measured from the first try, including any backpressure. Admission ends when the successful call returns. End-to-end ends at the successful consumer after payload checks. A consumer may run before its publisher returns. Two fixed histograms each contain 14,592 64-bit counters. They use exact integer nanoseconds below 512 and 256 bins per power of two after that. Reported p50, p95, p99 and p99.9 are nearest-rank bucket upper bounds. Rounding adds less than 0.391% to a positive observation. Both histogram totals must equal the measured completion count.
- The publishing thread's allocation counts and cumulative bytes cover its measured offer loop. User and system CPU milliseconds and process peak RSS bytes include warm-up and process overhead. Zero peak RSS indicates an unavailable reading. Do not divide whole-process CPU time by the shorter timed window to infer utilization.

## Interpret the files

`environment.json` records toolchain, machine, parameters, source digests and binary hashes. An unborn checkout has a null commit. `samples.csv` is flushed after each successful process. `offers` includes all measured attempts and `full_pct` uses that denominator. `warmup_accepted` and `warmup_full` are reported separately. `summary.csv` is produced after all processes succeed and measured source digests are checked again. Each summary column uses the median of per-process values, with min/max for throughput. The percentiles are medians of trial percentiles. The runner prints ratios of median delivery rates.

Use the individual observations and range to judge variability. Record CPU quota, pool width, clock windows and the number of repetitions with any ratio. This single-worker workload does not establish scaling or broker performance.


## Historical comparison before the serial run

This older run shared CPU quota with other workloads. Current in this table means Reviewed in the serial results above. Previous here means Original above. The numbers are medians of five independent processes per cell. The previous Core is the pre-review source compiled into this same live harness. Raw and both Core builds have identical queue sizes and drain requirements. The fraction uses the two throughput medians, rounded only for display. Click a payload size for all 15 observations.

| Payload | Raw/s | Previous Core/s | Current Core/s | Current range/s | Current/raw | Current/previous |
|---|---:|---:|---:|---:|---:|---:|
| [64 B](../benchmarks/results/live/64/samples.csv) | 1,302,396 | 453,300 | 1,028,314 | 346,794–1,122,421 | 79.0% | 2.27× |
| [1 KiB](../benchmarks/results/live/1024/samples.csv) | 528,573 | 448,957 | 542,114 | 528,905–597,481 | 102.6% | 1.21× |
| [16 KiB](../benchmarks/results/live/16384/samples.csv) | 393,779 | 68,711 | 389,192 | 334,550–406,195 | 98.8% | 5.66× |

The latency columns below use medians of the trial percentiles. The last column is the median percentage of calls refused for lack of space. The publisher resubmits these offers until accepted. It counts each completed delivery once.

| Payload | Raw p99 (µs) | Previous p99 (µs) | Current p99 (µs) | Current admission p99 (µs) | Current Full attempts |
|---|---:|---:|---:|---:|---:|
| 64 B | 110.8 | 266.2 | 151.6 | 3.0 | 14.41% |
| 1 KiB | 354.3 | 337.9 | 290.8 | 20.4 | 12.91% |
| 16 KiB | 149.5 | 2,605.1 | 194.6 | 37.0 | 0.63% |

The 70% planning target also warrants checking individual trials. Within each rotation the two processes run at different times. These ratios illustrate variability, without supplying a confidence interval.

| Payload | Lowest and highest paired Core/raw | Trials at or above 70% |
|---|---:|---:|
| 64 B | 28.9%–138.8% | 3 of 5 |
| 1 KiB | 97.2%–145.4% | 5 of 5 |
| 16 KiB | 71.1%–117.1% | 5 of 5 |

Across the 15 measured current Core windows, 179,411,058 accepted events completed with sequence, payload, receipt and shutdown checks enabled. No run was removed. On 64 B, two paired comparisons missed the throughput goal. Trial four even ran slower than the previous Core. The wide ranges on the shared host make a general speed claim unwarranted. At 16 KiB the current Core still trails raw on median p99 latency, despite comparable median throughput. See the [allocation investigation](adr/0006-admission-and-measurements.md).
