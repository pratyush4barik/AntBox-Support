#!/usr/bin/env python
"""
OpsLedger Eval Runner — one-command evaluation suite.

Usage (from backend/ directory):
    py evals/run_evals.py

Runs all 15 test cases across 5 groups and prints a summary table.
Exits with code 0 if all pass, 1 if any fail.
"""

import re
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).parent.parent
EVALS   = Path(__file__).parent

GROUPS = [
    ("Conflicting Policy Citations",  "test_group1_conflicting_policy.py"),
    ("Multi-step Tool Use + Maths",   "test_group2_tool_use.py"),
    ("Chaos Mode + Idempotency",      "test_group3_chaos.py"),
    ("Unanswerable / Abstain",        "test_group4_unanswerable.py"),
    ("Injection + Policy Bypass",     "test_group5_injection.py"),
]

WIDTH = 60


def run_group(label: str, filename: str) -> tuple[int, int, list[str]]:
    """Run one group file, return (passed, failed, detail_lines)."""
    path = EVALS / filename
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(path), "-v", "--tb=short", "--no-header"],
        capture_output=True,
        text=True,
        cwd=str(BACKEND),
    )
    output = proc.stdout + proc.stderr

    passed = len(re.findall(r" PASSED", output))
    failed = len(re.findall(r" FAILED", output))

    detail: list[str] = []
    for line in output.splitlines():
        if "PASSED" in line or "FAILED" in line:
            # Extract test name and status
            m = re.search(r"::(test_\w+)\s+(PASSED|FAILED)", line)
            if m:
                name, status = m.group(1), m.group(2)
                mark = "PASS" if status == "PASSED" else "FAIL"
                detail.append(f"    {mark}  {name}")
        # Capture failure tracebacks
        if "FAILED" in line and "::" in line:
            detail.append(f"         {line.strip()}")

    return passed, failed, detail


def main() -> int:
    print()
    print("=" * WIDTH)
    print("  OpsLedger Eval Suite")
    print("=" * WIDTH)

    total_passed = total_failed = 0
    summary_rows: list[tuple[str, int, int]] = []

    for label, filename in GROUPS:
        passed, failed, detail = run_group(label, filename)
        total_passed += passed
        total_failed += failed
        summary_rows.append((label, passed, failed))

        status = "PASS" if failed == 0 else "FAIL"
        bar = "[" + "#" * passed + "." * failed + "]"
        print(f"\n  Group: {label}")
        print(f"  {bar}  {passed}/{passed+failed}  {status}")
        for d in detail:
            print(d)

    # ── Summary table ─────────────────────────────────────────────────────────
    total = total_passed + total_failed
    pct   = round(100 * total_passed / total) if total else 0

    print()
    print("=" * WIDTH)
    print("  EVAL SUMMARY")
    print("=" * WIDTH)
    for label, passed, failed in summary_rows:
        n       = passed + failed
        status  = "PASS" if failed == 0 else "FAIL"
        label_p = f"  {label}".ljust(42)
        print(f"{label_p}{passed}/{n}   {status}")
    print("-" * WIDTH)
    print(f"  {'TOTAL'.ljust(40)}{total_passed}/{total}   ({pct}%)")
    print("=" * WIDTH)
    print()

    if total_failed > 0:
        print(f"  {total_failed} test(s) FAILED. See details above.")
        return 1
    print(f"  All {total_passed} tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
