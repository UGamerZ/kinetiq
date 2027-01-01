# Changelog

## 0.1.0 — release candidate, unreleased

- Added typed envelopes, stable versioned routes and immutable subscription settings.
- Added `kinetiq.binding.on` for one local handler with a scoped publisher and automatic shutdown.
- Added bounded local queues, fail-fast per-subscription receipts and addressed publication.
- Added competing workers, limited exponential retry, terminal failure capture, observer layers and cooperative shutdown.
- Added test fixtures, a bounded interleaving model, native memory stress and raw-channel performance measurements.
- Added the optional RabbitMQ transport with strict envelopes, bounded confirms, manual settlement, dead lettering and reconnection.
- Added runnable fan-out, two-stage order and telemetry examples, a private two-process broker demo and Linux/macOS CI.

See the [release notes](docs/release-notes.md) for compatibility and known limitations.
