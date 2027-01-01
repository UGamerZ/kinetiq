#!/usr/bin/env bash
# Check the source distribution before running the build and evidence checks.
set -euo pipefail
cd "$(dirname "$0")/.."

required=(
    README.md LICENSE SECURITY.md CONTRIBUTING.md CHANGELOG.md AGENTS.md
    .github/ISSUE_TEMPLATE/bug.md .github/ISSUE_TEMPLATE/proposal.md
    docs/spec-v0.1.0.md docs/implementation-plan.md docs/progress.md
    docs/release-notes.md docs/compatibility.md docs/packaging.md
    docs/quickstart.md docs/api.md docs/architecture.md docs/semantics.md
    docs/transport-contract.md docs/rabbitmq.md docs/spikes.md docs/testing.md
    docs/stress.md docs/benchmarks.md docs/sustained.md
    docs/acceptance-benchmarks.md docs/rc-benchmarks.md docs/rc30-benchmarks.md
    docs/adr/0001-static-handler-bindings.md docs/adr/0002-backpressure.md
    docs/adr/0003-delivery-semantics.md docs/adr/0004-rabbitmq-gate.md
    docs/adr/0005-benchmark-method.md docs/adr/0006-admission-and-measurements.md
    docs/adr/0007-serial-qa.md docs/adr/0008-allocator-sensitivity.md
    docs/adr/0009-deferred-destruction.md docs/adr/0010-burst-variance.md
    docs/adr/0011-blood-0030.md

    # T13 publish/stop tests and T14 independent consumer.
    pkg/testing/lifecycle_tests.blood pkg/testing/cancellation_tests.blood
    workspace.blood package.lock pkg/core/package.blood scripts/external.sh
    examples/{hello_events,telemetry_pipeline,order_pipeline,rabbitmq_demo}/{package,main}.blood
    pkg/rabbitmq/package.blood pkg/rabbitmq/package.lock scripts/broker-workspace.blood.in

    # scripts/check-recordings.sh separately checks hashes and measurement values.
    docs/review-benchmarks.md docs/adr/0012-paused-consumer.md
    benchmarks/results/review/recordings.sha256
    benchmarks/results/review/{live/64,live/1024,live/16384,bursts,repeat,saturation}/{environment.json,samples.csv,summary.csv}
    benchmarks/results/review/rabbitmq/{roundtrips.csv,sources.sha256}
    benchmarks/results/rc30/recordings.sha256
    benchmarks/results/rc30/{live/64,live/1024,live/16384,bursts,repeat}/{environment.json,samples.csv,summary.csv}
    benchmarks/results/rc30/rabbitmq/{roundtrips.csv,sources.sha256}
)

status=0
for file in "${required[@]}"; do
    if [[ ! -f "$file" || ! -s "$file" ]]; then
        printf 'Missing or empty release file: %s\n' "$file" >&2
        status=1
    fi
done
exit "$status"
