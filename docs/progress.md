# Local checkpoint

```json
{
  "candidate": "kinetiq 0.1.0",
  "status": "Local serial validation passed, pending hosted CI, tag installation and owner review.",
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
    "C hosted matrix and Git install",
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
    "docs/sustained.md"
  ],
  "review": [
    "Reproduced and fixed success after an elapsed shutdown deadline",
    "Split admission and progress locks, checked capacity caches with the two-route model",
    "Reproduced and fixed unwanted redelivery on one-shot RabbitMQ pulls",
    "Checked owned payloads, per-ID publish/stop races, both broker queues and rejection reasons",
    "Parent cancellation and Started observer deadline fixed",
    "Bounded reconnect attempts and guarded settlement replay",
    "Added optional caller-owned result vector and checked cross-engine schema conflicts"
  ],
  "commands": {
    "scripts/check.sh": "zero lint findings, three local examples built and ran",
    "scripts/test.sh": "7 pure VM, 35 native, 3 x 24 integration, 7 spike tests and 4 expected compiler refusals passed",
    "BLOOD_NO_VERDICT_CACHE=1 blood --frozen test --release --engine native --timeout 60": "35/35 passed",
    "scripts/external.sh": "independent workspace consumer passed with Clock and Scheduler only for Core",
    "scripts/stress.sh": "3 x 1024 lifecycle cycles, 0 retained tracked allocations at exit in 3 heap profiles",
    "docs/stress.md": "3 x 9984 extended cycles, 479232 deliveries completed",
    "model/README.md": "4 VM and 4 native passed including both expected counterexamples",
    "scripts/bench.sh --smoke": "24 cases passed",
    "scripts/sustained.sh --smoke": "9 current cases passed, 15 with historical builds",
    "scripts/broker.sh": "8 native plus process checks, all 9 scenarios passed",
    "scripts/broker.sh --bench": "5 x 100 sequential round trips in isolation, median 195.49/s",
    "scripts/external.sh --git": "standalone Git dependency passed after declaring Clock and Scheduler in the Core and consumer manifests"
  },
  "measurements": {
    "live": "75 processes with 5 s warm-up and 20 s measurement. Ordinary Core/raw medians 77.7%, 97.4%, 84.7% for 64 B, 1 KiB, 16 KiB",
    "bursts": "360 serial samples under benchmarks/results/serial/bursts",
    "audit": "scripts/check-recordings.sh"
  },
  "limitations": [
    "Two 64 B pairs and one 16 KiB pair missed 70%. Compared with the previous candidate the 1 KiB and 16 KiB medians fell.",
    "shared-host measurement variability",
    "remote TLS and broker cluster not evaluated",
    "cooperative deadlines",
    "Blood pre-alpha"
  ],
  "blockers": [
    "Hosted results pending",
    "No approved release tag or owner sign-off"
  ],
  "next": [
    "Run hosted matrix on dedicated CI branch",
    "Review evidence and license with owner",
    "Verify Git installation from an approved release tag"
  ],
  "deferred": [
    "P2 as listed in docs/spec-v0.1.0.md"
  ]
}
```
