#!/usr/bin/env bash
# T11. Exercise a single long-lived process, then compare cold heap profiles.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "${TMPDIR:-/tmp}/kinetiq-stress.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
export BLOOD_THREADS=4
blood --frozen build stress.main -o "$tmp/stress"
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
