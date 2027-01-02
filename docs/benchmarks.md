# Hemoflux performance

Use these numbers to compare queue behavior on one host. Handler I/O, payload ownership and backpressure can change both throughput and tail latency. The [examples](../README.md#run-the-examples) work without running benchmarks.

## Release candidate summary

[Core at 13021e8](https://github.com/UGamerZ/hemoflux/commit/13021e8c532293b0b7b8598706539fd6c3c6ee20) ran on a Linux x86-64 Xeon Platinum 8573C host with Blood 0.0.30, Clang 19.1.7 and optimization level 3. One producer and one consumer shared two CPUs. Queue capacity was 64 with a pending limit of 65. The table shows medians of six 20-second measurements after a 5-second warm-up per process. Latency starts at the first offer and includes backpressure.

| Payload | Raw Channel deliveries/s | Core deliveries/s | Core/raw | Core end-to-end p99 |
|---|---:|---:|---:|---:|
| 64 B | 1,228,125.5 | 1,058,999 | 86.2% | 579 µs |
| 1 KiB | 415,774.5 | 733,233 | 176.4% | 761 µs |
| 16 KiB | 219,351 | 447,672.5 | 204.1% | 963 µs |

Both implementations copied each payload once. Core can [defer releasing copies](architecture.md#ownership-and-synchronization), which changes scheduling and allocator costs. Two of twelve short burst cases fell below the 70% reference. The 64 B single-worker case reached 68.3% and the paused consumer reached 67.7% with 936 of 1,000 offers rejected. Across 100 additional pairs these reached 96.1% and 65.9% respectively. Fixed shutdown costs had a large effect on the paused case.

The separate [RabbitMQ](rabbitmq.md) loopback test measured 158.9 sequential deliveries/s across five clients with 100 measured exchanges each. Each exchange included a publisher confirm and a manual consumer ACK.

The [archived measurements](https://github.com/UGamerZ/hemoflux/tree/ae1c413daa2629ec9efa08f4f8ead92ea4f5c387/benchmarks/results/review) include historical comparison builds. For an audit of those files use the verifier from that revision. The current suite measures only the current source and the standard Channel.

## Run the benchmarks

From the repository root, use [the pinned toolchain](packaging.md). These short checks validate outcomes. Discard their timings.

```sh
scripts/bench.sh --smoke
scripts/sustained.sh --smoke
```

For the full comparison, use Linux, local Docker and two logical CPUs available to your process. Replace `3,4` if needed. Choose a new directory and leave the host idle. The sustained tests alone take at least 22½ minutes.

```sh
out=measurements/local
HEMOFLUX_CPUS=3,4 scripts/serial.sh "$out"
```

- **Sustained** rotates raw Channel, Core with ordinary receipts and Core with a reusable result vector. Each of three sizes runs six trials per mode. Timing includes the final drain.
- **Bursts** uses 15 alternating raw/Core pairs for each of 12 workloads covering sizes, worker counts, fan-out, saturation and retries. Throughput counts completed deliveries. A paused consumer accepts only the first 64 offers.
- **RabbitMQ** runs a disposable broker and checks round trips separately from local delivery.

The runner verifies the generated files before returning. To check them again against the same sources, run the command below. Keep samples, environment metadata and logs outside Git. See the [measurement decisions](adr/0005-benchmark-method.md).

```sh
python3 scripts/verify-results.py --live "$out/live" --bursts "$out/bursts" --broker "$out/rabbitmq"
```
