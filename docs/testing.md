# Testing Hemoflux

Run from the repository root with [Blood 0.0.30 and Python 3.10+](packaging.md). Start with `scripts/check.sh` to check and lint the workspace, build the local examples and verify their output.

| Command | Coverage |
|---|---|
| `scripts/test.sh --unit` | Core, test support and diagnostics. Runs `pure` tests on the VM and native runtime, and `native_unit` tests that need native effects or synchronization. |
| `scripts/broker.sh --unit` | Broker-free checks of JSON, AMQP metadata, returned messages, settlement and reconnect policy on the VM and native runtime. |
| `scripts/test.sh` | Pure policies on the VM, the native workspace and private queue tests, then the Core suite with 1, 2 and 4 pool threads. Includes the [language and packaging probes](spikes.md) and eight expected compiler refusals. |
| `scripts/negative.sh` | Run only the [compile-time checks](spikes.md#run-only-the-compiler-and-package-probes) for payloads, engine ownership and worker handlers. |
| `scripts/test.sh --release` | Native workspace and private queue tests under release optimization. |
| `scripts/test.sh --guard` | Native overflow and underflow guard runs on Linux. |
| `scripts/test.sh --model` | [Bounded admission and shutdown models](../model/README.md) on the VM and native runtime. A cold cache needs network access to fetch the locked verifier. |
| `scripts/stress.sh` | [T11 lifecycle and heap checks](stress.md) on Linux. Use `--extended PATH` for a longer RSS series. |
| `scripts/external.sh` | T14 builds an [independent consumer](packaging.md) from local files. Add `--git` to fetch the committed revision into two empty caches. |
| `scripts/broker.sh` or `scripts/broker.sh --local` | T16 runs the [RabbitMQ checks](adr/0004-rabbitmq-gate.md), including process failures, with Docker or a [private local node](rabbitmq.md). |

The [suite runner](../scripts/blood_suite.py) rejects cached, missing, duplicate, refused, skipped or incomplete verdicts and checks the engine, guard mode and test count. VM tests cover deterministic policies. Use native runs to exercise scheduling, real waits and shutdown races.

## Finding a test

The workspace includes [Core tests](../tests/core) and [diagnostics tests](../tests/diagnostics) as separate packages with test-only dependencies. Run either one directly with `blood --frozen test --engine native tests/core` or `blood --frozen test --engine native tests/diagnostics`.

The [queue reclamation tests](../tests/internal/reclaim_tests.blood) inspect private fields. `scripts/test.sh` runs them in a temporary copy of Core, including in release and guard modes. `scripts/broker.sh` uses the same approach for [RabbitMQ tests](../tests/rabbitmq) that exercise private adapter helpers. A direct workspace run skips both sets.

| Scenario | Tests |
|---|---|
| `hemoflux.binding.on` | [Defaults, invalid options, delivery and retries](../tests/core/binding_tests.blood), [capacity, deadlines and parent cancellation](../tests/core/binding_lifecycle_tests.blood) |
| T01–T05, T10, T15 | [Typed dispatch and competing workers](../tests/core/contract_tests.blood), [FIFO and partial fan-out](../tests/core/reference_tests.blood), [capacity and credit races](../tests/core/interleaving_tests.blood) |
| T06–T07 | [Retry delays and outcomes](../tests/core/reference_tests.blood), [policy boundaries and identity](../tests/core/boundary_tests.blood), [failure reporting](../tests/core/contract_tests.blood) |
| T08–T09, T13 | [Publish during stop](../tests/core/lifecycle_tests.blood), [cancellation between callbacks](../tests/core/cancellation_tests.blood), [per-handler deadlines and pool saturation](../tests/core/additional_tests.blood) |
| T11–T12 | [Owned copies under load](../tests/core/buffer_tests.blood), [live counters](../tests/core/additional_tests.blood), [bounded logs, label escaping and sink errors](../tests/diagnostics/buffer_tests.blood) |

This command repeats the interleaving tests with one pool thread and fresh verdicts.

```sh
BLOOD_THREADS=1 BLOOD_NO_VERDICT_CACHE=1 blood --frozen test --engine native --timeout 45 --tag interleaving tests/core
```

## Fault detection

Run `python3 scripts/mutation-tests.py` on Linux. The [runner](../scripts/mutation-tests.py) checks an unmodified native control, then changes one expression at a time in a temporary copy of Core. Only an assertion failure in the selected test counts as detection. Compilation errors, refusals, unrelated traps and timeouts fail the run. These checks cover the listed faults and cannot establish correctness for every concurrent schedule.
