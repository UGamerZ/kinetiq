# Loopback RabbitMQ adapter

The optional `kinetiq_rabbitmq` Blood package uses AMQP 0-9-1. Run it only with test data on an isolated Docker host. [ADR 0004](adr/0004-rabbitmq-gate.md) records the client audit, nine local acceptance checks and limitations.

## Run the demo

From the repository root with Blood 0.0.30 and Clang on PATH, run the following on Linux with a local Docker socket at `/var/run/docker.sock`.

```sh
scripts/broker.sh
```

The script stages an isolated workspace, fetches three locked packages and checks the lockfile against the original. It builds the example and starts a new RabbitMQ 4.4.2 container on a dynamically allocated IPv4 loopback port. It runs 13 pure checks on the VM and 37 native tests, including those same 13 checks. It then invokes `./demo publish` and `./demo consume` in **separate processes**. Expect `Confirmation.Confirmed`, then `generation=1 redelivered=false Disposition.Acked`.

The demo prints an event ID only if it consists entirely of ASCII letters, digits, dots, underscores or hyphens. For any other ID the consumer prints `[redacted]` and processes the original value. The script checks the output with a newline and a terminal escape in the same ID. This display rule applies only to the demo.

The script deliberately removes one test dead-letter queue, kills a test consumer, closes connections and suspends the test broker. It targets only its own temporary processes and container. The container and staging directory are removed on exit. Use `scripts/broker.sh --check` for compilation without Docker.

### Add the adapter to an application

Use [the workspace template](../scripts/broker-workspace.blood.in) and [the demo manifest](../examples/rabbitmq_demo/package.blood) as the tested local layout. Copy `pkg/core`, `pkg/rabbitmq` and `examples/rabbitmq_demo` into a new directory preserving their paths. Put the workspace template at `workspace.blood` in that directory and move the adapter's `package.lock` to its root. Run `blood pkg fetch`, `blood --frozen check`, then `blood --frozen build rabbitmq_demo.main --opt 2 -o ./demo`. The two process commands above use the same disposable broker. Set `KINETIQ_AMQP_URL` in each process to that broker's private loopback address. The demo defaults to `amqp://127.0.0.1:35691`. Do not use a shared broker or live account.

The adapter and client require Clock, Fs, Net and Random. The adapter also passes Scheduler to Core. Fs is required by the client's TLS dependency even with TLS disabled. Env and Stdio are granted separately to the application, and Env to live tests. The Core manifest is unchanged. No FFI grant is needed. The optional setup uses the client's source revision and hashes in [the broker lock](../pkg/rabbitmq/package.lock).

## Delivery protocol

### Routing and wire format

- A durable direct exchange `kinetiq.e.<domain.event>.v<version>` routes on the full event key. Use `declare_all` to reject duplicate subscription IDs and invalid configuration before making any declarations, or `Subscription.declare` for one subscription. No registry checks declarations by other processes. Each globally unique ID owns a durable queue `kinetiq.q.<id>` and a durable failure queue `kinetiq.dead.<id>`. Reuse the same ID for competing consumers only. Provision one schema per subscription and use a new ID or migrate topology explicitly when changing schema. Subscription IDs are 1–180 bytes of ASCII letters, digits, dots, underscores or hyphens. Dots cannot be leading, trailing or consecutive. Event key names must pass Core validation and fit in 180 bytes.
- Wire version 1 is a strict JSON object with `wire_version`, `event_id`, `event_key`, `schema_version`, `timestamp_ms`, optional `correlation_id` and `causation_id`, and `payload`. Derive `std.Json` on the payload and set `@std.Json(deny_unknown_fields)` for strict payload validation. Application IDs are nonempty and at most 255 UTF-8 bytes. The AMQP message ID must agree. The AMQP correlation property matches returns to positions inside one batch. Application correlation travels in the envelope.
- The [codec](../pkg/rabbitmq/codec.blood) accepts one UTF-8 JSON document with optional surrounding whitespace. Invalid UTF-8, unpaired surrogate escapes and trailing values fail with `Invalid.Json`. A valid surrogate pair, an escaped literal backslash and an actual U+FFFD character retain their meaning.
- Before sending any message in a batch, the publisher decodes each encoded body as its declared type. For example, a non-finite float that Blood serializes as `null` fails a required numeric field and prevents the whole batch from being sent. This checks readability only. A nullable field can accept `null`, so validate finite values in the application when the distinction matters.
- The encoded JSON byte cap is configurable from 1 to 1,048,576. The adapter enforces this after encoding and before decoding. The AMQP client may already have buffered the body. Keep the broker’s maximum message size at or below the client’s `max_message_size` so every admitted body can reach adapter validation. The integration suite reads the effective limit with `rabbitmqctl` and compares it with the URL-derived client configuration. The disposable broker allowed 16 MiB and the pinned client allowed 128 MiB. If a body exceeds the client's limit, the client may close before it can reject that delivery. The malformed-message test uses messages that fit the client but exceed the adapter limit.

### Publisher confirmations

`capabilities()` advertises manual ACK and confirms with durable topology. For an optional destination, `publish_configured` takes an optional AMQP config and opens a fresh connection per publication. Missing configuration returns `TransportError.Unavailable`. A zero `timeout_ms` or `connection_timeout_ms` returns `TransportError.Malformed`. Both checks run before connecting. A failed connection returns `Unavailable`. When supplying an existing connection to other entry points, configure finite timeouts yourself.

`publish` sends one persistent, mandatory event. `publish_window` takes a nonempty batch up to the route's `window` (1–64, default 1). Each call uses its own confirm channel and returns one result per position. A preflight error can occur after the exchange has been declared but before any event is sent. A caller that separates `open` and `send` must consume the window or close it.

| Result | What the publisher knows |
|---|---|
| `Confirmed` | The broker acknowledged the publication and the mandatory message was not returned. |
| `Unroutable` | A broker return matched the window position, message ID and exact encoded body. |
| `Rejected` | The broker sent a NACK or the publisher knows it did not send the item. Other queues may have received a NACKed item. |
| `Unknown` | The available evidence cannot resolve this position. The event may have reached a queue. |

After a timeout or channel failure, the adapter can still recover matching returns and individual answers already recorded by the client. If it cannot read the returns, attempted messages awaiting resolution stay `Unknown`. An unmatched return leaves other positions uncertain while preserving all matching returns. [Publisher tests](../pkg/rabbitmq/publisher_tests.blood) exercise these decisions. Comparing the returned bytes keeps the encoded batch live until resolution. At both maximum settings that is up to 64 MiB of encoded bodies per window, plus input values, client buffers, returned bodies and other overhead. Limit concurrent windows at the composition root.

The library never resends uncertain publications. In a [three-message window](../pkg/rabbitmq/boundary_tests.blood) a full queue caused two NACKs while the healthy queue received all three messages. Retrying both rejections without deduplication would create duplicates. A publish result never proves consumer completion.

### Pulls, retries and cancellation

- `receive<T>` invokes the same typed handler shape as Core. The adapter creates a typed `kinetiq.Delivery` with transport evidence, calls `kinetiq.dispatch` on each attempt and checks `kinetiq.settlement` before ACK or NACK. A fresh channel owns the tag. Success sends a manual ACK. Permanent failure or exhausted retries send NACK without requeue and return `Nacked`. Invalid wire data follows the same broker failure path with `Invalid`. The default exchange forwards dead letters to the subscription's failure queue on a best-effort basis. The returned receipt distinguishes the codec or handler failure. RabbitMQ's `x-death` records the generic rejection reason. It does not preserve the adapter's detailed reason. Capture the receipt locally if that detail matters. The receipt records generation, delivery tag, redelivery and attempts.
- Concurrency belongs to the application. One pull handles at most one logical event, including any redeliveries. Use competing pullers with a declared total concurrency and positive prefetch. The validated prefetch times concurrency cannot exceed capacity plus concurrency. Long-lived `Subscription.subscribe` consumers use the configured prefetch. Scoped `consume_one` and `receive` pulls always request exactly one credit and synchronously cancel the consumer before running the handler. This prevents ACK or NACK from releasing another delivery to a closing channel. The channel remains open for settlement. A delivery racing the wait timeout may arrive before the broker confirms cancellation. In that case the pull processes that single buffered message. Otherwise it returns None. Broker-side backlog requires its own queue policies. Keep finite AMQP connection and operation timeouts. To shut down, stop submitting pulls and wait for outstanding calls. A handler can return Cancelled to release unacknowledged work. A wait timeout only limits waiting for a delivery. Handler work and backoff can take longer.
- The handler sees the original ID and attempts starting at one. The local retry policy holds the delivery until settlement. On a recoverable failure, `receive` allows at most six connection attempts in total. The five reconnect delays are 100, 200, 400, 800 and 1,600 ms. Neither a slow connection attempt nor a long session resets this budget. Both AMQP timeout settings must be positive. Each connection recreates topology, QoS and consumer. Channel generations count connections within one call. `consume_one` instead lets the caller manage an existing connection. A redelivery can repeat business effects, starting a new attempt count. The handler receives no redelivery flag. It appears in the receipt after handling. Persist idempotency in the application on every invocation. ACK and application writes are separate operations.
- Before sending ACK or NACK, `receive` checks the channel with a passive queue declaration. That extra round trip detects a broker disconnect during the handler. If this check or the settlement send fails for a valid delivery, recovery only dispatches a redelivery with the same wire bytes. A different message remains unacknowledged and the original error is returned. An empty recovery pull also returns that error. If the client accepted the settlement but the final queue check fails, `receive` propagates the AMQP error immediately. The settlement outcome is uncertain. Start a separate pull to continue consuming.

Cancellation is cooperative. With a valid configuration, an already cancelled scope gets `amqp.Error.Cancelled` before the pull starts. Local retry and reconnect waits wake on scope cancellation. The adapter checks again before each attempt, after the handler and just before settlement. A handler returning `Cancelled`, or a cancellation observed at these delivery checks, yields a `Disposition.Cancelled` receipt and closes the channel without ACK or NACK. The broker can redeliver even if the handler already applied an external effect. Cancellation during network I/O can raise an AMQP error. Once settlement starts, cancellation cannot undo an ACK or NACK.

**A rejected event can be lost if the dead-letter queue is unavailable.** On the tested durable classic queues, deleting the destination during handling still produced a `Nacked` receipt. Recreating the queue recovered no message. [The control and outage tests](adr/0004-rabbitmq-gate.md#missing-dead-letter-destination) check ready and unacknowledged counts twice. If guaranteed failure retention is required, the current best-effort dead-letter policy is insufficient.

Remote TLS, clusters, broker restart durability and exactly-once processing remain unverified. Do not send credentials or real payloads over cleartext. Remote deployments would require a separately audited TLS backend or authenticated terminating proxy, hostname and certificate verification, secret handling and new integration tests. Avoid exposing raw AMQP errors, headers, payloads or configuration in logs.

## Separate broker measurement

Run `scripts/broker.sh --bench` with Python 3 installed. The script emits CSV observations and a throughput summary. Each of five independent native processes warms up with ten round trips and measures 100 more on a reused connection to one ephemeral broker. This fixed sample limits disk sync work on the shared test machine. It characterizes a sequential integration path with a tiny typed order payload (one u64, JSON `{"amount":42}`), one publisher, one consumer and one route. Prefetch and the confirm window are both one. Each pull includes a consumer cancellation round trip. Every event must confirm, deliver the correct ID and value, and ACK without redelivery. Any other outcome aborts the run.

At `13021e8` on Blood 0.0.30, [500 sequential exchanges](../benchmarks/results/review/rabbitmq/roundtrips.csv) reached a median of 158.90 deliveries/s (146.84–184.64). Median per-run p95 was 3.91 ms through confirm and 9.31 ms through ACK.

On Blood 0.0.30 at `96c4472`, [500 measured exchanges](../benchmarks/results/rc30/rabbitmq/roundtrips.csv) completed at a median of 171.05 deliveries/s (148.70–209.55). The median per-run p95 was 4.03 ms through confirm and 9.01 ms through ACK.

On Blood 0.0.28 at `099da19` all 500 [measured round trips](../benchmarks/results/rc/rabbitmq/roundtrips.csv) completed. Median throughput was 198.83 deliveries/s (181.71–203.03). The median per-run p95 was 2.78 ms to confirmation and 6.48 ms to ACK. This loopback measurement includes the new batch preflight and cancellation checks.

### Historical measurements before the new publisher, codec and cancellation checks

These figures predate the per-body decode during publisher preflight, the revised handling of partial confirms and the new cancellation checks. Rerun the command above to measure the current code.

The [acceptance series](../benchmarks/results/acceptance/rabbitmq/roundtrips.csv) at `1b1ed80` recorded **191.38 deliveries/s** with a range of **156.73–204.99** and 10.445 ms median p99 through ACK. See [all measurements](acceptance-benchmarks.md).

The [previous run](../benchmarks/results/serial/validated-broker/roundtrips.csv) with the stricter metadata checks recorded **179.48 deliveries/s** with a range of **132.52–189.92** and a median per-run p95 to ACK of **8.38 ms**. All 500 measured round trips completed. [Source fingerprints](../benchmarks/results/serial/validated-broker/sources.sha256) cover the inputs. That run used `BLOOD_JOBS=1 taskset -c 3,4 scripts/broker.sh --bench` on an otherwise idle Linux workspace.

The preceding [serial run](../benchmarks/results/serial/rabbitmq/roundtrips.csv) recorded 195.49 deliveries/s (158.85–212.64) and 7.08 ms median p95 to ACK. Both series used the same CPU affinity and finished 500 round trips each without concurrent project workloads. The throughput median fell by 8.2%. Separate processes against separate disposable brokers on a shared VM cannot isolate the cost of the metadata check.

### Historical measurements before recovery changes

The same Linux x86_64 command ran twice, each time against a fresh broker. Both runs used the same code, parameters and client CPU affinity. The second ran after all local benchmarks and builds had finished. The machine remained a shared cloud VM.

| Concurrent project work | Median deliveries/s | Range | Median per-run p95 through ACK |
|---|---:|---:|---:|
| [Other builds and a live benchmark](../benchmarks/results/rabbitmq/roundtrips.csv) | 77.76 | 71.14–100.03 | 19.90 ms |
| [No other project workload](../benchmarks/results/rabbitmq/isolated/roundtrips.csv) | 158.52 | 126.22–162.94 | 12.60 ms |

Events equal deliveries. All 1,000 measured round trips completed with no refusals or failed attempts. Short runs on a shared cloud VM make the measurements unsuitable for a capacity forecast. This workload includes per-message channel setup, declaration, mandatory persistent publication, confirm, decode, manual ACK, settlement barrier and channel close. It cannot be compared directly to the in-memory results.

- Linux 6.18.64 on Xeon Platinum 8573C, five visible CPUs, four CPU quota. The client ran with affinity to CPUs 3 and 4. Reproduce the client settings with `BLOOD_JOBS=1 taskset -c 3,4 scripts/broker.sh --bench` when those CPUs are available. Docker 29.9.2 and RabbitMQ 4.4.2. Blood 0.0.28, Clang 19.1.7, `--opt 2`. Local working copy before first commit. See [source fingerprints](../benchmarks/results/rabbitmq/sources.sha256).
- Times in nanoseconds use `std.perf.now_ns` with measured timer overhead in each row. The confirm percentiles end at publisher return. ACK percentiles include the full round trip. CPU milliseconds and peak RSS are client process totals including warmup. Blood allocator counters cover the measured loop on the client thread. No broker CPU or allocation data were collected.
