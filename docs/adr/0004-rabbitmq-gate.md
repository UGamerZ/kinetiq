# ADR 0004 · Isolate the RabbitMQ adapter

**Accepted for local, single-node Linux experiments.** Keep Core independent of HTTP, storage, sockets, TLS and AMQP. Ship the broker code with its own manifest, lock, grants and CI job. The optional workspace combines the actual Core sources with the adapter and demo in a throwaway directory. This avoids resolving broker dependencies during local-only development. See [usage and limits](../rabbitmq.md).

## SP-07 evidence

The Blood 0.0.28 package catalog returned no first-party AMQP package. Reviewed [amqp.blood v0.2.0](https://github.com/infinitytmbots/amqp.blood/tree/bc7b6aa00649a130ac9950269734cf713ec6d738) at that exact revision. Its MIT license permits use and redistribution with the notice. The GitHub advisories page listed no published advisories at inspection. The upstream security policy explicitly cautions against production use. The client uses Blood's pinned MIT-licensed `tls` and `tls.io` packages. The demo uses `tls.Disabled` on IPv4 loopback. No optional AWS-LC FFI is granted. There was no need to implement AMQP, use an FFI client, or defer for missing client features.

With a disposable `rabbitmq:4.4.2` container bound to IPv4 loopback, the following commands ran in a separate directory.

```sh
git clone --branch v0.2.0 --depth 1 https://github.com/infinitytmbots/amqp.blood.git
cd amqp.blood
test "$(git rev-parse HEAD)" = bc7b6aa00649a130ac9950269734cf713ec6d738
blood check --frozen
BLOOD_JOBS=2 BLOOD_NO_VERDICT_CACHE=1 AMQP_TEST_URL=amqp://127.0.0.1:35691 \
  blood test --engine native --timeout 100 scenario_tests.blood live_tests.blood fault_tests.blood
```

The first upstream run refused four tests while Clang was unavailable. With Clang 19.1.7 loaded, the fresh run reported 27 passed, zero refused. Four upstream tests return early without special flags (memory alarm, TLS, server restart and consumer timeout). The other scenarios include actual mandatory returns, NACKs, prefetch, channel failures, a broken connection before ACK and recovery. Some upstream cases also exercise an in-memory fake. None of those fake results count towards the following acceptance checks.

## T16 evidence

The [hosted RabbitMQ run on 64cc3de](https://github.com/UGamerZ/kinetiq/actions/runs/53030098492) passed eight native Blood tests plus the process checks. The [next hosted run](https://github.com/UGamerZ/kinetiq/actions/runs/53032391154) also checked removal of the dead-letter destination. The expanded suite adds [nine pure contracts and five broker scenarios](../../pkg/rabbitmq/boundary_tests.blood). All 23 native tests, 9 VM tests and the process checks passed locally using `scripts/broker.sh` on Linux x86_64 with Blood 0.0.28, Docker 29.9.2 and RabbitMQ 4.4.2. The nine acceptance criteria below span both the native suite and the process checks.

| §6.4 | Local result | Evidence |
|---|---|---|
| 1 | Passed | Separate publisher and consumer processes transfer a typed order. Generation 1, redelivered false, Acked. |
| 2 | Passed | Both queues deliver the same 32 unique IDs and corresponding typed values exactly once in this run. Two consumers on the first split them 16 each. The second drains all 32 through the adapter. |
| 3 | Passed | Confirmed routable message, two mandatory returns sharing one event ID, NACK from reject-publish overflow, and Unknown after suspending the broker past the confirm deadline. After resume, the uncertain event arrives once. The queue ends with zero ready and zero unacked. A disabled destination reports Unavailable. |
| 4 | Passed | Kill this test's consumer after the handler marker and before ACK. Replacement reports redelivered true. |
| 5 | Passed | Retry twice with one event ID then succeed. Permanent and exhausted cases generate one dead letter each when the destination is available. The missing-destination check below establishes the limit of that guarantee. |
| 6 | Passed | Broker closes connections during handling. Recovery creates generation 2, redelivers and ACKs. A separate handler cancellation closes without ACK and the next channel redelivers. Settlement with the wrong generation fails. |
| 7 | Passed | Two competing consumers hold one each while 30 stay ready. Four windows of eight confirm successfully. A ninth offer in one window is refused before sending. |
| 8 | Passed | Malformed JSON, excess bytes, unknown key, wire version, extra fields, schema version and mismatched message ID produce seven DLQ entries and zero handler calls. Assert the exact failure class with otherwise valid properties. |
| 9 | Passed | The script stages a new workspace, verifies three locked dependencies, checks, lints, builds and runs against a new disposable broker. |

## Missing dead-letter destination

The [integration test](../../pkg/rabbitmq/integration_tests.blood) confirms publication of one event to `kinetiq.q.audit_dlx`. Each pull declares the destination before receiving the event, so the test deletes its own empty `kinetiq.dead.audit_dlx` inside the handler. The handler returns a permanent failure. The adapter reports `Nacked` after a single attempt. Recreating the destination leaves both queues empty.

[The harness](../../scripts/broker.sh) checks the broker state immediately after the native tests and again after the process checks. RabbitMQ 4.4.2 reports durable classic queues on the pinned image. In the healthy control, `kinetiq.dead.retry` retains two failures. In the missing-destination case, the recreated DLQ and its source have zero ready and zero unacknowledged messages on both checks. This evidence applies to the tested default queue type and broker settings. The adapter leaves queue type selection to RabbitMQ.

## Single-delivery pulls

A regression test reproduced unintended redelivery with eight messages and a prefetch of eight. The old pull processed one, closed its channel and returned the remaining unhandled items. The second pull failed the assertion that its message was new. Even with a prefetch of one, settling a message can grant the broker fresh credit before the channel closes.

Keep the larger credit for long-lived consumers. A scoped pull grants just one credit, waits for the broker to cancel the consumer and only then processes and settles the delivery on the still-open channel. If a message raced the timeout, the cancelled stream can contain at most that one buffered item. The regression test now observes one NACK, seven ACKs, no incidental redeliveries, an empty pull and no remaining consumers. This choice adds a round trip per pull but avoids requeuing unrelated work.

## Recovery boundaries

Use a fixed budget of six connection attempts per pull. The pinned client's general recovery loop can reset the retry counter after a slow failed connection. That behavior suits longer sessions but can keep a single pull alive indefinitely. The adapter counts attempts regardless of elapsed time and retains the client’s error classification.

In a live regression run, a broker disconnect during the handler went unnoticed until the check after ACK. That makes the settlement outcome ambiguous. For `receive` only, add a pre-settlement passive queue declaration to detect disconnection while still certain the channel has not sent ACK or NACK. When a failure follows a handler invocation, only a broker redelivery with the same encoded event can run the handler again on that pull. The adapter keeps one size-checked body for this comparison. A failure after the client accepts an ACK or NACK ends the call immediately because the broker may already have applied the settlement. Tests check the delay schedule and stopping point, the recovery decision after real ACK and NACK, and refusal to process a different redelivery carrying the same event ID. The process test exercises actual connection loss before ACK. The final barrier error is covered by the recovery decision test without a network cut at that precise instant.

## Consequences

Use RabbitMQ dead lettering via NACK without requeue for terminal failure. The precise failure reason is local to the returned receipt. The broker records a generic rejection in its death history. This avoids silently retrying application logic but leaves an availability gap if the dead-letter queue cannot accept the message. No stronger DLQ durability guarantee is implied by a successful test with a healthy destination. Confirmed publication and successful consumer settlement remain separate. Keep manual retry after an unknown publication outcome with the application. Revisit this choice before requiring durable failure storage, cluster recovery, untrusted inputs, remote TLS or production availability.
