# ![](docs/hemoflux.svg) Hemoflux

**v0.1.0 · experimental release candidate for Blood 0.0.30**

Hemoflux routes typed events to bounded subscriptions. Applications choose how to handle a full queue, what to retry and when to stop. A receipt records which queues accepted each publication. A shutdown report accounts for the deliveries after processing.

To add Core to an existing Blood project, run this command in the directory containing `package.blood`.

```sh
blood pkg add github:UGamerZ/hemoflux --name hemoflux --branch dev --path pkg/core --caps Clock,Scheduler
```

Keep `package.lock` to pin the selected revision. See the [quickstart](docs/quickstart.md) and [API reference](docs/api.md). If you used an earlier preview, follow the [upgrade instructions](docs/release-notes.md#upgrading-an-earlier-preview).

Core works offline without a broker, HTTP server or database. The optional [RabbitMQ adapter](docs/rabbitmq.md) passed [nine loopback checks](docs/adr/0004-rabbitmq-gate.md) on Linux. Blood is pre-alpha. Use trusted test data and read [SECURITY.md](SECURITY.md) before experimenting.

## Run the examples

On Linux x86-64 with Clang 16+, Linux arm64 with Clang 18+ or macOS 15+ on Apple silicon with Apple Clang 17+ from Xcode command line tools, run from the repository root. See [installation and cloud setup](docs/packaging.md) for CPU requirements and the Debian cloud image.

```sh
scripts/install-blood.sh
. scripts/activate.sh
blood --frozen run compact_binding.main
blood --frozen run hello_events.main
blood --frozen run telemetry_pipeline.main
blood --frozen run order_pipeline.main
```

* [Compact binding](examples/compact_binding/main.blood) publishes a transaction to one handler. The first attempt simulates a busy indexer. Expect `completed=1 attempts=2 retries=1`.
* [Hello events](examples/hello_events/main.blood) publishes one order to billing and notifications. Expect `orders.created: 2 deliveries completed`.
* [Telemetry](examples/telemetry_pipeline/main.blood) deliberately saturates two queues, retries a transient error and records a permanent one. Expect `accepted=5 rejected=3 completed=4 retries=1 failed=1`. Counts are per delivery.
* [Order pipeline](examples/order_pipeline/main.blood) runs two typed engines concurrently. The upstream workers publish invoices and join before invoice intake closes. Expect `4 orders, 4 invoices, 2500 cents`.
* [RabbitMQ](examples/rabbitmq_demo/main.blood) runs on Linux with `scripts/broker.sh` (Docker) or `scripts/broker.sh --local` (installed RabbitMQ and Erlang). Both start a private loopback broker, test separate processes and inject connection failures. See [setup and test modes](docs/rabbitmq.md).

For a clean consumer run `scripts/external.sh`. After checkout, run `scripts/external.sh --git` to verify a separate consumer locked to the local Git commit. The [copyable local dependency recipe](docs/packaging.md) uses a workspace member called `hemoflux` with `caps: [.Clock, .Scheduler]`. A public release tag is pending owner approval.

## Install Core from Git

Run this from a checkout of a commit available on GitHub, with Blood 0.0.30 on PATH. The standalone application pins that commit and selects only [Core](pkg/core). The application needs Stdio for its output. Core receives only Clock and Scheduler.

```sh
(
  set -eu
  rev=$(git rev-parse --verify HEAD)
  app=$(mktemp -d)
  cp examples/hello_events/main.blood "$app/"
  cd "$app"
  git init --quiet
  cat > package.blood <<MANIFEST
Package {
    name: "hello_events"
    entry: "hello_events.main"
    toolchain: "0.0.30"
    caps: [.Stdio, .Scheduler, .Clock]
    deps: [Dep { name: "hemoflux", source: .Git { url: "https://github.com/UGamerZ/hemoflux.git", path: "pkg/core", rev: "$rev" }, caps: [.Clock, .Scheduler] }]
}
MANIFEST
  blood pkg lock
  blood --frozen check
  blood --frozen build hello_events.main -o ./hello
  ./hello
)
```

Expect `orders.created: 2 deliveries completed`. Keep the generated lockfile. Run `scripts/external.sh --git --github` on a published commit to verify the URL, resolved revision, version, grants and repeat installation in a second empty cache. See [local installation](docs/packaging.md) for an offline workspace.

## One handler

Core includes [`hemoflux.binding.on`](pkg/core/binding.blood). Pass an event name and your handler, then publish inside the block. The [complete example](examples/compact_binding/main.blood) provides `std.tasks.PoolTasks` and `hemoflux.Noop`.

```blood
let report = hemoflux.binding.on("blockchain.transaction", process_transaction) { txs =>
    let receipt = txs.try_publish("tx-1", 1700000000000, Transaction { hash: "0xabc" })
    assert receipt.status == .Accepted
}?
assert report.completed == 1
```

When the block returns, Hemoflux stops accepting events, drains accepted work and returns a shutdown report. The defaults give you one worker, 64 queue slots and up to two retries. Set only the [options](docs/quickstart.md#compact-binding) you need, such as `concurrency: 4, retries: 3` after the handler.

## Multiple handlers

This is the main flow from Hello events. `key`, `Order`, `bill` and `notify` belong to the application. Supply `std.tasks.PoolTasks` and a `hemoflux.Hooks` layer in the composition root. See the [full runnable example](examples/hello_events/main.blood) for effects and cleanup.

```blood
let app = hemoflux.open<Order>([
    hemoflux.Subscription { id: "billing", key: key.clone() },
    hemoflux.Subscription { id: "notifications", key: key.clone(), concurrency: 2 }
], hemoflux.Limits {})?
defer hemoflux.release(move app)
assert app.start() == .Started
let receipt = app.try_publish(event)
assert receipt.status == .Accepted
let _ = app.stop()
let report = hemoflux.serve(app) { order, id, _attempt =>
    match id {
        "billing" => bill(order.payload)
        "notifications" => notify(order.event_id)
        _ => hemoflux.Outcome.Permanent("unbound subscription")
    }
}
assert report.completed == 2
```

The example fills a finite batch before draining. In a streaming application, fork `serve` in a scope, publish, stop and join. The [quickstart](docs/quickstart.md) covers both forms. Always inspect receipts in applications that can overload.

**Planned handler decorators.** Once Blood supports user-defined function attributes that can generate bindings, we plan to let applications declare the event key and delivery policy on the handler itself. For example, `@On("blockchain.transaction")` could bind the function below it. This is proposed syntax. Blood 0.0.30 cannot compile it. Explicit bindings will remain available. See the [backlog](docs/implementation-plan.md#backlog).

## Delivery guarantees

- Publication never waits for space. Each matching subscription has its own FIFO. Its workers compete for the same items. Queue capacity and shared pending limits count deliveries, without a byte bound.
- Fan-out can partially succeed. Retry only rejected targets with the original envelope. Successful admission leaves a volatile copy in process memory. A crash can lose accepted work.
- Attempts start at one. Retry keeps the worker slot and event ID. Completion can reorder with multiple workers. Make external effects idempotent.
- Stop closes admission. Workers drain until the cooperative deadline, then account for cancellations. Uninterruptible code can delay shutdown. Cancellation leaves the external effect uncertain.
- Broker confirmation, consumer settlement and business completion are distinct. No exactly-once or unconditional durable dead-letter guarantee.

## Performance

See the [benchmark summary and methodology](docs/benchmarks.md) for throughput, tail latency and behavior under overload. Measure your own handlers, payloads and queue limits before sizing a deployment.

## Development

```sh
scripts/check.sh
scripts/test.sh
scripts/test.sh --release
scripts/test.sh --model
scripts/external.sh
scripts/bench.sh --smoke
scripts/sustained.sh --smoke
```

[Test coverage](docs/testing.md) · [Architecture](docs/architecture.md) · [API](docs/api.md) · [Semantics](docs/semantics.md) · [Transport contract](docs/transport-contract.md) · [Memory stress](docs/stress.md) · [Platform matrix](docs/compatibility.md) · [Release notes](docs/release-notes.md) · [Contributing](CONTRIBUTING.md) · [MIT license proposal](LICENSE)
