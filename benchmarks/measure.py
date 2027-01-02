"""Run paired, independent native processes and retain each checked observation."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
from statistics import median
import subprocess
import tempfile

FIELDS = """wall_ns events delivered rejected retries
enqueue_p50_ns enqueue_p95_ns enqueue_p99_ns
e2e_p50_ns e2e_p95_ns e2e_p99_ns
publisher_allocs publisher_bytes clock_ns clone_ns pool_width peak_rss_bytes""".split()

# Keep large payloads within a 64 MiB logical backlog per process.
# Capacity equals this fixed burst except for halted-consumer saturation.
CASES = [
    # profile, bytes, count, workers/route, routes, retry %
    ("single64", 64, 50000, 1, 1, 0),
    ("single1k", 1024, 30000, 1, 1, 0),
    ("single16k", 16384, 4000, 1, 1, 0),
    ("workers2", 64, 20000, 2, 1, 0),
    ("workers4", 64, 20000, 4, 1, 0),
    ("workers8", 64, 20000, 8, 1, 0),
    ("fanout2", 64, 20000, 1, 2, 0),
    ("fanout4", 64, 10000, 1, 4, 0),
    ("saturation1k", 64, 1000, 1, 1, 0),
    ("saturation", 64, 50000, 1, 1, 0),
    ("retry1", 64, 20000, 1, 1, 1),
    ("retry10", 64, 20000, 1, 1, 10),
]


def inspect(*command):
    out = subprocess.run(command, text=True, capture_output=True, check=False)
    return out.stdout.strip() if out.returncode == 0 else None


def metadata(repeats):
    cpu = platform.processor()
    quota = Path("/sys/fs/cgroup/cpu.max")
    if Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[-1].strip()
                break
    elif platform.system() == "Darwin":
        cpu = inspect("sysctl", "-n", "machdep.cpu.brand_string") or cpu
    sources = sorted(p for p in Path("pkg/core").glob("*.blood")
                     if not p.name.endswith("_tests.blood"))
    sources += sorted(Path("benchmarks").glob("*.blood"))
    sources += [Path(p) for p in ("scripts/bench.sh", "benchmarks/measure.py")]
    return {
        "commit": inspect("git", "rev-parse", "--verify", "HEAD"),
        "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "os": platform.platform(),
        "cpu": cpu,
        "logical_cpus": os.cpu_count(),
        "affinity_count": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "cpu_max": quota.read_text().strip() if quota.exists() else None,
        "blood": inspect("blood", "--version"),
        "clang": inspect(os.environ.get("BLOOD_CC", "clang"), "--version"),
        "blood_threads": os.environ.get("BLOOD_THREADS", "auto"),
        "blood_cpu": os.environ.get("BLOOD_CPU", "default"),
        "build_flags": "--frozen build benchmarks.main --opt 3",
        "warmup_events": 1000,
        "repeats": repeats,
    }


def measure(binary, case, engine, trial, smoke):
    profile, size, n, workers, routes, retry = case
    if smoke:
        n = 200
    mode = "saturation" if profile.startswith("saturation") else "normal"
    command = [binary, engine, size, n, workers, routes, retry, mode]
    start = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = subprocess.run(list(map(str, command)), timeout=60, check=True,
                            text=True, stdout=subprocess.PIPE)
    end = resource.getrusage(resource.RUSAGE_CHILDREN)
    data = [int(v) for v in result.stdout.strip().split(",")]
    if len(data) != len(FIELDS):
        raise ValueError(f"Unexpected benchmark output {data!r}")
    out = dict(zip(FIELDS, data))
    limit = 64 if mode == "saturation" else n
    if (out["events"] != limit or out["delivered"] != limit * routes or
            out["rejected"] != (n - limit) * routes or
            out["retries"] != limit * routes * retry // 100):
        raise ValueError(f"Incorrect counters {out!r}")
    return dict(profile=profile, engine=engine, trial=trial,
                bytes=size, offered=n, workers=workers, routes=routes,
                capacity=limit, retry_pct=retry, **out,
                # The native harness refuses any failure or cancellation.
                failures=n * routes - out["rejected"] - out["delivered"],
                rejected_pct=100 * out["rejected"] / (n * routes),
                user_ms=round((end.ru_utime - start.ru_utime) * 1000, 3),
                system_ms=round((end.ru_stime - start.ru_stime) * 1000, 3),
                events_s=round(out["events"] * 1e9 / out["wall_ns"]),
                deliveries_s=round(out["delivered"] * 1e9 / out["wall_ns"]))


def summarize(rows):
    summary = []
    for profile, *_ in CASES:
        pair = {}
        for engine in ("raw", "core"):
            samples = [r for r in rows if r["profile"] == profile and r["engine"] == engine]
            rates = [row["deliveries_s"] for row in samples]
            med = {k: median(s[k] for s in samples) for k in samples[0]
                   if k not in {"trial", "profile", "engine"}}
            pair[engine] = med["deliveries_s"]
            summary.append(dict(profile=profile, engine=engine, min_deliveries_s=min(rates),
                                max_deliveries_s=max(rates), **med))
        ratio = pair["core"] / pair["raw"]
        print(f"{profile:12s}  raw {pair['raw']:>10,.0f}  core {pair['core']:>10,.0f}"
              f" deliveries/s  ({ratio:.1%})", flush=True)
    return summary


def save_csv(path, rows):
    with path.open("x", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--smoke", action="store_true", help="one short correctness sweep")
    parser.add_argument("--output", type=Path, help="new directory for CSV and metadata")
    args = parser.parse_args()
    args.binary = args.binary.resolve(strict=True)
    output = args.output
    if output:
        output.mkdir(parents=True, exist_ok=False)
    else:
        output = Path(tempfile.mkdtemp(prefix="hemoflux-bench-"))
    repeats = 1 if args.smoke else 15
    print(f"Saving measurements under {output}", flush=True)
    info = metadata(repeats)
    rows = []
    for trial in range(1, repeats + 1):
        for case in CASES:
            for engine in (("raw", "core") if trial % 2 else ("core", "raw")):
                rows.append(measure(args.binary, case, engine, trial, args.smoke))
    save_csv(output / "samples.csv", rows)
    save_csv(output / "summary.csv", summarize(rows))
    (output / "environment.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
