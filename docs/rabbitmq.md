# RabbitMQ on loopback

The optional `hemoflux_rabbitmq` package uses AMQP 0-9-1. Use trusted test data on an isolated Linux host. The demo disables TLS and accepts only IPv4 loopback. Keep production credentials, real payloads and shared brokers out of this setup. See [security guidance](../SECURITY.md) and [adapter decisions](adr/0004-rabbitmq-gate.md).

## Run the demo and integration tests

Install [Blood 0.0.30 and Clang](packaging.md) and Python 3.10+. Run these commands from the repository root. A cold cache needs network access to fetch the locked packages.

| Command | What runs |
|---|---|
| `scripts/broker.sh --unit` | Adapter unit tests on the VM and native runtime. No broker, Erlang or Docker required. |
| `scripts/broker.sh` | Full suite with a pinned RabbitMQ 4.4.2 container. Requires local Docker at `/var/run/docker.sock`. |
| `scripts/broker.sh --local` | Same full suite with a temporary RabbitMQ process on the host. No Docker required. |

For `--local`, use the [generic UNIX distribution of RabbitMQ](https://www.rabbitmq.com/docs/install-generic-unix) and a compatible Erlang/OTP installation. Put RabbitMQ's `sbin` and Erlang's `bin` on `PATH`. Check that `rabbitmq-server`, `rabbitmqctl`, `rabbitmq-diagnostics`, `erl` and `epmd` resolve to those installations. Run as a regular user. The launcher must run the Erlang VM in the foreground and preserve its PID. Service managers and system service wrappers may change the user or PID.

The [script](../scripts/broker.sh) verifies the lockfile in a temporary workspace. Both full modes start a new node on a temporary loopback port and override `HEMOFLUX_AMQP_URL` for the test processes. The local mode gives the node its own storage, configuration, Erlang cookie and port mapper. It verifies the broker PID before injecting failures. The test programs run on the host in both modes.

Separate publisher and consumer processes exchange a typed order. Expect `Confirmation.Confirmed` followed by `generation=1 redelivered=false Disposition.Acked`. The tests also delete a test dead-letter queue, kill a test consumer, close connections and suspend the disposable broker. The script stops the node and removes its temporary workspace on exit. Use `scripts/broker.sh --check` to build without a broker or `scripts/broker.sh --bench` for the Docker [round-trip benchmark](benchmarks.md).

## Add the adapter to an application

Copy `pkg/core`, `pkg/rabbitmq` and `examples/rabbitmq_demo` into a fresh directory, preserving paths. Save the [workspace template](../scripts/broker-workspace.blood.in) there as `workspace.blood`. Move the copied [adapter lock](../pkg/rabbitmq/package.lock) to the workspace root as `package.lock`. Build the demo from that directory.

```sh
blood pkg fetch
blood --frozen check
blood --frozen build rabbitmq_demo.main --opt 2 -o ./demo
```

For a manual run, set `HEMOFLUX_AMQP_URL` to the same private loopback broker in both processes. The default is `amqp://127.0.0.1:35691`. Run `./demo publish` then `./demo consume`. The [demo](../examples/rabbitmq_demo/main.blood) redacts IDs containing characters outside ASCII letters, digits, dots, underscores and hyphens. Avoid logging raw errors, headers, payloads or configuration.

Follow the [demo manifest](../examples/rabbitmq_demo/package.blood) for grants. AMQP needs Clock, Fs, Net and Random. The TLS dependency requires Fs even when disabled. Core receives only Clock and Scheduler. The demo also needs Env and Stdio, and live tests need Env. No FFI grant is required.

## Configure routing and validation

- Call `declare_all` to validate a local set of subscriptions and reject duplicate IDs before declaring anything. Use `Subscription.declare` for one. The durable direct exchange `hemoflux.e.<domain.event>.v<version>` routes by event name to durable queues `hemoflux.q.<id>`. Give each subscription its own ID and schema. Reuse an ID only for competing consumers. Processes must coordinate schema migrations.
- Event names must pass Core validation and fit in 180 bytes. Subscription IDs use 1–180 ASCII letters, digits, dots, underscores or hyphens. Dots cannot be first, last or consecutive.
- Wire version 1 requires one UTF-8 JSON object with `wire_version`, `event_id`, `event_key`, `schema_version`, `timestamp_ms` and `payload`. The optional `correlation_id` and `causation_id` travel inside the envelope. The event ID must match the AMQP message ID and occupy 1–255 UTF-8 bytes.
- Derive `std.Json` and use `@std.Json(deny_unknown_fields)` for strict payloads. The [codec](../pkg/rabbitmq/codec.blood) rejects trailing values and unpaired surrogates. The publisher decodes every encoded body before sending the batch. Validate finite numbers separately because nullable fields can accept `null`.
- Set `Route.max_bytes` to 1–1,048,576 bytes for the complete JSON body. **Keep the broker's message limit at or below the client's `max_message_size`.** Otherwise the client can disconnect before the adapter can reject an oversized message.

## Upgrading existing queues

Hemoflux uses the prefixes `hemoflux.e.`, `hemoflux.q.` and `hemoflux.dead.`. Declaring the new topology does not move messages or bindings from a previous preview.

1. Pause publishers. Let the previous consumers drain their queues and confirm that both ready and unacknowledged counts reach zero. Inspect and retain any dead letters separately.
2. Stop the previous consumers. Update broker permissions, monitoring and both applications together. Declare the new exchanges, queues and bindings before publishing.
3. Start the new consumers and verify one test delivery per subscription. Resume publishers only after confirming routing. Retain the old queues until you have accounted for every delivery and any dead letters.

## Publish and interpret results

`capabilities()` advertises durable topology, publisher confirms and manual acknowledgements.

`publish` sends one persistent, mandatory event. `publish_window` sends a nonempty batch up to `Route.window` (1–64, default 1) on a dedicated channel. Each position has its own result. If using `open` directly, consume the window with `send` or close it. Limit concurrent windows in the application. One window can retain 64 MiB of encoded bodies plus client buffers, returns and application data.

| Result | Meaning |
|---|---|
| `Confirmed` | The broker acknowledged the publication without a mandatory return. Consumer processing is separate. |
| `Unroutable` | The broker returned the matching message. |
| `Rejected` | The item was unsent or the broker sent a NACK. Other queues may still have received it. |
| `Unknown` | Delivery remains possible. The adapter never resends automatically. |

`publish_configured` opens a connection per event. Missing configuration or connection failure yields `TransportError.Unavailable`. Set positive `timeout_ms` and `connection_timeout_ms` for all connections. A zero value yields `TransportError.Malformed` for configured publishing or `amqp.Error.Config` for `receive`.

## Consume and shut down

`receive<T>` manages reconnection. `consume_one<T>` uses your existing connection and generation. Each pull takes one delivery at a time. Its wait timeout covers waiting for a message only. A delivery arriving during consumer cancellation can still be processed. Long-lived `Subscription.subscribe` consumers use the configured prefetch. Limit concurrent pullers so `prefetch × concurrency ≤ capacity + concurrency`. Configure broker backlog limits separately.

**Make every handler invocation idempotent.** Retries keep the event ID. Redelivery can repeat a business effect and restart the attempt count at one. The redelivery flag appears only in the receipt after handling. ACK and application writes are separate operations.

- Success sends a manual ACK. Permanent failure, exhausted retries and invalid input send NACK without requeue. Capture the receipt for the specific failure reason. RabbitMQ records a generic rejection. Delivery to `hemoflux.dead.<id>` is best effort and can fail if the destination is unavailable.
- For shutdown, stop submitting pulls and wait for outstanding calls. Returning `Cancelled` leaves the delivery unacknowledged for redelivery. Scope cancellation wakes backoff waits. Cancellation during network I/O can raise an AMQP error and cannot undo settlement already underway.
- If the final channel check fails after settlement, the outcome is uncertain. The call returns an error. Start a separate pull to continue.
