# ADR 0002 · Fail-fast admission
Use positive-capacity standard channels and one state lock to coordinate queue slots, the pending budget and close. An atomic all-subscriber transaction would couple slow receivers. Blocking sends can deadlock handler cycles. Instead, return ordered per-target receipts, keep the original envelope and allow addressed re-offers. Revisit lock granularity after measuring large payloads. Any alternative must preserve the global per-engine bound and the close boundary.

[ADR 0006](0006-admission-and-measurements.md) retains this admission boundary and separates worker accounting from it.
