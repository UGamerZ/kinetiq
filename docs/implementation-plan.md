# v0.1.0 checkpoints
- [x] A / M0 — pin Blood, verify SP-01..06 and diagnostic fixtures before API freeze.
- [x] B / M1 ← M0 — typed routing FR-01/02/04, T01/02/05/10.
- [x] B / M2 ← M1 — bounded execution and lifecycle FR-03/05/08, T03/04/08/09/11/13/15.
- [x] B / M3 ← M2 — retry, sink, hooks and metrics FR-06/07/09/10, T06/07/12.
- [x] C / M4 ← M3 — transport and test support FR-11/12, external import T14.
- [x] C / M5 local — examples, streaming and burst comparisons, docs, CI configuration and fresh native repeats.
- [x] C / local package — build a standalone Git dependency from a fresh shallow clone and verify the resolved commit and grants.
- [x] C / release matrix — run hosted CI including Apple silicon and validate upstream HTTPS installation on the reviewed revision.
- [x] D / M6 ← M4 — SP-07 and T16, ship adapter only if all nine broker scenarios pass.
- [x] Owner decision — keep the release candidate. Defer license adoption, the public tag and publication.
- [x] Core API — include the [single-handler shorthand](api.md#single-handler-binding) in `pkg/core` and verify [the example](../examples/compact_binding/main.blood) in a standalone consumer.
- [ ] E — complete release acceptance with the hosted matrix, actual tag import, license decision and owner sign-off.

## Backlog

These items are outside the v0.1.0 release gates. No release date is assigned.

- [ ] Add optional handler decorators when Blood supports user-defined function attributes with compile-time binding generation. Generate a typed subscription and bind the annotated function at compile time. Invoke it on delivery. Preserve explicit `open` and `serve`. Check event name and version, stable subscription ID, concurrency, queue capacity, retry count and timeout against the equivalent explicit configuration. Test invalid payloads, duplicate IDs and non-shareable services. Follow [ADR 0001](adr/0001-static-handler-bindings.md).
- [ ] Evaluate Kafka and NATS adapters independently. Specify delivery guarantees, recovery and integration tests for each transport before implementation. Both are [P2](spec-v0.1.0.md#11-приоритеты).
