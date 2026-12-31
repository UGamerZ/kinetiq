#!/usr/bin/env bash
# Reconstruct the benchmark inputs preceding the Git grants fix in a scratch copy.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/pkg" "$tmp/examples"
cp -R benchmarks sustained scripts package.lock "$tmp/"
cp -R pkg/{core,rabbitmq} "$tmp/pkg/"
cp -R examples/rabbitmq_demo "$tmp/examples/"
cd "$tmp"
data=benchmarks/results/serial
patch -p1 --batch --fuzz=0 < "$data/measured-inputs.patch"
python3 scripts/verify-results.py --live "$data/live" --bursts "$data/bursts" --broker "$data/rabbitmq"
sha256sum -c "$data/rabbitmq/sources.sha256"
