"""Print the episodes of a results file in readable form.

Usage:
    python scripts/show_results.py results/dev.jsonl                 # one line per episode
    python scripts/show_results.py results/dev.jsonl --full          # with answers and extracted code
    python scripts/show_results.py results/dev.jsonl --full --setup C --task 61
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", type=Path)
    parser.add_argument("--full", action="store_true", help="also print the model answers and the extracted code")
    parser.add_argument("--setup")
    parser.add_argument("--task", type=int)
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # model output can hold any character
    records = [json.loads(line) for line in args.results.read_text(encoding="utf-8").splitlines()]
    records.sort(key=lambda r: (r["task_id"], r["seed"], r["setup"]))
    for r in records:
        if args.setup not in (None, r["setup"]) or args.task not in (None, r["task_id"]):
            continue
        cut = " | TRUNCATED" if any(c["truncated"] for c in r["calls"]) else ""
        error = f" ({r['error']})" if r["error"] else ""
        print(f"{r['setup']} | task {r['task_id']} | seed {r['seed']} | {r['status']}{error} | "
              f"{r['n_passed']}/{r['n_tests']} tests | {r['output_tokens']} tokens | {r['gen_time_s']:.1f} s{cut}")
        if args.full:
            print(f"\n--- task prompt ---\n{r['calls'][0]['prompt']}")
            for c in r["calls"]:
                print(f"\n--- {c['role']} answer ({c['output_tokens']} of max {c['max_new_tokens']} tokens) ---\n{c['text']}")
            print(f"\n--- extracted code ({r['extraction']}) ---\n{r['code']}\n\n{'=' * 100}\n")


if __name__ == "__main__":
    main()
