# First delivery

Follow [packaging](packaging.md) to install Blood 0.0.30, activate it and create the independent consumer. Start from [hello_events](../examples/hello_events/main.blood). Use a stable event key and version, declare unique subscription IDs and pass owned payloads. The caller supplies UTC milliseconds and the ID, or uses `stamp` with a clock and ID source.

1. Open the typed engine and defer `hemoflux.release(move app)`. Validation precedes queue allocation. Start admission once.
2. For short batches, publish within your capacity, stop and call `serve` to drain. The example deliberately separates admission from draining.
3. For streams, fork `hemoflux.serve(app, handle)` inside a Blood task scope. Publish from the caller while the runner owns the consumer group. Inspect every receipt. End the stream with `app.stop()` and consume the task with `std.tasks.Task.join_ok(move job)`. Avoid a fallible exit between fork and join. See [the race and shutdown tests](../tests/core/lifecycle_tests.blood) and [the running benchmark](../benchmarks/local.blood) for complete working patterns.
4. Check `report.not_drained == 0` and reconcile `accepted == completed + failed + cancelled`. Inspect `sink_errors` and `observer_errors` separately. Release only after all publishers and workers have joined.

## Compact binding

For one local handler, run `blood --frozen run compact_binding.main`. The [example](../examples/compact_binding/main.blood) uses only Core. Provide `std.tasks.PoolTasks` and a shareable `hemoflux.Hooks` layer such as `hemoflux.Noop`. Use the same handler signature as [`serve`](api.md#worker-and-observation).

Pass the event name and handler to use the defaults. To change the worker count or retry budget, add named options after the handler. Here `tx` is your transaction.

```blood
let report = hemoflux.binding.on("blockchain.transaction", process_transaction, concurrency: 4, retries: 3) { txs =>
    let receipt = txs.try_publish("tx-1", 1700000000000, tx)
    assert receipt.status == .Accepted
}?
```

The [options](api.md#single-handler-binding) default to `version: 1`, `concurrency: 1`, `capacity: 64`, `timeout_ms: 0` and `retries: 2`. Only `Retryable` outcomes request a retry. The example above allows three retries after the initial attempt, equivalent to `max_attempts: 4`.

The producer block runs in a scoped task. Capture only shareable services and handle producer errors inside the block. In production, inspect each [receipt](#handling-overload) and keep the original ID for any retry of a refused offer. Returning from the block stops admission. Check the report for failed or cancelled deliveries after the workers finish.

## Multiple event types

Run `blood --frozen run order_pipeline.main`. The [example](../examples/order_pipeline/main.blood) binds two independent engines for orders and invoices. Both are live while the caller publishes the four orders. Each price worker passes the order ID as the cause of a new invoice. The downstream engine has one subscription, so a Full receipt permits a bounded retry of that single publication. The two pending limits sum to eight. Stop and join producers first so the downstream engine can accept the last invoice. There is no transaction across these engines.

## Handling overload

For a `Partial` receipt, inspect `targets` in declaration order. For each `Full`, retain the original envelope and use `app.try_publish_to(target.id, event)` once capacity becomes available. Check the new receipt. Apply an upstream limit on attempts or propagate the refusal. A `Closed` target cannot reopen. A `NoRoute` needs a corrected binding or version. The [T05 example](../tests/core/contract_tests.blood) performs an addressed retry from a handler without resending to the first subscriber.

## Observing failures

The [telemetry example](../examples/telemetry_pipeline/main.blood) binds a shareable service, maps typed errors to retryable or permanent outcomes and drains a bounded diagnostic batch after join. Replace the example's in-memory layer with an application-specific sink for real persistence. For deterministic tests, provide `hemoflux_testing.Recording` and `std.sys.Clock.Fixed`, then inspect `hemoflux_testing.Tape.read()`.
