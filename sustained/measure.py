"""Measure paired, clock-driven, single-consumer runs on a live queue."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
from statistics import median
from time import monotonic_ns
import subprocess
import tempfile

FIELDS = """elapsed_ns warmup_accepted warmup_full accepted completed full
admit_p50_ns admit_p95_ns admit_p99_ns admit_p999_ns
e2e_p50_ns e2e_p95_ns e2e_p99_ns e2e_p999_ns
publisher_allocs publisher_bytes peak_rss_bytes pool_width
blocked pauses pause_ns longest_streak clock_ns""".split()
EXTRA = """offers full_pct user_ms system_ms deliveries_s child_ns voluntary_cs
involuntary_cs cpu_periods throttled_periods throttled_us steal_ticks total_ticks
other_cpu_us""".split()


def output(*cmd):
    result = subprocess.run(cmd, text=True, capture_output=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def sources():
    paths = [p for d in ("pkg/core", "sustained") for p in Path(d).glob("*.blood")
             if not p.name.endswith("_tests.blood")]
    paths.extend(Path(p) for p in ["scripts/sustained.sh", "sustained/measure.py", "package.lock"])
    paths.extend(Path(p) for p in ["scripts/build-previous.sh", "scripts/serial.sh",
                                   "benchmarks/results/serial/reviewed-core.patch", "benchmarks/results/live/previous-core.patch"])
    paths.extend(Path(p) for p in ["benchmarks/results/acceptance/restore.patch",
                                   "benchmarks/results/serial/pre-gate-fixes.patch",
                                   "benchmarks/results/serial/measured-inputs.patch"])
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def metadata(args):
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    elif platform.system() == "Darwin":
        cpu = output("sysctl", "-n", "machdep.cpu.brand_string") or cpu
    quota = Path("/sys/fs/cgroup/cpu.max")
    return {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "commit": output("git", "rev-parse", "--verify", "HEAD"),
        "source_sha256": sources(),
        "binary_sha256": hashlib.sha256(args.binary.read_bytes()).hexdigest(),
        "prior_sha256": hashlib.sha256(args.prior.read_bytes()).hexdigest() if getattr(args, "prior", None) else None,
        "before_sha256": hashlib.sha256(args.before.read_bytes()).hexdigest() if args.before else None,
        "original_sha256": hashlib.sha256(args.original.read_bytes()).hexdigest() if args.original else None,
        "os": platform.platform(), "cpu": cpu, "logical_cpus": os.cpu_count(),
        "affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "clock_ticks_per_second": os.sysconf("SC_CLK_TCK"),
        "host_counters": Path("/proc/stat").exists(),
        "cgroup_counters": Path("/sys/fs/cgroup/cpu.stat").exists(),
        "cpu_max": quota.read_text().strip() if quota.exists() else None,
        "blood": output("blood", "--version"),
        "clang": output(os.environ.get("BLOOD_CC", "clang"), "--version"),
        "blood_cpu": os.environ.get("BLOOD_CPU", "default"),
        "blood_threads": os.environ.get("BLOOD_THREADS", "auto"),
        "build": "blood --frozen build sustained.main --opt 3",
        "warmup_ms": args.warmup_ms, "requested_ms": args.duration_ms,
        "runs": args.runs, "payload_bytes": args.bytes,
        "queue_capacity": 64, "workers": 1,
    }


def load_counters():
    """Read only at child boundaries. Counter files can be absent outside Linux."""
    quota = Path("/sys/fs/cgroup/cpu.stat")
    counters = {}
    if quota.exists():
        counters = {k: int(v) for k, v in (line.split() for line in quota.read_text().splitlines())}
    ticks = [0] * 8
    host = Path("/proc/stat")
    if host.exists():
        for line in host.read_text().splitlines():
            cpu, *values = line.split()
            if cpu.startswith("cpu") and cpu[3:].isdigit() and int(cpu[3:]) in os.sched_getaffinity(0):
                for i, v in enumerate(values[:8]):
                    ticks[i] += int(v)
    return dict(cpu_periods=counters.get("nr_periods", 0),
                throttled_periods=counters.get("nr_throttled", 0),
                throttled_us=counters.get("throttled_usec", 0),
                usage_us=counters.get("usage_usec", 0), steal_ticks=ticks[7],
                total_ticks=sum(ticks))


def measure(args, size, engine, trial):
    baseline = engine in ("original", "before", "prior")
    binary = getattr(args, engine) if baseline else args.binary
    mode = "core" if baseline else engine
    command = [str(binary), mode, str(size), str(args.warmup_ms), str(args.duration_ms)]
    start_load = load_counters()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = monotonic_ns()
    result = subprocess.run(command, timeout=args.warmup + args.seconds + 45,
                            check=True, text=True, stdout=subprocess.PIPE)
    wall = monotonic_ns() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    delta = {k: v - start_load[k] for k, v in load_counters().items()}
    child_cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    other_cpu_us = max(0, delta.pop("usage_us") - round(child_cpu * 1e6))
    data = dict(zip(FIELDS, map(int, result.stdout.strip().split(",")), strict=True))
    if (data["elapsed_ns"] < args.duration_ms * 1_000_000 or data["completed"] == 0 or
            data["completed"] != data["accepted"] or data["warmup_accepted"] == 0):
        raise ValueError(f"Unreconciled delivery or timing window {data}")
    for metric in ("admit", "e2e"):
        quantiles = [data[f"{metric}_p{p}_ns"] for p in (50, 95, 99, 999)]
        if quantiles != sorted(quantiles) or quantiles[0] <= 0:
            raise ValueError(f"Invalid histogram {data}")
    if not (data["blocked"] <= min(data["accepted"], data["full"]) and
            data["longest_streak"] <= data["full"] and
            16 * data["pauses"] <= data["full"] and data["pause_ns"] <= data["elapsed_ns"]):
        raise ValueError(f"Inconsistent pressure counters {data}")
    offers = data["accepted"] + data["full"]
    return dict(engine=engine, payload_bytes=size, trial=trial,
                **data, **delta, other_cpu_us=other_cpu_us, child_ns=wall,
                voluntary_cs=after.ru_nvcsw - before.ru_nvcsw,
                involuntary_cs=after.ru_nivcsw - before.ru_nivcsw, offers=offers, full_pct=round(100 * data["full"] / offers, 4),
                user_ms=round((after.ru_utime - before.ru_utime) * 1000, 3),
                system_ms=round((after.ru_stime - before.ru_stime) * 1000, 3),
                deliveries_s=round(data["completed"] * 1e9 / data["elapsed_ns"]))


def summary(rows, sizes, engines):
    for size in sizes:
        pair = {}
        for engine in engines:
            samples = [r for r in rows if r["payload_bytes"] == size and r["engine"] == engine]
            rates = [r["deliveries_s"] for r in samples]
            med = {k: median(r[k] for r in samples) for k in FIELDS + EXTRA}
            pair[engine] = med["deliveries_s"]
            yield dict(engine=engine, payload_bytes=size, runs=len(samples),
                       min_deliveries_s=min(rates), max_deliveries_s=max(rates), **med)
        ratio = pair["core"] / pair["raw"]
        print(f"{size} B   raw {pair['raw']:,.0f}   core {pair['core']:,.0f}"
              f" deliveries/s   ({ratio:.1%})", flush=True)
        print(f"  reused targets {pair['reuse']:,.0f} deliveries/s  "
              f"({pair['reuse'] / pair['raw']:.1%} of raw)", flush=True)
        if "prior" in pair:
            print(f"  change vs prior {pair['core'] / pair['prior'] - 1:+.1%}", flush=True)
        if "before" in pair:
            print(f"  before {pair['before']:,.0f} deliveries/s   "
                  f"change {pair['core'] / pair['before'] - 1:+.1%}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--before", type=Path, help="same harness compiled against an earlier Core")
    parser.add_argument("--prior", type=Path, help="previous acceptance candidate executable")
    parser.add_argument("--original", type=Path, help="additional pre-review baseline executable")
    parser.add_argument("--smoke", action="store_true", help="one short validation per case")
    parser.add_argument("--warmup", type=float, default=5, help="warm-up in seconds")
    parser.add_argument("--seconds", type=float, default=20, help="measured seconds per process")
    parser.add_argument("--runs", type=int, default=5, help="paired repetitions per payload")
    parser.add_argument("--bytes", type=int, nargs="+", choices=[64, 1024, 16384],
                        default=[64, 1024, 16384], help="payload sizes")
    parser.add_argument("--output", type=Path, help="new directory for CSV and metadata")
    args = parser.parse_args()
    if args.smoke:
        args.warmup, args.seconds, args.runs = 0.05, 0.1, 1
    if not (0.001 <= args.warmup <= 3600 and 0.001 <= args.seconds <= 3600 and args.runs > 0):
        parser.error("use positive runs and durations between 0.001 and 3600 seconds")
    if len(set(args.bytes)) != len(args.bytes):
        parser.error("duplicate size")
    args.binary = args.binary.resolve(strict=True)
    engines = ["raw", "core", "reuse"]
    if args.prior:
        args.prior = args.prior.resolve(strict=True)
        engines.insert(1, "prior")
    if args.before:
        args.before = args.before.resolve(strict=True)
        engines.insert(1, "before")
    if args.original:
        args.original = args.original.resolve(strict=True)
        engines.insert(1, "original")
    args.warmup_ms = round(args.warmup * 1000)
    args.duration_ms = round(args.seconds * 1000)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
    else:
        args.output = Path(tempfile.mkdtemp(prefix="kinetiq-sustained-"))
    print(f"Writing native observations to {args.output}", flush=True)
    info = metadata(args)
    (args.output / "environment.json").write_text(json.dumps(info, indent=2) + "\n")
    rows = []
    with (args.output / "samples.csv").open("x", newline="") as stream:
        for trial in range(1, args.runs + 1):
            for size in args.bytes:
                offset = (trial - 1) % len(engines)
                for engine in engines[offset:] + engines[:offset]:
                    row = measure(args, size, engine, trial)
                    if not rows:
                        writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
                        writer.writeheader()
                    rows.append(row)
                    writer.writerow(row)
                    stream.flush()
                    print(f"{trial}/{args.runs} {size} B {engine} {row['deliveries_s']:,}/s"
                          f" p99 {row['e2e_p99_ns']:,} ns", flush=True)
    if sources() != info["source_sha256"]:
        raise RuntimeError("Benchmark inputs changed during measurement")
    medians = list(summary(rows, args.bytes, engines))
    with (args.output / "summary.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(medians[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(medians)


if __name__ == "__main__":
    main()
