# Kinetiq 0.1.0 release candidate

This candidate includes Core and an optional RabbitMQ adapter. It has no release tag. The [hosted matrix](compatibility.md) covers Linux x86-64 and macOS arm64 with Blood 0.0.28. All three local examples, the independent consumer and the disposable broker demo run from the [README](../README.md).

## Acceptance evidence

| Gate | Observed result |
|---|---|
| A / M0 | [SP-01 through SP-06](spikes.md) passed. Blood 0.0.28 and Clang 19.1.7 installed and checked. |
| B / M1–3 | FR-01–10 passed locally. See the test mapping below. |
| C / M4–5 | FR-11–12, clean workspace and local Git consumers, all three local examples, release builds, stress, model and benchmark workloads passed locally. Hosted matrix and upstream HTTPS passed at `feb5287`. Release tag install pending. |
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
- `scripts/test.sh` ran 20 pure VM tests, 63 native workspace tests, then 50 native test support cases at each of three thread settings (1, 2 and 4). Language probes ran 5 native and 1 VM tests, and packaging ran 1 native test and an executable. All selected tests passed with zero skipped or refused. Four negative programs were refused for the intended diagnostic classes. The fresh release-mode native workspace run also passed 63/63. Both native guard modes passed all 63 tests. See [test coverage and fault injection](testing.md).
- [Model](../model/README.md) passed 4 VM and 4 native tests including two deliberately broken transitions. The two-route model explored 6,225 states across six capacity and budget combinations. [T11 stress](stress.md) ran three processes with 1,024 lifecycles each. The extended run completed 479,232 deliveries over another 29,952 lifecycles. Three independent heap profiles ended with zero retained tracked allocations.
- `scripts/external.sh` built and ran a clean workspace consumer with only Clock and Scheduler granted to Core. `scripts/external.sh --git` fetched the committed package into a separate cache and passed. The local Git test also passed from a shallow clone. Upstream HTTPS passed on both hosted runners at `feb5287` including a second fetch from the lock into an empty cache. The release tag remains pending.
- `scripts/broker.sh` passed 9 VM and 23 fresh native tests and separate process checks on a disposable broker. The previous six-test suite also passed with an empty package cache. See [broker limits and measurements](rabbitmq.md).
- [Serial live measurements](sustained.md) include 75 processes covering raw Channel, two prior implementations and the two current APIs. Current ordinary Core achieved 77.7%, 97.4% and 84.7% of raw median throughput for 64 B, 1 KiB and 16 KiB. Two 64 B pairs and one 16 KiB pair fell below 70%. The 1 KiB and 16 KiB medians regressed relative to the previous candidate. See [ADR 0007](adr/0007-serial-qa.md).
- A [separate eight-run 16 KiB comparison](adr/0008-allocator-sensitivity.md) measured **65.7% of Channel** under default settings and 74.0% under a process-local glibc experiment. The higher threshold improved throughput and worsened p99 latency. Kinetiq retains the host defaults. The 70% target is not consistently met.
- [Serial finite bursts](benchmarks.md) include 360 fresh samples. Single-worker ratios were 93.5%, 83.3% and 104.7%. [Loopback RabbitMQ](rabbitmq.md) completed 500 measured round trips at a median of 179.48/s after transport validation changed. The prior run recorded 195.49/s.

## Defects reproduced during review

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
