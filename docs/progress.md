# Local checkpoint

```json
{
  "candidate": "kinetiq 0.1.0",
  "status": "Local candidate validated. Hosted Linux and macOS jobs have not started. Owner review and a release tag remain pending.",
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
    "C hosted matrix and upstream HTTPS install",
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
    "Confirmed identical local benchmark binaries and reran the changed broker benchmark"
  ],
  "commands": {
    "scripts/check.sh": "zero lint findings, three local examples built and ran",
    "scripts/test.sh": "7 pure VM, 35 native, 3 x 24 integration, 7 spike tests and 4 expected compiler refusals passed",
    "scripts/external.sh": "independent workspace consumer passed with Clock and Scheduler only for Core",
    "scripts/stress.sh": "3 x 1024 lifecycle cycles, 0 retained tracked allocations at exit in 3 heap profiles",
    "docs/stress.md": "3 x 9984 extended cycles, 479232 deliveries completed",
    "scripts/bench.sh --smoke": "24 cases passed",
    "scripts/sustained.sh --smoke": "9 current cases passed, 15 with historical builds",
    "scripts/broker.sh": "8 native plus process checks, all 9 scenarios passed",
    "scripts/broker.sh --bench": "5 x 100 isolated round trips after validation fix, median 179.48/s. Previous 195.49/s.",
    "scripts/external.sh --git": "standalone Git dependency passed after declaring Clock and Scheduler in the Core and consumer manifests",
    "scripts/test.sh --release": "35/35 passed",
    "scripts/test.sh --model": "4 VM and 4 native passed including both expected counterexamples",
    "scripts/check-recordings.sh": "Verified 75 live runs, 360 finite samples, both broker snapshots and 80 allocator trials"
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
    "GitHub returned HTTP 403 on the CI branch push. Wait for the owner to request a retry and verify connector access before another push.",
    "No approved release tag or owner sign-off"
  ],
  "next": [
    "Once authorized access is confirmed, push ci/kinetiq-v0.1.0-qa and inspect the Linux, macOS and RabbitMQ jobs",
    "Review evidence and license with owner",
    "Verify Git installation from an approved release tag"
  ],
  "deferred": [
    "P2 as listed in docs/spec-v0.1.0.md"
  ]
}
```
