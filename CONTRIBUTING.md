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

Keep library test cases under [tests](tests). Blood downloads every source in a package directory, including inline tests. Run `scripts/check-materials.sh` to check the package layout. See [test coverage](docs/testing.md) for test locations, fault injection and guard runs. For lifecycle changes, also run [native heap stress](docs/stress.md) on Linux and the [bounded admission model](model/README.md).

Use `dev` for development and run checks locally. Branch pushes and pull requests have no automatic checks in this configuration. Before a release, choose **Actions → Release checks → Run workflow** and select the branch to verify. This runs Core, RabbitMQ and the release materials check. For a narrower check, run **Core** or **RabbitMQ** manually. Pushing the `v0.1.0` tag triggers the release checks, including installation from that tag. These workflows cannot create tags, publish or deploy.

Keep Core free of unsafe code, FFI, network dependencies and ambient application state. Validate configuration before admitting events. Test each observable result, including overload, cancellation and secondary errors. Use fresh native runs for races. Provide both workload parameters and raw data for performance changes.

In a pull request, describe the changed guarantee, failure paths, checks actually run and any limitations. Note migration steps for incompatible API changes. Keep dependencies and capability grants minimal. Do not include generated executables, caches, credentials or real payloads. Follow [SECURITY.md](SECURITY.md) for sensitive issues.

Keep generated measurements in the ignored `measurements/` directory. Run [the benchmark suite](docs/benchmarks.md) for performance changes. Include the tested revision, conditions and a summary of the trade-offs in the review. Keep raw data, profiles and logs outside Git. For a release, attach the verified archive separately and link to it from the summary.
