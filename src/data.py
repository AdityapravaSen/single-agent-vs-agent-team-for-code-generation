"""Load MBPP (sanitized) and select the fixed task list for the experiment.

Usage:
    python -m src.data                      # 20 tasks, seed 42 -> data/tasks.json
    python -m src.data --n 20 --seed 42 --out data/tasks.json
    python -m src.data --n 5 --seed 0 --exclude data/tasks.json --out data/dev_tasks.json
"""

import argparse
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


def save_tasks(tasks, path, seed, pool_size):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": DATASET,
        "config": CONFIG,
        "split": SPLIT,
        "pool_size": pool_size,
        "seed": seed,
        "n": len(tasks),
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
    args = parser.parse_args()

    pool = load_mbpp()
    if args.exclude:
        excluded = {t["task_id"] for t in load_tasks(args.exclude)}
        pool = [t for t in pool if t["task_id"] not in excluded]
    tasks = select_tasks(pool, args.n, args.seed)
    save_tasks(tasks, args.out, args.seed, len(pool))
    print(f"Selected {len(tasks)} of {len(pool)} tasks (seed {args.seed}) -> {args.out}")
    print("Task IDs:", [t["task_id"] for t in tasks])


if __name__ == "__main__":
    main()
