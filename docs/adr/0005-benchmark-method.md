# ADR 0005 · Compare completed deliveries

Keep the raw bounded channel as a baseline for the same payload, queue limits and number of consumers. Count completions through drain and join. Rate at enqueue alone can reward an implementation that leaves work queued.

Use sustained runs to compare steady traffic and finite bursts to isolate fan-out, extra workers, retry and overload. When consumption pauses, fixed shutdown costs can dominate the small number of accepted deliveries. The [benchmark summary](../benchmarks.md) includes cases below the 70% single-handler reference. Retain their results when reporting performance. Never tune queue limits or skip checks to improve a measurement.

Keep the workload and verifier in Git. Validate each run against the sources used to produce it, then archive the raw samples separately. This lets a clean checkout run the suite without previous build artifacts.
