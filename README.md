# Single Agent vs. Agent Team for Code Generation

**Do AI agent teams actually write better code?**

Student project, ML Group RPTU Kaiserslautern (AI software engineering), supervised by Denys Senkin.

Multi-agent setups are popular, and they use more tokens. This project tests whether splitting the work across roles (a *planner* and a *coder*) improves code generation, or whether a single agent that plans first does just as well.

**Status (28.11.2026):** Phases 0–5 are done. Main result (Qwen2.5-Coder-1.5B-Instruct, 3 setups × 45 tasks × 3 runs; 15 easy, 15 medium, 15 hard tasks): A 56%, B 53%, C 53% of episodes passed. The team is not better than the single agent (C − A = −3.7 points, 95% CI −13.3 to 5.9) and uses 2.8× its tokens. By difficulty, the single agent is best on easy and medium tasks and planning (B) on hard ones, a trend that is not significant. A 20-task pilot gave the same overall picture. Tables and plots: [analysis/out/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a/](analysis/out/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a/); case studies: [analysis/case_studies.md](analysis/case_studies.md). Next is Phase 6: the report. See [progress.md](progress.md).

---

## Experimental setups

All three setups use the **same small model**, the **same 20 MBPP tasks**, and **3 runs per task**.

```
A · Single agent        B · Plan, then code         C · Planner + coder
  Task                    Task                        Task
   ↓                       ↓                           ↓
  Agent                   Agent: plan → code          Planner
   ↓                       ↓                           ↓
  Code                    Code                        Coder
                                                       ↓
                                                      Code
 (baseline)              (control: adds planning)    (team: splits roles)
```

## Research questions

| # | Question | Comparison |
|---|---|---|
| 1 | Does the team solve more tasks than a solo agent? | C vs. A |
| 2 | If so, does the gain come from teamwork or just from planning? | C vs. B |
| 3 | How much does each extra solved task cost? | Tokens and GPU time |

## Metrics

- **Pass rate**: share of tasks that pass all of their MBPP tests
- **Cost**: tokens and GPU time spent
- **Run time**: how long each task takes
- **Variance**: how much results change across the 3 runs

No manual grading: the generated code runs against MBPP's own unit tests.

## Dataset

[MBPP (Mostly Basic Python Problems)](https://huggingface.co/datasets/google-research-datasets/mbpp) has about 1,000 entry-level Python tasks, each with a description, a reference solution and 3 assert-based tests. Licence CC-BY-4.0.
Original source: [google-research/mbpp](https://github.com/google-research/google-research/tree/master/mbpp) · Paper: Austin et al., 2021, *Program Synthesis with Large Language Models*.

## Models

Candidates (small, instruction-tuned):
- Qwen2.5-Coder-1.5B-Instruct
- Qwen3-0.6B
- Llama 3.2 1B Instruct
- Gemma 3 1B-it

## Repository structure

```
run_experiment.py           runs setups x tasks x runs, logs episodes (exists)
src/data.py                 loads MBPP and selects the tasks         (exists)
src/model.py                loads the model, generates, counts tokens (exists)
src/setups.py               the three setups A, B, C                 (exists)
src/extract.py              takes the code out of a model answer     (exists)
src/executor.py             runs code against a task's tests         (exists)
prompts/                    prompt templates for each setup and role (exists)
data/tasks.json             the 20 experiment tasks (seed 42)        (exists)
data/dev_tasks.json         5 dev tasks outside the 20 (seed 0)      (exists)
notebooks/                  Colab notebook for GPU runs              (exists)
scripts/                    check_env, check_executor,
                            check_pipeline, show_results             (exists)
requirements.txt            generation packages (Colab + local)      (exists)
requirements-analysis.txt   analysis packages (local only)           (exists)
results/                    JSONL logs, one line per episode         (exists)
analysis/analysis.ipynb     tables, plots, statistics for one run    (exists)
analysis/case_studies.md    tasks where the setups disagree          (exists)
analysis/out/               the notebook's tables (CSV), plots (PNG) (exists)
report/                     report and slides                        (planned)
```

## Setup

**Compute:** all GPU runs happen on **Google Colab (free T4)**. RPTU GPU access (provided by the supervisor) is an optional alternative. Local machines handle development and CPU-only work.

### Google Colab (GPU runs)
1. Open [notebooks/colab_run.ipynb](notebooks/colab_run.ipynb) in Colab (*File → Open notebook → GitHub*, paste the repo URL).
2. *Runtime → Change runtime type → T4 GPU*.
3. Optional: add a Hugging Face token as a secret (see below).
4. *Runtime → Run all*. The notebook clones this repo, installs `requirements.txt`, loads the token and runs the environment check (`Environment OK`). It then mounts Google Drive (Colab asks for permission), runs setups A, B and C on the dev tasks, and prints the results.

Edits made inside Colab are **not** saved back to GitHub. Change the notebook in the repo, push, then re-open it in Colab.

### Local (development, CPU)
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install torch                          # CPU build; see pytorch.org for a CUDA build
pip install -r requirements.txt            # generation packages
pip install -r requirements-analysis.txt   # numpy, pandas, scipy, matplotlib, ipykernel
python scripts/check_env.py --skip-model   # checks Python, torch, MBPP loading
```

There are two requirements files:
- `requirements.txt`: what generation runs need. Both Colab and local machines install it. It leaves out `torch` (Colab ships its own CUDA build) and does not pin numpy or pandas, so Colab's preinstalled packages stay intact.
- `requirements-analysis.txt`: analysis packages, pinned, **local only**. Installing these on Colab breaks its built-in packages.

### Hugging Face access
The Qwen models are public and need no token. Llama 3.2 and Gemma 3 are *gated*:
1. Create a **Read** token at huggingface.co → *Settings → Access Tokens*.
2. Accept the licences on the model pages ([Llama 3.2 1B Instruct](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct), [Gemma 3 1B-it](https://huggingface.co/google/gemma-3-1b-it)). Check the status under *Settings → Gated Repositories*.
3. Log in:
   - **Locally:** `hf auth login`. The token is saved in the Hugging Face cache, not in the repo. Check with `hf auth whoami`.
   - **Colab:** 🔑 *Secrets* → add `HF_TOKEN` with *Notebook access* on. The notebook loads it automatically.

Never put the token in a repo file.

## Tasks and test runner

The 20 tasks are fixed in [data/tasks.json](data/tasks.json): a random draw from the 257 tasks of the sanitized MBPP test split, with seed 42. To recreate the file:

```bash
python -m src.data --n 20 --seed 42
```

A second, larger task set is balanced by difficulty: [data/tasks_strat45.json](data/tasks_strat45.json). The 252 test tasks outside the dev tasks are sorted by the size of MBPP's reference solution (AST nodes) and cut into three equal groups (easy, medium, hard); 15 tasks are drawn at random from each, with seed 42. To recreate it:

```bash
python -m src.data --n 45 --stratify 3 --seed 42 --exclude data/dev_tasks.json --out data/tasks_strat45.json
```

`src/executor.py` runs a solution against a task's tests in a separate Python process with a time limit. It reports one status per solution: `pass`, `wrong_answer`, `test_error`, `load_error`, `syntax_error`, `timeout` or `crash`. To check it (about 1 minute; all 257 reference solutions must pass):

```bash
python scripts/check_executor.py
```

The runner guards against hangs and crashes. It is not a security sandbox, so run model output on a disposable machine such as Colab.

## Running the experiment

An *episode* is one setup on one task with one seed. `run_experiment.py` runs every episode, tests the answer and appends one JSON line to the results file.

```bash
# Dev run: 3 setups x 5 dev tasks x 3 runs
python run_experiment.py --tasks data/dev_tasks.json --runs 3 --out results/dev.jsonl

# Main experiment: 3 setups x 20 tasks x 3 runs (seeds 0, 1, 2)
python run_experiment.py --out results/main.jsonl

# Another model, or only some setups
python run_experiment.py --model Qwen/Qwen3-0.6B --setups A C --out results/qwen3.jsonl
```

- A stopped run restarts with the same command and skips finished episodes. A results file from another model or another git commit is refused.
- Each line holds the setup, task, seed, model, git commit, GPU and decoding settings; every model call with its prompt, answer, token counts and GPU time; the extracted code; and the test results.
- Decoding is the same everywhere: sampling with temperature 0.7 and top-p 0.95.
- Token budget: 512 for code, 256 for a plan. A gets 512, B gets 768 in its one call, C gets 256 (planner) + 512 (coder).

To read a results file:

```bash
python scripts/show_results.py results/dev.jsonl          # one line per episode
python scripts/show_results.py results/dev.jsonl --full   # with the model's answers and the extracted code
```

To check the pipeline without a GPU (a fake model answers with the reference solutions; a few seconds):

```bash
python scripts/check_pipeline.py
```

The prompts are in [prompts/](prompts/). The dev tasks were drawn with `python -m src.data --n 5 --seed 0 --exclude data/tasks.json --out data/dev_tasks.json`.

> ⚠️ This project runs model-generated code in a subprocess with a time limit. That is not a security sandbox, so run it on a disposable machine such as Colab.

## Analysis

[analysis/analysis.ipynb](analysis/analysis.ipynb) runs locally (CPU, a few seconds) after `pip install -r requirements-analysis.txt`:

1. Open the notebook in VS Code or Jupyter and select the `.venv` kernel.
2. Set `FILE` in the first code cell to a results file (default: the stratified run, `results/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a.jsonl`).
3. *Run All*. Tables (CSV) and plots (PNG) are shown and saved to `analysis/out/<results file>/`.

Sections: task selection (difficulty measure, groups, sample), data quality, pass rate with 95% bootstrap CIs, pass rate per difficulty group, paired tests overall and per group (exact sign test on tasks, McNemar on episodes, forest plot of the differences), per-task heatmap, variance across the 3 runs, cost overall, per group and per extra solved task, failure types, tasks where the setups disagree, and a summary generated from the tables. The difficulty groups are recomputed from the MBPP pool, so any results file works, including the 20-task pilot. [analysis/case_studies.md](analysis/case_studies.md) reads the plans and code of the tasks where the setups disagree.

## Timeline

| Week | Phase | Goal |
|---|---|---|
| 1 | Setup | MBPP, a test runner, and Setup A working on 5 tasks |
| 2 | Build | Setups B and C, plus logging |
| 3 | Run | 3 setups × 20 tasks × 3 runs |
| 4 | Analyze | Tables, plots, statistics, unusual cases |
| 5 | Write | 3–4 page report |
| 6 | Wrap up | Hand in by **16.12.2026**, plus a 5-minute talk |

## Deliverables

- Code for all three setups that others can rerun
- Results: tables, plots, statistics
- A 3–4 page report
- A short talk (5 minutes max)

## Project docs

- [plan.md](plan.md): detailed phased plan, design decisions, risks, open questions
- [progress.md](progress.md): running log of work done and decisions made
