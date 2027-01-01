# Kinetiq

**v0.1.0 · experimental release candidate for Blood 0.0.30**

Kinetiq routes typed events to bounded subscriptions. Applications choose how to handle a full queue, what to retry and when to stop. A receipt records which queues accepted each publication. A shutdown report accounts for the deliveries after processing.

Core works offline without a broker, HTTP server or database. The optional [RabbitMQ adapter](docs/rabbitmq.md) passed [nine loopback checks](docs/adr/0004-rabbitmq-gate.md) on Linux. Blood is pre-alpha. Use trusted test data and read [SECURITY.md](SECURITY.md) before experimenting.

## Run the examples

On Linux x86-64 with Clang 16+, Linux arm64 with Clang 18+ or macOS 15+ on Apple silicon with Apple Clang 17+ from Xcode command line tools, run from the repository root. See [installation and cloud setup](docs/packaging.md) for CPU requirements and the Debian cloud image.

```sh
scripts/install-blood.sh
. scripts/activate.sh
blood --frozen run hello_events.main
blood --frozen run telemetry_pipeline.main
blood --frozen run order_pipeline.main
```

* [Hello events](examples/hello_events/main.blood) publishes one order to billing and notifications. Expect `orders.created: 2 deliveries completed`.
* [Telemetry](examples/telemetry_pipeline/main.blood) deliberately saturates two queues, retries a transient error and records a permanent one. Expect `accepted=5 rejected=3 completed=4 retries=1 failed=1`. Counts are per delivery.
* [Order pipeline](examples/order_pipeline/main.blood) runs two typed engines concurrently. The upstream workers publish invoices and join before invoice intake closes. Expect `4 orders, 4 invoices, 2500 cents`.
* [RabbitMQ](examples/rabbitmq_demo/main.blood) runs via `scripts/broker.sh` on Linux with local Docker. This command starts and removes an isolated loopback broker, tests two processes and injects connection failures. No shared account is required.

For a clean consumer run `scripts/external.sh`. After checkout, run `scripts/external.sh --git` to verify a separate consumer locked to the local Git commit. The [copyable local dependency recipe](docs/packaging.md) uses a workspace member called `kinetiq` with `caps: [.Clock, .Scheduler]`. A public release tag is pending owner approval.

## Install Core from Git

From the root of this checkout, with Blood 0.0.30 on PATH, build a standalone application using the public revision that produced the [candidate measurements](docs/review-benchmarks.md). The application needs Stdio for its output. Core receives only Clock and Scheduler.

```sh
(
  set -eu
  app=$(mktemp -d)
  cp examples/hello_events/main.blood "$app/"
  cd "$app"
  git init --quiet
  cat > package.blood <<'MANIFEST'
Package {
    name: "hello_events"
    entry: "hello_events.main"
    toolchain: "0.0.30"
    caps: [.Stdio, .Scheduler, .Clock]
    deps: [Dep { name: "kinetiq", source: .Git { url: "https://github.com/UGamerZ/kinetiq.git", path: "pkg/core", rev: "13021e8c532293b0b7b8598706539fd6c3c6ee20" }, caps: [.Clock, .Scheduler] }]
}
MANIFEST
  blood pkg lock
  blood --frozen check
  blood --frozen build hello_events.main -o ./hello
  ./hello
)
```

Expect `orders.created: 2 deliveries completed`. Keep the generated lockfile. Run `scripts/external.sh --git --github` on a published commit to verify the URL, resolved revision, version, grants and repeat installation in a second empty cache. See [local installation](docs/packaging.md) for an offline workspace.

## A first binding

This is the main flow from Hello events. `key`, `Order`, `bill` and `notify` belong to the application. Supply `std.tasks.PoolTasks` and a `kinetiq.Hooks` layer in the composition root. See the [full runnable example](examples/hello_events/main.blood) for effects and cleanup.

```blood
let app = kinetiq.open<Order>([
    kinetiq.Subscription { id: "billing", key: key.clone() },
    kinetiq.Subscription { id: "notifications", key: key.clone(), concurrency: 2 }
], kinetiq.Limits {})?
defer kinetiq.release(move app)
assert app.start() == .Started
let receipt = app.try_publish(event)
assert receipt.status == .Accepted
let _ = app.stop()
let report = kinetiq.serve(app) { order, id, _attempt =>
    match id {
        "billing" => bill(order.payload)
        "notifications" => notify(order.event_id)
        _ => kinetiq.Outcome.Permanent("unbound subscription")
    }
}
assert report.completed == 2
```

The example fills a finite batch before draining. In a streaming application, fork `serve` in a scope, publish, stop and join. The [quickstart](docs/quickstart.md) covers both forms. Always inspect receipts in applications that can overload.

## Delivery guarantees

- Publication never waits for space. Each matching subscription has its own FIFO. Its workers compete for the same items. Queue capacity and shared pending limits count deliveries, without a byte bound.
- Fan-out can partially succeed. Retry only rejected targets with the original envelope. Successful admission leaves a volatile copy in process memory. A crash can lose accepted work.
- Attempts start at one. Retry keeps the worker slot and event ID. Completion can reorder with multiple workers. Make external effects idempotent.
- Stop closes admission. Workers drain until the cooperative deadline, then account for cancellations. Uninterruptible code can delay shutdown. Cancellation leaves the external effect uncertain.
- Broker confirmation, consumer settlement and business completion are distinct. No exactly-once or unconditional durable dead-letter guarantee.

## Performance

The [Blood 0.0.30 comparison](docs/review-benchmarks.md) measured complete deliveries over six 20-second trials per mode and size. Ordinary Core reached **86.2%, 176.4% and 204.1%** of raw Channel throughput at 64 B, 1 KiB and 16 KiB on one Linux host. [Where copies are released](docs/adr/0009-deferred-destruction.md) affects scheduling and heap costs. Against the previous candidate, Core throughput increased at all three sizes. End-to-end p99 increased at 64 B and 16 KiB and fell at 1 KiB. [Two short burst profiles](docs/adr/0012-paused-consumer.md) fell below the 70% reference. With consumption paused and 936 of 1,000 offers refused, Core reached 65.9% of raw across 100 additional pairs. Results vary across runs. For repeated publication, `try_publish_into` reuses the result vector. See [API and limits](docs/api.md).

## Development

```sh
scripts/check.sh
scripts/test.sh
scripts/test.sh --release
scripts/test.sh --model
scripts/external.sh
scripts/bench.sh --smoke
scripts/sustained.sh --smoke
scripts/check-recordings.sh
```

[Test coverage](docs/testing.md) · [Architecture](docs/architecture.md) · [API](docs/api.md) · [Semantics](docs/semantics.md) · [Transport contract](docs/transport-contract.md) · [Sustained measurements](docs/sustained.md) · [Burst benchmarks](docs/benchmarks.md) · [Memory stress](docs/stress.md) · [Platform matrix](docs/compatibility.md) · [Release notes](docs/release-notes.md) · [Contributing](CONTRIBUTING.md) · [MIT license proposal](LICENSE)
