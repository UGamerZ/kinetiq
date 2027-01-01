# Security policy

Treat this build as an experimental release candidate. Use trusted source, payloads and test data. Keep secrets out of event bodies, logs, reports, command lines and examples. A bounded message count cannot prevent memory pressure from an oversized message. Limit sizes at ingress. Avoid untrusted input and production credentials.

Treat event IDs as data. The RabbitMQ demo prints only short ASCII identifiers with letters, digits, dots, underscores or hyphens. Apply equivalent controls to your own logs. Validate application-level constraints such as finite numbers before encoding. A round trip through a custom JSON codec can change values even if decoding succeeds. The mandatory return check retains one bounded batch of bodies for comparison. Set both the window and byte limit to match the available memory.

## Reporting

Use the repository's private security reporting channel if available. Otherwise, request a private contact from the maintainer without disclosing the problem publicly. Include the affected revision, `blood --version`, OS, architecture, expected behavior, impact and a minimal sanitized reproduction. Report compiler or runtime issues privately to [Blood](https://github.com/anomalyco/blood/security/advisories/new) as well.

## Trust and supply chain

- Only the current candidate is assessed. No support window or backports are guaranteed. The proposed project license is MIT, pending owner approval before release.
- Core uses Blood's bundled standard library. Blood is [MIT licensed](https://github.com/anomalyco/blood/blob/v0.0.30/LICENSE). Review its [third-party notices](https://github.com/anomalyco/blood/blob/v0.0.30/THIRD-PARTY-NOTICES.md) and [Unicode license](https://github.com/anomalyco/blood/blob/v0.0.30/UNICODE-LICENSE.txt) before redistribution.
- The isolated model uses the MIT-licensed first-party `verify` package from that same release. The separate broker harness pins [amqp.blood 0.2.0](https://github.com/infinitytmbots/amqp.blood/blob/bc7b6aa00649a130ac9950269734cf713ec6d738/LICENSE) (MIT), and Blood’s first-party `tls` and `tls.io`. Review the client’s [security limitations](https://github.com/infinitytmbots/amqp.blood/blob/bc7b6aa00649a130ac9950269734cf713ec6d738/SECURITY.md). Neither optional graph is fetched by a local Core consumer.
- The [installer](scripts/install-blood.sh) verifies new archives against pinned SHA-256 values from the official [0.0.30 release](https://github.com/anomalyco/blood/releases/tag/v0.0.30). Use a private installation path. It checks the version and presence of the standard library store when reusing an installation. Existing binaries and local build caches must already be trusted. Review manifests, grants, lock changes and CI scripts before running code.
- The local package grants no filesystem or network access. Host services explicitly supplied by the application still run with application privileges. Capability declarations do not sandbox native code or protect against compiler bugs.
- Blood is pre-alpha. Its [security policy](https://github.com/anomalyco/blood/blob/v0.0.30/.github/SECURITY.md) documents known ownership-checker gaps and unaudited crypto/TLS. The test suite cannot establish memory safety. Keep broker experiments private and use independently verified TLS termination before any remote evaluation.

## Pin review

**Build the candidate with Blood 0.0.30.** The [ownership checker advisory](https://github.com/anomalyco/blood/security/advisories/GHSA-q6xh-4cr9-gqgc) and [AArch64 stack probe advisory](https://github.com/anomalyco/blood/security/advisories/GHSA-rc92-4mg4-7277) cover releases through 0.0.29. Linux arm64 and macOS arm64 now require upstream Clang 18+ or Apple Clang 17+. Linux x86-64 retains the Clang 16+ minimum. [ADR 0011](docs/adr/0011-blood-0030.md) records the migration and the checks to repeat.

On 2027-01-01 UTC, the [published Blood advisory index](https://github.com/anomalyco/blood/security/advisories) listed 44 advisories. Twelve listed 0.0.29 as the fix and four listed 0.0.30. The remaining 28 listed earlier fixes. The [AMQP client index](https://github.com/infinitytmbots/amqp.blood/security/advisories) listed zero published advisories. These counts describe public disclosures at review time. They do not establish that a dependency is safe.

At initial setup and the earlier acceptance check the latest observed release was [0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28). The 28 advisories then listed fixes from 0.0.20 through 0.0.27, including the [transitive derive grant fix](https://github.com/anomalyco/blood/security/advisories/GHSA-cjp6-mwgm-9966) and [generic view comparison fix](https://github.com/anomalyco/blood/security/advisories/GHSA-qr67-7929-7m6v). The earlier acceptance check also found zero published AMQP client advisories.

Recheck before publishing. Upstream fixes only the latest release and the development branch. For a relevant advisory, suspend affected builds, update the pin, installer hashes and first-party dependency locks together, then rerun the capability probes and release checks.
