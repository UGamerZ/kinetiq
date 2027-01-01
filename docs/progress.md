# QA checkpoint

```json
{
  "candidate": "kinetiq 0.1.0",
  "status": "Revised Core and RabbitMQ candidate. The owner elected to keep RC status and defer release. Prior results are historical. Awaiting the new hosted matrix and full serial comparison.",
  "platform": "Debian 13 Linux x86_64",
  "toolchain": "Blood 0.0.28 #de7e0ab5, Clang 19.1.7",
  "completed_local": [
    "M0",
    "M1",
    "M2",
    "M3",
    "M4",
    "M5",
    "M6"
  ],
  "pending_gates": [
    "E owner and release acceptance"
  ],
  "restore": [
    "workspace.blood",
    "pkg/core",
    "pkg/testing",
    "pkg/diagnostics",
    "pkg/rabbitmq",
    "scripts/broker-workspace.blood.in",
    "examples",
    "docs/release-notes.md",
    "docs/sustained.md",
    "docs/adr/0008-allocator-sensitivity.md",
    "docs/acceptance-benchmarks.md",
    "benchmarks/results/acceptance",
    "docs/testing.md",
    "docs/adr/0009-deferred-destruction.md",
    "benchmarks/results/disposal"
  ],
  "review": [
    "Reproduced and fixed success after an elapsed shutdown deadline",
    "Split admission and progress locks, checked capacity caches with the two-route model",
    "Reproduced and fixed unwanted redelivery on one-shot RabbitMQ pulls",
    "Checked owned payloads, per-ID publish/stop races, both broker queues and rejection reasons",
    "Parent cancellation and Started observer deadline fixed",
    "Bounded reconnect attempts and guarded settlement replay",
    "Added optional caller-owned result vector and checked cross-engine schema conflicts",
    "Rejected invalid transport keys and blank subscription IDs before invoking handlers",
    "Verified all 18 retry and terminal notifications and both failure records",
    "Confirmed identical local benchmark binaries and reran the changed broker benchmark",
    "Fixed cold cache setup and exercised retry of the same event with simulated time",
    "Verified rejection precedence during drain and external shutdown after retry scheduling",
    "Observed loss with a missing classic DLQ and checked actual queue type, durability and depths",
    "Compared 1,500 traces against independent FIFO lists, measured bounded telemetry losses",
    "Checked exact configuration and broker limit boundaries and concurrent control operations",
    "Verified real nonzero retry delays and per-route handler time lower and upper bounds",
    "Compared prior, aligned state, bounded return channel and their combination in 48 isolated native windows. Included independent lifetime tests and an allocation cutoff.",
    "Fixed broker cancellation and redelivery, disabled timeouts, partial confirm evidence, JSON surrogate validation and demo output escaping."
  ],
  "commands": {
    "scripts/check.sh": "zero lint findings, three local examples built and ran",
    "scripts/test.sh": "20 VM, 72 native, 3 x 54 test support cases, 7 spike tests and 4 expected compiler refusals passed",
    "scripts/external.sh": "independent workspace consumer passed with Clock and Scheduler only for Core",
    "scripts/stress.sh": "3 x 1024 lifecycle cycles, 0 retained tracked allocations at exit in 3 heap profiles",
    "docs/stress.md": "3 x 9984 extended cycles, 479232 deliveries completed",
    "scripts/bench.sh --smoke": "24 cases passed",
    "scripts/sustained.sh --smoke": "9 current cases passed, 18 with historical builds",
    "scripts/broker.sh": "13 pure VM, 36 native and process checks passed",
    "scripts/broker.sh --bench": "Prior measurement at 1b1ed80, 191.38/s median, 5 x 100 round trips",
    "scripts/external.sh --git": "standalone Git dependency passed after declaring Clock and Scheduler in the Core and consumer manifests",
    "scripts/test.sh --release": "72/72 passed",
    "scripts/test.sh --model": "Empty cache, lock unchanged. 4 VM and 4 native passed including both expected counterexamples",
    "scripts/check-recordings.sh": "Verified 75 live runs, 360 bursts and 500 broker round trips on 1b1ed80, plus the earlier series and allocator trials",
    "scripts/external.sh --git --github": "Prior measurement matched the revision on both hosted platforms with a second cold install and unchanged lockfile",
    "scripts/test.sh --guard": "72/72 passed in each of two modes",
    "python3 scripts/mutation-tests.py": "19 unchanged controls passed and all 23 injected faults triggered the intended assertions",
    "README.md": "Previous pin and all three local examples ran from a cold cache"
  },
  "limitations": [
    "One of five 64 B pairs below 70% in the acceptance series. Core was slower than Reviewed at 1 and 16 KiB. A previous default 16 KiB replication missed the reference in 6 of 8 pairs.",
    "shared-host measurement variability",
    "remote TLS and broker cluster not evaluated",
    "cooperative deadlines",
    "Blood pre-alpha"
  ],
  "blockers": [
    "Release acceptance and release tag require owner approval"
  ],
  "next": [
    "Verify CI including Linux arm64 and a cold Git checkout",
    "Run 108 live windows followed by all bursts and loopback broker samples, verify and archive",
    "Keep the RC untagged and await owner acceptance for a release"
  ],
  "deferred": [
    "P2 as listed in docs/spec-v0.1.0.md"
  ],
  "ci": {
    "prior_core": "https://github.com/UGamerZ/kinetiq/actions/runs/53033173921",
    "prior_broker": "https://github.com/UGamerZ/kinetiq/actions/runs/53033173823"
  },
  "prior_measurements": {
    "live": "75 processes. Ordinary Core/raw medians 82.1%, 102.0%, 99.3%. All 209438417 admitted Core deliveries completed. See docs/acceptance-benchmarks.md.",
    "bursts": "360 serial samples in benchmarks/results/acceptance/bursts",
    "audit": "scripts/check-recordings.sh",
    "allocator": "48 short and 32 long Linux trials on commit 86854ea. 16 KiB default Core/raw median 65.7% (2/8 pairs at least 70%). At 8 MiB trim threshold 74.0% (5/8), with higher p99.",
    "revision": "1b1ed80e6277a82710f2c9edd17b48a3973729ab",
    "historical": "The earlier serial comparison measured 77.7%, 97.4% and 84.7%."
  }
}
```
