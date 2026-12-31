# Compatibility

| Target | Status for this local candidate |
|---|---|
| Debian 13 Linux x86-64 | Passed Core, examples, standalone workspace and local Git imports, stress, measurements and live RabbitMQ |
| macOS 15 Apple silicon | Required CI job configured, not run locally |
| Linux arm64 | Best effort, installer recognizes it, not run |
| Windows and WebAssembly | Outside the supported runtime matrix |
| Hosted CI | Three workflows statically checked, no hosted execution |
| GitHub HTTPS and release tag consumer | Not run, upstream checks pending and no published release |
| RabbitMQ 4.4.2, one private Docker node | Local Linux acceptance passed |
| Remote TLS, failover cluster, trusted durability across broker restarts | Not verified |

The root workspace pins Blood 0.0.28. Its release archive contains the precompiled standard library. Clang 19.1.7 was used locally. See [minimum host requirements](packaging.md) and [security limitations](../SECURITY.md). The VM is used for pure policies, a small interleaving model and deterministic simulated time. Native PoolTasks tests cover OS concurrency, timing and shutdown. The VM cannot substitute for those checks.

Kinetiq 0.1.0 has no stability promise across pre-1.0 releases. Pin a revision, keep the lock and run the independent consumer on upgrades. Wire version 1 is distinct from the compiler, package and application schema versions. Reject unsupported versions at ingress.
