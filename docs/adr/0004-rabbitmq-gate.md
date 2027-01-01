# ADR 0004 · Isolate the RabbitMQ adapter

**Accepted for single-node Linux loopback experiments.** The adapter has its own [manifest](../../pkg/rabbitmq/package.blood), [lock](../../pkg/rabbitmq/package.lock), workspace and [integration workflow](../../.github/workflows/broker.yml). Core users can build without AMQP, TLS or network grants. See the [user guide](../rabbitmq.md) for setup and API limits.

## SP-07 client and security

Use the pinned MIT-licensed [amqp.blood 0.2.0](https://github.com/infinitytmbots/amqp.blood/tree/bc7b6aa00649a130ac9950269734cf713ec6d738) client. It supports publisher confirms, mandatory returns, manual ACK/NACK and prefetch. The adapter owns bounded reconnects. The demo uses `tls.Disabled` on loopback with test data. Remote use would require an independently audited TLS backend or authenticated proxy, certificate and hostname verification, secret handling and separate integration tests. Clusters, restart durability and exactly-once execution are outside this decision.

## Delivery decisions

- **Partial confirmations.** Each [publisher window](../../pkg/rabbitmq/publisher.blood) owns a channel. Match returns by position, AMQP message ID and exact body so repeated IDs remain distinguishable. After a failed wait, snapshot pending tags before draining returns. A late ACK could otherwise hide an unread return. Preserve matching returns and leave unresolved attempts `Unknown`.
- **One delivery per pull.** The [consumer](../../pkg/rabbitmq/consumer.blood) requests one credit and waits for broker cancellation before invoking the handler. This keeps settlement from releasing another delivery onto a closing channel. Scope cancellation interrupts retries and leaves unsettled work available for redelivery.
- **Reconnect.** `receive` allows six connection attempts with delays of 100, 200, 400, 800 and 1,600 ms. Each connection restores topology, prefetch and consumer with a fresh generation. Never reuse delivery tags. A passive queue check probes connectivity before settlement. Recovery after handling requires a redelivery with identical wire bytes. Once the client accepts ACK or NACK, a failed final check propagates the error without replay.
- **Dead lettering.** Reject terminal failures without requeue. The default exchange forwards to the subscription's dead-letter queue. On durable classic queues, deleting that destination can lose the rejected message even when the caller receives `Nacked`. Persist detailed failure information separately when required.

## T16 acceptance checks

Run [`scripts/broker.sh`](../../scripts/broker.sh) from the repository root. The harness runs pure VM checks, native tests against a disposable RabbitMQ node and separate process checks. Docker is the default. With [`--local`](../rabbitmq.md), the same checks use a temporary host process.

| Case | Required behavior |
|---|---|
| 1 | Separate publisher and consumer processes exchange and acknowledge a typed order. |
| 2 | [Two subscriptions](../../tests/rabbitmq/integration_tests.blood) receive the same IDs. Competing consumers split one queue. |
| 3 | [Publisher checks](../../tests/rabbitmq/publisher_tests.blood) distinguish confirms, mandatory returns, NACKs and uncertain outcomes. Suspending the broker forces a timeout without automatic resend. |
| 4 | Killing a consumer during handling causes redelivery before a replacement acknowledges the order. |
| 5 | Retry keeps the event ID and stops at the configured limit. Permanent and exhausted failures follow the dead-letter policy. |
| 6 | Disconnect and [cancellation](../../tests/rabbitmq/cancellation_tests.blood) release unacknowledged work. Recovery uses a fresh generation and refuses stale settlement. |
| 7 | [Boundary tests](../../tests/rabbitmq/boundary_tests.blood) enforce prefetch credit and the configured publication window under load. |
| 8 | The broker limit fits the client. Malformed [Unicode](../../tests/rabbitmq/unicode_tests.blood), invalid JSON, oversized bodies, unknown schemas and bad metadata bypass the handler and are rejected without requeue. |
| 9 | A clean workspace fetches locked dependencies, verifies the unchanged lock, checks, lints and builds the demo before integration tests. |
