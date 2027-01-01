# Blood capability checks

## Fixed compiler rerun

Blood 0.0.30 (#b47e811c, store #0a10e4f8), release tag commit `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309`. [ADR 0011](adr/0011-blood-0030.md) explains the pin change. Checked the bundled skill, upgrade guide, CLI help and exported `kinetiq.*` signatures. On Debian 13 x86-64 with Clang 19.1.7, `scripts/test.sh` repeated the five native and one VM language probes, the package probe and executable, and the four negative fixtures. Both VM and native model tests passed with the release's `verify` package. No Core or adapter API change was necessary.

## Original baseline

Blood 0.0.28 (#de7e0ab5, store #b6a0044a), release tag c3b7430d145ebedb7248e0b92a86780d14c8c211, Debian 13 x86_64, Clang 19.1.7. Verified release SHA256SUMS and reviewed release notes, SECURITY and the installed share/skill/SKILL.md. See SECURITY.md for advisory review.

Inspected `blood --help`, `blood guide` (language, ownership, effects, concurrency, testing, packages), `blood map --sig 'std.sync.*Channel*' 'std.*Mutex*' std.tasks.for_n_bounded`, `blood pkg search schedule` and `blood pkg add schedule --dry-run`. Schedule would add a Clock grant. Core needs only a saturating deterministic delay and interruptible Tasks waits. Use the standard Clock test providers and explicit counter snapshots instead of pulling in a telemetry stack.

Run from spikes/language with BLOOD_NO_VERDICT_CACHE=1. `blood check`, `blood test --engine native --skip-tag sim` (5 passed), `blood test --engine vm --tag sim` (1 passed).

* SP-01. Inline borrowed closures can carry effects through a generic scoped fork. Order uses Tax and a typed failure, Ping uses Clock. No stored callbacks.
* SP-02. Moved Envelope returned in both Full and Closed, retried on b. Channel of view str refused with [access] rejected trait_impl, no impl of Portable. Every linear queue released.
* SP-03. Explicit clone per subscriber, tested beyond inline str length. O(payload bytes × subscriptions) for owned variable sized payloads.
* SP-04. PoolTasks parallel_for drained two closed, previously full queues with 1+2 workers. 64 maximum independent parallel_for runs, 8 MiB stack per pool worker per guide. Never assume all slots run simultaneously.
* SP-05. A controlled first failure is retried with the same order ID and payload. The handler asserts both fields on each call and succeeds only on the second call. Deterministic VM sleep advances SimClock by exactly 10 ms. Native explicitly refused the VM case with “the test runs VM fibers”. The separate native test advances Clock.Test by the same delay with PoolTasks. Both probes check token cancellation after the retry. T06 separately checks the actual Core retry loop.
* SP-06. In spikes/packaging run blood pkg lock, blood --frozen check, blood --frozen test --engine native and blood --frozen run consumer.main. Passed, one test. Standalone Path outside workspace failed (“does not resolve to a workspace member”). Explicit workspace with caps [] worked for the spike. A fetched Core package additionally requires Clock and Scheduler. The [Git consumer](packaging.md) checks the resolved lock and grants. VM refused the channel test (“host effects require native execution”).
* SP-07. See [broker gate](adr/0004-rabbitmq-gate.md) for the independent, live test matrix.
