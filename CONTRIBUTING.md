# Contributing

Read [the specification](docs/spec-v0.1.0.md), the decisions in [docs/adr](docs/adr) and [the current checkpoint](docs/progress.md). Use the pinned compiler and [setup instructions](docs/packaging.md). Keep public documentation in English.

Before proposing changes, run from the repository root with Clang and Blood on PATH.

```sh
scripts/check.sh
scripts/test.sh
scripts/external.sh
scripts/bench.sh --smoke
scripts/sustained.sh --smoke
```

See [test coverage](docs/testing.md) for the fault injection and guard runs. For lifecycle changes, also run [native heap stress](docs/stress.md) on Linux and the [bounded admission model](model/README.md).

Use `dev` for development and run checks locally. Branch pushes and pull requests have no automatic checks in this configuration. Before a release, choose **Actions → Release checks → Run workflow** and select the branch to verify. This runs Core, RabbitMQ and the release materials check. For a narrower check, run **Core** or **RabbitMQ** manually. Pushing the `v0.1.0` tag triggers the release checks, including installation from that tag. These workflows cannot create tags, publish or deploy.

Keep Core free of unsafe code, FFI, network dependencies and ambient application state. Validate configuration before admitting events. Test each observable result, including overload, cancellation and secondary errors. Use fresh native runs for races. Provide both workload parameters and raw data for performance changes.

In a pull request, describe the changed guarantee, failure paths, checks actually run and any limitations. Note migration steps for incompatible API changes. Keep dependencies and capability grants minimal. Do not include generated executables, caches, credentials or real payloads. Follow [SECURITY.md](SECURITY.md) for sensitive issues.

For release review, the [verification script](scripts/verify-results.py) compares the saved samples to the sources being reviewed. Follow the [sustained](docs/sustained.md) and [burst](docs/benchmarks.md) procedures when measuring a new revision. Keep the previous source fingerprints with any historical comparisons.
