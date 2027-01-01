#!/usr/bin/env bash
# Rebuild the pre-review comparison without changing the active checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
version=reviewed
case ${1:-} in
    --original) version=original; shift ;;
    --prior) version=prior; shift ;;
esac
if [[ $# != 1 || $1 != /* || -e $1 ]]; then
    echo 'Expected one unused absolute output path for the comparison binary' >&2
    exit 2
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
root=$PWD
mkdir "$tmp/pkg"
cp -R pkg/core "$tmp/pkg/core"
cp -R sustained "$tmp/sustained"
cd "$tmp"
# First restore the files that changed after the serial measurements.
git init --quiet
git apply --include='pkg/core/*' "$root/benchmarks/results/rc30/restore.patch"
git apply --include='pkg/core/*' "$root/benchmarks/results/acceptance/restore.patch"
if [[ $version == prior ]]; then
    metadata="$root/benchmarks/results/acceptance/live/64/environment.json"
else
    git apply --include='pkg/core/*' "$root/benchmarks/results/serial/pre-gate-fixes.patch"
    git apply --include='pkg/core/*' --include='sustained/*' "$root/benchmarks/results/serial/measured-inputs.patch"
    patch -p1 --batch --fuzz=0 < "$root/benchmarks/results/serial/reviewed-core.patch"
    metadata="$root/benchmarks/results/live/64/environment.json"
    if [[ $version == original ]]; then
        patch -p1 --batch --fuzz=0 < "$root/benchmarks/results/live/previous-core.patch"
        metadata="$root/benchmarks/results/linux-x86_64/environment.json"
    fi
fi
python3 - "$metadata" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

hashes = json.loads(Path(sys.argv[1]).read_text())["source_sha256"]
expected = {k: v for k, v in hashes.items() if k.startswith("pkg/core/")}
found = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("pkg/core").glob("*.blood")
         if not p.name.endswith("_tests.blood")}
if found != expected:
    sys.exit("Comparison sources do not match the original measurements")
PY
echo 'Workspace { members: ["pkg/core", "sustained"], toolchain: "0.0.30" }' >workspace.blood
blood pkg lock
blood --frozen build sustained.main --opt 3 -o "$1"
