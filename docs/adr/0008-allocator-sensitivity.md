# ADR 0008 · Keep heap tuning outside the framework

## Decision

Leave the allocator and the default benchmark environment unchanged. On this Linux host, changing one glibc setting improved 16 KiB throughput for both implementations but raised tail latency. The small payloads showed no consistent benefit. No process-wide tuning, additional library dependency or capability is required to run Kinetiq.

## What the profiles show

The [serial run](../sustained.md) raised two questions. Why is the 64 B rate sensitive to scheduling? Why did the current Core trail its predecessor at the two larger sizes? We sampled fresh processes with a symbol-enabled build at the same optimization level. Each row below describes a single diagnostic sample of CPU activity with 0.5 s warm-up and 5 s measurement. Neither tracing nor sampling was active during the rate comparisons.

| Payload | Core CPU samples | Raw Channel CPU samples |
|---|---|---|
| 64 B | [20.67% receive spin, 19.74% try-send](../../benchmarks/results/allocator/profiles/64-core.log) | [23.36% receive spin, 25.99% try-send](../../benchmarks/results/allocator/profiles/64-raw.log) |
| 1 KiB | [23.07% glibc lock wake, 6.76% malloc](../../benchmarks/results/allocator/profiles/1024-core.log) | [27.08% glibc lock wake, 8.96% malloc](../../benchmarks/results/allocator/profiles/1024-raw.log) |
| 16 KiB | [10.99% brk, 16.49% glibc lock wake](../../benchmarks/results/allocator/profiles/16384-core.log) | [7.66% brk, 14.90% glibc lock wake](../../benchmarks/results/allocator/profiles/16384-raw.log) |

The sampler records instruction pointers. These proportions exclude time spent asleep. They give neither wall-time attribution nor a call chain for a glibc lock. On 64 B, producers and consumers spend substantial CPU time in the same Channel operations in both engines. The earlier one-CPU affinity control and pause measurements give stronger evidence of scheduling sensitivity than the profile alone.

For large owned vectors the producer allocates each delivery and the worker frees it. A queue holding 64 copies of a 16 KiB vector can vary by 1 MiB of live payload alone. An allocator repeatedly returning unused heap pages may have to request them again during the next burst. We tested this explanation by setting `MALLOC_TRIM_THRESHOLD_=8388608` only for specific child processes. A fixed threshold also disables glibc's dynamic mmap threshold adjustment, so this experiment cannot separate the two policies.

A [filtered system call trace](../../benchmarks/results/allocator/profiles/default-filtered.txt) of the 16 KiB Core recorded 28,755 calls to `brk`. The [8 MiB variant](../../benchmarks/results/allocator/profiles/trim-filtered.txt) recorded 14. The two processes completed different amounts of work. Ordinary tracing without kernel filtering perturbed scheduling so heavily that [both](../../benchmarks/results/allocator/profiles/default-heap.txt) [variants](../../benchmarks/results/allocator/profiles/trim-heap.txt) recorded 14 calls. These counts are corroborating observations, not an estimate of syscall frequency in an untraced run.

## Short comparison

[48 fresh processes](../../benchmarks/results/allocator/short/samples.csv) ran sequentially. Each had 0.5 s of warm-up and 3 s of measurement. Each engine and setting occupied each position once per size. The win count compares a given engine's rates across settings within each of four rotations.

| Payload | Core default/s | Core 8 MiB/s | Core wins | Raw default/s | Raw 8 MiB/s | Raw wins |
|---|---:|---:|---:|---:|---:|---:|
| 64 B | 1,290,236.5 | 1,329,622.5 | 2/4 | 1,798,127.0 | 1,813,965.5 | 2/4 |
| 1 KiB | 539,385.0 | 550,053.5 | 2/4 | 587,168.0 | 549,501.5 | 1/4 |
| 16 KiB | 277,309.5 | 527,346.5 | 4/4 | 414,866.5 | 693,785.0 | 4/4 |

## Longer confirmation at 16 KiB

[32 fresh processes](../../benchmarks/results/allocator/long/samples.csv) used 5 s warm-up and 20 s measurement each. Each configuration occupied every position twice. The median of eight values is the mean of the two middle values. The p99 column is the median of per-process end-to-end p99 values. Peak RSS and CPU steal use medians over whole processes.

| Engine | Trim threshold | Median/s | Range/s | p99 µs | Peak RSS KiB | CPU steal |
|---|---|---:|---|---:|---:|---:|
| Core | default | 340,992.5 | 255,118–481,958 | 211.967 | 2,856 | 10.28% |
| Core | 8 MiB | 522,128.5 | 475,452–546,237 | 228.351 | 2,800 | 9.19% |
| Channel | default | 519,034.5 | 415,870–572,944 | 124.031 | 2,824 | 9.10% |
| Channel | 8 MiB | 705,288.0 | 609,607–797,809 | 156.927 | 2,776 | 9.05% |

With the 8 MiB setting, both engines ran faster in all eight rotations. Median throughput rose 53.1% for Core and 35.9% for Channel. Core's producer spent a larger share of the window paused after repeated Full responses (1.5% to 16.5%). Core p99 increased 7.7%. Peak RSS in these short processes cannot establish how much memory a long-running application would retain after a spike.

**The default Core/Channel median ratio was 65.7%**, below the 70% reference, with two of eight pairs at or above it. At 8 MiB the ratio was 74.0% with five of eight pairs at or above it. All 137,367,831 measured Core deliveries completed. The earlier [five-run default comparison](../sustained.md) gave 84.7% for the same binary. Both results stand. The VM reported 7.2–12.4% CPU steal across the longer comparison and zero cgroup throttled periods. The evidence shows allocator sensitivity on this host. It cannot establish that heap trimming caused the historical regression relative to a different Core implementation.

## Reproduce

Run on an idle Linux host with glibc and two available CPUs. Start with all `MALLOC_*`, `LD_PRELOAD` and `GLIBC_TUNABLES` variables unset. Check the environment before running the probe. Its guard checks the trim override and the latter two variables only. The recorded environment was [glibc 2.41, Blood 0.0.28, Clang 19.1.7](../../benchmarks/results/allocator/long/environment.json) on commit `86854ea`. The four modes used the same executable, the same owned payload copies, queue capacity 64, pending limit 65 and one worker. The executable digest agrees with all three original live measurements. Each process checks the full FIFO sequence and final delivery accounting. The following commands require a fresh output directory.

```sh
out=$(mktemp -d)
blood --frozen build sustained.main --opt 3 -o "$out/live"
BLOOD_THREADS=2 taskset -c 3,4 python3 scripts/allocator-probe.py "$out/live" "$out/short"
BLOOD_THREADS=2 taskset -c 3,4 python3 scripts/allocator-probe.py "$out/live" "$out/long" \
  --seconds 20 --warmup 5 --runs 8 --bytes 16384
```

Use `scripts/check-recordings.sh` to audit the published data without running the workloads. It verifies the rotation, pool width, timing bounds, trial counts, delivery totals, source fingerprints and executable identity. CPU samples and syscall traces are separate diagnostic files.

To inspect the same signals independently, build `sustained.main` with `--opt 3 --symbols`. We used the official Blood SIGPROF helper from [tools/prof](https://github.com/anomalyco/blood/tree/v0.0.28/tools/prof), built separately with GCC 14.2.0. Its source `prof_auto.c` had SHA-256 `2f2f80b0048e7fc4dce74d8ba2e467da29dd52c0459d31c6e599000398816bd3`. Set the helper's interval to 1,000 µs and top symbol count to 40. Run the symbol build with `core` or `raw`, a payload size, then `500 5000`. For syscall counts use strace 6.13 with `--seccomp-bpf -qq -f -c -e trace=brk,mmap,munmap,madvise` on the ordinary binary with `core 16384 500 2000`. The unfiltered controls used `100 800`. In both cases keep the affinity and pool width above. The diagnostics require no change to application code.
