# What the checks prove

Run the commands below with Blood 0.0.28 on PATH. The suites require fresh verdicts. Refusals, timeouts, skipped tests and discovery below the checked minimum fail the run. A VM run of a pure case, or a repeat at another thread count, exercises the same test again.

| Command | Coverage |
|---|---|
| `scripts/test.sh` | 65 native workspace cases. Includes 20 also run on VM, 52 from the test support package repeated with 1, 2 and 4 threads, and 3 in diagnostics. The workspace also includes 7 direct Core tests and 3 tests of benchmark percentile calculations. Separate language and packaging probes run 7 tests and 4 expected compile failures. |
| `scripts/test.sh --release` | All 65 workspace tests at release optimization. |
| `scripts/test.sh --guard` | All 65 native tests with each of Blood's overflow and underflow guard modes on Linux. These checks complement the [heap profiles](stress.md). |
| `scripts/test.sh --model` | [Small state spaces](../model/README.md) on VM and native, including two models expected to produce counterexamples. |
| `python3 scripts/mutation-tests.py` | Targeted changes to a temporary copy of Core, each checked against a passing native control. |
| `scripts/broker.sh` | 9 pure VM tests, 23 native tests including those 9, then [process failures and recovery](adr/0004-rabbitmq-gate.md) on a real disposable broker. |
| `scripts/external.sh --git` | Fetch and lock a separate consumer, fetch again into a second empty cache, then compile and run. Use `--github` as the second option for a public commit on the upstream repository. |

## Cases chosen to expose lost or duplicated work

- [Two independent FIFO lists](../pkg/testing/reference_tests.blood) predict ordered target results and queue depth on the actual engine before any consumer runs. Three successive actions have five choices each. The actions are broadcast, address A, address B, address a missing route and stop. Both queue capacities range from one to two and the shared pending limit from one to three. All 1,500 combinations are run, including repeated stop. The test then drains each engine, checking the successful event IDs in order per route, the final counters and the shutdown report.
- [Six concurrent tests](../pkg/testing/interleaving_tests.blood) cover competing starts, stops and runners, the final slot, cross-key credit reuse, recursive publication under pressure and retry occupying one of two workers. Races use explicit rendezvous points. A blocked publication to the handler’s own full queue would hit the native test timeout. [Lifecycle tests](../pkg/testing/cancellation_tests.blood) also pause synchronous notices so shutdown can land between individual targets, before a handler or after scheduling a retry.
- [Boundary checks](../pkg/testing/boundary_tests.blood) exercise legal and illegal alphabets, neighboring numeric bounds, overflow, worker budgets, generation changes, invalid dispatch, clocks and identity. [Independent terminal outcomes](../pkg/testing/reference_tests.blood) cover one event with success on the first or tenth attempt, cancellation and immediate exhaustion. The publisher mutates its original identity and trace links before the workers run. Two other tests require a real retry after 23 ms and 35 ms delays, and compare the reported handler duration with the sum measured inside its invocations.
- [Buffered telemetry](../pkg/diagnostics/buffer_tests.blood) records 100 permanent failures on four workers. Exactly 64 records and 256 of 301 notices fit. The remaining 36 sink and 45 observer errors must be counted. Draining returns independent batches.
- [Broker boundaries](../pkg/rabbitmq/boundary_tests.blood) cover exact byte and confirm limits, prefetch, schema separation, metadata and partial routing. The broker tests also exercise [a missing destination](../pkg/rabbitmq/integration_tests.blood). A negative publisher confirmation can coexist with delivery on another queue.

## Fault detection

The [mutation runner](../scripts/mutation-tests.py) requires one named, uncached control test to pass first. It changes one expression at a time in a disposable workspace. A detection requires an assertion failure in the selected test source, with exactly one test run and no refusals. Compilation errors, generic traps and timeouts never count as detections. Each replacement must match exactly once. The runner restores the input before the next case.

The 18 selected faults cover missing runtime delays, unrecorded handler time, an invalid backoff boundary, a monotonic timestamp used as wall time, invalid key acceptance, capacity and worker limits, extra pending credit, wrong addressed targets, version mismatch, closed intake, missing partial status, one excess attempt, failure reason loss, cancellation counted as success, a missing sink, observer error loss and stale settlement. This is a list of specific faults that tests can detect. It gives no percentage estimate for all possible defects or concurrent schedules.

See the [release matrix](release-notes.md) for the FR and T mapping.
