"""Checks for Phase 1: task selection (src/data.py) and the test runner (src/executor.py).

Usage:
    python scripts/check_executor.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # make `src` importable

from src.data import DEFAULT_SEED, load_mbpp, select_tasks  # noqa: E402
from src.executor import run_tests  # noqa: E402

# The answer Qwen2.5-Coder-1.5B gave for task 11 in the first Colab test. It is wrong:
# rstrip() removes trailing characters, not the last occurrence.
WRONG_REMOVE_OCC = '''
def remove_Occ(s, c):
    s = s.replace(c, '', 1)
    s = s.rstrip(c)
    return s
'''

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


def main():
    pool = load_mbpp()
    by_id = {t["task_id"]: t for t in pool}

    # 1. Task selection
    ids = [t["task_id"] for t in select_tasks(pool, 20, DEFAULT_SEED)]
    check("selection: 20 unique tasks", len(set(ids)) == 20)
    check("selection: same seed gives the same list", ids == [t["task_id"] for t in select_tasks(pool, 20, DEFAULT_SEED)])
    check("selection: another seed gives another list", ids != [t["task_id"] for t in select_tasks(pool, 20, DEFAULT_SEED + 1)])

    # 2. Every reference solution must pass its own tests
    print(f"Running {len(pool)} reference solutions (about 1 minute)...")
    bad = [(t["task_id"], r["status"], r["error"]) for t in pool if not (r := run_tests(t["reference_code"], t))["passed"]]
    check(f"reference solutions pass: {len(pool) - len(bad)}/{len(pool)}", not bad, f"failing: {bad[:5]}" if bad else "")

    # 3. Known-bad code on task 11 must fail with the right status
    task11 = by_id[11]
    cases = [
        ("wrong answer (rstrip bug from Colab)", WRONG_REMOVE_OCC, "wrong_answer"),
        ("wrong function name", "def remove_occ(s, c):\n    return s", "test_error"),
        ("exception while loading", "raise ValueError('boom')", "load_error"),
        ("syntax error", "def remove_Occ(s, c)\n    return s", "syntax_error"),
        ("infinite loop", "while True:\n    pass", "timeout"),
    ]
    for name, code, expected in cases:
        r = run_tests(code, task11, timeout=3)
        check(f"task 11, {name} -> {expected}", r["status"] == expected and not r["passed"], f"got {r['status']}: {r['error']}")

    print()
    print("All checks passed" if not failures else f"{len(failures)} check(s) failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
