"""Load MBPP (sanitized) and select the fixed task list for the experiment.

Usage:
    python -m src.data                      # 20 tasks, seed 42 -> data/tasks.json
    python -m src.data --n 20 --seed 42 --out data/tasks.json
    python -m src.data --n 5 --seed 0 --exclude data/tasks.json --out data/dev_tasks.json
    python -m src.data --n 45 --stratify 3 --seed 42 --exclude data/dev_tasks.json --out data/tasks_strat45.json

Stratified selection (--stratify K): the pool is sorted by difficulty and cut into K equal-size
groups (easy, medium, hard for K = 3); n / K tasks are drawn at random from each group.
Difficulty = number of AST nodes in MBPP's reference solution: objective, and independent of
any model or result.
"""

import argparse
import ast
import json
import random
from pathlib import Path

DATASET = "google-research-datasets/mbpp"
CONFIG = "sanitized"
SPLIT = "test"
DEFAULT_N = 20
DEFAULT_SEED = 42
DEFAULT_OUT = Path("data/tasks.json")


def load_mbpp(split=SPLIT):
    """Return all tasks of one split as plain dicts, sorted by task_id."""
    from datasets import load_dataset  # imported here so loading tasks.json needs no `datasets`

    ds = load_dataset(DATASET, CONFIG, split=split)
    tasks = [
        {
            "task_id": row["task_id"],
            "prompt": row["prompt"],
            "test_imports": list(row["test_imports"]),
            "test_list": list(row["test_list"]),
            "reference_code": row["code"],
        }
        for row in ds
    ]
    return sorted(tasks, key=lambda t: t["task_id"])


def select_tasks(tasks, n, seed):
    """Pick n tasks at random with a fixed seed. The same seed and pool always give the same list."""
    picked = random.Random(seed).sample(tasks, n)
    return sorted(picked, key=lambda t: t["task_id"])


def difficulty(task):
    """Size of MBPP's reference solution: the number of nodes in its syntax tree."""
    return sum(1 for _ in ast.walk(ast.parse(task["reference_code"])))


def stratify(tasks, k):
    """Sort by difficulty (ties by task_id) and cut into k equal-size groups.
    Adds `difficulty` and `group` to every task; returns the groups, easiest first."""
    names = ["easy", "medium", "hard"] if k == 3 else [f"group {i + 1}" for i in range(k)]
    ranked = sorted(tasks, key=lambda t: (difficulty(t), t["task_id"]))
    size, extra = divmod(len(ranked), k)
    groups, start = [], 0
    for i, name in enumerate(names):
        end = start + size + (i < extra)
        group = [dict(t, difficulty=difficulty(t), group=name) for t in ranked[start:end]]
        groups.append(group)
        start = end
    return groups


def select_stratified(tasks, n, k, seed):
    """Pick n / k tasks at random from each of the k difficulty groups, with a fixed seed."""
    if n % k:
        raise ValueError(f"--n {n} is not divisible by --stratify {k}")
    rng = random.Random(seed)
    groups = stratify(tasks, k)
    picked = [t for group in groups for t in rng.sample(group, n // k)]
    bounds = {g[0]["group"]: [g[0]["difficulty"], g[-1]["difficulty"]] for g in groups}
    return sorted(picked, key=lambda t: t["task_id"]), bounds


def save_tasks(tasks, path, seed, pool_size, info=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": DATASET,
        "config": CONFIG,
        "split": SPLIT,
        "pool_size": pool_size,
        "seed": seed,
        "n": len(tasks),
        **(info or {}),
        "tasks": tasks,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def load_tasks(path=DEFAULT_OUT):
    """Load the frozen task list written by save_tasks()."""
    return json.loads(Path(path).read_text(encoding="utf-8"))["tasks"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--exclude", type=Path, help="task list whose tasks must not be picked")
    parser.add_argument("--stratify", type=int, default=0, metavar="K",
                        help="draw n/K tasks from each of K difficulty groups (default: plain random draw)")
    args = parser.parse_args()

    pool = load_mbpp()
    if args.exclude:
        excluded = {t["task_id"] for t in load_tasks(args.exclude)}
        pool = [t for t in pool if t["task_id"] not in excluded]
    info = None
    if args.stratify:
        tasks, bounds = select_stratified(pool, args.n, args.stratify, args.seed)
        info = {"stratify": {"groups": args.stratify, "measure": "AST nodes of reference_code",
                             "bounds": bounds}}
    else:
        tasks = select_tasks(pool, args.n, args.seed)
    save_tasks(tasks, args.out, args.seed, len(pool), info)
    print(f"Selected {len(tasks)} of {len(pool)} tasks (seed {args.seed}) -> {args.out}")
    if args.stratify:
        for name, (lo, hi) in bounds.items():
            ids = [t["task_id"] for t in tasks if t["group"] == name]
            print(f"  {name} (difficulty {lo}-{hi}): {len(ids)} tasks {ids}")
    else:
        print("Task IDs:", [t["task_id"] for t in tasks])


if __name__ == "__main__":
    main()
