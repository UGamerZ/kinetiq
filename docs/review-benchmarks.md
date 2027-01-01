# Post-review measurements on Blood 0.0.30

[Measured source `13021e8`](https://github.com/UGamerZ/kinetiq/commit/13021e8c532293b0b7b8598706539fd6c3c6ee20) · [Recordings](../benchmarks/results/review) · [Checksums](../benchmarks/results/review/recordings.sha256) · [Earlier series](rc30-benchmarks.md)

## Sustained delivery

All **262,663,088** admissions in ordinary Core runs completed. Core reached **86.2%, 176.4% and 204.1%** of raw throughput at 64 B, 1 KiB and 16 KiB respectively. 18 of 18 paired observations met the 70% single-handler reference. Core exceeded Prior in 17 of 18 pairs. Each process checked FIFO sequence, payload, delivery counts and shutdown. Timed handlers are covered by separate cancellation tests. This throughput workload uses the default disabled attempt timeout.

| Payload | Raw/s | Prior/s | Core/s | Core/raw | vs Prior | vs Reviewed | Core/raw by trial |
|---|---:|---:|---:|---:|---:|---:|---:|
| [64 B](../benchmarks/results/review/live/64/samples.csv) | 1,228,125.5 | 892,903.0 | 1,058,999.0 | 86.2% | +18.6% | +75.9% | 82.4%–98.4% |
| [1 KiB](../benchmarks/results/review/live/1024/samples.csv) | 415,774.5 | 382,550.5 | 733,233.0 | 176.4% | +91.7% | +76.6% | 120.7%–204.2% |
| [16 KiB](../benchmarks/results/review/live/16384/samples.csv) | 219,351.0 | 184,611.5 | 447,672.5 | 204.1% | +142.5% | +84.6% | 160.4%–222.2% |

The Linux x86-64 machine had an Intel Xeon Platinum 8573C, five visible CPUs, a four-CPU quota and glibc 2.41. The [runner](../scripts/serial.sh) used [Blood 0.0.30](adr/0011-blood-0030.md), Clang 19.1.7, optimization level 3 and default allocator settings. Only one local workload ran at a time. GitHub Actions used separate hosts.

Each size used six rotations of six modes in independent processes, with 5 s warm-up and 20 s measured through final drain. One producer and one worker used CPUs 3 and 4, two Blood threads, capacity 64 and a Core pending limit of 65. Raw uses a bounded standard Channel. Original and Reviewed are reconstructed historical builds. Prior uses the Core sources from `e6e7dca`. All four binaries, including both historical builds, were freshly compiled on 0.0.30. The [0.0.28 comparison](rc-benchmarks.md) has its own fingerprints. Core uses ordinary receipts. Reuse supplies a result vector. Every mode deep-copies the payload once per logical offer and retries Full until admission. The new engine can defer destruction of a settled clone to a publisher. That changes heap and scheduling costs even with identical copy counts. The results for 1 and 16 KiB depend on that workload and host.

### Latency and dispersion

All rates are medians. Each range shows all six trials. Latencies are medians of per-process percentiles, in microseconds from the first offer including backpressure. Full is the share of refused calls, retried by the producer. RSS is the median process peak in KiB. See [method and counters](sustained.md) for histogram precision, CPU, RSS, clock overhead and allocation scope.

| Payload | Mode | Delivered/s | Range | Admit p99 | End p50 | End p95 | End p99 | Full | RSS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 64 B | Raw | 1,228,125.5 | 1,032,957–1,277,152 | 1.5 | 0.6 | 15.4 | 450.6 | 6.07% | 1,732 |
| 64 B | Original | 360,673.0 | 327,225–371,777 | 66.8 | 38.7 | 122.2 | 1,470.5 | 27.51% | 1,728 |
| 64 B | Reviewed | 602,097.0 | 564,232–870,648 | 2.8 | 30.4 | 107.1 | 711.2 | 18.72% | 1,732 |
| 64 B | Prior | 892,903.0 | 460,112–943,635 | 1.7 | 1.1 | 41.0 | 422.9 | 6.22% | 1,732 |
| 64 B | Core | 1,058,999.0 | 889,013–1,121,853 | 1.6 | 0.7 | 23.6 | 578.6 | 6.53% | 1,776 |
| 64 B | Reuse | 942,838.5 | 870,586–1,078,734 | 1.5 | 0.8 | 28.4 | 594.9 | 6.92% | 1,776 |
| 1 KiB | Raw | 415,774.5 | 359,683–436,528 | 56.4 | 28.5 | 110.1 | 1,437.7 | 22.03% | 1,808 |
| 1 KiB | Original | 322,148.5 | 259,764–328,943 | 67.1 | 41.1 | 204.5 | 1,734.7 | 30.16% | 1,804 |
| 1 KiB | Reviewed | 415,294.5 | 389,274–468,716 | 19.8 | 38.8 | 113.4 | 695.3 | 16.27% | 1,810 |
| 1 KiB | Prior | 382,550.5 | 323,222–422,915 | 27.6 | 36.8 | 126.5 | 1,470.5 | 20.53% | 1,808 |
| 1 KiB | Core | 733,233.0 | 527,104–787,005 | 1.2 | 33.4 | 80.4 | 760.8 | 29.30% | 1,852 |
| 1 KiB | Reuse | 726,759.5 | 448,591–825,854 | 1.2 | 37.3 | 76.5 | 776.7 | 37.38% | 1,852 |
| 16 KiB | Raw | 219,351.0 | 190,833–245,148 | 48.8 | 6.4 | 204.9 | 1,675.3 | 12.03% | 2,836 |
| 16 KiB | Original | 55,517.5 | 52,219–257,565 | 123.6 | 375.8 | 1,771.5 | 2,863.1 | 29.25% | 2,830 |
| 16 KiB | Reviewed | 242,469.5 | 191,024–320,634 | 40.5 | 1.8 | 118.3 | 1,283.1 | 7.23% | 2,832 |
| 16 KiB | Prior | 184,611.5 | 170,129–212,341 | 44.7 | 13.9 | 142.6 | 811.0 | 3.54% | 2,830 |
| 16 KiB | Core | 447,672.5 | 383,581–490,988 | 14.4 | 1.2 | 37.6 | 962.6 | 5.52% | 2,868 |
| 16 KiB | Reuse | 455,565.0 | 391,367–499,238 | 15.7 | 1.2 | 47.9 | 819.2 | 4.55% | 2,854 |

End-to-end p99 for Core was 578.6, 760.8, 962.6 µs in increasing payload order. Prior recorded 422.9, 1,470.5, 811.0 µs. Throughput and tail latency can move in different directions. The results include every trial, including the slowest. Compare builds within a series because host scheduling and heap behavior vary over time.

## Finite bursts

The [360 observations](../benchmarks/results/review/bursts/samples.csv) used four Blood threads, 1,000 warm-up events, 15 alternating pairs per case, and [fixed burst sizes](benchmarks.md). Each duration includes setup, delivery, drain and join. Saturation halts consumption during offers. Only the 64 accepted events count toward throughput in those cases. The retry profiles inject exactly one additional attempt for 1% or 10% of deliveries with no backoff. All profiles completed with zero unexpected failures.

| Case | Raw/s | Core/s | Core range | Core/raw | Core p99 µs | Refused |
|---|---:|---:|---:|---:|---:|---:|
| single64 | 1,409,750 | 963,036 | 519,093–2,491,635 | 68.3% | 2,384.1 | 0 |
| single1k | 793,694 | 1,228,413 | 742,607–2,598,419 | 154.8% | 2,588.1 | 0 |
| single16k | 534,763 | 762,223 | 288,446–1,285,336 | 142.5% | 95.2 | 0 |
| workers2 | 675,845 | 571,366 | 323,651–827,626 | 84.5% | 188.5 | 0 |
| workers4 | 270,226 | 202,580 | 110,961–848,255 | 75.0% | 146.0 | 0 |
| workers8 | 162,881 | 149,459 | 107,320–295,690 | 91.8% | 123.4 | 0 |
| fanout2 | 1,139,254 | 1,481,369 | 513,127–1,940,872 | 130.0% | 1,280.3 | 0 |
| fanout4 | 646,437 | 596,380 | 217,754–1,438,277 | 92.3% | 1,962.1 | 0 |
| saturation1k | 306,109 | 207,088 | 169,342–299,700 | 67.7% | 192.2 | 936 |
| saturation | 8,896 | 8,636 | 4,102–9,432 | 97.1% | 7,344.0 | 49,936 |
| retry1 | 1,030,177 | 1,083,372 | 615,245–2,645,826 | 105.2% | 1,058.3 | 0 |
| retry10 | 1,226,825 | 1,083,201 | 216,884–2,513,146 | 88.3% | 2,196.1 | 0 |

10 of 12 profiles reached 70% of the matching raw median. The [repeat series](../benchmarks/results/review/repeat/samples.csv) runs 100 pairs each for the two historically variable workloads. Single64 reached 96.1% and retry10 reached 85.0%. [ADR 0010](adr/0010-burst-variance.md) describes sensitivity to scheduling on short runs.

The short 64 B burst reached 68.3% in the full matrix. The 1,000-offer paused-consumer test reached 67.7%. In the [additional saturation series](../benchmarks/results/review/saturation/samples.csv) the latter reached 65.9%, while the 50,000-offer version reached 95.7%. Both completed exactly 64 deliveries per process. The [phase timings and CPU profiles](adr/0012-paused-consumer.md) show the cost of closing, draining and releasing the engine in short runs.

## RabbitMQ

[Five native processes](../benchmarks/results/review/rabbitmq/roundtrips.csv) each completed 10 warm-up and 100 measured sequential exchanges against one disposable RabbitMQ 4.4.2 broker. Median throughput was **158.90/s**, range 146.84–184.64/s. Median per-run p95 was 3.91 ms through publisher confirm and 9.31 ms through manual consumer ACK. See [broker methodology and limitations](rabbitmq.md#separate-broker-measurement).

## Reproduce

On the same Linux setup, start in the checkout root with an unused output path. Select two available logical CPUs. The live series alone takes at least 45 minutes. Keep the machine free of other project work.

```sh
scripts/check-recordings.sh
KINETIQ_CPUS=3,4 scripts/serial.sh measurements/serial
blood --frozen build benchmarks.main --opt 3 -o measurements/bursts
BLOOD_THREADS=4 python3 scripts/repeat-bursts.py measurements/bursts measurements/serial/repeat
BLOOD_THREADS=4 python3 scripts/repeat-bursts.py --saturation measurements/bursts measurements/serial/saturation
python3 scripts/verify-results.py --repeat measurements/serial/repeat --repeat-saturation measurements/serial/saturation
```

The recording check verifies the current source hashes, all six positions, counts, medians, prior executable identities across sizes, broker totals and the supplemental burst series. It reconstructs earlier sources in a temporary directory before checking the older results. The [earlier sub-70% replication](adr/0008-allocator-sensitivity.md) remains available.
