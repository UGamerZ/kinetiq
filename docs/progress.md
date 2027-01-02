# Current checkpoint

```json
{
  "candidate": "Hemoflux 0.1.0 RC",
  "package": "github:UGamerZ/hemoflux (pkg/core)",
  "rabbitmq": "hemoflux.e.*, hemoflux.q.*, hemoflux.dead.* with wire version 1",
  "branch": "dev",
  "toolchain": "Blood 0.0.30",
  "completed": ["M0–M6", "Gates A–D"],
  "checks": {
    "scripts/check.sh": "workspace and four local examples passed",
    "scripts/external.sh": "explicit and single-handler examples passed with local files and a temporary Git snapshot",
    "scripts/test.sh --unit": "24 VM, 31 native passed",
    "scripts/test.sh": "24 VM, 92 native (87 workspace and 5 private queue tests), 79 repeated at 1/2/4 threads",
    "scripts/test.sh --release": "92 native passed",
    "scripts/test.sh --guard": "92 native passed in each guard mode",
    "scripts/negative.sh": "8 expected compiler refusals for payloads, engine ownership, publisher access and worker handlers",
    "scripts/mutation-tests.py": "23 native controls passed, 27 injected faults detected",
    "scripts/test.sh --model": "4 VM and 4 native passed",
    "scripts/broker.sh --unit": "22 VM and 22 native passed without a broker",
    "scripts/broker.sh": "22 VM, 47 native and process checks passed with Docker and with --local",
    "scripts/bench.sh --smoke": "passed",
    "scripts/sustained.sh --smoke": "passed"
  },
  "restore": ["docs/implementation-plan.md", "docs/testing.md", "docs/benchmarks.md"],
  "next": ["Keep measurements outside Git", "Await owner approval before release"],
  "blocker": "Gate E deferred by owner, including MIT adoption and release tag",
  "deferred": ["Remote TLS and cluster testing", "P2"]
}
```

Only `main` carries release CI. Local checks cover development. Publishing a full GitHub Release from `main` starts the hosted checks.
