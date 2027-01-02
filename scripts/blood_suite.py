"""Run a frozen suite and require fresh Blood 0.0.30 verdicts for every test."""

import argparse
import json
import os
import shlex
import subprocess
import sys

# Blood reports optimized and guarded native runs as separate engines.
# Both guard directions use the same engine name.
MODES = {
    "vm": (["--engine", "vm"], "vm", "off"),
    "native": (["--engine", "native"], "native", "off"),
    "release": (["--engine", "native", "--release"], "release", "off"),
    "guard": (["--engine", "native", "--guard"], "guarded", "on"),
    "underflow": (["--engine", "native", "--guard=underflow"], "guarded", "underflow"),
}


def expect(record, label, **fields):
    for field, expected in fields.items():
        actual = record.get(field)
        if type(actual) is not type(expected) or actual != expected:
            raise ValueError(f"{label}: expected {field}={expected!r}, got {actual!r}")


def verify(report, mode, count, *, exact=False):
    _, engine, guard = MODES[mode]
    if not isinstance(report, dict) or not isinstance(report.get("choices"), list):
        raise ValueError(f"Missing Blood test results: {str(report)[:1000]}")
    # Surface the original refusal or assertion before secondary count errors.
    if report.get("refusals"):
        raise ValueError("\n".join(f"{r['name']}: {r['why']}" for r in report["refusals"]))
    names = set()
    for choice in report["choices"]:
        name = choice["name"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError(f"Missing or duplicate test name: {name!r}")
        names.add(name)
        if choice.get("refusal"):
            raise ValueError(f"{name}: {choice['refusal']}")
        expect(choice, name, cached=False, engine=engine)
        obs = choice.get("observation")
        if not isinstance(obs, dict):
            raise ValueError(f"{name}: no execution observed")
        if obs.get("stop") != "Complete":
            raise ValueError(f"{name}: {obs.get('stop')}\n{obs.get('detail', '')}\n"
                             f"{obs.get('rerun', '')}".rstrip())
        cases = choice["cases"]
        if type(cases) is not int or cases < 1:
            raise ValueError(f"{name}: expected a positive case count")
        expect(obs, name, engine=engine, ran=cases, budget_reached=False)

    total = len(names)
    expect(report, "Blood summary", requested_engine=engine, guard=guard, release=mode == "release",
           ok=True, exit_code=0, listing=False, picked=total, executed=total, passed=total,
           cached=0, skipped=0, refused=0, failed=0, omitted=0, refusals=[])
    if count < 1 or total < count or (exact and total != count):
        raise ValueError(f"Expected {'exactly' if exact else 'at least'} {count} tests, got {total}")
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    counts = parser.add_mutually_exclusive_group(required=True)
    counts.add_argument("--count", type=int, help="require exactly this many tests")
    counts.add_argument("--minimum", type=int, help="require at least this many tests")
    parser.add_argument("--timeout", type=int, required=True)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("selection", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    exact = args.count is not None
    count = args.count if exact else args.minimum
    if count < 1 or args.timeout < 1:
        parser.error("test count and timeout must be positive")

    flags, engine, guard = MODES[args.mode]
    command = ["blood", "--frozen", "--json", "test", "--timeout", str(args.timeout),
               *flags, *args.selection]
    print(f"{os.getcwd()}: {shlex.join(command)}", flush=True)
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True,
                            env={**os.environ, "BLOOD_NO_VERDICT_CACHE": "1"})
    try:
        total = verify(json.loads(result.stdout), args.mode, count, exact=exact)
    except json.JSONDecodeError as exc:
        sys.exit(f"Invalid Blood JSON (exit {result.returncode}): {exc}\n{result.stdout[-2000:]}")
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        sys.exit(f"{exc}\nBlood {args.mode} suite failed (exit {result.returncode})")
    if result.returncode:
        sys.exit(f"Blood reported success but exited with status {result.returncode}")
    print(f"ok engine={engine} guard={guard} picked={total} executed={total} passed={total} "
          "failed=0 skipped=0 refused=0 cached=0")


if __name__ == "__main__":
    main()
