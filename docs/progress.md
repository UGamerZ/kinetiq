# QA checkpoint

```json
{
  "candidate": "kinetiq 0.1.0",
  "status": "Both hosted platforms, the HTTPS consumer and RabbitMQ passed on feb5287. Expanded suites passed locally. Revalidate the expanded suite in CI and repeat the measurements.",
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
    "docs/adr/0008-allocator-sensitivity.md"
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
    "Checked exact configuration and broker limit boundaries and concurrent control operations"
  ],
  "commands": {
    "scripts/check.sh": "zero lint findings, three local examples built and ran",
    "scripts/test.sh": "20 VM, 63 native, 3 x 50 test support cases, 7 spike tests, 4 expected compiler refusals passed",
    "scripts/external.sh": "independent workspace consumer passed with Clock and Scheduler only for Core",
    "scripts/stress.sh": "3 x 1024 lifecycle cycles, 0 retained tracked allocations at exit in 3 heap profiles",
    "docs/stress.md": "3 x 9984 extended cycles, 479232 deliveries completed",
    "scripts/bench.sh --smoke": "24 cases passed",
    "scripts/sustained.sh --smoke": "9 current cases passed, 15 with historical builds",
    "scripts/broker.sh": "9 pure VM, 23 native and process checks passed",
    "scripts/broker.sh --bench": "5 x 100 isolated round trips after validation fix, median 179.48/s. Previous 195.49/s.",
    "scripts/external.sh --git": "standalone Git dependency passed after declaring Clock and Scheduler in the Core and consumer manifests",
    "scripts/test.sh --release": "63/63 passed",
    "scripts/test.sh --model": "Empty cache, lock unchanged. 4 VM and 4 native passed including both expected counterexamples",
    "scripts/check-recordings.sh": "Verified 75 live runs, 360 finite samples, both broker snapshots and 80 allocator trials",
    "scripts/external.sh --git --github": "Passed on both hosted platforms with a second cold install and unchanged lockfile",
    "scripts/test.sh --guard": "63/63 passed in each of two modes",
    "python3 scripts/mutation-tests.py": "13 unchanged controls passed and all 16 injected faults triggered the intended assertions"
  },
  "measurements": {
    "live": "75 processes with 5 s warm-up and 20 s measurement. Ordinary Core/raw medians 77.7%, 97.4%, 84.7% for 64 B, 1 KiB, 16 KiB",
    "bursts": "360 serial samples under benchmarks/results/serial/bursts",
    "audit": "scripts/check-recordings.sh",
    "allocator": "48 short and 32 long Linux trials on commit 86854ea. 16 KiB default Core/raw median 65.7% (2/8 pairs at least 70%). At 8 MiB trim threshold 74.0% (5/8), with higher p99."
  },
  "limitations": [
    "The 70% reference was missed in 2/5 pairs at 64 B, 1/5 at 16 KiB and 6/8 in a second default 16 KiB series. The 1 KiB and 16 KiB medians regressed against the previous build in the first series.",
    "shared-host measurement variability",
    "remote TLS and broker cluster not evaluated",
    "cooperative deadlines",
    "Blood pre-alpha"
  ],
  "blockers": [
    "Release acceptance and release tag require owner approval"
  ],
  "next": [
    "Check Linux, macOS and broker workflows on the updated branch",
    "Repeat the full serial measurements and record the results",
    "Verify installation from the approved release tag and record owner decisions"
  ],
  "deferred": [
    "P2 as listed in docs/spec-v0.1.0.md"
  ],
  "ci": {
    "core": "https://github.com/UGamerZ/kinetiq/actions/runs/53032391147",
    "broker": "https://github.com/UGamerZ/kinetiq/actions/runs/53032391154"
  }
}
```
