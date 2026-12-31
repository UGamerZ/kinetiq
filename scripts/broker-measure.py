"""Five fresh client processes against the temporary broker from broker.sh."""
import resource
import statistics
import subprocess

print("trial,events,wall_ns,confirm_p50_ns,confirm_p95_ns,confirm_p99_ns,"
      "ack_p50_ns,ack_p95_ns,ack_p99_ns,allocs,alloc_bytes,clock_ns,"
      "peak_rss_bytes,user_ms,system_ms,deliveries_s")
rates = []
for trial in range(1, 6):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = subprocess.run(["./demo", "bench"], check=True, text=True,
                            stdout=subprocess.PIPE, timeout=90)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    fields = [int(value) for value in result.stdout.strip().split(",")]
    if len(fields) != 12 or fields[0] != 100:
        raise ValueError("Incomplete roundtrip sample")
    rate = round(fields[0] * 1e9 / fields[1], 2)
    rates.append(rate)
    print(trial, *fields, round(1000 * (after.ru_utime - before.ru_utime), 3),
          round(1000 * (after.ru_stime - before.ru_stime), 3), rate, sep=",")
print(f"deliveries/s median {statistics.median(rates)} range {min(rates)}..{max(rates)}")
