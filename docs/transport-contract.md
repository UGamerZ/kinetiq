# Transport boundary

The portable unit is an owned `Envelope<T>` and the binding shape is `(Envelope<T>, str, u64) -> Outcome`. The ID, key, version, application timestamps and trace links survive attempts. The subscription ID and attempt number describe a delivery. `Delivery<T>` optionally adds a generation, delivery tag and redelivery flag.

[Pure dispatch](../pkg/core/transport.blood) checks mandatory metadata before calling the binding. An invalid event key, blank subscription ID, empty event ID or attempt zero returns `Malformed`. A well-formed key that differs from the expected key returns `UnsupportedSchema`. Each adapter must also enforce its own encoding limits and provenance before invocation. Core receives typed objects in memory, so no JSON work is required locally. The [RabbitMQ codec](../pkg/rabbitmq/codec.blood) owns the strict wire format.

| Operation | In memory | RabbitMQ |
|---|---|---|
| Publish | Queue admission receipt per route | Positional Confirmed, Unroutable, Rejected or Unknown for a bounded window |
| Receive | Competing scoped worker | Dedicated consumer channel with positive prefetch |
| Success | Release reservation | Manual ACK |
| Permanent or exhausted | Record failure and release | NACK without requeue and configured dead lettering |
| Cancelled | Release, external effect unknown | Close without ACK, possible redelivery |
| Process loss | Volatile work can disappear | Unacked work may be redelivered under broker availability assumptions |

An adapter chooses its own evidence and capability declarations. `local_capabilities()` identifies the volatile transport. `settlement` refuses stale generations. The AMQP client settles only inside the channel that received the message. Never persist a delivery tag for later settlement on a new connection. A disconnect before a confirm leaves ambiguity. Return Unknown and let the application choose its idempotency policy. See [the tested topology and failure path](rabbitmq.md).
