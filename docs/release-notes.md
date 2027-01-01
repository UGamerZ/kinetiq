# Kinetiq 0.1.0 release candidate

This preview targets [Blood 0.0.30](packaging.md). Use a [pinned Git revision](../README.md#install-core-from-git) and keep the lockfile. The release tag and final license approval are pending.

## Before adopting

- [Core](quickstart.md) runs in memory. Check each target in a partial receipt and retry only the rejected targets. Process exit loses queued work.
- [Shutdown](semantics.md) is cooperative. A handler blocked in external code can delay shutdown. Cancellation cannot undo a side effect.
- The optional [RabbitMQ adapter](rabbitmq.md) supports manual settlement, bounded retries and reconnection. Make handlers idempotent. Dead lettering can lose rejected events if the destination is unavailable.
- The broker demo uses a disposable loopback node. Remote TLS and clustered recovery remain unverified. Review the [security guidance](../SECURITY.md) before choosing a deployment.

See [supported platforms](compatibility.md), [performance](benchmarks.md) and the [changelog](../CHANGELOG.md).
