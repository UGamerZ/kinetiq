#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bad"
cp -R pkg/core "$tmp/core"
echo 'Workspace { members: ["core", "bad"], toolchain: "0.0.30" }' > "$tmp/workspace.blood"
echo 'Package { name: "negative", caps: [.Scheduler, .Clock], deps: [Dep { name: "hemoflux", caps: [.Clock, .Scheduler] }] }' > "$tmp/bad/package.blood"
reject() {
    cp "tests/negative/$1.blood.in" "$tmp/bad/fixture.blood"
    if (cd "$tmp" && blood check) >"$tmp/output" 2>&1; then
        echo "Unexpectedly compiled: $1" >&2
        exit 1
    fi
    # Match the diagnostic and its source together, even if Core also emits errors.
    grep -Eq "rejected ($2).*bad/fixture[.]blood:" "$tmp/output" || {
        echo "Unexpected diagnostic: $1" >&2
        cat "$tmp/output" >&2
        exit 1
    }
    echo "Expected rejection: $1"
}
reject payload '(type_mismatch|argument_type).*Envelope'
reject portable 'trait_impl.*Portable'
reject leak 'linear_not_consumed'
reject after_release 'use_after_move'
reject provider 'service_wiring.*Shareable'
reject handler_result 'type_mismatch.*Outcome.*Status'
reject binding_payload 'type_mismatch.*u64.*str'
reject binding_engine 'sealed_field_read.*app'
