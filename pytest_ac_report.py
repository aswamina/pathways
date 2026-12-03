"""pytest plugin used by test.sh: prints a pass/fail line per acceptance criterion.

Reporting only; it doesn't change what any test checks. Criteria are read from test
names (test_ac3_..., test_c7_...), which map to SPEC.md Section 10.
"""
from __future__ import annotations

import os
import re
from collections import defaultdict

TITLES = {
    "AC-1": "Records match the original challenge table",
    "AC-2": "Every fact shown carries a source tag",
    "AC-3": "Output guard blocks ungrounded or promissory text",
    "AC-4": "Closed deadline: no questions asked",
    "AC-5": "Eligibility statuses (meets / doesn't meet / can't confirm)",
    "AC-6": "Unknowns get \"can't confirm\" + advisor",
    "AC-7": "No commitment language; plan labeled \"not an application\"",
    "AC-8": "Privacy gate drops every non-allowlisted field",
    "AC-9": "Canaries (note, free text, name, answers) never reach the model log",
    "AC-10": "Every model call logged, model = mock-v1",
    "AC-11": "Dani ends on a saved, dated, source-tagged plan",
    "AC-12": "One-command run",
    "AC-13": "No persona logic in the core",
    "AC-14": "New persona profile, no code change",
    "C7": "Demo-mode badge",
}
_RE = re.compile(r"test_(ac|c)(\d+)_")
_results: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0, "skipped": 0})


def _key(nodeid: str) -> str:
    m = _RE.search(nodeid)
    if not m:
        return "other"
    return f"AC-{m.group(2)}" if m.group(1) == "ac" else f"C{m.group(2)}"


def pytest_runtest_logreport(report):
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        _results[_key(report.nodeid)][report.outcome] += 1


def pytest_terminal_summary(terminalreporter):
    tr = terminalreporter
    order = sorted((k for k in _results if k != "other"), key=lambda k: (k.startswith("C"), int(re.sub(r"\D", "", k))))
    tr.write_sep("=", "Acceptance criteria (SPEC.md Section 10)")
    total = {"passed": 0, "failed": 0, "skipped": 0}
    for k in order + (["other"] if "other" in _results else []):
        r = _results[k]
        for o in total:
            total[o] += r[o]
        status = "FAIL" if r["failed"] else ("PASS" if r["passed"] else "SKIP")
        extra = f", {r['skipped']} skipped" if r["skipped"] else ""
        tr.write_line(f"  {status:4}  {k:<6} {TITLES.get(k, 'Other checks'):<70} {r['passed']} passed, {r['failed']} failed{extra}")
    verdict = "PASS" if total["failed"] == 0 else "FAIL"
    tr.write_line(f"\n  RESULT: {verdict}  ({total['passed']} passed, {total['failed']} failed, {total['skipped']} skipped)")
    run_log = os.environ.get("PATHWAYS_RUN_LOG")
    if run_log and os.path.exists(run_log):
        with open(run_log, encoding="utf-8") as f:
            calls = sum(1 for line in f if line.startswith("=== CALL "))
        tr.write_line(f"  Model calls during this run: {calls}, logged to {os.path.relpath(run_log)}")
