"""Repeat the historically variable short profiles or both paused-consumer workloads."""
import argparse
import json
import os
from pathlib import Path
from runpy import run_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--saturation", action="store_true", help="repeat saturation1k and saturation")
    args = parser.parse_args()
    if os.environ.get("BLOOD_THREADS") != "4":
        parser.error("Set BLOOD_THREADS=4 to match the short burst matrix")
    binary = args.binary.resolve(strict=True)
    args.output.mkdir(parents=True, exist_ok=False)
    harness = run_path("benchmarks/measure.py")
    # The same list drives both measurement and summarization in this process.
    cases = harness["CASES"]
    selected = ("saturation1k", "saturation") if args.saturation else ("single64", "retry10")
    cases[:] = [case for case in cases if case[0] in selected]
    info = harness["metadata"](100)
    data = []
    for trial in range(1, 101):
        for case in cases:
            for engine in (("raw", "core") if trial % 2 else ("core", "raw")):
                data.append(harness["measure"](binary, case, engine, trial, False))
    harness["save_csv"](args.output / "samples.csv", data)
    harness["save_csv"](args.output / "summary.csv", harness["summarize"](data))
    (args.output / "environment.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
