#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
blood --version
blood --frozen check
blood --frozen lint
for app in hello_events telemetry_pipeline order_pipeline compact_binding; do
    blood --frozen build "$app.main" -o "$tmp/$app"
    "$tmp/$app" | tee "$tmp/$app.out"
done
grep -Fxq 'orders.created: 2 deliveries completed' "$tmp/hello_events.out"
grep -Fxq 'accepted=5 rejected=3 completed=4 retries=1 failed=1' "$tmp/telemetry_pipeline.out"
grep -Fxq '4 orders, 4 invoices, 2500 cents' "$tmp/order_pipeline.out"
grep -Fxq 'completed=1 attempts=2 retries=1' "$tmp/compact_binding.out"
