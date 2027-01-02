#!/usr/bin/env python3
"""Check that specific runtime faults produce assertion failures in the intended tests."""

import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
# Description, module, one unique replacement, one unique test name fragment.
MUTATIONS = [
    ("count the initial binding attempt as a retry", "binding", "options.retries + 1",
     "options.retries", "defaults exhaust three attempts"),
    ("run a producer after cancellation", "binding", "if !std.tasks.scope_cancelled()",
     "if true", "skips the producer in an already cancelled scope"),
    ("omit real retry waits", "execution", "let wait = backoff_ms(c.retry, attempt)",
     "let wait = backoff_ms(c.retry, attempt) * 0", "nonzero backoff completes"),
    ("lose handler duration", "execution", "handler_ns += elapsed",
     "handler_ns += elapsed * 0", "handler duration includes both"),
    ("clamp at exactly half of an odd ceiling", "contracts", "delay > policy.max_ms / 2",
     "delay >= policy.max_ms / 2", "backoff distinguishes exact half"),
    ("use monotonic time as an epoch", "transport", "std.sys.Clock.wall().ns",
     "std.sys.Clock.now().to_i64()", "stamping truncates wall time"),
    ("wrap pre-epoch timestamps", "transport", "std.num.max(std.sys.Clock.wall().ns, 0i64)",
     "std.sys.Clock.wall().ns", "stamping clamps pre-epoch"),
    ("share a deadline across jobs", "execution", "d.job == job", "d.job != 0 && job != 0",
     "unrelated worker ignores"),
    ("ignore extra schema segments", "local", "parts.len() != 2",
     "parts.len() < 2", "registration rejects empty segments"),
    ("reject the largest supported queue", "local", "c.capacity > 65536",
     "c.capacity >= 65536", "validation accepts both inclusive ends"),
    ("pending credit overrun", "local", "s.known_settled >= budget { return false }",
     "s.known_settled > budget { return false }", "compare 1500 traces"),
    ("ignore addressed target", "local", "if id != c.id { continue }",
     "if id == c.id { continue }", "compare 1500 traces"),
    ("accept unsupported schema", "local", "c.key != event.key",
     "c.key.name != event.key.name", "bounded FIFO with consumers halted"),
    ("wrong rejection during drain", "local", "Status.NoRoute } else { Status.Closed",
     "Status.NoRoute } else { Status.NoRoute", "closed intake takes precedence"),
    ("unreported partial admission", "local", "else { .Partial }",
     "else { .Accepted }", "compare 1500 traces"),
    ("retry past the attempt cap", "execution", "attempt < c.retry.max_attempts",
     "attempt <= c.retry.max_attempts", "attempt identity terminal sink"),
    ("drop the failure reason", "execution", "attempts: attempt, reason",
     'attempts: attempt, reason: "lost-$reason"', "attempt identity terminal sink"),
    ("report cancellation as success", "execution", "if outcome is .Cancelled { break }",
     "if outcome is .Cancelled { stage = .Succeeded; break }", "mixed terminal outcomes"),
    ("mask absent failure storage", "observer", "record(failure: Failure) -> bool { false }",
     "record(failure: Failure) -> bool { true }", "Noop reports each missing"),
    ("count observer failure as success", "local", "s.metrics[i].observer_errors += 1",
     "s.metrics[i].observer_errors += 0", "observer and sink errors do not repeat"),
    ("accept a stale settlement", "transport", "proof.generation != generation",
     "proof.generation > generation", "transport keeps type identity"),
    ("ignore the pending bound on deferred drops", "local", "std.num.min(limits.pending, 4)",
     "4", "single pending slot also bounds"),
    ("retain small copies", "local", "bytes >= 1024",
     "bytes >= 1", "small copies bypass deferred"),
    ("retain oversized clones", "local", "bytes <= 1048576", "bytes <= 4194304",
     "very large copies bypass deferred"),
    ("skip publisher reclamation", "local", "if large { let _ = e.returned.try_recv() }",
     "if !large { let _ = e.returned.try_recv() }", "large settled copies stay bounded"),
    ("retain completed events at shutdown", "execution", "while e.returned.try_recv().is_ok() { () }",
     "", "large settled copies stay bounded"),
    ("allow one extra worker", "local", "workers > 64", "workers > 65",
     "configuration fails before allocation"),
]


def execute(work, pattern, *, fault=False):
    cmd = ["blood", "--frozen", "--json", "test", "--engine", "native", "--timeout", "30", "-k", pattern]
    result = subprocess.run(cmd, cwd=work, env={**os.environ, "BLOOD_NO_VERDICT_CACHE": "1"},
                            capture_output=True, text=True, timeout=90)
    try:
        summary = json.loads(result.stdout)
        choice, = summary["choices"]
        obs = choice["observation"]
        valid = (pattern in choice["name"] and choice["engine"] == "native" and
                 summary["executed"] == summary["picked"] == obs["ran"] == 1 and
                 summary["cached"] == summary["refused"] == summary["skipped"] == 0 and
                 not choice["cached"] and result.returncode == summary["exit_code"] == int(fault) and
                 summary["passed"] == int(not fault) and summary["failed"] == int(fault) and
                 obs["stop"] == ("Failed" if fault else "Complete"))
        if fault:
            # Blood reports a test assertion as a failure and an assertion in
            # its helper as a trap. Neither a generic trap nor a timeout counts.
            detail = obs["detail"]
            valid = (valid and choice["path"] in detail and detail.startswith(
                ("blood failure: assert failed in ", "blood trap: assertion_failed in ")))
    except (ValueError, KeyError, TypeError):
        valid = False
    if not valid:
        raise SystemExit(f"Unexpected result for {pattern!r}, fault={fault}\n"
                         f"{result.stderr[-1000:]}\n{result.stdout[-1600:]}")
    return choice["name"]


def main():
    with TemporaryDirectory(prefix="hemoflux-mutations-") as folder:
        work = Path(folder)
        for member in ("pkg/core", "pkg/testing", "tests/core"):
            shutil.copytree(ROOT / member, work / member)
        for test in (ROOT / "tests/internal").glob("*_tests.blood"):
            shutil.copy2(test, work / "pkg/core")
        (work / "workspace.blood").write_text(
            'Workspace { members: ["pkg/core", "pkg/testing", "tests/core"], toolchain: "0.0.30" }\n')
        subprocess.run(["blood", "pkg", "lock"], cwd=work, check=True, timeout=45)
        controls = {pattern: execute(work, pattern) for pattern in sorted({m[-1] for m in MUTATIONS})}
        print(f"{len(controls)} unchanged native controls passed", flush=True)
        for name, module, old, new, pattern in MUTATIONS:
            source = work / "pkg/core" / f"{module}.blood"
            original = source.read_text()
            if original.count(old) != 1:
                raise SystemExit(f"Mutation site moved or ambiguous for {name}")
            source.write_text(original.replace(old, new))
            try:
                if execute(work, pattern, fault=True) != controls[pattern]:
                    raise SystemExit(f"Different test selected for {name}")
                print(f"Detected {name} in {pattern}", flush=True)
            finally:
                source.write_text(original)
        print(f"{len(MUTATIONS)} injected faults detected by test assertions")


if __name__ == "__main__":
    main()
