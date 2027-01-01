#!/usr/bin/env bash
# One foreground workload at a time. Run only on an otherwise idle test host.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 || -e $1 ]]; then
    echo "usage: KINETIQ_CPUS=3,4 scripts/serial.sh NEW_RESULTS_DIRECTORY" >&2
    exit 2
fi
pair=${KINETIQ_CPUS:?Set KINETIQ_CPUS to two available logical CPUs, for example 3,4}
taskset -c "$pair" python3 -c 'import os, sys
if len(os.sched_getaffinity(0)) != 2: sys.exit("Exactly two CPUs are required")'
mkdir -p "$1"
out=$(cd "$1" && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export BLOOD_JOBS=1
export BLOOD_NO_VERDICT_CACHE=1
scripts/build-previous.sh --original "$tmp/original"
scripts/build-previous.sh "$tmp/reviewed"
scripts/build-previous.sh --prior "$tmp/prior"
blood --frozen build sustained.main --opt 3 -o "$tmp/current"
blood --frozen build benchmarks.main --opt 3 -o "$tmp/bursts"

for size in 64 1024 16384; do
    BLOOD_THREADS=2 taskset -c "$pair" python3 sustained/measure.py "$tmp/current" \
        --runs 6 --prior "$tmp/prior" --before "$tmp/reviewed" --original "$tmp/original" --bytes "$size" --output "$out/live/$size"
done

BLOOD_THREADS=4 python3 benchmarks/measure.py "$tmp/bursts" --output "$out/bursts"
mkdir "$out/rabbitmq"
taskset -c "$pair" scripts/broker.sh --bench | tee "$tmp/broker.log"
awk '/^trial,events,/{keep=1} /^deliveries\/s median/{keep=0} keep' "$tmp/broker.log" > "$out/rabbitmq/roundtrips.csv"
sha256sum scripts/broker-measure.py scripts/broker-workspace.blood.in scripts/broker.sh \
    pkg/rabbitmq/*.blood pkg/rabbitmq/package.lock examples/rabbitmq_demo/*.blood \
    pkg/core/*.blood > "$out/rabbitmq/sources.sha256"
python3 scripts/verify-results.py --live "$out/live" --bursts "$out/bursts" --broker "$out/rabbitmq"
