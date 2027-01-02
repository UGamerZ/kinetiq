#!/usr/bin/env bash
# Check the source distribution without depending on local measurements.
set -euo pipefail
cd "$(dirname "$0")/.."

required=(
    README.md LICENSE SECURITY.md CONTRIBUTING.md CHANGELOG.md AGENTS.md
    .github/ISSUE_TEMPLATE/bug.md .github/ISSUE_TEMPLATE/proposal.md
    docs/hemoflux.svg docs/spec-v0.1.0.md docs/implementation-plan.md docs/progress.md
    docs/release-notes.md docs/compatibility.md docs/packaging.md
    docs/quickstart.md docs/api.md docs/architecture.md docs/semantics.md
    docs/transport-contract.md docs/rabbitmq.md docs/spikes.md docs/testing.md
    docs/stress.md docs/benchmarks.md
    docs/adr/0001-static-handler-bindings.md docs/adr/0002-backpressure.md
    docs/adr/0003-delivery-semantics.md docs/adr/0004-rabbitmq-gate.md
    docs/adr/0005-benchmark-method.md

    # T13 publish/stop tests and T14 independent consumer.
    tests/core/{package,lifecycle_tests,cancellation_tests,binding_tests,binding_lifecycle_tests}.blood
    tests/negative/{binding_payload,binding_engine}.blood.in
    tests/diagnostics/{package,buffer_tests}.blood tests/internal/reclaim_tests.blood
    tests/rabbitmq/integration_tests.blood
    workspace.blood package.lock pkg/core/{package,binding}.blood scripts/external.sh
    examples/{hello_events,telemetry_pipeline,order_pipeline,compact_binding,rabbitmq_demo}/{package,main}.blood
    pkg/rabbitmq/package.blood pkg/rabbitmq/package.lock scripts/broker-workspace.blood.in

    # The benchmark harness verifies the results it generates.
    {benchmarks,sustained}/{main.blood,package.blood,measure.py}
    scripts/{bench.sh,sustained.sh,serial.sh,verify-results.py,broker-measure.py}
)

status=0
for file in "${required[@]}"; do
    if [[ ! -f "$file" || ! -s "$file" ]]; then
        printf 'Missing or empty release file: %s\n' "$file" >&2
        status=1
    fi
done

# Blood downloads every source file in the selected package, including tests.
while IFS= read -r -d '' file; do
    case ${file##*/} in
        *_tests.blood|*_spec.blood|tests.blood|*.blood.in) ;;
        *) grep -Eq '^[[:space:]]*test[[:space:]]+"' "$file" || continue ;;
    esac
    printf 'Move test code out of the distributed package: %s\n' "$file" >&2
    status=1
done < <(find pkg -type f \( -name '*.blood' -o -name '*.blood.in' \) -print0)
exit "$status"
