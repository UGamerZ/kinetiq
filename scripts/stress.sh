#!/usr/bin/env bash
# T11. Run lifecycle and heap checks or record an extended RSS series.
set -euo pipefail
if (( $# )) && [[ $# != 2 || $1 != --extended || -z ${2-} ]]; then
    echo "usage: scripts/stress.sh [--extended OUTPUT.csv]" >&2
    exit 2
fi
if (( $# )); then
    output=$2
    if [[ $output != /* ]]; then output="$PWD/$output"; fi
    if [[ -e $output || -L $output ]]; then
        echo "Choose a new file for the RSS samples: $output" >&2
        exit 1
    fi
fi
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "${TMPDIR:-/tmp}/hemoflux-stress.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
export BLOOD_THREADS=4
blood --frozen build stress.main -o "$tmp/stress"
if (( $# )); then
    python3 - "$tmp/stress" "$output" <<'PY'
import csv
import subprocess
import sys

binary, output = sys.argv[1:]
cycles = 9984
samples = range(128, cycles + 1, 128)
completed = cycles * 16
series = []
for run in range(1, 4):
    result = subprocess.run([binary, str(cycles), "rss"], check=True, stdout=subprocess.PIPE, text=True)
    rows = result.stdout.splitlines()
    if len(rows) != len(samples) + 1 or rows[-1] != f"completed {completed} deliveries":
        sys.exit(f"Process {run} expected {len(samples)} RSS samples and {completed} completions")
    values = []
    for cycle, row in zip(samples, rows):
        count, _, rss = row.partition(",")
        if count != str(cycle) or not rss.isascii() or not rss.isdecimal() or int(rss) <= 0:
            sys.exit(f"Process {run} expected cycle {cycle} and a positive RSS, got {row!r}")
        values.append(int(rss))
    series.append(values)
    print(f"Process {run} completed {completed} deliveries in {cycles} cycles", flush=True)

with open(output, "x", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["cycles", "rss_1_bytes", "rss_2_bytes", "rss_3_bytes"])
    writer.writerows(zip(samples, *series))
print(f"Recorded {len(samples) * len(series)} RSS samples and verified {completed * len(series)} deliveries")
PY
    exit 0
fi
for run in 1 2 3; do
    echo "process $run: cycles,rss_bytes"
    "$tmp/stress" 1024 rss > "$tmp/rss"
    cat "$tmp/rss"
    awk -F, 'NF == 2 && $2 > 0 && $2 ~ /^[0-9]+$/ {n++} END {exit n != 8}' "$tmp/rss"
    grep -qx 'completed 16384 deliveries' "$tmp/rss"
done
echo 'cycles,peak_live_bytes,exit_live_count,exit_live_bytes,dropped'
for cycles in 64 256 1024; do
    blood --frozen --json profile stress.main --heap-live --runs 1 --warmup 0 -- "$cycles" > "$tmp/profile.json" || {
        status=$?
        cat "$tmp/profile.json" >&2
        exit "$status"
    }
    python3 - "$tmp/profile.json" "$cycles" <<'PY'
import json
import sys

with open(sys.argv[1]) as raw:
    result = json.load(raw)
if not result["ok"] or result["target"]["entry"] != "stress.main":
    sys.exit("Expected a successful profile of stress.main")
runs = result["summary"]["run_results"]
if len(runs) != 1 or runs[0]["exit_code"] != 0 or runs[0]["signal"] is not None:
    sys.exit("Expected one clean native execution")
heap = result["heap_live"]
print(sys.argv[2], heap["peak_bytes"], heap["live_count"], heap["live_bytes"], heap["dropped"], sep=",")
if (heap["peak_bytes"] <= 0 or heap["incomplete"] or heap["overflow_count"]
        or heap["overflow_bytes"] or heap["dropped"] != 0):
    sys.exit("Incomplete heap trace")
if heap["live_count"] != 0 or heap["live_bytes"] != 0:
    sys.exit(f"Retained allocations at exit: {heap['sites']}")
PY
done
