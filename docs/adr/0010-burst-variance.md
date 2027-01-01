# ADR 0010 — 64 B finite bursts below the reference

## Decision

Keep the original [360 observations](../rc-benchmarks.md#finite-bursts) and the full sustained comparison. Treat the §9.2 single-handler 70% figure as an optimization reference. Two short profiles fell below it in the complete matrix. Neither the 64 B throughput nor retry cost should be represented as guaranteed. A performance claim requires owner review.

## Repetition

All three series used the same native workload, exact 64 B byte vector, one worker, four runtime threads, 1,000 warm-up events and unchanged queue capacities. Only the two affected profiles were repeated. Each new process ran to completion, including final drain and join. Raw and Core alternated first position. The repeats ran separately from sampling, builds and other project work on the [measurement host](../rc-benchmarks.md). Rates are medians of completed deliveries/s. The percentage divides the two medians. The pair count compares individual trials.

| Source | Case | Raw | Core | Ratio | Pairs ≥70% | Median time raw / Core |
|---|---|---:|---:|---:|---:|---:|
| [Full matrix](../../benchmarks/results/rc/bursts/samples.csv) | single64 | 1,511,602 | 980,183 | 64.8% | 5/15 | 33.1 / 51.0 ms |
| [Repeat](../../benchmarks/results/rc/repeat/samples.csv) | single64 | 1,356,217 | 1,057,314 | 78.0% | 51/100 | 36.9 / 47.3 ms |
| [Script check](../../benchmarks/results/rc/recheck/samples.csv) | single64 | 1,065,682.5 | 993,772.5 | 93.3% | 69/100 | 46.9 / 50.3 ms |
| Full matrix | retry10 | 1,490,738 | 1,027,625 | 68.9% | 9/15 | 13.4 / 19.5 ms |
| Repeat | retry10 | 1,281,451 | 1,055,364.5 | 82.4% | 65/100 | 15.6 / 19.0 ms |
| Script check | retry10 | 1,244,494 | 1,003,191 | 80.6% | 62/100 | 16.1 / 19.9 ms |

The raw median for single64 fell 29.5% between the full matrix and the last repeat. The corresponding Core median changed by only 1.4%. Both workloads have bursts lasting tens of milliseconds. Runtime wakeups, overlap between producer and worker, and setup and drain costs can materially change these ratios. The prior [affinity control](../sustained.md) also showed sensitivity to available scheduling time. The evidence does not isolate a single cause of any slow trial.

## CPU profiles

The [SIGPROF setup](0008-allocator-sensitivity.md) used a separate symbol-enabled build with the same optimization level. There were 24 additional processes for each cell, interval 1,000 µs, top 200 symbols, pool width four. The two argument lists after the engine were `64 50000 1 1 0 normal` and `64 20000 1 1 10 normal`. Samples cover the whole process including warm-up, sorting and output. They exclude sleeping threads and cannot identify the caller of a libc syscall.

| Cell | Samples | libc syscall | Clock read | Selected other symbols |
|---|---:|---:|---:|---|
| [single64 Raw](../../benchmarks/results/rc/repeat/single64-raw.log) | 371 | 67 | 22 | 40 channel send under lock, 38 channel receive |
| [single64 Core](../../benchmarks/results/rc/repeat/single64-core.log) | 401 | 63 | 36 | 48 channel receive, 29 channel send under lock, 20 serve |
| [retry10 Raw](../../benchmarks/results/rc/repeat/retry10-raw.log) | 143 | 24 | 10 | 15 channel send under lock, 12 channel receive |
| [retry10 Core](../../benchmarks/results/rc/repeat/retry10-core.log) | 172 | 25 | 20 | 19 channel receive, 15 offer, 12 serve |

Both paths spend CPU time in the channel. Core additionally records attempts, checks expiration, reports per-route status and times handlers. The sample counts are small. Removing cancellation checks, retry logging, timing or receipt work to improve the ratio would compromise the contract. The [bounded reclamation change](0009-deferred-destruction.md) bypasses small allocations and helps the larger cases.

## Reproduce the repetition

Use a new output directory for each repetition. The script uses the same case definitions, native measurements and counter checks as the full burst matrix.

```sh
blood --frozen build benchmarks.main --opt 3 -o /tmp/kinetiq-bursts
BLOOD_THREADS=4 python3 scripts/repeat-bursts.py /tmp/kinetiq-bursts measurements/repeat
python3 scripts/verify-results.py --repeat measurements/repeat
```
