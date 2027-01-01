# Historical measurements on Blood 0.0.28

See the [current comparison](review-benchmarks.md) for the fixed compiler.

[Measured source `099da19`](https://github.com/UGamerZ/kinetiq/commit/099da1915974f429e666725e8b64f964fb0bb94d) · [All recordings](../benchmarks/results/rc) · [Checksums](../benchmarks/results/rc/recordings.sha256) · [Decision and controls](adr/0009-deferred-destruction.md)

## Sustained delivery

The 16 KiB throughput regression against Reviewed changed from [−24.6% in the previous comparison](acceptance-benchmarks.md) to **+40.0%** in this run. The same historical executable ran again alongside the new one. Core also completed more deliveries per second than Prior in all 18 paired trials. All **294,957,134** measured ordinary Core admissions completed. Each process checked FIFO sequence, payload, refusal handling, latency totals, attempts and shutdown.

| Payload | Raw/s | Prior/s | Core/s | Core/raw | vs Prior | vs Reviewed | Core/raw by trial |
|---|---:|---:|---:|---:|---:|---:|---:|
| [64 B](../benchmarks/results/rc/live/64/samples.csv) | 1,245,678.0 | 961,846.5 | 1,160,718.5 | 93.2% | +20.7% | +47.7% | 91.6%–103.2% |
| [1 KiB](../benchmarks/results/rc/live/1024/samples.csv) | 451,311.5 | 445,733.0 | 893,221.0 | 197.9% | +100.4% | +88.5% | 174.5%–202.8% |
| [16 KiB](../benchmarks/results/rc/live/16384/samples.csv) | 247,551.5 | 196,031.0 | 466,668.5 | 188.5% | +138.1% | +40.0% | 147.2%–211.3% |

The Linux x86-64 machine had an Intel Xeon Platinum 8573C, five visible CPUs, a four-CPU quota and glibc 2.41. The [runner at that revision](https://github.com/UGamerZ/kinetiq/blob/099da19/scripts/serial.sh) used Blood 0.0.28, Clang 19.1.7, optimization level 3 and default allocator settings. Only one local workload ran at a time. GitHub Actions used separate hosts.

Each size used six rotations of six modes in independent processes, with 5 s warm-up and 20 s measured through final drain. One producer and one worker used CPUs 3 and 4, two Blood threads, capacity 64 and a Core pending limit of 65. Raw uses a bounded standard Channel. Original and Reviewed are reconstructed historical builds. Prior uses the exact Core binary from `e6e7dca`. Core uses ordinary receipts. Reuse supplies a result vector. Every mode deep-copies the payload once per logical offer and retries Full until admission. The new engine can defer destruction of a settled clone to a publisher. That changes heap and scheduling costs even with identical copy counts. The results for 1 and 16 KiB depend on that workload and host.

### Latency and dispersion

All rates are medians. Each range shows all six trials. Latencies are medians of per-process percentiles, in microseconds from the first offer including backpressure. Full is the share of refused calls, retried by the producer. RSS is the median process peak in KiB. See [method and counters](sustained.md) for histogram precision, CPU, RSS, clock overhead and allocation scope.

| Payload | Mode | Delivered/s | Range | Admit p99 | End p50 | End p95 | End p99 | Full | RSS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 64 B | Raw | 1,245,678.0 | 1,116,767–1,269,358 | 1.5 | 0.5 | 13.7 | 97.2 | 3.18% | 1,750 |
| 64 B | Original | 378,334.0 | 361,493–380,404 | 66.6 | 38.8 | 106.6 | 1,175.6 | 26.41% | 1,748 |
| 64 B | Reviewed | 785,800.5 | 646,605–937,117 | 2.2 | 21.2 | 85.6 | 560.9 | 9.39% | 1,766 |
| 64 B | Prior | 961,846.5 | 884,217–979,917 | 1.7 | 1.1 | 30.1 | 768.0 | 6.95% | 1,756 |
| 64 B | Core | 1,160,718.5 | 1,127,396–1,194,762 | 1.5 | 0.7 | 15.4 | 187.4 | 4.53% | 1,796 |
| 64 B | Reuse | 1,157,133.0 | 1,091,945–1,227,526 | 1.6 | 0.7 | 16.8 | 129.5 | 3.29% | 1,798 |
| 1 KiB | Raw | 451,311.5 | 426,289–463,458 | 27.4 | 28.5 | 71.3 | 274.9 | 15.47% | 1,830 |
| 1 KiB | Original | 351,254.0 | 336,860–361,058 | 66.3 | 41.9 | 118.9 | 1,898.5 | 30.95% | 1,824 |
| 1 KiB | Reviewed | 473,925.5 | 456,755–484,023 | 14.1 | 37.1 | 96.9 | 1,691.6 | 18.31% | 1,820 |
| 1 KiB | Prior | 445,733.0 | 418,020–449,976 | 19.0 | 36.3 | 88.4 | 244.0 | 13.58% | 1,830 |
| 1 KiB | Core | 893,221.0 | 781,734–918,003 | 1.1 | 39.8 | 60.0 | 275.2 | 32.98% | 1,872 |
| 1 KiB | Reuse | 890,210.5 | 865,807–923,406 | 1.1 | 39.7 | 58.4 | 439.3 | 38.74% | 1,872 |
| 16 KiB | Raw | 247,551.5 | 129,522–360,280 | 44.9 | 4.2 | 78.5 | 1,736.7 | 9.54% | 2,822 |
| 16 KiB | Original | 55,727.5 | 44,856–57,103 | 106.1 | 389.1 | 1,976.3 | 2,883.6 | 32.87% | 2,810 |
| 16 KiB | Reviewed | 333,368.5 | 142,709–432,029 | 29.6 | 1.6 | 74.2 | 1,787.9 | 9.74% | 2,856 |
| 16 KiB | Prior | 196,031.0 | 118,096–295,145 | 44.7 | 12.5 | 217.1 | 1,787.9 | 10.71% | 2,848 |
| 16 KiB | Core | 466,668.5 | 256,875–532,201 | 11.0 | 1.2 | 31.0 | 1,161.2 | 6.09% | 2,876 |
| 16 KiB | Reuse | 515,849.5 | 293,456–532,906 | 8.1 | 1.2 | 20.9 | 1,665.0 | 8.92% | 2,866 |

At 1 KiB the faster publisher found a full queue on 32.98% of calls. End-to-end p99 increased from 244.0 to 275.2 µs versus Prior. At 64 B Core p99 improved over Prior but remained higher than Raw. At 16 KiB the raw rate varied by a factor of 2.8 and Core by 2.1. Comparing absolute p99 across different runs can be misleading. The 16 KiB Core p99 was 1,161.2 µs this time, above the previous series' 432.1 µs even though it improved against the baselines measured in this same series. No samples were excluded.

## Finite bursts

The [360 observations](../benchmarks/results/rc/bursts/samples.csv) used four Blood threads, 1,000 warm-up events, 15 alternating pairs per case, and [fixed burst sizes](benchmarks.md). Each duration includes setup, delivery, drain and join. Saturation halts consumption during offers. Only the 64 accepted events count toward throughput in those cases. The retry profiles inject exactly one additional attempt for 1% or 10% of deliveries with no backoff. All profiles completed with zero unexpected failures.

| Case | Raw/s | Core/s | Core range | Core/raw | Core p99 µs | Refused |
|---|---:|---:|---:|---:|---:|---:|
| single64 | 1,511,602 | 980,183 | 609,838–2,273,067 | 64.8% | 6,590.2 | 0 |
| single1k | 899,820 | 946,790 | 433,365–2,713,380 | 105.2% | 7,378.6 | 0 |
| single16k | 494,080 | 526,639 | 89,569–1,361,022 | 106.6% | 783.4 | 0 |
| workers2 | 674,297 | 660,194 | 365,577–1,024,397 | 97.9% | 539.7 | 0 |
| workers4 | 229,154 | 251,260 | 122,057–921,847 | 109.6% | 150.8 | 0 |
| workers8 | 178,322 | 183,449 | 99,182–969,833 | 102.9% | 147.9 | 0 |
| fanout2 | 1,349,617 | 1,334,951 | 664,645–1,842,120 | 98.9% | 2,041.4 | 0 |
| fanout4 | 482,421 | 388,794 | 176,926–1,143,659 | 80.6% | 1,811.4 | 0 |
| saturation1k | 374,324 | 264,625 | 170,600–312,523 | 70.7% | 186.4 | 936 |
| saturation | 9,077 | 9,215 | 5,123–9,822 | 101.5% | 6,879.2 | 49,936 |
| retry1 | 1,435,814 | 1,009,941 | 689,535–1,541,796 | 70.3% | 2,633.7 | 0 |
| retry10 | 1,490,738 | 1,027,625 | 801,864–2,022,901 | 68.9% | 3,911.0 | 0 |

The two results below 70% remain part of the record. [ADR 0010](adr/0010-burst-variance.md) covers the CPU samples and two independent repetitions of 100 pairs per case. The sustained reference passed in all 18 pairs. It gives no minimum rate for finite bursts.

## RabbitMQ

[Five native clients](../benchmarks/results/rc/rabbitmq/roundtrips.csv) each completed 10 warm-up and 100 measured sequential round trips against one disposable RabbitMQ 4.4.2 node. Median throughput was **198.83/s**, range 181.71–203.03/s. Median per-run p95 was 2.78 ms through publisher confirm and 6.48 ms through manual consumer ACK. [Broker methodology and limitations](rabbitmq.md#separate-broker-measurement) describe the extra operations and trust boundary.

## Reproduce

On the same Linux setup, start in the checkout root with an unused output path. Select two available logical CPUs. The live series alone takes at least 45 minutes. Keep the machine free of other project work.

```sh
scripts/check-recordings.sh
KINETIQ_CPUS=3,4 scripts/serial.sh measurements/serial
```

The recording check verifies the current source hashes, all six positions, counts, medians, prior executable identities across sizes, broker totals and the supplemental burst series. It reconstructs earlier sources in a temporary directory before checking the older results. The [earlier sub-70% replication](adr/0008-allocator-sensitivity.md) remains available.
