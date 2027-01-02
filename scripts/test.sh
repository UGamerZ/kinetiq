#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
scripts=$PWD/scripts
test_timeout=45
pure_count=24
suite() {
    local minimum=$1
    shift
    python3 "$scripts/blood_suite.py" --minimum "$minimum" --timeout "$test_timeout" "$@"
}
native_suite() (
    suite 87 "$1"

    # Reclamation tests inspect private queues. Give them access only in this copy.
    local stage
    stage=$(mktemp -d)
    trap 'rm -rf -- "$stage"' EXIT
    cp -R pkg/core "$stage/core"
    cp tests/internal/*_tests.blood "$stage/core/"
    cp package.lock "$stage/"
    cd "$stage"
    echo 'Workspace { members: ["core"], toolchain: "0.0.30" }' > workspace.blood
    blood --frozen lint
    suite 5 "$1"
)
case "$#:${1-}" in
    0:) python3 "$scripts/test_blood_suite.py" ;;
    1:--unit)
        suite "$pure_count" vm --tag pure
        suite "$pure_count" native --tag pure
        suite 7 native --tag native_unit
        exit 0
        ;;
    1:--release)
        test_timeout=60
        native_suite release
        exit 0
        ;;
    1:--guard)
        test_timeout=60
        native_suite guard
        native_suite underflow
        exit 0
        ;;
    1:--model)
        cd model
        # A fresh runner has no local receipt for the locked verify package.
        # Fetch only during this step. Refuse lockfile changes before compiling.
        original_lock=$(mktemp)
        trap 'rm -f "$original_lock"' EXIT
        cp package.lock "$original_lock"
        blood pkg fetch
        cmp "$original_lock" package.lock
        blood --frozen check
        blood --frozen lint
        suite 4 vm
        suite 4 native
        exit 0
        ;;
    *)
        echo "usage: scripts/test.sh [--unit|--release|--guard|--model]" >&2
        exit 2
        ;;
esac

suite "$pure_count" vm --tag pure
native_suite native
for width in 1 2 4; do
    BLOOD_THREADS=$width suite 79 native tests/core
done
(
    cd spikes/language
    blood --frozen check
    blood --frozen lint
    suite 5 native --skip-tag sim
    suite 1 vm --tag sim
)
(
    cd spikes/packaging
    blood --frozen check
    suite 1 native
    blood --frozen run consumer.main
)
scripts/negative.sh
