"""Regression checks for the data emitted by blood --frozen --json test."""

import io
import json
import subprocess
import unittest
from unittest.mock import patch

from blood_suite import main, verify


def passing(engine="native", guard="off"):
    # The relevant fields from two ordinary tests on Blood 0.0.30.
    choices = [
        {"name": name, "engine": engine, "cases": 1, "cached": False, "refusal": "",
         "observation": {"engine": engine, "stop": "Complete", "ran": 1,
                         "budget_reached": False, "detail": "", "rerun": ""}}
        for name in ("fixtures.math succeeds", "fixtures.simple succeeds")
    ]
    return {"requested_engine": engine, "guard": guard, "release": engine == "release",
            "choices": choices, "refusals": [], "listing": False, "picked": 2,
            "executed": 2, "passed": 2, "failed": 0, "skipped": 0, "refused": 0,
            "cached": 0, "omitted": 0, "ok": True, "exit_code": 0}


class SuiteTest(unittest.TestCase):
    def test_modes_and_discovery_limits(self):
        for mode, engine, guard in (("vm", "vm", "off"), ("native", "native", "off"),
                                    ("release", "release", "off"), ("guard", "guarded", "on"),
                                    ("underflow", "guarded", "underflow")):
            with self.subTest(mode=mode):
                self.assertEqual(verify(passing(engine, guard), mode, 2, exact=True), 2)
        self.assertEqual(verify(passing(), "native", 1), 2)
        with self.assertRaisesRegex(ValueError, "exactly 1"):
            verify(passing(), "native", 1, exact=True)
        with self.assertRaisesRegex(ValueError, "at least 3"):
            verify(passing(), "native", 3)
        with self.assertRaisesRegex(ValueError, "guard="):
            verify(passing("guarded", "on"), "underflow", 2)

    def test_inconsistent_summary(self):
        for field in ("cached", "skipped", "refused", "failed", "omitted", "picked", "passed",
                      "executed", "exit_code", "requested_engine", "listing", "release", "ok"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                verify({**passing(), field: 1}, "native", 2)

    def test_aggregate_success_cannot_hide_a_bad_choice(self):
        for change in ({"cached": True}, {"engine": "vm"}, {"cases": 0}, {"observation": None},
                       {"name": "fixtures.math succeeds"}, {"refusal": "host effects require native"}):
            report = passing()
            report["choices"][1].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify(report, "native", 2)
        report = passing()
        report["choices"].pop()
        with self.assertRaisesRegex(ValueError, "picked="):
            verify(report, "native", 1)

    def test_aggregate_success_cannot_hide_a_bad_observation(self):
        for change in ({"engine": "vm"}, {"ran": 0}, {"ran": 2}, {"stop": "Timeout"},
                       {"budget_reached": True}):
            report = passing()
            report["choices"][1]["observation"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify(report, "native", 2)

    def test_refusal_or_assertion_precedes_count_mismatch(self):
        report = passing("vm")
        report.update(executed=1, passed=1, ok=False, refused=1, exit_code=2,
                      refusals=[{"name": "fixtures.host", "why": "host effects require native execution"}])
        report["choices"][1].update(engine="", observation=None)
        with self.assertRaisesRegex(ValueError, "fixtures.host: host effects require native"):
            verify(report, "vm", 2)
        report = passing()
        report.update(passed=1, failed=1, ok=False, exit_code=1)
        report["choices"][1]["observation"].update(
            stop="Failed", detail="assert failed at sample.blood:12", rerun="blood test fixtures")
        with self.assertRaisesRegex(ValueError, "Failed\nassert failed at sample.blood:12\nblood test"):
            verify(report, "native", 3)

    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("sys.argv", ["blood_suite.py", "--minimum", "2", "--timeout", "45", "vm", "--tag", "pure"])
    @patch("subprocess.run")
    def test_cli_requires_json_and_clean_process_exit(self, run, output):
        for status, body in ((0, "ok executed=2 passed=2 failed=0 skipped=0 refused=0"),
                             (1, json.dumps(passing("vm")))):
            run.return_value = subprocess.CompletedProcess([], status, stdout=body)
            with self.assertRaises(SystemExit):
                main()
        self.assertNotIn("ok engine=", output.getvalue())
        self.assertEqual(run.call_args.kwargs["env"]["BLOOD_NO_VERDICT_CACHE"], "1")
        self.assertEqual(run.call_args.args[0][-4:], ["--engine", "vm", "--tag", "pure"])


if __name__ == "__main__":
    unittest.main()
