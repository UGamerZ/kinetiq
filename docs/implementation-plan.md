# v0.1.0 checkpoints
- [x] A / M0 — pin Blood, verify SP-01..06 and diagnostic fixtures before API freeze.
- [x] B / M1 ← M0 — typed routing FR-01/02/04, T01/02/05/10.
- [x] B / M2 ← M1 — bounded execution and lifecycle FR-03/05/08, T03/04/08/09/11/13/15.
- [x] B / M3 ← M2 — retry, sink, hooks and metrics FR-06/07/09/10, T06/07/12.
- [x] C / M4 ← M3 — transport and test support FR-11/12, external import T14.
- [x] C / M5 local — examples, streaming and burst comparisons, docs, CI configuration and fresh native repeats.
- [x] C / local package — build a standalone Git dependency from a fresh shallow clone and verify the resolved commit and grants.
- [x] C / release matrix — run hosted CI including Apple silicon and validate upstream HTTPS installation on the reviewed revision.
- [x] D / M6 ← M4 — SP-07 and T16, ship adapter only if all nine broker scenarios pass.
- [x] Owner decision — keep the release candidate. Defer license adoption, the public tag and publication.
- [ ] E — complete release acceptance with the hosted matrix, actual tag import, license decision and owner sign-off.

These checkpoints track local implementation and review. The first [Core run](https://github.com/UGamerZ/kinetiq/actions/runs/53030098420) passed the HTTPS consumer on both platforms but failed at cold model setup. [RabbitMQ](https://github.com/UGamerZ/kinetiq/actions/runs/53030098492) passed. The [rerun](https://github.com/UGamerZ/kinetiq/actions/runs/53032391147) passed on Linux x86-64 and macOS arm64 after the lock-preserving fetch fix. The [expanded matrix](https://github.com/UGamerZ/kinetiq/actions/runs/53033173921) and [23 native broker cases](https://github.com/UGamerZ/kinetiq/actions/runs/53033173823) passed on the [measured revision](acceptance-benchmarks.md). See [release acceptance](release-notes.md).

The owner retained RC status. After the [bounded return channel](adr/0009-deferred-destruction.md) and broker fixes, [Core](https://github.com/UGamerZ/kinetiq/actions/runs/53092957203) passed Linux x86-64, Linux arm64 and macOS arm64 at `099da19`. [RabbitMQ](https://github.com/UGamerZ/kinetiq/actions/runs/53092957206) passed the 36-test suite and process scenarios. The [full rerun](rc-benchmarks.md) includes the previous candidate as a baseline.

After the [security update](adr/0011-blood-0030.md), [Core on all three platforms](https://github.com/UGamerZ/kinetiq/actions/runs/53098573379) and [RabbitMQ](https://github.com/UGamerZ/kinetiq/actions/runs/53098573416) passed at `96c4472`. [New measurements](rc30-benchmarks.md) include the historical engines recompiled with Blood 0.0.30. Gate E remains deferred by the owner.

The [post-review candidate](review-benchmarks.md) at `13021e8` passed [all three hosted platforms](https://github.com/UGamerZ/kinetiq/actions/runs/53105157700) and the [broker workflow](https://github.com/UGamerZ/kinetiq/actions/runs/53105157709). This revision isolates handler deadlines, clamps pre-epoch timestamps and escapes diagnostic labels. The [short-burst review](adr/0012-paused-consumer.md) preserves two results below the 70% reference.
