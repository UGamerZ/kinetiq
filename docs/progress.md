# QA checkpoint

```json
{
  "candidate": "kinetiq 0.1.0",
  "status": "Post-review Core and RabbitMQ release candidate verified on Blood 0.0.30. Owner deferred release, license adoption and tag.",
  "platform": "Debian 13 Linux x86_64",
  "toolchain": "Blood 0.0.30 #b47e811c, Clang 19.1.7",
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
    "benchmarks/results/disposal",
    "docs/rc-benchmarks.md",
    "docs/adr/0010-burst-variance.md",
    "benchmarks/results/rc",
    "docs/adr/0011-blood-0030.md",
    "docs/rc30-benchmarks.md",
    "benchmarks/results/rc30",
    "docs/adr/0012-paused-consumer.md",
    "docs/review-benchmarks.md",
    "benchmarks/results/review",
    "benchmarks/results/stress"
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
    "Fixed broker cancellation and redelivery, disabled timeouts, partial confirm evidence, JSON surrogate validation and demo output escaping.",
    "Updated the compiler and first-party packages after review of 44 Blood advisories. Retained the 0.0.28 results and restored historical inputs separately.",
    "Direct polling of timed attempts under one-thread saturation, cross-job isolation and the 64-worker limit",
    "Prevent unsigned wraparound for pre-epoch readings and escape untrusted diagnostic labels",
    "Validate broker and client limits, uncached per-case outcomes and required distribution files"
  ],
  "limitations": [
    "p99 increased at 64 B and 1 KiB versus Prior. Deferred destruction can hold up to four settled copies per engine while idle.",
    "shared-host measurement variability",
    "remote TLS and broker cluster not evaluated",
    "cooperative deadlines",
    "Blood pre-alpha"
  ],
  "blockers": [
    "Release acceptance and release tag require owner approval"
  ],
  "next": [
    "Retain the release candidate without tagging or changing main. Release and license decisions remain with the owner."
  ],
  "deferred": [
    "P2 as listed in docs/spec-v0.1.0.md"
  ],
  "prior_measurements": {
    "live": "75 processes. Ordinary Core/raw medians 82.1%, 102.0%, 99.3%. All 209438417 admitted Core deliveries completed. See docs/acceptance-benchmarks.md.",
    "bursts": "360 serial samples in benchmarks/results/acceptance/bursts",
    "audit": "scripts/check-recordings.sh",
    "allocator": "48 short and 32 long Linux trials on commit 86854ea. 16 KiB default Core/raw median 65.7% (2/8 pairs at least 70%). At 8 MiB trim threshold 74.0% (5/8), with higher p99.",
    "revision": "1b1ed80e6277a82710f2c9edd17b48a3973729ab",
    "historical": "The earlier serial comparison measured 77.7%, 97.4% and 84.7%."
  },
  "blood_28_measurements": {
    "revision": "099da1915974f429e666725e8b64f964fb0bb94d",
    "live": "108 processes. Core/raw 93.2%, 197.9% and 188.5%. 294957134 measured Core admissions and completions. At 16 KiB +40.0% against Reviewed, +138.1% against Prior.",
    "bursts": "360 serial observations. Below 70% in single64 and retry10. See ADR 0010 for CPU profiles and two additional sets of 100 pairs.",
    "audit": "scripts/check-recordings.sh"
  },
  "blood_28_commands": {
    "scripts/check.sh": "zero lint findings, three local examples built and ran",
    "scripts/test.sh": "20 VM, 72 native, 3 x 54 test support cases, 7 spike tests and 4 expected compiler refusals passed",
    "scripts/external.sh": "independent workspace consumer passed with Clock and Scheduler only for Core",
    "scripts/stress.sh": "3 x 1024 lifecycle cycles, 0 retained tracked allocations at exit in 3 heap profiles",
    "docs/stress.md": "3 x 9984 extended cycles, 479232 deliveries completed",
    "scripts/bench.sh --smoke": "24 cases passed",
    "scripts/sustained.sh --smoke": "9 current cases passed, 18 with historical builds",
    "scripts/broker.sh": "13 pure VM, 36 native and process checks passed",
    "scripts/broker.sh --bench": "198.83/s median, five clients with 100 measured round trips each",
    "scripts/external.sh --git": "standalone Git dependency passed after declaring Clock and Scheduler in the Core and consumer manifests",
    "scripts/test.sh --release": "72/72 passed",
    "scripts/test.sh --model": "Empty cache, lock unchanged. 4 VM and 4 native passed including both expected counterexamples",
    "scripts/check-recordings.sh": "108 live processes, 360 bursts, two 400-sample burst follow-ups and 500 broker round trips, plus all earlier recordings",
    "scripts/external.sh --git --github": "Passed on Linux x86-64, Linux arm64 and macOS arm64 including a second cold fetch with an unchanged lock",
    "scripts/test.sh --guard": "72/72 passed in each of two modes",
    "python3 scripts/mutation-tests.py": "19 unchanged controls passed and all 23 injected faults triggered the intended assertions",
    "README.md": "Pinned candidate consumer and all three local examples checked"
  },
  "blood_28_ci": {
    "prior_core": "https://github.com/UGamerZ/kinetiq/actions/runs/53033173921",
    "prior_broker": "https://github.com/UGamerZ/kinetiq/actions/runs/53033173823",
    "measured_core": "https://github.com/UGamerZ/kinetiq/actions/runs/53092957203",
    "measured_broker": "https://github.com/UGamerZ/kinetiq/actions/runs/53092957206"
  },
  "ci": {
    "triggers": "Development continues on dev. Core and RabbitMQ run manually or through Release checks. Only the v0.1.0 tag starts Release checks automatically.",
    "measured_core": "https://github.com/UGamerZ/kinetiq/actions/runs/53105157700",
    "measured_broker": "https://github.com/UGamerZ/kinetiq/actions/runs/53105157709"
  },
  "measurements": {
    "revision": "13021e8c532293b0b7b8598706539fd6c3c6ee20",
    "live": "All 262663088 ordinary Core admissions completed. 86.2%, 176.4% and 204.1% of raw. All 18 pairs exceeded 70%. Tail latency above Prior at 64 B and 16 KiB.",
    "bursts": "360 observations plus 800 additional observations. Short 64 B burst 68.3%, then 96.1%. Paused 1000-offer run 67.7%, then 65.9%. See ADR 0012 and 4000 phase diagnostics.",
    "audit": "scripts/check-recordings.sh"
  },
  "commands": {
    "scripts/check.sh": "zero lint findings, three local examples built and ran",
    "scripts/test.sh": "20 VM, 79 native, 3 x 59 test support cases, 7 spike tests and 4 expected compiler refusals passed",
    "scripts/external.sh": "independent workspace consumer passed with Clock and Scheduler only for Core",
    "scripts/stress.sh": "3 x 1024 lifecycle cycles, 0 retained tracked allocations at exit in 3 heap profiles",
    "scripts/bench.sh --smoke": "24 cases passed",
    "scripts/sustained.sh --smoke": "9 current cases passed, 18 with historical builds",
    "scripts/broker.sh": "13 pure VM, 37 native and process checks passed",
    "scripts/broker.sh --bench": "500 sequential round trips, median 158.90/s",
    "scripts/external.sh --git": "standalone Git dependency passed after declaring Clock and Scheduler in the Core and consumer manifests",
    "scripts/test.sh --release": "79/79 passed",
    "scripts/test.sh --model": "Empty cache, lock unchanged. 4 VM and 4 native passed including both expected counterexamples",
    "scripts/check-recordings.sh": "108 sustained, 360 bursts, 800 additional burst samples, 4000 timed cycles, 500 round trips and historical recordings",
    "scripts/external.sh --git --github": "Passed on Linux x86-64, Linux arm64 and macOS arm64 including a second cold fetch with an unchanged lock",
    "scripts/test.sh --guard": "79/79 passed in each of two modes",
    "python3 scripts/mutation-tests.py": "21 unchanged controls passed and all 25 injected faults triggered the intended assertions",
    "README.md": "Pinned candidate consumer and all three local examples checked",
    "scripts/stress.sh --extended": "479232 verified deliveries, 234 RSS readings in three processes",
    "scripts/check-materials.sh": "Required artifacts present. Missing and empty fixtures rejected."
  },
  "pre_review_ci": {
    "measured_core": "https://github.com/UGamerZ/kinetiq/actions/runs/53098573379",
    "measured_broker": "https://github.com/UGamerZ/kinetiq/actions/runs/53098573416"
  },
  "pre_review_measurements": {
    "revision": "96c4472d07c83946df33c1b25605ee8e51a8fbf7",
    "live": "108 processes, 251216317 measured ordinary Core deliveries completed. Ratios to raw 87.8%, 178.3%, 223.1%. 16 KiB +67.8% vs Reviewed.",
    "bursts": "360 samples plus 400 repeated samples. All 12 primary medians at or above 70%.",
    "audit": "scripts/check-recordings.sh"
  }
}
```
