"""Run the experiment: every setup on every task, several runs, one log line per episode.

Usage:
    python run_experiment.py --tasks data/dev_tasks.json --runs 1 --out results/dev.jsonl
    python run_experiment.py --out results/main.jsonl      # 3 setups x 20 tasks x 3 runs

A stopped run can be restarted with the same command: finished episodes are skipped.
"""

import argparse
import json
import platform
import subprocess
import time
from pathlib import Path

from src.data import DEFAULT_OUT, load_tasks
from src.executor import run_tests
from src.extract import extract_code
from src.setups import SETUPS

DEFAULT_MODEL = "Qwen/Qwen2.5-Coder-1.5B-Instruct"


def run_episode(setup, task, seed, generate):
    """One setup on one task with one seed: generate, extract the code, run the tests."""
    start = time.perf_counter()
    calls = SETUPS[setup](task, generate, seed)
    code, method = extract_code(calls[-1]["text"])
    result = run_tests(code, task)
    return {
        "setup": setup,
        "task_id": task["task_id"],
        "seed": seed,
        "calls": calls,
        "input_tokens": sum(c["input_tokens"] for c in calls),
        "output_tokens": sum(c["output_tokens"] for c in calls),
        "gen_time_s": round(sum(c["gen_time_s"] for c in calls), 3),
        "extraction": method,
        "code": code,
        **result,
        "wall_time_s": round(time.perf_counter() - start, 3),
    }


def run(tasks, setups, seeds, generate, out, run_info):
    """Run every episode that is not in `out` yet, append each one, and return all records."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    records = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    for r in records:
        if (r["model"], r["commit"]) != (run_info["model"], run_info["commit"]):
            raise SystemExit(
                f"{out} holds results from {r['model']} at commit {r['commit']}, "
                f"but this run is {run_info['model']} at commit {run_info['commit']}. Use a new --out file."
            )
    done = {(r["setup"], r["task_id"], r["seed"]) for r in records}

    # Setups take turns on each task, so a slow or fast phase of the GPU hits all three alike.
    todo = [(seed, task, setup) for seed in seeds for task in tasks for setup in setups
            if (setup, task["task_id"], seed) not in done]
    print(f"{len(done)} episodes already in {out}; {len(todo)} to run", flush=True)
    for i, (seed, task, setup) in enumerate(todo, 1):
        record = {**run_info, **run_episode(setup, task, seed, generate)}
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        records.append(record)
        print(f"[{i}/{len(todo)}] {setup} task {task['task_id']} seed {seed}: {record['status']} "
              f"({record['output_tokens']} tokens, {record['gen_time_s']:.1f} s)", flush=True)
    return records


def print_summary(records):
    print(f"\n{'setup':<7}{'episodes':>9}{'passed':>8}{'pass rate':>11}{'out tokens/ep':>15}{'GPU s/ep':>10}")
    for setup in sorted({r["setup"] for r in records}):
        rows = [r for r in records if r["setup"] == setup]
        n, passed = len(rows), sum(r["passed"] for r in rows)
        tokens = sum(r["output_tokens"] for r in rows) / n
        seconds = sum(r["gen_time_s"] for r in rows) / n
        print(f"{setup:<7}{n:>9}{passed:>8}{passed / n:>11.0%}{tokens:>15.0f}{seconds:>10.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--tasks", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--setups", nargs="+", choices=list(SETUPS), default=list(SETUPS))
    parser.add_argument("--runs", type=int, default=3, help="runs per task; run i uses seed i")
    parser.add_argument("--out", type=Path, required=True, help="results file (.jsonl)")
    args = parser.parse_args()

    # Imported here so that run() can be checked without torch (scripts/check_pipeline.py).
    import torch
    import transformers

    from src.model import DECODING, ChatModel

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=Path(__file__).parent,
                            capture_output=True, text=True, check=True).stdout.strip()
    run_info = {
        "model": args.model,
        "commit": commit,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "versions": {"python": platform.python_version(), "torch": torch.__version__,
                     "transformers": transformers.__version__},
        "decoding": DECODING,
    }
    print(f"Model {args.model} | commit {commit} | {run_info['gpu']}", flush=True)
    model = ChatModel(args.model)
    records = run(load_tasks(args.tasks), args.setups, range(args.runs), model.generate, args.out, run_info)
    print_summary(records)


if __name__ == "__main__":
    main()
