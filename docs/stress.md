# T11 · Native memory and lifecycle checks

Run from the repository root on Linux with the [pinned toolchain](packaging.md) and Python 3.10+. Both modes use four Blood threads and three independent processes.

```sh
scripts/stress.sh
work=$(mktemp -d)
scripts/stress.sh --extended "$work/stress.csv"
```

Each [cycle](../stress/main.blood) creates an engine with two eight-slot queues and two workers per queue. It fills both queues with owned 4 KiB payloads, checks two refusals, closes intake, drains the queues and releases the engine. Each cycle must finish 16 deliveries in 18 attempts with two retries and no failures, cancellations or remaining work.

| Mode | Required checks |
|---|---|
| Default | 1,024 cycles and 16,384 completions per process. Separate heap profiles at 64, 256 and 1,024 cycles must have complete traces, zero dropped records and zero tracked allocations or bytes live at exit. |
| `--extended PATH` | 9,984 cycles and 159,744 completions per process. Each process must report 78 positive resident set size (RSS) readings in order at 128-cycle intervals. The script validates all three runs before writing a new CSV with one column of bytes per process. Use an existing directory and an unused filename. |

Compare RSS over time across processes. RSS includes stacks and allocator caches. Only the default mode profiles retained allocations, and the profiler covers only allocations tracked by Blood. The [buffer lifetime tests](../tests/internal/reclaim_tests.blood) also check deferred copies during idle periods and after cancellation.
