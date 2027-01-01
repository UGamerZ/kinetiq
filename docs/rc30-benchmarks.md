# Release candidate measurements on Blood 0.0.30

[Measured source `96c4472`](https://github.com/UGamerZ/kinetiq/commit/96c4472d07c83946df33c1b25605ee8e51a8fbf7) · [All recordings](../benchmarks/results/rc30) · [Checksums](../benchmarks/results/rc30/recordings.sha256) · [Decision and controls](adr/0009-deferred-destruction.md)

See the [post-review measurements](review-benchmarks.md) for the revised handler deadlines and full burst analysis.

## Sustained delivery

Core completed **251,216,317** measured deliveries, exactly one for each admission in the ordinary Core runs. Core outperformed the previous candidate in 16 of 18 paired trials and met the 70% raw reference in all 18. The [earlier 16 KiB deficit](acceptance-benchmarks.md) against Reviewed was 24.6%. On the fixed compiler the new engine exceeded Reviewed by 67.8% and Prior by 118.4%. All six builds or modes check FIFO sequence, payload, counts and shutdown.

| Payload | Raw/s | Prior/s | Core/s | Core/raw | vs Prior | vs Reviewed | Core/raw by trial |
|---|---:|---:|---:|---:|---:|---:|---:|
| [64 B](../benchmarks/results/rc30/live/64/samples.csv) | 1,153,474.0 | 890,979.0 | 1,013,283.5 | 87.8% | +13.7% | +18.0% | 77.7%–99.9% |
| [1 KiB](../benchmarks/results/rc30/live/1024/samples.csv) | 414,798.0 | 394,589.5 | 739,708.5 | 178.3% | +87.5% | +69.8% | 157.5%–182.6% |
| [16 KiB](../benchmarks/results/rc30/live/16384/samples.csv) | 174,079.5 | 177,849.5 | 388,358.5 | 223.1% | +118.4% | +67.8% | 155.4%–274.4% |

The Linux x86-64 machine had an Intel Xeon Platinum 8573C, five visible CPUs, a four-CPU quota and glibc 2.41. The [runner](../scripts/serial.sh) used [Blood 0.0.30](adr/0011-blood-0030.md), Clang 19.1.7, optimization level 3 and default allocator settings. Only one local workload ran at a time. GitHub Actions used separate hosts.

Each size used six rotations of six modes in independent processes, with 5 s warm-up and 20 s measured through final drain. One producer and one worker used CPUs 3 and 4, two Blood threads, capacity 64 and a Core pending limit of 65. Raw uses a bounded standard Channel. Original and Reviewed are reconstructed historical builds. Prior uses the Core sources from `e6e7dca`. All four binaries, including both historical builds, were freshly compiled on 0.0.30. The [0.0.28 comparison](rc-benchmarks.md) has its own fingerprints. Core uses ordinary receipts. Reuse supplies a result vector. Every mode deep-copies the payload once per logical offer and retries Full until admission. The new engine can defer destruction of a settled clone to a publisher. That changes heap and scheduling costs even with identical copy counts. The results for 1 and 16 KiB depend on that workload and host.

### Latency and dispersion

All rates are medians. Each range shows all six trials. Latencies are medians of per-process percentiles, in microseconds from the first offer including backpressure. Full is the share of refused calls, retried by the producer. RSS is the median process peak in KiB. See [method and counters](sustained.md) for histogram precision, CPU, RSS, clock overhead and allocation scope.

| Payload | Mode | Delivered/s | Range | Admit p99 | End p50 | End p95 | End p99 | Full | RSS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 64 B | Raw | 1,153,474.0 | 829,898–1,207,310 | 1.6 | 0.6 | 24.8 | 229.1 | 5.21% | 1,728 |
| 64 B | Original | 354,945.0 | 308,920–363,153 | 67.1 | 39.1 | 143.1 | 1,783.8 | 28.26% | 1,728 |
| 64 B | Reviewed | 858,618.5 | 606,433–1,011,363 | 1.8 | 5.5 | 62.9 | 208.6 | 4.97% | 1,740 |
| 64 B | Prior | 890,979.0 | 771,697–912,637 | 1.6 | 0.9 | 61.1 | 199.4 | 4.00% | 1,732 |
| 64 B | Core | 1,013,283.5 | 815,433–1,088,656 | 1.6 | 0.7 | 40.1 | 370.7 | 5.46% | 1,768 |
| 64 B | Reuse | 1,106,901.5 | 901,891–1,123,392 | 1.6 | 0.8 | 25.6 | 295.4 | 5.14% | 1,768 |
| 1 KiB | Raw | 414,798.0 | 399,859–448,577 | 65.3 | 29.5 | 98.4 | 663.6 | 19.07% | 1,804 |
| 1 KiB | Original | 330,385.5 | 310,348–344,839 | 66.6 | 41.4 | 151.0 | 1,286.1 | 26.12% | 1,804 |
| 1 KiB | Reviewed | 435,600.5 | 396,403–497,366 | 18.8 | 33.6 | 119.7 | 1,366.0 | 17.41% | 1,808 |
| 1 KiB | Prior | 394,589.5 | 385,205–420,215 | 31.1 | 36.9 | 119.9 | 503.3 | 17.08% | 1,806 |
| 1 KiB | Core | 739,708.5 | 629,832–780,377 | 1.2 | 34.6 | 75.0 | 1,120.3 | 34.92% | 1,844 |
| 1 KiB | Reuse | 805,592.0 | 596,295–817,929 | 1.2 | 39.2 | 76.8 | 844.8 | 36.05% | 1,844 |
| 16 KiB | Raw | 174,079.5 | 160,043–248,824 | 58.6 | 13.2 | 194.3 | 1,624.1 | 9.45% | 2,828 |
| 16 KiB | Original | 53,592.0 | 49,918–56,051 | 169.0 | 408.6 | 1,988.6 | 2,814.0 | 43.97% | 2,816 |
| 16 KiB | Reviewed | 231,430.5 | 176,896–305,176 | 41.3 | 2.3 | 144.0 | 1,242.1 | 6.45% | 2,830 |
| 16 KiB | Prior | 177,849.5 | 161,216–202,214 | 57.4 | 11.6 | 316.9 | 1,665.0 | 11.43% | 2,830 |
| 16 KiB | Core | 388,358.5 | 329,329–439,090 | 21.0 | 1.2 | 70.5 | 630.8 | 3.34% | 2,868 |
| 16 KiB | Reuse | 418,477.0 | 389,530–435,562 | 19.5 | 1.3 | 59.7 | 866.8 | 5.22% | 2,868 |

Throughput rose at every size relative to Prior. End-to-end p99 rose at 64 B from 199.4 to 370.7 µs and at 1 KiB from 503.3 to 1,120.3 µs. At 1 KiB the share of Full responses increased from 17.08% to 34.92%. At 16 KiB p99 fell from 1,665.0 to 630.8 µs. Jobs ran sequentially on a shared host. Scheduling and heap behavior varied across trials. Compare implementations within each series. Differences between series cannot be attributed to the compiler alone. No trials were discarded.

## Finite bursts

The [360 observations](../benchmarks/results/rc30/bursts/samples.csv) used four Blood threads, 1,000 warm-up events, 15 alternating pairs per case, and [fixed burst sizes](benchmarks.md). Each duration includes setup, delivery, drain and join. Saturation halts consumption during offers. Only the 64 accepted events count toward throughput in those cases. The retry profiles inject exactly one additional attempt for 1% or 10% of deliveries with no backoff. All profiles completed with zero unexpected failures.

| Case | Raw/s | Core/s | Core range | Core/raw | Core p99 µs | Refused |
|---|---:|---:|---:|---:|---:|---:|
| single64 | 958,614 | 954,056 | 445,730–2,521,148 | 99.5% | 727.6 | 0 |
| single1k | 870,148 | 898,008 | 507,482–2,866,565 | 103.2% | 1,005.1 | 0 |
| single16k | 471,872 | 609,162 | 426,733–1,165,100 | 129.1% | 342.7 | 0 |
| workers2 | 743,077 | 654,318 | 359,681–1,151,630 | 88.1% | 378.1 | 0 |
| workers4 | 303,525 | 237,235 | 125,631–592,209 | 78.2% | 184.9 | 0 |
| workers8 | 178,365 | 158,486 | 125,624–657,203 | 88.9% | 120.9 | 0 |
| fanout2 | 969,567 | 1,459,747 | 679,120–2,031,911 | 150.6% | 417.0 | 0 |
| fanout4 | 609,271 | 478,871 | 279,577–1,332,064 | 78.6% | 2,219.5 | 0 |
| saturation1k | 369,671 | 260,194 | 16,949–308,330 | 70.4% | 183.0 | 936 |
| saturation | 8,573 | 8,180 | 4,381–9,683 | 95.4% | 7,737.7 | 49,936 |
| retry1 | 1,102,586 | 949,479 | 561,080–2,389,285 | 86.1% | 1,820.4 | 0 |
| retry10 | 972,475 | 1,080,560 | 587,058–2,402,939 | 111.1% | 673.6 | 0 |

All twelve medians exceeded 70% of the matching raw case. The closest was the halted-consumer 1,000-offer test at 70.4%. The [two short cases below 70% in the previous series](adr/0010-burst-variance.md) received a further [100 pairs each](../benchmarks/results/rc30/repeat/samples.csv) on the new compiler. Their ratios of medians were 80.9% for single64 and 83.6% for retry10. None of these measurements gives a lower bound for individual runs or other machines.

## RabbitMQ

[Five native clients](../benchmarks/results/rc30/rabbitmq/roundtrips.csv) each completed 10 warm-up and 100 measured sequential round trips against one disposable RabbitMQ 4.4.2 node. Median throughput was **171.05/s**, range 148.70–209.55/s. Median per-run p95 was 4.03 ms through publisher confirm and 9.01 ms through manual consumer ACK. [Broker methodology and limitations](rabbitmq.md#separate-broker-measurement) describe the extra operations and trust boundary.

## Reproduce

On the same Linux setup, start in the checkout root with an unused output path. Select two available logical CPUs. The live series alone takes at least 45 minutes. Keep the machine free of other project work.

```sh
scripts/check-recordings.sh
KINETIQ_CPUS=3,4 scripts/serial.sh measurements/serial
```

The recording check verifies the current source hashes, all six positions, counts, medians, prior executable identities across sizes, broker totals and the supplemental burst series. It reconstructs earlier sources in a temporary directory before checking the older results. The [earlier sub-70% replication](adr/0008-allocator-sensitivity.md) remains available.
