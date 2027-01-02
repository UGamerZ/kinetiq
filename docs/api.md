# Public API for 0.1.0

All names below belong to `hemoflux` unless qualified. The linked sources are the authoritative Blood signatures. Inspect them locally with `blood map --sig 'hemoflux.*'`. Until 1.0 pin an exact revision, review the changelog and repeat the consumer check on every upgrade.

## [Identity and settings](../pkg/core/contracts.blood)

`Envelope<T>` owns an opaque application-supplied `event_id`, `key`, UTC epoch `timestamp_ms`, optional `correlation_id` and `causation_id`, and a payload. Use a nonempty stable ID. Local publication trusts IDs and timestamps. The application owns uniqueness. `stamp(key, move payload)` reads `IdSource.next()` and `std.sys.Clock.wall()` for a nonnegative UTC timestamp. It truncates fractional milliseconds and maps readings before the Unix epoch to zero.

`EventKey { name, version }` requires two ASCII segments separated by one dot. Use letters, digits, underscores and hyphens. Versions start at one. `Subscription { id, key, ... }` requires a nonblank ID unique in this topology. Routing compares both fields of the key, independent of the type's spelling.

| Field | Default | Range |
|---|---:|---|
| Subscription.capacity | 64 | 1–65,536 queued copies |
| Subscription.concurrency | 1 | 1–64, sum ≤64 per engine |
| Subscription.retry.max_attempts | 3 | 1–10 including first invocation |
| Subscription.retry.initial_ms | 100 | 0 through max_ms |
| Subscription.retry.max_ms | 5,000 | 0–86,400,000 |
| Subscription.timeout_ms | 0 | 0 disables, ≤86,400,000 |
| Limits.pending | 4,096 | positive, shared by all routes in one engine |
| Limits.shutdown_ms | 10,000 | 0 for immediate cancellation, ≤86,400,000 |

For multiple typed engines, call [`validate_topology(groups)`](../pkg/core/topology.blood) at the composition root with one list of subscriptions per payload family. It rejects empty groups, duplicate IDs within and across groups, and a schema key bound to different groups. Multiple subscribers within one group may share the key. Each engine checks only its own subscriptions and limits on open. Divide the application's worker and pending delivery budgets among the engines before opening them.

`validate(configs, limits)` returns the worker count or fails with `ConfigError`. `open<T>(configs, limits)` runs validation and takes an independent copy of the settings. Use owned, portable, shareable, cloneable payloads.

Run `scripts/negative.sh` to check the [compiler diagnostics](spikes.md#run-only-the-compiler-and-package-probes). Blood rejects incompatible event types and borrowed payloads such as `open<view str>`. It also rejects dropping an engine without releasing it, using it after release, capturing a non-shareable service in a worker or returning a publication `Status` from a handler that requires an `Outcome`.

## Single-handler binding

Core includes [`hemoflux.binding.on(name, handler, options) { publisher => ... }?`](../pkg/core/binding.blood). Each call runs an independent local engine with one subscription. Its ID equals the event name. The handler has the same signature and effects as the callback to [`serve`](#worker-and-observation). Invalid configuration fails with `ConfigError` before the producer runs.

Omit `options`, pass a `hemoflux.binding.Options` value or specify individual named fields as in the [quickstart](quickstart.md#compact-binding). The defaults match a single subscription with version 1. The fields `capacity`, `concurrency` and `timeout_ms` follow the table above. Set `retries` to 0–9 additional attempts (default 2). Zero allows only the initial call. The engine uses `Limits {}` and the standard retry delays.

The producer receives a scoped `hemoflux.binding.Publisher<T>`. Its `try_publish(event_id, timestamp_ms, payload)` returns a `Receipt` with a single target. It copies the payload into an envelope so the caller can reuse it after a refusal. Core takes its usual queue copy on acceptance. For large payloads, custom metadata, limits, backoff, multiple subscriptions or direct lifecycle control, use `open` and `serve` with explicit envelopes.

Provide `std.tasks.PoolTasks` and `hemoflux.Hooks`. The producer returns `()` and runs concurrently with the workers. It must cooperate with cancellation. An already cancelled scope skips the producer. On normal return, Hemoflux closes intake and drains the queue. The call joins the producer and workers before returning a `ShutdownReport` and releasing the engine.

## [Publishing and inspection](../pkg/core/local.blood)

| Operation | Result |
|---|---|
| `e.start()` | Started, AlreadyRunning or Closed |
| `e.try_publish(event)` | Receipt with Accepted, Partial or Rejected and ordered Target records |
| `e.try_publish_into(event, mut targets)` | Admission and ordered results in a caller-owned `Vec<hemoflux.Target>` |
| `e.try_publish_to(id, event)` | One target for the requested ID and key |
| `e.metrics(id)` | Optional Counters snapshot for a registered ID |
| `e.report()` | Aggregate ShutdownReport with current phase, outstanding and terminal counts |
| `e.stop()` | True only on transition from Running to Draining |
| `hemoflux.release(move e)` | Consumes state and queues after work has settled |

Each accepted route owns a separate clone. The pending limit counts queued and active work. Completed clones can take additional space. After settlement an engine can defer destruction of up to `min(pending, 4)` copies until a later publication or the end of `serve`. This is a count bound. Limit the payload size at ingress and account for shared backing storage. See [ownership and synchronization](architecture.md#ownership-and-synchronization).

Publish borrows the envelope. The ordinary receipt owns its results. To avoid allocating a fresh vector on every call in a loop, declare `let targets = Vec.new<hemoflux.Target>()` once per producer and pass `mut targets` to `try_publish_into`. Each call clears and refills the vector, even for a complete refusal. Inspect it before the next call. Retain a copy when individual results must outlive the buffer. See the [mixed-route example test](../tests/core/contract_tests.blood).

Each target carries `id` and `status`. An unmatched offer returns Rejected with one target containing the requested ID or an empty string for broadcast. Its status is NoRoute while Running and Closed in Configuring, Draining and Stopped. The engine counts one rejection and emits a notice with empty labels and version zero.

## [Worker and observation](../pkg/core/execution.blood)

`hemoflux.serve(e, handler)` runs the worker group and returns a ShutdownReport. The inline handler receives the envelope, subscription ID and one-based attempt. Use `Outcome.Success`, `Retryable(reason)`, `Permanent(reason)` or `Cancelled`. Map declared Blood failures explicitly at the binding. `e.expired()` lets cooperative application code check scope cancellation, the drain deadline and the current handler job’s attempt deadline. The latter applies to calls made by the handler itself. Child jobs can observe scope cancellation once the timer runs. No hook runs under the admission mutex.

Provide `std.tasks.PoolTasks` for native execution and a shareable `Hooks` layer for publication and execution. `observe(Notice)` and `record(Failure)` return a boolean acknowledging their own work. The default example explicitly binds `Noop`, which acknowledges notices and reports failure storage as unavailable. `hemoflux_diagnostics.Buffered` holds up to 256 text lines and 64 failures per drain. In each text line, subscription and key values use RFC 3986 percent encoding. Split fields before decoding their values. Structured failure records retain the original strings. Its `Buffer.drain()` takes the current batch. `hemoflux_testing.Recording` stores test history and issues deterministic IDs. Combine it with `std.sys.Clock.Test` or `Fixed`. `hemoflux_testing.Broken` refuses both operations.

[Counter fields](../pkg/core/observer.blood) include queued, in_flight, attempts, retries, terminal counts, observer_errors, sink_errors and cumulative handler_ns. Attempt counts advance immediately before calling the handler, after the Started observer returns. A cancellation during that observer can leave a Started notice with no handler call. Handler time accumulates across attempts and is added to the snapshot when the delivery settles. It excludes retry backoff. Use registered key and ID labels only. Event IDs belong in failure records, never metric labels. The in-memory test history is unbounded and intended only for finite tests.
