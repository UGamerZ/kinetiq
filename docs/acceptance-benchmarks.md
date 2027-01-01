# Previous acceptance measurements

See [the current comparison](review-benchmarks.md) for the revised implementation, a direct comparison with this executable and all short profiles.

[Measured revision 1b1ed80](https://github.com/UGamerZ/kinetiq/commit/1b1ed80e6277a82710f2c9edd17b48a3973729ab) · [All inputs and results](../benchmarks/results/acceptance) · [File digests](../benchmarks/results/acceptance/recordings.sha256)

The complete series ran on a Linux x86-64 cloud machine with an Intel Xeon Platinum 8573C, five visible CPUs and a four-CPU quota. Blood 0.0.28 compiled the local workloads at optimization level 3 with Clang 19.1.7. The [runner](../scripts/serial.sh) executed one foreground workload at a time. There were no concurrent project builds, tests or other benchmarks on that machine. Hosted CI ran on separate GitHub machines.

## Live single-consumer results

All 75 processes warmed up for 5 s, measured for 20 s and drained. The 5 modes changed starting position on each of 5 trials per size. One producer and one consumer used CPUs 3 and 4, a queue of 64 and two pool threads. Each measurement counts completed deliveries and checks the entire FIFO sequence. Ordinary Core reconciled **209,438,417 accepted and completed deliveries**. All five modes together completed 943,604,990. Full responses are separate attempts at admission.

Rates are medians of five runs. Ratios divide medians. The final column compares the individual Core and Channel trials paired by round. Reviewed is the earlier implementation reconstructed by [build-previous.sh](../scripts/build-previous.sh). It predates the split worker activity counters. See [reproduction and historical identities](sustained.md#source-and-binary-identity).

| Payload | Channel/s | Reviewed/s | Core/s | Core range/s | Core / Channel | Core vs Reviewed | Pairs ≥70% |
|---|---:|---:|---:|---:|---:|---:|---:|
| [64 B](../benchmarks/results/acceptance/live/64/samples.csv) | 1,589,138 | 983,141 | 1,304,554 | 1,243,129–1,417,671 | 82.1% | +32.7% | 4/5 |
| [1 KiB](../benchmarks/results/acceptance/live/1024/samples.csv) | 487,754 | 527,427 | 497,623 | 433,108–577,937 | 102.0% | -5.7% | 5/5 |
| [16 KiB](../benchmarks/results/acceptance/live/16384/samples.csv) | 262,271 | 345,538 | 260,489 | 190,311–373,303 | 99.3% | -24.6% | 5/5 |

Ordinary Core met the reference in 14 of 15 pairs. The paired ranges were 67.9–94.9%, 89.7–107.7% and 72.6–111.8%. Compared with the [earlier serial series](sustained.md), absolute Core rates fell by 2.3%, 17.9% and 18.5%. Raw rates fell more, by 7.5%, 21.6% and 30.5%. A higher ratio alone cannot demonstrate a speedup. The previous [16 KiB replication at 65.7%](adr/0008-allocator-sensitivity.md) remains relevant.

### End-to-end latency and reuse

Each latency is a median of the five per-process percentiles in microseconds. Reuse uses `try_publish_into` with caller-owned storage. The per-trial CSV files also report admission latency, processor time, rejection counts, publisher allocations, clock cost and peak RSS.

| Payload | Mode | Deliveries/s | p50 µs | p95 µs | p99 µs | Full | Peak RSS KiB |
|---|---|---:|---:|---:|---:|---:|---:|
| 64 B | Channel | 1,589,138 | 0.5 | 33.7 | 94.7 | 2.01% | 1,724 |
| 64 B | Original | 485,135 | 39.6 | 116.7 | 245.2 | 22.57% | 1,748 |
| 64 B | Reviewed | 983,141 | 20.5 | 97.3 | 149.0 | 9.91% | 1,756 |
| 64 B | Core | 1,304,554 | 0.7 | 41.0 | 108.8 | 2.37% | 1,756 |
| 64 B | Reuse | 1,295,624 | 0.8 | 42.5 | 110.1 | 2.35% | 1,756 |
| 1 KiB | Channel | 487,754 | 31.0 | 111.9 | 344.1 | 17.50% | 1,800 |
| 1 KiB | Original | 402,822 | 43.9 | 204.3 | 514.0 | 25.04% | 1,828 |
| 1 KiB | Reviewed | 527,427 | 34.6 | 106.2 | 279.6 | 11.73% | 1,832 |
| 1 KiB | Core | 497,623 | 35.3 | 112.4 | 297.0 | 14.40% | 1,832 |
| 1 KiB | Reuse | 494,023 | 30.6 | 99.6 | 273.4 | 11.26% | 1,832 |
| 16 KiB | Channel | 262,271 | 6.5 | 60.2 | 187.9 | 0.64% | 2,812 |
| 16 KiB | Original | 64,519 | 347.1 | 933.9 | 1,835.0 | 19.33% | 2,828 |
| 16 KiB | Reviewed | 345,538 | 1.5 | 97.5 | 304.1 | 1.57% | 2,852 |
| 16 KiB | Core | 260,489 | 11.3 | 100.4 | 432.1 | 1.94% | 2,852 |
| 16 KiB | Reuse | 268,564 | 8.5 | 73.0 | 234.5 | 0.93% | 2,848 |

### What varied

- At 64 B, Core's fastest-to-slowest ratio was 1.14, versus 1.62 for Reviewed in this series and 3.24 for Reviewed in an [earlier shared run](sustained.md#why-64-b-varied). The lowest paired Core ratio coincided with 1,832,053 Channel deliveries/s and 1,243,129 Core deliveries/s. Median publisher pause time after repeated Full was 14.5% for Core and 14.9% for Channel. Reuse reduced publisher allocations from 2.024 to 1.000 per completion without a median rate gain.
- At 1 KiB, ordinary Core spent 36.8% of the median measurement window paused, versus 32.5% for Reviewed. Core lost four of the five rate comparisons against Reviewed despite its near-parity with Channel.
- At 16 KiB, Core lost four of five against Reviewed. Median p99 was 2.30 times Channel's. Core throughput spanned a factor of 1.96. Core saw 167 voluntary context switches per 1,000 measured completions versus 102 for Reviewed, including switches during warm-up. Full-related pauses took just 1.9% of the median Core window. The [profiles and allocator experiment](adr/0008-allocator-sensitivity.md) show sensitivity to the host's allocation policy. They cannot isolate the cause of this regression.
- Hypervisor CPU steal varied from 7.3% to 20.2% over all 75 processes, with no cgroup throttled periods. Estimated median background CPU time was 0.075 s per child. This VM does not provide dedicated cores.

## Finite bursts

[360 samples](../benchmarks/results/acceptance/bursts/samples.csv) · [24 summaries](../benchmarks/results/acceptance/bursts/summary.csv) · [Environment](../benchmarks/results/acceptance/bursts/environment.json) · [Workload definitions](benchmarks.md#workloads)

Each engine ran 15 independent processes per profile with four pool threads and 1,000 warm-up events. The [finite method](adr/0005-benchmark-method.md) keeps the offered backlog fixed. Saturation counts only the 64 completed deliveries while timing every rejected offer. Retry cases use zero backoff.

| Profile | Channel/s | Core/s | Core range/s | Core / Channel | Core p99 µs | Rejections per run |
|---|---:|---:|---:|---:|---:|---:|
| single64 | 1,329,168 | 1,106,452 | 752,624–2,934,727 | 83.2% | 7,818.4 | 0 |
| single1k | 840,690 | 664,329 | 274,511–2,687,265 | 79.0% | 16,261.1 | 0 |
| single16k | 564,200 | 511,856 | 290,191–1,427,661 | 90.7% | 296.5 | 0 |
| workers2 | 571,357 | 537,610 | 342,104–991,483 | 94.1% | 183.3 | 0 |
| workers4 | 192,717 | 166,761 | 144,721–430,439 | 86.5% | 340.7 | 0 |
| workers8 | 155,938 | 155,737 | 132,112–173,562 | 99.9% | 93.3 | 0 |
| fanout2 | 1,073,187 | 1,343,418 | 759,753–1,685,696 | 125.2% | 221.0 | 0 |
| fanout4 | 482,636 | 419,114 | 181,843–1,699,121 | 86.8% | 723.6 | 0 |
| saturation1k | 351,735 | 235,130 | 150,130–362,134 | 66.8% | 174.6 | 936 |
| saturation | 9,507 | 9,496 | 3,005–9,865 | 99.9% | 6,708.1 | 49,936 |
| retry1 | 1,409,968 | 974,719 | 813,070–2,966,675 | 69.1% | 1,476.8 | 0 |
| retry10 | 1,142,026 | 1,077,489 | 887,949–2,617,966 | 94.3% | 3,130.7 | 0 |

All three single-worker cases reached 70% of Channel in 10 of 15 pairs each. The 1,000-offer saturation and 1% retry profiles fell below that reference on their medians. Median Core peak RSS was 1,548 KiB at both saturation sizes. No handler failures were recorded. Fixed counts do not guarantee fixed byte usage for arbitrary payloads.

## RabbitMQ on loopback

[Five independent batches](../benchmarks/results/acceptance/rabbitmq/roundtrips.csv) of 100 persistent messages each completed with publisher confirmation and consumer ACK. The median was **191.38 deliveries/s**, range **156.73–204.99**. Median per-process p99 was 4.761 ms to confirmation and 10.445 ms through ACK. See [conditions and limitations](rabbitmq.md#separate-broker-measurement) and the [source hashes](../benchmarks/results/acceptance/rabbitmq/sources.sha256).

## Reproduction

Run the first command from a checkout or extracted archive to verify the data. To repeat all workloads on a quiet Linux host with Docker, choose two available CPUs and use a new output path for the second command. See [tooling and timing](sustained.md#reproduce).

```sh
scripts/check-recordings.sh
KINETIQ_CPUS=3,4 scripts/serial.sh measurements/acceptance
```
