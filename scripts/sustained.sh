#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$(mktemp -d)
trap 'if test -f "$dir/run"; then unlink "$dir/run"; fi; rmdir "$dir"' EXIT
blood --frozen build sustained.main --opt 3 -o "$dir/run"
python3 sustained/measure.py "$dir/run" "$@"
