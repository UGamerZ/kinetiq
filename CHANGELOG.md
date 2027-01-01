# Changelog

## 0.1.0 — release candidate, unreleased

- Added typed envelopes, stable versioned routes and immutable subscription settings.
- Added bounded local queues, fail-fast per-subscription receipts and addressed publication.
- Added competing workers, limited exponential retry, terminal failure capture, observer layers and cooperative shutdown.
- Added test fixtures, a bounded interleaving model, native memory stress and raw-channel performance measurements.
- Added the optional RabbitMQ transport with strict envelopes, bounded confirms, manual settlement, dead lettering and reconnection.
- Added runnable fan-out, two-stage order and telemetry examples, a private two-process broker demo and Linux/macOS CI.

### Candidate review

- Fixed attempt deadline polling on a saturated pool, pre-epoch time conversion and diagnostic field escaping.
- Verified test execution per case, guarded against missing release files and checked broker message limits against the AMQP client.
- Repeated all benchmark workloads, profiled two short cases below the reference and recorded the extended lifetime stress run on Blood 0.0.30.

- Pinned Blood 0.0.30 for the compiler ownership and stack-probe fixes and refreshed the matching model and TLS packages. Arm64 builds now require Clang 18+ or Apple Clang 17+.

- Added bounded publisher-side reclamation of settled copies and verification under concurrent publication, shutdown and cancellation.
- Preserved individual RabbitMQ returns and resolved confirms when a batch is interrupted. Refused disabled connection and RPC timeouts.
- Stopped retrying deliveries after scope cancellation and made backoff interruptible. Added redelivery tests on a real broker.
- Rejected invalid surrogate escapes and non-decodable typed JSON before sending the first batch item. Redacted unsafe event IDs in the demo.
- Added Linux arm64 CI and the previous candidate as a fourth executable in the full performance comparison.

### Serial validation

- Added cross-engine topology checks, caller-owned publication results and independent worker counters.
- Closed admission on parent cancellation and prevented a late handler start after a synchronous observer.
- Bounded reconnect attempts and guarded uncertain broker settlements.
- Rejected malformed delivery metadata before transport dispatch and checked the complete retry and failure notification sequence.
- Added sequential performance runs, scheduler diagnostics and an [allocator sensitivity experiment](docs/adr/0008-allocator-sensitivity.md) with a below-target 16 KiB replication.

### Acceptance checks

- Compared 1,500 admission sequences with a reference FIFO model and added concurrent starts, stops, competing runners and nested publication under overload.
- Published [fresh serial measurements](docs/acceptance-benchmarks.md) with the recorded revision and digests, including results below the optimization reference.
- Added memory guards, focused fault injection, telemetry overflow tests and broker boundary cases including mixed confirms and partial routing.
- Fixed cold installs of the admission model and verified Git dependency restore in a second empty cache.
- Closed unmatched routes during shutdown and checked interruption of a scheduled retry from another task.
- Tested RabbitMQ dead lettering with the destination missing. Checked the queue type, durability and outstanding messages on the broker.

### Pre-release review

- Fixed a race in which a handler could report success after the drain deadline if the alarm task had not run.
- Separated publisher locking from worker progress and kept queue and pending accounting consistent under concurrent inspection.
- Added live, fixed-capacity measurements against both raw Channel and the previous Core. Retained the original burst data.
- Prevented one-shot RabbitMQ consumers from receiving extra deliveries while settling and closing.
- Expanded lifecycle, histogram and broker tests. Both broker queues are now checked for every expected event ID.

See [acceptance evidence and pending checks](docs/release-notes.md). The MIT license proposal awaits owner approval.
