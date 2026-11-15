"""Offline check for Phases 2-3: code extraction, the three setups, logging and resume.

Uses a fake model that answers with each task's reference solution, so it needs no GPU
and no model download. Every episode must pass its tests.

Usage:
    python scripts/check_pipeline.py
"""

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # make `src` and `run_experiment` importable

from run_experiment import run  # noqa: E402
from src.data import load_tasks  # noqa: E402
from src.extract import extract_code  # noqa: E402
from src.setups import CODE_TOKENS, PLAN_TOKENS  # noqa: E402

PLAN = "1. Read the input.\n2. Compute the result.\n3. Return it."
failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


def check_extraction():
    solution = "def f(x):\n    return x + 1"
    cases = [
        ("code block, then an explanation", f"```python\n{solution}\n```\nThis adds one.", "python_block"),
        ("plan first, then the code block", f"{PLAN}\n\n```python\n{solution}\n```", "python_block"),
        ("solution block, then a usage block", f"```python\n{solution}\n```\nUsage:\n```python\nprint(f(1))\n```", "python_block"),
        ("usage block before the solution", f"```python\nprint(f(1))\n```\n```python\n{solution}\n```", "python_block"),
        ("block that is never closed", f"Sure:\n```python\n{solution}", "python_block"),
        ("block without a language", f"```\n{solution}\n```", "plain_block"),
        ("indented block", f"1. Code:\n   ```python\n   def f(x):\n       return x + 1\n   ```", "python_block"),
        ("no block at all", solution, "raw"),
    ]
    for name, text, expected_method in cases:
        code, method = extract_code(text)
        check(f"extract: {name}", (code, method) == (solution, expected_method), f"got {method}: {code!r}")


def make_fake_generate(tasks, log):
    def generate(messages, max_new_tokens, seed):
        prompt = messages[0]["content"]
        task = next(t for t in tasks if t["prompt"] in prompt)
        if "You are the planner" in prompt:
            text = PLAN
        else:
            text = f"{PLAN}\n\n```python\n{task['reference_code']}\n```\n\nThis follows the plan."
        log.append(max_new_tokens)
        return {"text": text, "input_tokens": len(prompt.split()), "output_tokens": len(text.split()),
                "gen_time_s": 0.0, "truncated": False}
    return generate


def check_pipeline():
    tasks = load_tasks(ROOT / "data" / "tasks.json")[:3]
    run_info = {"model": "fake", "commit": "abc1234"}
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "check.jsonl"
        log = []
        records = run(tasks, ["A", "B", "C"], range(1), make_fake_generate(tasks, log), out, run_info)

        check("pipeline: 9 episodes logged (3 setups x 3 tasks)", len(records) == 9 == len(out.read_text(encoding="utf-8").splitlines()))
        check("pipeline: every episode passes its tests", all(r["passed"] for r in records),
              str([(r["setup"], r["task_id"], r["status"], r["error"]) for r in records if not r["passed"]]))
        check("pipeline: code comes from a python block", all(r["extraction"] == "python_block" for r in records))
        check("pipeline: every record carries model and commit", all(r["model"] == "fake" and r["commit"] == "abc1234" for r in records))

        by_setup = {s: [r for r in records if r["setup"] == s] for s in "ABC"}
        budgets = {s: {tuple(c["max_new_tokens"] for c in r["calls"]) for r in rows} for s, rows in by_setup.items()}
        check("setup A: one call with the code budget", budgets["A"] == {(CODE_TOKENS,)}, str(budgets["A"]))
        check("setup B: one call with plan + code budget", budgets["B"] == {(PLAN_TOKENS + CODE_TOKENS,)}, str(budgets["B"]))
        check("setup C: planner call, then coder call", budgets["C"] == {(PLAN_TOKENS, CODE_TOKENS)}
              and all([c["role"] for c in r["calls"]] == ["planner", "coder"] for r in by_setup["C"]), str(budgets["C"]))
        check("setup C: the coder prompt holds the planner's plan", all(PLAN in r["calls"][1]["prompt"] for r in by_setup["C"]))
        check("all setups: the same task block in every prompt",
              all(f"Task: {t['prompt']}" in c["prompt"] and all(test in c["prompt"] for test in t["test_list"])
                  for t in tasks for r in records if r["task_id"] == t["task_id"] for c in r["calls"]))

        calls_before = len(log)
        again = run(tasks, ["A", "B", "C"], range(1), make_fake_generate(tasks, log), out, run_info)
        check("resume: a second run skips finished episodes", len(again) == 9 and len(log) == calls_before)

        try:
            run(tasks, ["A"], range(1), make_fake_generate(tasks, log), out, {"model": "fake", "commit": "other"})
            refused = False
        except SystemExit:
            refused = True
        check("resume: results from another commit are refused", refused)


def main():
    check_extraction()
    check_pipeline()
    print()
    print("All checks passed" if not failures else f"{len(failures)} check(s) failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
