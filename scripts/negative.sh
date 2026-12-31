#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bad"
cp -R pkg/core "$tmp/core"
echo 'Workspace { members: ["core", "bad"], toolchain: "0.0.28" }' > "$tmp/workspace.blood"
echo 'Package { name: "negative", caps: [.Scheduler, .Clock], deps: [Dep { name: "kinetiq", caps: [.Clock, .Scheduler] }] }' > "$tmp/bad/package.blood"
reject() {
    cp "tests/negative/$1.blood.in" "$tmp/bad/fixture.blood"
    if (cd "$tmp" && blood check) >"$tmp/output" 2>&1; then
        echo "Unexpectedly compiled: $1" >&2
        exit 1
    fi
    grep -q 'fixture.blood' "$tmp/output" && grep -Eq "$2" "$tmp/output" || {
        cat "$tmp/output" >&2
        exit 1
    }
    echo "Expected rejection: $1"
}
reject payload 'type_mismatch|argument_type'
reject portable 'trait_impl.*Portable'
reject leak 'linear_not_consumed'
reject provider 'service_wiring.*Shareable'
