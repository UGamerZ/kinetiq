# Blood capability probes

Use [Blood 0.0.30](packaging.md). Run `scripts/test.sh` from the repository root for SP-01 through SP-06 and the compiler refusal checks. The [language probes](../spikes/language/probes_tests.blood) isolate compiler and runtime behavior. The [Core tests](testing.md) exercise the engine itself.

| Probe | Expected behavior |
|---|---|
| SP-01 · Typed effects | A scoped worker calls the `Order` binding with a shareable tax service and a typed failure, then a separate worker calls the `Ping` binding with a clock. Neither binding needs a stored callback. |
| SP-02 · Ownership | Both `Full` and `Closed` return the moved envelope. The caller can send the item recovered from `Full` to a different bounded channel. Both handles are released. |
| SP-03 · Fan-out | Both subscribers receive the same string contents beyond inline storage. Each owned clone costs space proportional to the payload size. |
| SP-04 · Drain | One worker on the first queue and two on the second drain 16 items from two full, closed queues. The scheduler can run fewer workers simultaneously. |
| SP-05 · Retry and cancellation | The second attempt succeeds with the same ID and payload after 10 ms of controlled time. The VM advances `SimClock` during sleep. The native test advances `Clock.Test` explicitly. Both check token cancellation. |
| SP-06 · Package access | The [consumer](../spikes/packaging/consumer/main.blood) calls the [channel provider](../spikes/packaging/provider/lib.blood) in a shared workspace with empty grants. Test the actual Core import with `scripts/external.sh --git`. Core requires Clock and Scheduler. |
| SP-07 · Broker | Run `scripts/broker.sh` separately. The [RabbitMQ gate](adr/0004-rabbitmq-gate.md) lists the live routing, confirmation, settlement and recovery checks. |

## Run only the compiler and package probes

```sh
export BLOOD_NO_VERDICT_CACHE=1
(
  cd spikes/language
  blood --frozen check
  blood --frozen lint
  blood --frozen test --engine native --skip-tag sim
  blood --frozen test --engine vm --tag sim
)
(
  cd spikes/packaging
  blood --frozen check
  blood --frozen test --engine native
  blood --frozen run consumer.main
)
scripts/negative.sh
```

Expect five native language tests, one VM simulation and one native package test. The consumer exits with status zero. The [negative fixtures](../tests/negative) must fail for the expected diagnostic class.

| Fixture | Expected diagnostic |
|---|---|
| `payload` | `type_mismatch` or `argument_type` for a different payload type |
| `portable` | `trait_impl` because `hemoflux.open<view str>` requires a `Portable` payload |
| `leak` | `linear_not_consumed` for an unreleased engine |
| `after_release` | `use_after_move` for calling `app.start()` after `hemoflux.release(move app)` |
| `provider` | `service_wiring` for a worker service that lacks `Shareable` |
| `handler_result` | `type_mismatch` for a `serve` handler returning `Status.Accepted` instead of an `Outcome` |
| `binding_payload` | `type_mismatch` for publishing a `str` when the `hemoflux.binding.on` handler takes `Envelope<u64>` |
| `binding_engine` | `sealed_field_read` for trying to stop the private engine through `hemoflux.binding.Publisher` |
