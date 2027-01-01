# Compatibility

| Target | Status for this release candidate |
|---|---|
| Debian 13 Linux x86-64 | Passed Core, examples, standalone workspace and local Git imports, stress, measurements and live RabbitMQ |
| macOS 15 Apple silicon | Passed the required native, VM, release, examples, model and Git checks in hosted CI |
| Linux arm64 | Best effort, passed native, VM, guard, release, model, stress, examples and Git checks on Ubuntu 24.04 arm64 |
| Windows and WebAssembly | Outside the supported runtime matrix |
| Hosted CI | [Core](https://github.com/UGamerZ/kinetiq/actions/runs/53092957203) and [RabbitMQ](https://github.com/UGamerZ/kinetiq/actions/runs/53092957206) passed at `099da19` |
| GitHub HTTPS and release tag consumer | HTTPS and a second cold-cache fetch passed on all three hosted platforms at `099da19`, tag unavailable |
| RabbitMQ 4.4.2, one private Docker node | Local Linux acceptance passed |
| Remote TLS, failover cluster, trusted durability across broker restarts | Not verified |

The first macOS attempt for the measured revision expired in the GitHub queue before a runner was assigned. The rerun on the same revision passed. Heap profiling, native guard modes and fault injection run on Linux. Tag installation runs only on the framework release tag.

The root workspace pins Blood 0.0.28. Its release archive contains the precompiled standard library. Clang 19.1.7 was used locally. See [minimum host requirements](packaging.md) and [security limitations](../SECURITY.md). The VM is used for pure policies, a small interleaving model and deterministic simulated time. Native PoolTasks tests cover OS concurrency, timing and shutdown. The VM cannot substitute for those checks.

Kinetiq 0.1.0 has no stability promise across pre-1.0 releases. Pin a revision, keep the lock and run the independent consumer on upgrades. Wire version 1 is distinct from the compiler, package and application schema versions. Reject unsupported versions at ingress.
