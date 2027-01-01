# Security policy

Treat this build as an experimental release candidate. Use trusted source, payloads and test data. Keep secrets out of event bodies, logs, reports, command lines and examples. A bounded message count cannot prevent memory pressure from an oversized message. Limit sizes at ingress. Avoid untrusted input and production credentials.

Treat event IDs as data. The RabbitMQ demo prints only short ASCII identifiers with letters, digits, dots, underscores or hyphens. Apply equivalent controls to your own logs. Validate application-level constraints such as finite numbers before encoding. A round trip through a custom JSON codec can change values even if decoding succeeds. The mandatory return check retains one bounded batch of bodies for comparison. Set both the window and byte limit to match the available memory.

## Reporting

Use the repository's private security reporting channel if available. Otherwise, request a private contact from the maintainer without disclosing the problem publicly. Include the affected revision, `blood --version`, OS, architecture, expected behavior, impact and a minimal sanitized reproduction. Report compiler or runtime issues privately to [Blood](https://github.com/anomalyco/blood/security/advisories/new) as well.

## Trust and supply chain

- Only the current candidate is assessed. No support window or backports are guaranteed. The proposed project license is MIT, pending owner approval before release.
- The Core uses Blood's bundled standard library. Blood is [MIT licensed](https://github.com/anomalyco/blood/blob/v0.0.28/LICENSE). Review its [third-party notices](https://github.com/anomalyco/blood/blob/v0.0.28/THIRD-PARTY-NOTICES.md) and the Unicode license shipped with the compiler before redistribution. Clang is a host prerequisite.
- The isolated model uses the MIT-licensed first-party `verify` package from that same release. The separate broker harness pins [amqp.blood 0.2.0](https://github.com/infinitytmbots/amqp.blood/blob/bc7b6aa00649a130ac9950269734cf713ec6d738/LICENSE) (MIT), and Blood’s first-party `tls` and `tls.io`. Review the client’s [security limitations](https://github.com/infinitytmbots/amqp.blood/blob/bc7b6aa00649a130ac9950269734cf713ec6d738/SECURITY.md). Neither optional graph is fetched by a local Core consumer.
- The setup script verifies new archives against pinned SHA-256 values from the official 0.0.28 release. Use a private installation path. An existing installation and local build caches are trusted. Review manifests, grants, lock changes and CI scripts before running code.
- The local package grants no filesystem or network access. Host services explicitly supplied by the application still run with application privileges. Capability declarations do not sandbox native code or protect against compiler bugs.
- Blood is pre-alpha. Its [security policy](https://github.com/anomalyco/blood/blob/v0.0.28/.github/SECURITY.md) documents known ownership-checker gaps and unaudited crypto/TLS. The test suite cannot establish memory safety. Keep broker experiments private and use independently verified TLS termination before any remote evaluation.

## Pin review

At setup, the [upstream advisory index](https://github.com/anomalyco/blood/security/advisories) contained 28 entries. Their listed fixes ranged from 0.0.20 through 0.0.27. In particular, 0.0.27 includes the [transitive derive grant fix](https://github.com/anomalyco/blood/security/advisories/GHSA-cjp6-mwgm-9966), and 0.0.24 includes the [generic view comparison fix](https://github.com/anomalyco/blood/security/advisories/GHSA-qr67-7929-7m6v). The latest observed tagged toolchain was [0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28). A second check at acceptance found the same release and 28 Blood advisories, and zero published advisories for the pinned AMQP client. Recheck before publishing. Upstream fixes only the latest release and development branch. For a relevant advisory, suspend affected builds, update the pin and installer hashes together and rerun spikes and release checks.
