# Progress Log

Running record of work done, decisions made and next steps. Newest entries at the top.

**Working agreement:** every change to the project (files, code, git) is proposed first and made only after approval.

---

## Status overview

| Phase | Description | Status |
|---|---|---|
| 0 | Project setup (docs, git, environment) | ✅ Done |
| 1 | Data loading and test runner | ✅ Done |
| 2 | Setup A end to end on 5 tasks | 🟡 Code written and checked offline; Colab dev run pending |
| 3 | Setups B and C, plus logging | 🟡 Code written and checked offline; Colab dev run pending |
| 4 | Full experiment (3 × 20 × 3) | ⚪ Not started |
| 5 | Analysis | ⚪ Not started |
| 6 | Report | ⚪ Not started |
| 7 | Wrap up and talk (deadline 16.12.2026) | ⚪ Not started |

### Where to pick up next session
- **Colab dev run** (finishes Phases 2 and 3): run `notebooks/colab_run.ipynb`; it runs setups A, B, C on the 5 dev tasks and prints every answer
  - Read the outputs: do the answers follow the format, is the code extracted correctly, does anything hit the token limit?
  - Fix prompts or extraction only if the dev run shows a problem
- **Then Phase 4:** freeze the code and prompts, and run the main experiment (3 setups × 20 tasks × 3 runs)

---

## 2026-11-15 (Sun): Phases 2 and 3: setups, prompts, experiment script

### Written
| File | What it does |
|---|---|
| `src/model.py` | `ChatModel`: loads a model in fp16 on the GPU and generates one answer. Returns the text, input and output token counts, GPU time (with `torch.cuda.synchronize()`), and whether the answer hit the token limit. The seed is set before every call |
| `src/extract.py` | `extract_code`: takes the first ```` ```python ```` block that defines a function; falls back to a block without a language, then to the raw text. Records which of the three it used |
| `src/setups.py` | The three setups as functions: `single` (A), `plan_then_code` (B), `team` (C). Each returns the list of model calls it made |
| `prompts/*.txt` | `task` (task text + the 3 tests, shared by all prompts), `a_single`, `b_plan_then_code`, `c_planner`, `c_coder` |
| `run_experiment.py` | Loops over runs × tasks × setups, tests each answer, appends one JSON line per episode, prints a summary. Resumes a stopped run |
| `scripts/show_results.py` | Prints a results file: one line per episode, or with `--full` the answers and the extracted code |
| `scripts/check_pipeline.py` | Offline check with a fake model |
| `src/data.py` | New option `--exclude`, used to draw the dev tasks |
| `notebooks/colab_run.ipynb` | New cells: mount Drive, dev run, show results |

### Design decisions (plan.md §3)
- **Prompts (D4, D7):** every prompt is one user message without a system message, so all candidate models get the same input. The task block is the same in all prompts. B and C use the same planning instruction; the difference is one call (B) against two calls with the roles "planner" and "coder" (C). The coder gets the task, the tests and the planner's full answer
- **Decoding (D5):** sampling with temperature 0.7 and top-p 0.95. Top-k and repetition penalty are switched off, so the per-model defaults from `generation_config.json` do not apply. Run *i* uses seed *i*
- **Token budget (D6, changed):** 512 tokens for code, 256 for a plan. A: 512. B: 768 in one call. C: 256 + 512. B and C can write the same total. The old proposal was the same limit per call, which would have given C twice the budget of B
- **Dev tasks (D11, new):** prompts and pipeline are checked on 5 tasks outside the 20 experiment tasks, so the prompts are not tuned on the evaluation tasks
- **Order of episodes:** runs → tasks → setups. The three setups take turns on each task, so changes in GPU speed during a session affect all setups alike
- **One results file = one model and one git commit.** The script refuses to add to a file from another commit, so results never mix code versions
- **`src/setups.py` is one file** instead of the planned `src/setups/` folder with three files: the setups are three short functions

### Logged per episode (one JSON line)
- `setup`, `task_id`, `seed`, `model`, `commit`, `gpu`, `versions`, `decoding`
- `calls`: for each model call the role, prompt, answer, token budget, input and output tokens, GPU time, truncated or not
- `input_tokens`, `output_tokens`, `gen_time_s` (sums over the calls), `wall_time_s` (generation + extraction + tests)
- `extraction`, `code`, `passed`, `status`, `error`, `n_tests`, `n_passed`, `tests`

### Checked offline (`scripts/check_pipeline.py`, fake model that answers with the reference solutions): all passed
- Extraction: 8 answer shapes (code then explanation, plan then code, usage block before or after the solution, unclosed block, block without a language, indented block, no block)
- Pipeline: 3 setups × 3 tasks, all 9 episodes pass and are logged
- Budgets: A one call of 512; B one call of 768; C planner 256 then coder 512; the coder prompt contains the plan
- Resume: a second run makes no model calls; a file from another commit is refused

### Not checked yet
- `src/model.py` with a real model, and `scripts/show_results.py`: both run for the first time in the Colab dev run

### Next steps
- [ ] Draw the dev tasks: `python -m src.data --n 5 --seed 0 --exclude data/tasks.json --out data/dev_tasks.json`
- [ ] Colab dev run: 3 setups × 5 dev tasks × 1 run; read the outputs
- [ ] Phase 4: freeze code and prompts; main run

---

## 2026-11-15 (Sun): Phase 1: task selection and test runner

### Done
- `src/data.py`
  - Loads the sanitized MBPP test split (257 tasks) and draws 20 with `random.Random(42).sample`
  - Writes `data/tasks.json`: for each task the prompt, `test_imports`, `test_list` and the reference solution, plus the dataset, config, split, pool size and seed
  - `load_tasks()` reads the frozen list, so experiment runs do not need to download MBPP again
- **Selected task IDs (seed 42):** 61, 62, 64, 65, 97, 100, 105, 113, 130, 228, 240, 242, 245, 250, 257, 274, 277, 433, 435, 448
  - Every task has 3 tests; none needs test imports
- `src/executor.py`: `run_tests(code, task, timeout=10)`
  - Runs the code in a separate Python process: isolated mode (`-I`), its own temp directory, no stdin, a time limit
  - Runs each assert on its own, so there is one result per test
  - Returns `passed`, a status, the error message, and the per-test results

| Status | Meaning |
|---|---|
| `pass` | All tests passed |
| `wrong_answer` | An assert failed |
| `test_error` | A test raised another exception, e.g. `NameError` from a wrong function name |
| `load_error` | The code raised an exception while being defined |
| `syntax_error` | The code does not compile |
| `timeout` | The time limit was hit, e.g. an infinite loop |
| `crash` | The process died without writing a result |

### Check results (`scripts/check_executor.py`): all passed
- Task selection: 20 unique tasks; the same seed gives the same list; another seed gives another list
- **257/257 reference solutions pass their own tests**, so the runner and the dataset agree
- Known-bad code for task 11 gets the right status:
  - the wrong `remove_Occ` from the first Colab test (`rstrip` bug) → `wrong_answer`
  - wrong function name → `test_error` (`NameError: name 'remove_Occ' is not defined`)
  - exception while loading → `load_error`
  - missing colon → `syntax_error`
  - infinite loop → `timeout` after 3 s

### Notes
- The runner guards against hangs and crashes. It is not a security sandbox, so model output runs on Colab
- The separate statuses let the analysis tell "wrong logic" apart from "wrong function name" and "no valid code"

### Next steps
- [ ] Phase 2: `src/model.py`, `src/extract.py`, Setup A and its prompt; run on 5 tasks on Colab
- [ ] Still open with the supervisor (plan.md §7): Q3 sampling vs. greedy, Q4 tests in the prompt, Q5 GPU time measurement, Q6 report format, Q7 more than 20 tasks

---

## 2026-11-09 (Mon): Supervisor meeting

### Answers (plan.md §7)
- **Q1 Dataset → sanitized MBPP** ✅ (D1 confirmed). The task selection method was not discussed, so we keep the random draw of 20 with a fixed seed (D2)
- **Q2 Models → one main model; comparing other models is optional** ✅ (D8 confirmed)
  - Main experiment: Qwen2.5-Coder-1.5B-Instruct
  - Optional extension if time allows: Llama 3.2 1B, Gemma 3 1B, Qwen3-0.6B (about 1 h of Colab each)
  - Consequence for the code: `src/model.py` takes the model name as a parameter and handles Qwen3's thinking mode and Gemma's missing system role, so the extension needs no code changes
- **Q8 Compute → Colab is fine** ✅. The supervisor will provide RPTU GPU access; using it is optional (D10 confirmed)

### Other updates
- Hugging Face gated access **accepted for both Llama 3.2 and Gemma 3** (07.11)

### Still open (plan.md §7)
- Q3 sampling vs. greedy · Q4 tests in the prompt · Q5 GPU time measurement · Q6 report format · Q7 more than 20 tasks

---

## 2026-11-07 (Sat): Compute decision and environment setup

### Decisions
- **Google Colab (free T4) is the only GPU platform** (plan.md D10). The Elwetritsch cluster is a backup. Reasons:
  - The workload is small: about 240 model calls, roughly 30–60 minutes for one model on a T4
  - The kickoff slides allow either platform ("Elwetritsch V100s or free Google Colab")
  - It avoids the cluster account, SLURM and queue waits
- Models load in **fp16** (T4 has no bf16); every result logs the GPU name; the main experiment runs in one session; runs can resume; results go to Google Drive
- Local laptop (RTX 3050, 4 GB) is for development and CPU-only work
- To confirm with the supervisor (plan.md §7, question 8)

### Done
- `requirements.txt` with pinned versions: transformers 5.22.2, accelerate 1.15.0, datasets 5.1.0, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2, tqdm 4.70.1, PyYAML 6.0.3. `torch` is left out on purpose (Colab has its own CUDA build). This was later split into two files (see "Fix" below)
- Local `.venv`: Python 3.13.9 with torch 2.15.0 (CPU build)
- `scripts/check_env.py`: prints Python and GPU info, loads MBPP, and optionally runs one test generation with the main model (memory, time, tokens/s)
- `notebooks/colab_run.ipynb`: clone repo → install requirements → load HF token from Colab secrets → environment check
- README: new Setup section (Colab, local CPU, Hugging Face access); plan.md updated (D10, risks, folder structure, Phase 0 checklist)
- Local check passed (`check_env.py --skip-model`): **MBPP sanitized test split has 257 tasks** (train 120, validation 43, prompt 7). First test task: #11 `remove_Occ`
- Harmless warnings during the check: no HF token (only affects download rate limits); Windows has no symlink support for the HF cache (uses a bit more disk space)

### First Colab run (`notebooks/colab_run.ipynb`)
| | Result |
|---|---|
| GPU | Tesla T4, 14.6 GB |
| Python / torch | 3.13.16 / 2.14.1+cu130 (same Python minor version as local) |
| Model | Qwen2.5-Coder-1.5B-Instruct, fp16 |
| Speed | 68 tokens in, 139 tokens out in 7.0 s → **19.9 tokens/s** (greedy, batch size 1) |
| Peak GPU memory | **2.89 GB** |

- **Runtime estimate:** about 300 output tokens per call is about 15 s, so ~240 calls take about **60 minutes**. That still fits in one Colab session
- **The sample answer for task #11 is wrong.** The model used `s.rstrip(c)` to remove the "last occurrence", but `rstrip` only strips trailing characters. `remove_Occ("hello","l")` returns `"helo"` instead of `"heo"`. This is the kind of mistake the test runner has to catch
- **The model adds an explanation after the code block.** The code extractor (Phase 2) must take just the ```` ```python ```` block

### Fix: the install conflicted with Colab's packages
- Problem: pinning `pandas==3.1.1` and `numpy==2.5.4` upgraded Colab's preinstalled packages. That broke `google-colab` (needs pandas 2.2.3), `numba` (needs numpy < 2.5) and `cudf`, and caused a `bottleneck` warning
- Fix: split the requirements
  - `requirements.txt` (Colab + local): transformers, accelerate, datasets, tqdm, PyYAML. numpy and pandas are not pinned, so Colab keeps its own
  - `requirements-analysis.txt` (local only): numpy, pandas, scipy, matplotlib, pinned
- `check_env.py`: replaced the deprecated `torch_dtype=` argument with `dtype=`

### Next steps
- [x] Run `notebooks/colab_run.ipynb` on a T4 and record GPU memory and tokens/s for Qwen2.5-Coder-1.5B
- [x] Re-run the notebook on a fresh Colab runtime and confirm the install shows no conflicts
  - Verified: only `cudf` vs `pyarrow` remains (harmless; we don't use cudf). The pandas, numpy and bottleneck conflicts and the `torch_dtype` warning are gone
  - 23.1 tokens/s, peak memory 2.89 GB; the same answer as the first run (greedy decoding is deterministic)
- [x] Hugging Face account and token
  - Locally: token stored with `hf auth login` (in the user's HF cache, not in the repo)
  - Colab: `HF_TOKEN` secret, loaded into the environment by a notebook cell so `!python` scripts can use it
  - Gemma 3 1B-it licence accepted; **Llama 3.2 1B Instruct is waiting for Meta's approval**
- [x] Monday 09.11 meeting: open questions (plan.md §7); see the 09.11 entry
- [x] Phase 1: `src/data.py` (task selection) and `src/executor.py` (test runner); see the 15.11 entry

---

## 2026-11-07 (Sat): Git repository setup

### Done
- Initialised a local git repo on branch `main`
- Linked the remote `origin` → https://github.com/AdityapravaSen/single-agent-vs-agent-team-for-code-generation
- Based local `main` on the remote's first commit, which holds the MIT `LICENSE`, so nothing was overwritten or force-pushed
- Added `.gitignore`: the kickoff PDF (course material, kept local only), Python caches, virtual environments, Jupyter checkpoints, model/dataset caches, `results/raw/`, SLURM logs, `.env`, editor files
- Committed and pushed `README.md`, `plan.md`, `progress.md`, `.gitignore`

### Next steps
- [x] Set up the Python environment and `requirements.txt` (see the entry above)
- [x] Take the open questions (plan.md §7) to the Monday 09.11 meeting
- [x] Start Phase 1: data loader and test runner

---

## 2026-11-07 (Sat): Kickoff review and planning

### Done
- Read the kickoff slides (`kickoff_rptu_1.pdf`, 9 slides, dated 02.11.2026). Key points:
  - Three setups: **A** single agent, **B** plan then code (one agent), **C** planner + coder (team)
  - Same small model everywhere · 20 MBPP tasks · 3 runs each
  - Research questions: C vs. A (does the team help?), C vs. B (teamwork or just planning?), cost per extra solved task
  - Metrics: pass rate, cost (tokens, GPU time), run time, variance across runs
  - Candidate models: Qwen2.5-Coder-1.5B-Instruct, Qwen3-0.6B, Llama 3.2 1B Instruct, Gemma 3 1B-it
  - Compute: Elwetritsch V100s or Google Colab
  - Deliverables: code others can rerun, results (tables, plots, statistics), a 3–4 page report, a 5-minute talk
  - Deadline **16.12.2026**; weekly meeting Mondays 12:00
- Reviewed the MBPP dataset card on Hugging Face:
  - `full` config (974 tasks; train 374, test 500, validation 90, prompt 10) and `sanitized` config (427 hand-verified tasks)
  - Each task has 3 assert tests in `test_list`, plus `test_setup_code` / `test_imports`
  - The card warns to run generated code in a safe environment
- Reviewed the original google-research/mbpp repo:
  - Task ID splits: 1–10 prompt, 11–510 test, 511–600 validation, 601–974 train
  - Paper prompt format: "You are an expert Python programmer, and here is your task: … Your code should pass these tests: …", with `[BEGIN]`/`[DONE]` delimiters and 3-shot examples from tasks 2–4
- Created `plan.md` (phases, design decisions D1–D9, risks, open questions), `README.md` and `progress.md`

### Decisions (proposed, waiting for supervisor confirmation)
- Use the `sanitized` test split; pick 20 tasks with a fixed seed
- Show the test asserts in the prompt so the model knows the function signature
- Sample with seeds 0/1/2 so that run-to-run variance exists
- Main model: Qwen2.5-Coder-1.5B-Instruct

### Next steps
- [x] Set up the git repo (done, see the entry above)
