#!/usr/bin/env python3
"""Verify recorded local and loopback broker results against this checkout."""

import argparse
import csv
from hashlib import sha256
from datetime import datetime, timedelta
import json
from math import isfinite
from pathlib import Path
import re
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
SIZES = (64, 1024, 16384)
# Payload bytes, publications, workers, subscriptions, failure percentage.
BURSTS = {
    "single64": (64, 50000, 1, 1, 0),
    "single1k": (1024, 30000, 1, 1, 0),
    "single16k": (16384, 4000, 1, 1, 0),
    **{f"workers{n}": (64, 20000, n, 1, 0) for n in (2, 4, 8)},
    **{f"fanout{n}": (64, 40000 // n, 1, n, 0) for n in (2, 4)},
    "saturation1k": (64, 1000, 1, 1, 0),
    "saturation": (64, 50000, 1, 1, 0),
    **{f"retry{n}": (64, 20000, 1, 1, n) for n in (1, 10)},
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_sources(meta, live):
    package, script = ("sustained", "sustained") if live else ("benchmarks", "bench")
    paths = [f"scripts/{script}.sh", f"{package}/measure.py"]
    if live:
        paths.extend(["package.lock", "scripts/build-previous.sh", "scripts/serial.sh",
                      "benchmarks/results/live/previous-core.patch",
                      "benchmarks/results/serial/reviewed-core.patch"])
        if "prior_sha256" in meta:
            paths.extend(["benchmarks/results/acceptance/restore.patch",
                          "benchmarks/results/serial/pre-gate-fixes.patch",
                          "benchmarks/results/serial/measured-inputs.patch"])
    for folder in ("pkg/core", package):
        paths.extend(str(p.relative_to(ROOT)) for p in (ROOT / folder).glob("*.blood")
                     if folder == "benchmarks" or not p.name.endswith("_tests.blood"))
    hashes = meta["source_sha256"]
    require(set(paths) == set(hashes), "source file list differs from checkout")
    for path in sorted(paths):
        require(sha256((ROOT / path).read_bytes()).hexdigest() == hashes[path],
                f"source digest mismatch for {path}")


def rows(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        require(fields and len(fields) == len(set(fields)), f"{path.name} invalid header")
        for line, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f"{path.name}:{line} ragged row")
            for key, value in row.items():
                if key in ("profile", "engine", "trim"):
                    continue
                decimal = key.endswith(("_ms", "_pct")) or (key == "deliveries_s" and "ack_p99_ns" in fields)
                number = float(value) if decimal or path.name == "summary.csv" else int(value)
                require(isfinite(number) and number >= 0, f"{path.name}:{line} invalid {key}")
                row[key] = number
            yield row


def check_sample(r, name, live, line, *, warmup_ms=5000, requested_ms=20000):
    for metric in ("admit" if live else "enqueue", "e2e"):
        ranks = (50, 95, 99, 999) if live else (50, 95, 99)
        values = [r[f"{metric}_p{rank}_ns"] for rank in ranks]
        require(values == sorted(values) and values[0] > 0, f"{line} invalid {metric} percentiles")
    if live:
        elapsed, done = r["elapsed_ns"], r["completed"]
        require(elapsed >= requested_ms * 1_000_000 and r["warmup_accepted"] > 0, f"{line} short window")
        require(r["payload_bytes"] == name and r["accepted"] == done > 0 and
                r["offers"] == done + r["full"] and
                r["full_pct"] == round(100 * r["full"] / r["offers"], 4), f"{line} invalid counts")
        require(r["blocked"] <= min(done, r["full"]) and
                r["longest_streak"] <= r["full"] and
                r["pauses"] * 16 <= r["full"] and r["pause_ns"] <= elapsed and
                r["child_ns"] >= elapsed + warmup_ms * 1_000_000 and
                r["throttled_periods"] <= r["cpu_periods"] and r["steal_ticks"] <= r["total_ticks"],
                f"{line} invalid scheduler or backpressure observations")
    else:
        elapsed, done = r["wall_ns"], r["delivered"]
        _, offered, _, routes, pct = BURSTS[name]
        n = 64 if name.startswith("saturation") else offered
        require((r["bytes"], r["offered"], r["workers"], r["routes"], r["retry_pct"]) ==
                BURSTS[name] and r["capacity"] == n, f"{line} wrong workload")
        require(r["events"] == n and done == n * routes and r["failures"] == 0 and
                r["rejected"] == (offered - n) * routes and r["retries"] == done * pct // 100 and
                r["rejected_pct"] == 100 * r["rejected"] / (offered * routes) and
                elapsed > 0 and r["events_s"] == round(n * 1e9 / elapsed), f"{line} invalid counts")
    require(r["deliveries_s"] == round(done * 1e9 / elapsed) > 0, f"{line} wrong delivery rate")


def compare_pairs(values, baseline, name):
    ratios = [r["deliveries_s"] / b["deliveries_s"] for r, b in zip(values, baseline, strict=True)]
    hits = sum(x >= 0.70 for x in ratios)
    print(f"    {name}/raw by trial {min(ratios):.1%}–{max(ratios):.1%} • "
          f"{hits}/{len(ratios)} at least 70%")


def verify(directory, size=None, *, repeat=None):
    live = size is not None
    meta = json.loads((directory / "environment.json").read_text())
    check_sources(meta, live)
    width = 2 if live else 4
    pin = re.search(r'toolchain: "(0[.]0[.](28|30))"', (ROOT / "scripts/build-previous.sh").read_text())
    require(pin and meta["blood"].startswith(f"blood {pin[1]} ") and meta["blood_threads"] == str(width),
            "wrong toolchain or Blood thread count")
    if live:
        engines = ["raw", "original", "before", "core", "reuse"]
        binaries = ["binary_sha256", "before_sha256", "original_sha256"]
        if "prior_sha256" in meta:
            engines.insert(3, "prior")
            binaries.append("prior_sha256")
        profiles, runs = [size], len(engines)
        require(meta["payload_bytes"] == [size] and meta["runs"] == runs and
                meta["warmup_ms"] == 5000 and meta["requested_ms"] == 20000 and
                meta["workers"] == 1 and meta["queue_capacity"] == 64 and
                len(set(meta["affinity"])) == 2 and
                meta["build"] == "blood --frozen build sustained.main --opt 3", "wrong live settings")
        for k in binaries:
            require(re.fullmatch("[0-9a-f]{64}", meta[k]), f"invalid {k}")
        require(len({meta[k] for k in binaries}) == len(binaries), "identical comparison binaries")
    else:
        runs = 100 if repeat else 15
        require(meta["warmup_events"] == 1000 and meta["repeats"] == runs and
                meta["build_flags"] == "--frozen build benchmarks.main --opt 3", "wrong burst settings")
        engines = ["raw", "core"]
        if repeat == "saturation":
            profiles = ["saturation1k", "saturation"]
        elif repeat == "repeat":
            profiles = ["single64", "retry10"]
        else:
            profiles = list(BURSTS)

    groups = {(p, e): [] for p in profiles for e in engines}
    samples = list(rows(directory / "samples.csv"))
    expected = runs * len(groups)
    for i, row in enumerate(samples):
        trial, slot = divmod(i, len(groups))
        profile = profiles[slot // len(engines)]
        engine = engines[(slot + trial) % len(engines)]
        line = f"samples.csv:{i + 2}"
        require(row["pool_width"] == width, f"{line} wrong runtime pool width")
        require(row["trial"] == trial + 1 and row["engine"] == engine and
                (live or row["profile"] == profile), f"{line} wrong trial, profile or rotation")
        check_sample(row, profile, live, line)
        groups[profile, engine].append(row)
    require(len(samples) == expected, f"expected {expected} samples, found {len(samples)}")

    summary = list(rows(directory / "summary.csv"))
    require(len(summary) == len(groups), "wrong summary row count")
    rates = {}
    for (profile, engine), values in groups.items():
        med = {k: median(r[k] for r in values) for k in values[0]
               if k not in ("engine", "trial", "profile")}
        speeds = [r["deliveries_s"] for r in values]
        med.update(engine=engine, min_deliveries_s=min(speeds), max_deliveries_s=max(speeds))
        med["runs" if live else "profile"] = runs if live else profile
        require(med in summary, f"{profile} {engine} summary mismatch")
        rates[profile, engine] = med["deliveries_s"]
    print(f"{directory} • {expected} samples • {len(groups)} summaries")
    for p in profiles:
        core = rates[p, "core"]
        change = f" • vs before {core / rates[p, 'before'] - 1:+.1%}" if live else ""
        if "prior" in engines:
            change += f" • vs prior {core / rates[p, 'prior'] - 1:+.1%}"
        print(f"  {p}  {core:,} Core deliveries/s • {core / rates[p, 'raw']:.1%} of raw{change}")
        if live:
            reused = rates[p, "reuse"]
            print(f"  {p}  {reused:,} reuse deliveries/s • {reused / rates[p, 'raw']:.1%} of raw")
            for mode in ("core", "reuse"):
                compare_pairs(groups[p, mode], groups[p, "raw"], mode)
    if live:
        keys = binaries + ["blood", "clang", "cpu", "affinity", "os", "commit"]
        started = datetime.fromisoformat(meta["started_utc"])
        duration = timedelta(microseconds=sum(r["child_ns"] for r in samples) // 1000)
        return tuple(meta[k] for k in keys), started, started + duration


def audit_allocator(directory, *, sizes, runs, warmup_ms, requested_ms):
    meta = json.loads((directory / "environment.json").read_text())
    check_sources(meta, live=True)
    require(meta["libc"][0] == "glibc" and meta["setting"] == "MALLOC_TRIM_THRESHOLD_" and
            meta["threshold"] == 8 * 1024 * 1024 and meta["runs"] == runs and
            meta["payload_bytes"] == sizes and meta["affinity"] and len(set(meta["affinity"])) == 2 and
            meta["blood_threads"] == "2" and meta["queue_capacity"] == 64 and meta["workers"] == 1 and
            meta["warmup_ms"] == warmup_ms and meta["requested_ms"] == requested_ms,
            "wrong allocator probe settings")
    script = ROOT / "scripts/allocator-probe.py"
    require(sha256(script.read_bytes()).hexdigest() == meta["script_sha256"], "probe fingerprint differs")
    modes = [("core", "default"), ("raw", "8MiB"), ("raw", "default"), ("core", "8MiB")]
    samples = list(rows(directory / "samples.csv"))
    expected = len(sizes) * runs * len(modes)
    require(len(samples) == expected, f"expected {expected} probe samples")
    groups = {}
    for i, row in enumerate(samples):
        step, slot = divmod(i, len(modes))
        size_index, trial = divmod(step, runs)
        size = sizes[size_index]
        engine, setting = modes[(slot + trial) % len(modes)]
        line = f"samples.csv:{i + 2}"
        require((row["trial"], row["engine"], row["trim"], row["pool_width"]) ==
                (trial + 1, engine, setting, 2), f"{line} unexpected allocator probe rotation")
        check_sample(row, size, True, line, warmup_ms=warmup_ms, requested_ms=requested_ms)
        groups.setdefault((size, engine, setting), []).append(row["deliveries_s"])
    print(f"{directory} • {expected} allocator observations")
    for size in sizes:
        for engine in ("core", "raw"):
            baseline = groups[size, engine, "default"]
            tuned = groups[size, engine, "8MiB"]
            wins = sum(a > b for a, b in zip(tuned, baseline, strict=True))
            print(f"  {size} {engine} • default {median(baseline):,.1f}/s • "
                  f"8 MiB {median(tuned):,.1f}/s • higher in {wins}/{runs} pairs")
        for setting in ("default", "8MiB"):
            core, raw = (groups[size, mode, setting] for mode in ("core", "raw"))
            hits = sum(c / r >= 0.70 for c, r in zip(core, raw, strict=True))
            print(f"  {size} {setting} • Core/raw {median(core)/median(raw):.1%} • "
                  f"{hits}/{runs} at least 70%")
    return meta


def verify_allocator(directory):
    short = audit_allocator(directory / "short", sizes=[16384, 1024, 64],
                            runs=4, warmup_ms=500, requested_ms=3000)
    long = audit_allocator(directory / "long", sizes=[16384],
                           runs=8, warmup_ms=5000, requested_ms=20000)
    for key in ("binary_sha256", "commit", "libc", "blood", "clang", "affinity", "cpu", "os"):
        require(short[key] == long[key], f"different {key} in allocator runs")
    for n in SIZES:
        live = json.loads((ROOT / "benchmarks/results/serial" / "live" / str(n) / "environment.json").read_text())
        require(live["binary_sha256"] == long["binary_sha256"], "different binary in serial run")


def broker(directory):
    samples = list(rows(directory / "roundtrips.csv"))
    require(len(samples) == 5, "expected five broker processes")
    for trial, row in enumerate(samples, 1):
        require(row["trial"] == trial and row["events"] == 100 and row["wall_ns"] > 0,
                f"trial {trial} invalid broker workload")
        require(round(row["events"] * 1e9 / row["wall_ns"], 2) == row["deliveries_s"],
                f"trial {trial} invalid round-trip rate")
        for p in (50, 95, 99):
            require(0 < row[f"confirm_p{p}_ns"] <= row[f"ack_p{p}_ns"] <= row["wall_ns"],
                    f"trial {trial} invalid confirm or ACK latency")
        for metric in ("confirm", "ack"):
            ranks = [row[f"{metric}_p{p}_ns"] for p in (50, 95, 99)]
            require(ranks == sorted(ranks), f"trial {trial} unordered {metric} percentiles")
    speed = median(row["deliveries_s"] for row in samples)
    print(f"{directory} • 500 round trips • {speed:.2f} median deliveries/s")


def verify_phases(directory):
    header = "iteration,setup_ns,fill_ns,reject_ns,drain_ns,elapsed_ns,clock_ns,copy_ns,threads"
    for engine in ("raw", "core"):
        for trial in (1, 2):
            path = directory / f"phases-{engine}-{trial}.csv"
            with path.open(newline="") as stream:
                rows = list(csv.reader(stream))
            require(len(rows) == 1001 and rows[0] == header.split(","), f"{path} invalid sample count or header")
            for i, row in enumerate(rows[1:], 1):
                require(len(row) == 9, f"{path}:{i} invalid column count")
                numbers = list(map(int, row))
                require(numbers[0] == i and numbers[-1] == 4 and min(numbers[1:8]) > 0 and
                        sum(numbers[1:5]) == numbers[5], f"{path}:{i} invalid phase times or run settings")
    print(f"{directory} • 4000 timed cycles")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, help="live directory or one of its size subdirectories")
    parser.add_argument("--bursts", type=Path, help="review-bursts directory")
    parser.add_argument("--repeat", type=Path, help="100 paired repetitions of single64 and retry10")
    parser.add_argument("--repeat-saturation", type=Path, help="100 pairs per paused-consumer profile")
    parser.add_argument("--phases", type=Path, help="paused-consumer diagnostic timing records")
    parser.add_argument("--broker", type=Path, help="broker round-trip directory")
    parser.add_argument("--allocator", type=Path, help="recorded short and long glibc comparisons")
    args = parser.parse_args()
    if not (args.live or args.bursts or args.repeat or args.repeat_saturation or args.phases or args.broker or args.allocator):
        parser.error("provide at least one results directory")
    jobs = []
    if args.live:
        if args.live.name in map(str, SIZES):
            jobs.append((args.live, int(args.live.name)))
        else:
            jobs.extend((args.live / str(n), n) for n in SIZES)
    if args.bursts:
        jobs.append((args.bursts, None))
    if args.repeat:
        jobs.append((args.repeat, "repeat"))
    if args.repeat_saturation:
        jobs.append((args.repeat_saturation, "saturation"))
    if args.phases:
        jobs.append((args.phases, "phases"))
    if args.broker:
        jobs.append((args.broker, "broker"))
        if (args.broker / "isolated").is_dir():
            jobs.append((args.broker / "isolated", "broker"))
    if args.allocator:
        jobs.append((args.allocator, "allocator"))
    previous = None
    for directory, size in jobs:
        try:
            if size == "broker":
                broker(directory)
            elif size in ("repeat", "saturation"):
                verify(directory, repeat=size)
            elif size == "phases":
                verify_phases(directory)
            elif size == "allocator":
                verify_allocator(directory)
            else:
                evidence = verify(directory, size)
                if evidence and previous:
                    require(previous[0] == evidence[0], "different live binaries or hosts across sizes")
                    require(previous[2] <= evidence[1],
                            "live window overlaps the preceding size or the host clock moved backwards")
                previous = evidence
        except (OSError, KeyError, ValueError, TypeError, OverflowError, csv.Error) as exc:
            raise SystemExit(f"{directory}: {exc}") from exc


if __name__ == "__main__":
    main()
