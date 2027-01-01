# Kinetiq 0.1.0 release candidate

This candidate includes Core and an optional RabbitMQ adapter. It has no release tag. The [hosted matrix](compatibility.md) covers Linux x86-64 and macOS arm64 with Blood 0.0.28. All three local examples, the independent consumer and the disposable broker demo run from the [README](../README.md).

## Acceptance evidence

| Gate | Observed result |
|---|---|
| A / M0 | [SP-01 through SP-06](spikes.md) passed. Blood 0.0.28 and Clang 19.1.7 installed and checked. |
| B / M1–3 | FR-01–10 passed locally. See the test mapping below. |
| C / M4–5 | FR-11–12, clean workspace and local Git consumers, all three local examples, release builds, stress, model and benchmark workloads passed locally. Hosted matrix and upstream HTTPS passed at `1b1ed80`. Release tag install pending. |
| D / M6 | [SP-07 and T16](adr/0004-rabbitmq-gate.md) passed all nine local criteria. |
| E | **Open.** Owner sign-off and external release checks remain outstanding. |

### Functional mapping

| Contract | Runtime checks |
|---|---|
| FR-01 typed routing | T01, SP-01, four negative compiler fixtures and [two types in one running pipeline](../examples/order_pipeline/main.blood) |
| FR-02 fan-out | T02, T05, per-ID counters and a six-route, 16 KiB partial delivery with publisher buffer reuse |
| FR-03 competition | T03 checks all 10,000 indexes once and observes two busy slots while two items remain queued |
| FR-04 receipts | T04, T05, T10, T13, ordered partial results and addressed retry |
| FR-05 bounded execution | T03, T04, T11, queue capacity 8 and pending budget 1 including active work |
| FR-06 retry | T06, T07, pure clamping and saturating delay checks |
| FR-07 terminal failure | T07, exhausted and permanent failures, separate failed sink count |
| FR-08 lifecycle | T08, T09, T11, T13, T15, idle and full close, interruption, per-ID reconciliation of 1,101 racing offers, FIFO |
| FR-09 metrics | T12, in-flight and quiescent accounting, unknown label suppression and observer error counters |
| FR-10 middleware | T06, T07, T12, stage observations, no repeated business call on diagnostic failure |
| FR-11 test utilities | Recording, Broken, deterministic IDs, Clock.Fixed, Clock.Test and VM SimClock |
| FR-12 transport | Typed dispatch, settlement provenance and stale-generation check, T14 import and T16 broker runs |

### Linux results

- `scripts/check.sh` passed check and lint with zero findings and built and executed all three local programs.
- `scripts/test.sh` ran 20 pure VM tests, 72 native workspace tests, then 54 native test support cases at each of three thread settings (1, 2 and 4). Language probes ran 5 native and 1 VM tests, and packaging ran 1 native test and an executable. All selected tests passed with zero skipped or refused. Four negative programs were refused for the intended diagnostic classes. The fresh release-mode native workspace run also passed 72/72. Both native guard modes passed all 72 tests. See [test coverage and fault injection](testing.md).
- [Model](../model/README.md) passed 4 VM and 4 native tests including two deliberately broken transitions. The two-route model explored 6,225 states across six capacity and budget combinations. [T11 stress](stress.md) ran three processes with 1,024 lifecycles each. The extended run completed 479,232 deliveries over another 29,952 lifecycles. Three independent heap profiles ended with zero retained tracked allocations.
- `scripts/external.sh` built and ran a clean workspace consumer with only Clock and Scheduler granted to Core. `scripts/external.sh --git` fetched the committed package into a separate cache and passed. The local Git test also passed from a shallow clone. Upstream HTTPS passed on both hosted runners at `1b1ed80` including a second fetch from the lock into an empty cache. The release tag remains pending.
- `scripts/broker.sh` passed 13 VM and 36 fresh native tests and separate process checks on a disposable broker. The previous six-test suite also passed with an empty package cache. See [broker limits and measurements](rabbitmq.md).
- [Historical measurements](acceptance-benchmarks.md) cover 75 live processes, 360 bursts and 500 broker round trips at `1b1ed80`. Core reached 82.1%, 102.0% and 99.3% of the raw medians at 64 B, 1 KiB and 16 KiB. Fourteen of fifteen individual pairs reached 70%. Against the older Reviewed build, Core rates changed by +32.7%, −5.7% and −24.6%. At 16 KiB Core p99 reached 432.1 µs, versus 187.9 µs for Channel and 304.1 µs for Reviewed.
- [Previous series](sustained.md) and [a separate eight-run 16 KiB comparison](adr/0008-allocator-sensitivity.md) include a 65.7% result with default heap settings. Kinetiq retains the host defaults. A higher ratio in the acceptance series reflects slower raw measurements. The optimization reference is not consistently met.
- [Finite bursts](acceptance-benchmarks.md#finite-bursts) measured 83.2%, 79.0% and 90.7% in single-worker cases. The 1,000-offer saturation and 1% retry cases recorded 66.8% and 69.1%. [Loopback RabbitMQ](rabbitmq.md) reached a median 191.38/s.
- All 23 injected faults triggered the intended native assertions. The [mutation runner](testing.md#fault-detection) checks each unmodified control before injection.
- The [previous acceptance run](acceptance-benchmarks.md) is reproducible using the stored source patches. The updated [serial runner](sustained.md) adds that exact Core to the rotation.

## Defects reproduced during review

- A cancelled RabbitMQ handler could run again or settle the original delivery. [Cancellation tests](../pkg/rabbitmq/cancellation_tests.blood) now check redelivery. Cooperative cancellation can still race an ACK or NACK already in progress.
- The publisher accepted disabled timeouts and discarded partial evidence after channel failure. [Confirm tests](../pkg/rabbitmq/publisher_tests.blood) cover both cases, including a real channel closure and a simulated missing final tag.
- Escaped surrogate errors could become replacement text and required non-finite numbers could become undecodable JSON. [Wire tests](../pkg/rabbitmq/unicode_tests.blood) exercise publication and dead-letter routing. Optional non-finite numbers and custom codecs still require application validation.
- The demo now redacts event IDs containing terminal controls, verified with a two-process publish and consume check.

- Unmatched addresses could return NoRoute during drain. The admission lock now orders all unmatched offers with shutdown. [T08 and T10](../pkg/testing/contract_tests.blood) cover all four phases. An [external stop](../pkg/testing/cancellation_tests.blood) also checks cancellation after retry scheduling.
- With no receipt in the package cache, frozen fetch refused to download the model dependency. The setup now compares the lock byte for byte after fetching and requires frozen compilation.
- A classic broker queue can acknowledge a negative settlement without retaining a copy in an unavailable DLQ. [The failure test](adr/0004-rabbitmq-gate.md) checks a healthy and a missing destination.

- The shutdown alarm could lose a race to an immediate handler return. An elapsed drain deadline now wins even if the alarm task has yet to run. See [T09](../pkg/testing/additional_tests.blood).
- A single-message RabbitMQ pull could reserve extra messages and cause unexpected redelivery on the next channel. The pull now requests one credit and confirms consumer cancellation before settling. See the [broker regression](../pkg/rabbitmq/integration_tests.blood).
- The previous burst test could not establish sustained throughput, and the second broker queue was checked only by depth. The new workloads measure sustained completed deliveries and the broker tests inspect all 32 unique IDs on both routes.

- The transport helper accepted a blank subscription ID and matching invalid schema keys. Reproduced the failure in the VM, then verified rejection in both engines. The retry observer test checks all 18 notifications in order, including terminal outcomes and shutdown.
- Cancellation while receiving a continuous backlog could leave intake open. Expiry during a Started observer could allow a late side effect. Both cases and stop between two fan-out admissions now have [controlled regressions](../pkg/testing/cancellation_tests.blood).
- The new topology check refuses ambiguous versioned bindings and duplicate IDs across typed groups at the composition root. The order pipeline exercises it before opening the engines.
- RabbitMQ now caps reconnect attempts even across slow failures. Uncertain settlement after a successful ACK or NACK write does not start a new pull. See [SP-07 and T16](adr/0004-rabbitmq-gate.md) for the limits of fault injection.

## Final review

The operational checks cover nonblocking admission, shared slot reservation, cancellation while waiting, one terminal outcome per accepted copy, ownership of issued tasks and channels, and concurrent callbacks. The package review verified the isolated broker graph, Clock and Scheduler only for Core, pinned dependencies and no Core FFI or unsafe code. No production data or credentials are required. Caller-provided code still needs review. Pre-alpha ownership checking, potential indefinite waits for uncooperative handlers, volatile memory, best-effort dead lettering and ambiguous external effects remain material limitations.

## Owner checklist before release

- [ ] Accept the public API, project name and proposed MIT license.
- [ ] Review the Linux evidence, performance limitations and RabbitMQ scope.
- [x] Run hosted Linux and Apple silicon jobs on a reviewed commit, including the fetched consumer.
- [ ] Verify installation from the actual release tag before announcing distribution.

No automated publication is configured. See [compatibility](compatibility.md) and [security](../SECURITY.md).
