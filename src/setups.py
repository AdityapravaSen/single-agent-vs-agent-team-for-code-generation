"""The three setups: A single agent, B plan then code, C planner + coder.

Each setup takes a task, a `generate(messages, max_new_tokens, seed)` function and a seed,
and returns the list of model calls it made. The last call's text is the final answer.
The setups differ only in how they prompt the model.
"""

from pathlib import Path

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"

# Output budget per job. B gets both budgets in its one call, so B and C can write
# the same total number of tokens.
PLAN_TOKENS = 256
CODE_TOKENS = 512


def _template(name):
    return (PROMPTS / f"{name}.txt").read_text(encoding="utf-8").strip()


def task_block(task):
    """The task description and its tests. Identical in every prompt."""
    return _template("task").format(prompt=task["prompt"], tests="\n".join(task["test_list"]))


def _call(generate, role, prompt, max_new_tokens, seed):
    answer = generate([{"role": "user", "content": prompt}], max_new_tokens, seed)
    return {"role": role, "prompt": prompt, "max_new_tokens": max_new_tokens, **answer}


def single(task, generate, seed):
    prompt = _template("a_single").format(task=task_block(task))
    return [_call(generate, "agent", prompt, CODE_TOKENS, seed)]


def plan_then_code(task, generate, seed):
    prompt = _template("b_plan_then_code").format(task=task_block(task))
    return [_call(generate, "agent", prompt, PLAN_TOKENS + CODE_TOKENS, seed)]


def team(task, generate, seed):
    block = task_block(task)
    planner = _call(generate, "planner", _template("c_planner").format(task=block), PLAN_TOKENS, seed)
    coder_prompt = _template("c_coder").format(task=block, plan=planner["text"].strip())
    coder = _call(generate, "coder", coder_prompt, CODE_TOKENS, seed)
    return [planner, coder]


SETUPS = {"A": single, "B": plan_then_code, "C": team}
