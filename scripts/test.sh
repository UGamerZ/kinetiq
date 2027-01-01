#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export BLOOD_NO_VERDICT_CACHE=1
log=$(mktemp)
trap 'rm -f "$log"' EXIT
test_timeout=45
workspace_count=72
suite() {
    # A successful subset must not pass if the compiler stopped discovering a package.
    local minimum=$1
    shift
    echo "$PWD: blood --frozen test --timeout $test_timeout $*"
    blood --frozen test --timeout "$test_timeout" "$@" 2>&1 | tee "$log"
    local pattern='executed=([0-9]+) passed=([0-9]+) failed=0 skipped=0 refused=0'
    if [[ ! $(cat "$log") =~ $pattern ]] || (( BASH_REMATCH[1] < minimum || BASH_REMATCH[2] != BASH_REMATCH[1] )); then
        echo "Expected at least $minimum tests and all selected tests to pass" >&2
        exit 1
    fi
}
case "$#:${1-}" in
    0:) ;;
    1:--release)
        test_timeout=60
        suite "$workspace_count" --release --engine native
        exit 0
        ;;
    1:--guard)
        test_timeout=60
        suite "$workspace_count" --engine native --guard
        suite "$workspace_count" --engine native --guard=underflow
        exit 0
        ;;
    1:--model)
        cd model
        # A fresh runner has no local receipt for the locked verify package.
        # Fetch only during this step. Refuse lockfile changes before compiling.
        cp package.lock "$log"
        blood pkg fetch
        cmp "$log" package.lock
        blood --frozen check
        blood --frozen lint
        suite 4 --engine vm
        suite 4 --engine native
        exit 0
        ;;
    *)
        echo "usage: scripts/test.sh [--release|--guard|--model]" >&2
        exit 2
        ;;
esac

suite 20 --engine vm --tag pure
suite "$workspace_count" --engine native
for width in 1 2 4; do
    BLOOD_THREADS=$width suite 54 --engine native kinetiq_testing
done
(
    cd spikes/language
    blood --frozen check
    blood --frozen lint
    suite 5 --engine native --skip-tag sim
    suite 1 --engine vm --tag sim
)
(
    cd spikes/packaging
    blood --frozen check
    suite 1 --engine native
    blood --frozen run consumer.main
)
scripts/negative.sh
