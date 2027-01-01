#!/usr/bin/env python3
"""Verify the live, burst and loopback broker outputs of scripts/serial.sh."""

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
WARMUP_MS = 5000
REQUESTED_MS = 20000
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


def check_sources(paths, hashes):
    require(set(paths) == set(hashes), "source file list differs from checkout")
    for path in sorted(paths):
        require(sha256((ROOT / path).read_bytes()).hexdigest() == hashes[path],
                f"source digest mismatch for {path}")


def local_sources(live):
    package, script = ("sustained", "sustained") if live else ("benchmarks", "bench")
    paths = [f"scripts/{script}.sh", f"{package}/measure.py"]
    if live:
        paths.extend(["workspace.blood", "package.lock", "scripts/serial.sh"])
    for folder in ("pkg/core", package):
        paths.extend(str(p.relative_to(ROOT)) for p in (ROOT / folder).glob("*.blood")
                     if folder == "benchmarks" or not p.name.endswith("_tests.blood"))
    return paths


def rows(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        require(fields and len(fields) == len(set(fields)), f"{path.name} invalid header")
        for line, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f"{path.name}:{line} ragged row")
            for key, value in row.items():
                if key in ("profile", "engine"):
                    continue
                decimal = key.endswith(("_ms", "_pct")) or (key == "deliveries_s" and "ack_p99_ns" in fields)
                number = float(value) if decimal or path.name == "summary.csv" else int(value)
                require(isfinite(number) and number >= 0, f"{path.name}:{line} invalid {key}")
                row[key] = number
            yield row


def check_sample(r, name, live, line):
    for metric in ("admit" if live else "enqueue", "e2e"):
        ranks = (50, 95, 99, 999) if live else (50, 95, 99)
        values = [r[f"{metric}_p{rank}_ns"] for rank in ranks]
        require(values == sorted(values) and values[0] > 0, f"{line} invalid {metric} percentiles")
    if live:
        elapsed, done = r["elapsed_ns"], r["completed"]
        require(elapsed >= REQUESTED_MS * 1_000_000 and r["warmup_accepted"] > 0, f"{line} short window")
        require(r["payload_bytes"] == name and r["accepted"] == done > 0 and
                r["offers"] == done + r["full"] and
                r["full_pct"] == round(100 * r["full"] / r["offers"], 4), f"{line} invalid counts")
        require(r["blocked"] <= min(done, r["full"]) and
                r["longest_streak"] <= r["full"] and
                r["pauses"] * 16 <= r["full"] and r["pause_ns"] <= elapsed and
                r["child_ns"] >= elapsed + WARMUP_MS * 1_000_000 and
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


def verify(directory, size=None):
    live = size is not None
    meta = json.loads((directory / "environment.json").read_text())
    check_sources(local_sources(live), meta["source_sha256"])
    width = 2 if live else 4
    pin = re.search(r'\btoolchain:\s*"(\d+\.\d+\.\d+)"', (ROOT / "workspace.blood").read_text())
    require(pin and meta["blood"].startswith(f"blood {pin[1]} ") and meta["blood_threads"] == str(width),
            "wrong toolchain or Blood thread count")
    if live:
        engines = ["raw", "core", "reuse"]
        profiles, runs = [size], 6
        require(meta["payload_bytes"] == [size] and meta["runs"] == runs and
                meta["warmup_ms"] == WARMUP_MS and meta["requested_ms"] == REQUESTED_MS and
                meta["workers"] == 1 and meta["queue_capacity"] == 64 and
                len(set(meta["affinity"])) == 2 and
                meta["build"] == "blood --frozen build sustained.main --opt 3", "wrong live settings")
        require(re.fullmatch("[0-9a-f]{64}", meta["binary_sha256"]), "invalid binary_sha256")
    else:
        profiles, runs = list(BURSTS), 15
        require(meta["warmup_events"] == 1000 and meta["repeats"] == runs and
                meta["build_flags"] == "--frozen build benchmarks.main --opt 3", "wrong burst settings")
        engines = ["raw", "core"]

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
        print(f"  {p}  {core:,} Core deliveries/s • {core / rates[p, 'raw']:.1%} of raw")
        if live:
            reused = rates[p, "reuse"]
            print(f"  {p}  {reused:,} reuse deliveries/s • {reused / rates[p, 'raw']:.1%} of raw")
            for mode in ("core", "reuse"):
                compare_pairs(groups[p, mode], groups[p, "raw"], mode)
    if live:
        keys = ["binary_sha256", "blood", "clang", "cpu", "affinity", "os", "commit"]
        started = datetime.fromisoformat(meta["started_utc"])
        duration = timedelta(microseconds=sum(r["child_ns"] for r in samples) // 1000)
        return tuple(meta[k] for k in keys), started, started + duration


def broker(directory):
    paths = ["scripts/broker-measure.py", "scripts/broker-workspace.blood.in",
             "scripts/broker.sh", "pkg/rabbitmq/package.lock"]
    for folder in ("pkg/rabbitmq", "examples/rabbitmq_demo", "pkg/core"):
        paths.extend(str(p.relative_to(ROOT)) for p in (ROOT / folder).glob("*.blood"))
    lines = (directory / "sources.sha256").read_text().splitlines()
    require(len(lines) == len(paths), "wrong broker source count")
    check_sources(paths, {path: digest for digest, path in (line.split("  ", 1) for line in lines)})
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, help="live directory or one of its size subdirectories")
    parser.add_argument("--bursts", type=Path, help="burst results directory")
    parser.add_argument("--broker", type=Path, help="broker round-trip directory")
    args = parser.parse_args()
    if not (args.live or args.bursts or args.broker):
        parser.error("provide at least one results directory")
    jobs = []
    if args.live:
        if args.live.name in map(str, SIZES):
            jobs.append((args.live, int(args.live.name)))
        else:
            jobs.extend((args.live / str(n), n) for n in SIZES)
    if args.bursts:
        jobs.append((args.bursts, None))
    if args.broker:
        jobs.append((args.broker, "broker"))
    previous = None
    for directory, size in jobs:
        try:
            if size == "broker":
                broker(directory)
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
