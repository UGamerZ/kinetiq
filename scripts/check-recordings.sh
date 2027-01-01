#!/usr/bin/env bash
# Restore historical inputs in a throwaway copy, including in a source archive.
set -euo pipefail
cd "$(dirname "$0")/.."
data=benchmarks/results/serial
verify_hashes() {
    if command -v sha256sum >/dev/null; then
        sha256sum -c "$1"
    else
        shasum -a 256 -c "$1"
    fi
}
review=benchmarks/results/review
verify_hashes "$review/recordings.sha256"
python3 scripts/verify-results.py --live "$review/live" --bursts "$review/bursts" \
    --broker "$review/rabbitmq" --repeat "$review/repeat" \
    --repeat-saturation "$review/saturation" --phases "$review/profiles"
verify_hashes "$review/rabbitmq/sources.sha256"
verify_hashes benchmarks/results/stress/blood-0.0.30.sha256
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/pkg" "$tmp/examples"
cp -R benchmarks sustained scripts package.lock "$tmp/"
cp -R pkg/{core,rabbitmq} "$tmp/pkg/"
cp -R examples/rabbitmq_demo "$tmp/examples/"
cd "$tmp"
git init --quiet
git apply benchmarks/results/rc30/restore.patch
candidate=benchmarks/results/rc30
verify_hashes "$candidate/recordings.sha256"
python3 scripts/verify-results.py --live "$candidate/live" --bursts "$candidate/bursts" \
    --broker "$candidate/rabbitmq" --repeat "$candidate/repeat"
verify_hashes "$candidate/rabbitmq/sources.sha256"
git apply benchmarks/results/rc/toolchain.patch
current=benchmarks/results/rc
verify_hashes "$current/recordings.sha256"
python3 scripts/verify-results.py --live "$current/live" --bursts "$current/bursts" \
    --broker "$current/rabbitmq" --repeat "$current/repeat"
python3 scripts/verify-results.py --repeat "$current/recheck"
verify_hashes "$current/rabbitmq/sources.sha256"
git apply benchmarks/results/acceptance/restore.patch
latest=benchmarks/results/acceptance
verify_hashes "$latest/recordings.sha256"
python3 scripts/verify-results.py --live "$latest/live" --bursts "$latest/bursts" --broker "$latest/rabbitmq"
verify_hashes "$latest/rabbitmq/sources.sha256"
git apply "$data/pre-gate-fixes.patch"
python3 scripts/verify-results.py --broker "$data/validated-broker" --allocator benchmarks/results/allocator
verify_hashes "$data/validated-broker/sources.sha256"
git apply "$data/measured-inputs.patch"
python3 scripts/verify-results.py --live "$data/live" --bursts "$data/bursts" --broker "$data/rabbitmq"
verify_hashes "$data/rabbitmq/sources.sha256"
