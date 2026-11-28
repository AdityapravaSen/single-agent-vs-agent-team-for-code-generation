# Project Plan — Single Agent vs. Agent Team for Code Generation

> Student project · ML Group RPTU Kaiserslautern · Supervisor: Denys Senkin (dsenkin@rhrk.uni-kl.de)
> Kickoff: 02.11.2026 · **Deadline: 16.12.2026** · Weekly meeting: **Mondays 12:00**

---

## 1. Goal

Agent teams use more tokens. Do they also write better code? We compare three ways of generating code with the **same small model** on **20 MBPP tasks**, each run **3 times**:

| Setup | Name | Pipeline | Role in the study |
|---|---|---|---|
| **A** | Single agent | Task → Agent → Code | Baseline |
| **B** | Plan, then code | Task → Agent (plan → code, one call) → Code | Control: adds planning only |
| **C** | Planner + coder | Task → Planner → Coder → Code | Team: splits the roles |

### Research questions

1. **RQ1: Does the team solve more tasks than a solo agent?** (C vs. A)
2. **RQ2: If so, does the gain come from teamwork or just from planning?** (C vs. B)
3. **RQ3: How much does each extra solved task cost?** (tokens and GPU time)

"Teams don't help" is an acceptable result.

### Metrics

| Metric | Definition |
|---|---|
| **Pass rate** | Share of tasks whose generated code passes **all** of its MBPP tests |
| **Cost** | Tokens (input + output, summed over every model call) and GPU time |
| **Run time** | Wall-clock time per task, end to end |
| **Variance** | How much results change across the 3 runs |

Grading is fully automatic: the generated code runs against MBPP's own tests. After that we compare the setups task by task and study the tasks where they disagree.

---

## 2. Key resources

- **Dataset:** [google-research-datasets/mbpp](https://huggingface.co/datasets/google-research-datasets/mbpp) (CC-BY-4.0)
  - `full` config: 974 tasks with fields `task_id`, `text`, `code`, `test_list` (3 asserts), `test_setup_code`, `challenge_test_list`
  - `sanitized` config: 427 hand-verified tasks with clearer descriptions; fields `task_id`, `prompt`, `code`, `test_imports`, `test_list`
  - Task ID splits: **1–10 prompt (few-shot)**, **11–510 test**, 511–600 validation, 601–974 train
- **Original repo:** [google-research/mbpp](https://github.com/google-research/google-research/tree/master/mbpp)
  - Paper: Austin et al., 2021, *Program Synthesis with Large Language Models* (arXiv 2108.07732)
  - Paper prompt format: `You are an expert Python programmer, and here is your task: {text} Your code should pass these tests:\n\n{tests}`, with the answer between `[BEGIN]` and `[DONE]`; it used 3-shot examples from task IDs 2, 3 and 4
- **Candidate models** (small, instruction-tuned):
  1. Qwen2.5-Coder-1.5B-Instruct (likely main model)
  2. Qwen3-0.6B
  3. Llama 3.2 1B Instruct (gated on Hugging Face; needs licence approval)
  4. Gemma 3 1B-it (gated on Hugging Face; needs licence approval)
- **Compute:** **Google Colab (free T4 GPU)** is the main platform (see D10). The supervisor will provide RPTU GPU access (e.g. Elwetritsch V100); using it is optional
  - Estimated workload: about 240 model calls (A and B make 1 call per task-run, C makes 2), roughly 30–60 minutes on a T4 for one model
  - Local laptop (RTX 3050, 4 GB): development and CPU-only work (data loader, test runner)

---

## 3. Design decisions

✅ = confirmed by the supervisor (meeting 09.11.2026). All others are still proposals.

| # | Decision | Proposal | Reason |
|---|---|---|---|
| D1 ✅ | Dataset config | `sanitized`, test split (257 tasks) | Clearer task descriptions, so fewer failures caused by vague wording |
| D2 | Task selection | 20 tasks drawn at random from the test split with a fixed seed; save the list to `data/tasks.json` | Reproducible, no cherry-picking |
| D3 | Tests in prompt | Show the test asserts in the prompt, as the original paper does, plus "Use the function name exactly as written in the tests." | The model needs the exact function name and signature the tests call. Some MBPP names are misspelled (e.g. `check_occurences`), and the model tends to "correct" them |
| D4 | Few-shot | Zero-shot with a fixed output format (one ```python block); same instructions in all setups. Every prompt is one user message with no system message | Keeps the setups comparable; small instruct models follow chat formats well. Without a system message, every candidate model gets the same prompt |
| D5 | Decoding | Sampling with temperature 0.7 and top-p 0.95; top-k and repetition penalty are switched off, so the per-model defaults do not apply. Seeds 0, 1, 2 for the 3 runs | Greedy decoding would make all 3 runs identical, so we could not measure variance. The same decoding for every model keeps the optional model comparison clean |
| D6 | Token budget | An output budget per job: 256 tokens for a plan, 512 for code. A: 512. B: 768 in its one call (256 + 512). C: planner 256, coder 512. Every call logs its token counts and whether it hit the limit | B and C can write the same total, so a difference between them comes from splitting the roles, not from a larger budget |
| D7 | Setup B vs. C | Same planning instructions for B's plan section and C's Planner; the only difference is one call vs. two calls with separate role prompts | Isolates the effect of the team from the effect of planning (RQ2) |
| D8 ✅ | Main model | **Qwen2.5-Coder-1.5B-Instruct** for the main experiment. Optional extension if time allows: the same experiment with Llama 3.2 1B Instruct, Gemma 3 1B-it and Qwen3-0.6B, then compare across models. `src/model.py` takes the model name as a parameter, so the extension needs no code changes | The supervisor wants one main model; comparing models is optional. Six-week time box |
| D9 | Sandbox | Each solution runs in its own subprocess with a timeout (e.g. 10 s) in a temp directory | The dataset card warns against running generated code unsafely; also catches infinite loops |
| D10 ✅ | Compute | Google Colab T4 for every GPU run (the supervisor will also provide RPTU GPU access; using it is optional); models in **fp16** (T4 has no bf16); log the GPU name with each result; the full main experiment runs in **one session** on one GPU type; resumable runs; results saved to Google Drive, then copied into the repo | The workload is small enough for Colab. Using the same hardware for all setups keeps GPU time comparable. Avoids the Elwetritsch account and SLURM overhead |
| D11 | Dev tasks | The pipeline and the prompts are checked on 5 dev tasks, drawn from the test split outside the 20 experiment tasks (seed 0, `data/dev_tasks.json`) | The prompts are not tuned on the tasks used for the evaluation |
| D12 | Stratified task set (28.11) | 45 tasks: the 252 test tasks outside the dev tasks are sorted by difficulty (AST nodes of MBPP's reference solution; ties by task ID) and cut into three equal groups of 84 (easy, medium, hard); 15 tasks drawn at random from each, seed 42 (`data/tasks_strat45.json`). The 20-task run becomes the pilot | A random 20 can be unbalanced (ours: 9 easy, 2 medium, 9 hard) and cannot show whether planning helps on harder tasks. Stratifying by an objective measure that does not depend on any model or result gives a balanced mix without hand-picking. All 252 tasks (`data/tasks_full.json`) remain the option with no selection at all |

---

## 4. Phases

### Phase 0: Project setup (Week 1, until 08.11)
- [x] Read the kickoff slides, the dataset card and the original repo
- [x] Draft `plan.md`, `README.md`, `progress.md`
- [x] Initialise the git repo, add `.gitignore`, push to GitHub
- [x] Python environment: `requirements.txt`, local `.venv` (CPU), `scripts/check_env.py`
- [x] Colab notebook: `notebooks/colab_run.ipynb` (clone → install → environment check)
- [x] Run the Colab notebook once on a T4 and record GPU, memory and generation speed (T4, 2.89 GB, ~20–23 tok/s)
- [x] Hugging Face account and token (local `hf auth login`, Colab `HF_TOKEN` secret); Gemma 3 and Llama 3.2 access accepted (07.11)

### Phase 1: Data and test runner (Week 1)
- [x] `src/data.py`: load MBPP and select 20 tasks with a fixed seed (D1, D2). Done 15.11: seed 42 → `data/tasks.json`
- [x] `src/executor.py`: test runner (D9)
  - runs the imports, the generated code and each assert in a separate Python process (temp directory, no stdin, 10 s limit)
  - returns pass/fail per assert plus a status: `pass`, `wrong_answer`, `test_error`, `load_error`, `syntax_error`, `timeout`, `crash`
  - guards against hangs and crashes; it is not a security sandbox, so model output runs on Colab
- [x] Sanity check (`scripts/check_executor.py`): 257/257 reference solutions pass their own tests; five kinds of bad code get the right status

### Phase 2: Setup A, end to end (Week 1 → early Week 2)
- [x] `src/model.py`: load the model and tokenizer, generate with a chat template, count tokens, time each call (with `torch.cuda.synchronize()`). Written 15.11; first real run is the Colab dev run
  - Model name is a parameter (D8), so the optional models need no code changes
  - Model differences: Qwen3 thinking mode off (`enable_thinking=False`); no system message in any prompt, so Gemma 3 needs no special case
- [x] `src/extract.py`: pull code out of the model's answer: the first ```python block that defines a function, then a block without a language, then the raw text
- [x] `src/setups.py`: Setup A (`single`). All three setups live in this one file
- [x] Run A on the 5 dev tasks (D11) on Colab and check the output by hand (15.11, dev run 1)

**Milestone, Monday 09.11:** Setup A works on 5 tasks.

### Phase 3: Setups B and C, plus logging (Week 2: 09.11–15.11)
- [x] `src/setups.py`: Setup B (`plan_then_code`: one call, plan then code)
- [x] `src/setups.py`: Setup C (`team`: Planner call, then Coder call that receives the task and the plan)
- [x] `prompts/`: every prompt template as a text file (`task`, `a_single`, `b_plan_then_code`, `c_planner`, `c_coder`)
- [x] Structured logging, one JSONL record per (setup, task, run):
  - setup, task_id, seed, model, git commit, GPU, library versions, decoding params
  - every model call: role, prompt, raw output, token budget, input/output tokens, GPU time, truncated or not
  - extracted code and how it was found, per-test results, pass flag, status, total wall time
- [x] `run_experiment.py` with a CLI (setups, task list, runs, model, output file). A stopped run resumes; results from another commit or model are refused
- [x] Offline check with a fake model (`scripts/check_pipeline.py`): extraction, the three setups, logging, resume
- [x] Dry run on Colab: all 3 setups × 5 dev tasks × 1 run; read the outputs with `scripts/show_results.py` (15.11, dev run 1: the pipeline works)
- [x] Dev run 2 after the prompt revision (5 dev tasks × 3 runs): B planned 15/15; C's planner wrote no code and stayed under its limit 15/15
- [x] Dev run 3 with prompt v3 ("use the function name exactly as written in the tests"). The model still renamed `check_occurences` in 6/9 episodes; no main task is affected, so prompt v3 was frozen. Noted as a limitation

**Milestone, Monday 16.11:** all three setups run and log correctly.

### Phase 4: Full experiment (Week 3: 16.11–22.11)
- [x] Main run (notebook cell with `RUN_MAIN = True`): **3 setups × 20 tasks × 3 runs = 180 episodes** (240 model calls). Done 15.11; 15.8 minutes of episode time (15.4 of it generation), not counting model loading: `results/main-5e7c865.jsonl`. Passed: A 45/60, B 40/60, C 41/60
- [x] Freeze the code and prompts before the run; record the git commit hash, library versions and GPU type in the results (commit `5e7c865`, Tesla T4, recorded in every line)
- [x] Stratified run (D12), 28.11: Qwen, 3 setups × 45 tasks × 3 runs = 405 episodes, 35.5 minutes on a T4 (commit `71c152a`): `results/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a.jsonl`. Passed: A 76/135, B 71/135, C 71/135. **This is the main result; the 20-task run is the pilot**
- [ ] Optional extension (D8), only after the main run is complete: the same experiment with Llama 3.2 1B, Gemma 3 1B and Qwen3-0.6B, about 20–30 min of Colab each, with the same frozen prompts. The supervisor encouraged it (16.11)
  - Gemma 3 1B-it: fp16 works on the T4 (check_env, 1.93 GB peak); dev run done (commit `4d13b2e`: A, B, C each 8/15). Results file still on Google Drive; main run not started
  - Extra analysis: does the team effect (C vs. A, C vs. B) hold across models?

**Milestone, Monday 23.11:** raw results complete.

### Phase 5: Analysis (Week 4: 23.11–29.11)
- [x] `analysis/analysis.ipynb` (22.11): reads one results file (`FILE` in the first code cell) and writes CSV tables and PNG figures to `analysis/out/<results file>/`:
  - pass rate per setup (mean ± std over 3 runs, 95% bootstrap CI over tasks)
  - task × setup pass matrix (heatmap)
  - cost: mean tokens, GPU time and wall time per episode and setup; **cost per extra solved task** = Δcost / Δsolved (RQ3)
  - variance: std of pass rate across runs; per-task consistency (solved 0/3, 1/3, 2/3 or 3/3 times)
  - failure types: a `load_error` caused by an `AssertionError` means the model pasted the tests into its code and the solution was wrong, so it counts as a wrong answer
  - statistics: exact sign test on tasks (main test, since the 3 runs of a task are not independent), exact McNemar on episodes (secondary), bootstrap CI of each difference. With n = 20 the tests have low power, so we report effect sizes and CIs, not only p-values
- [x] Main run analysed: `analysis/out/main-5e7c865/` (results in progress.md, 22.11)
- [x] Notebook rewritten (28.11) for the stratified run, 11 sections: task selection (pool, difficulty measure, groups, sample, histogram), data quality, pass rate, pass rate by difficulty group, statistical tests overall and per group (with a forest plot), per-task heatmap by group, variance, cost overall and per group, cost per extra solved task, failure types, disagreements, an auto-generated summary. Only `FILE` needs to be set; the difficulty groups are recomputed from the MBPP pool, so the pilot file works too
- [x] Stratified run analysed: `analysis/out/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a/` (results in progress.md, 28.11); case studies for tasks 14, 140, 401 (planning helped)
- [x] Case studies (`analysis/case_studies.md`): tasks 433, 65, 240, 257, 448. Failures sorted by cause: in 4 of 5 the plan misread or dropped part of the task and the coder followed it; 448 is missing domain knowledge
- [ ] Optional: the same notebook on the extra models' results (D8), and a cross-model comparison

**Milestone, Monday 30.11:** tables, plots and a draft of the findings.

### Phase 6: Report (Week 5: 30.11–06.12)
- [ ] 3–4 page report: introduction, setups, experimental setup, results (RQ1–RQ3), case studies, limitations, conclusion
- [ ] Final figures exported to `report/figures/`

**Milestone, Monday 07.12:** full draft goes to the supervisor for feedback.

### Phase 7: Wrap up (Week 6: 07.12–16.12)
- [ ] Apply the feedback; final report PDF
- [ ] 5-minute talk (about 4–5 slides)
- [ ] Reproducibility check: fresh clone → install → `run_experiment.py` reproduces the tables
- [ ] **Hand in by 16.12.2026**

---

## 5. Planned repository structure

```
.
├── README.md
├── plan.md
├── progress.md
├── requirements.txt
├── configs/              # experiment configs (model, decoding, tasks)
├── data/tasks.json       # the 20 selected tasks (prompt, tests, reference solution)
├── data/dev_tasks.json   # 5 dev tasks outside the 20, for checking prompts and pipeline
├── prompts/              # prompt templates for A, B, C (planner, coder)
├── src/
│   ├── data.py
│   ├── model.py
│   ├── extract.py
│   ├── executor.py
│   └── setups.py         # the three setups: single, plan_then_code, team
├── run_experiment.py
├── results/              # raw JSONL logs (large files possibly git-ignored)
├── analysis/             # analysis.ipynb, case_studies.md, out/ (tables and plots)
├── notebooks/            # Colab notebook(s) for GPU runs
├── scripts/              # helper scripts (e.g. check_env.py)
└── report/               # report source, figures, slides
```

---

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| A small model ignores the output format, so code extraction fails | Robust extractor; log extraction failures separately from test failures |
| Wrong function name, so the asserts fail | Show the tests in the prompt (D3) |
| The plan uses up the token budget in B | Generous `max_new_tokens`; log truncation |
| 20 tasks are too few for significant results | Report CIs and effect sizes; mention as a limitation; ask whether more tasks are allowed |
| Colab disconnects (idle or time limits) | Resumable runs: write each finished episode to disk and skip finished ones on restart |
| Colab files are lost when the session ends | Write results to Google Drive; copy them into the repo afterwards |
| Colab assigns a different GPU, or the free quota runs out | Log the GPU name with every result; run the main experiment in one session; develop on CPU and keep Colab for real runs; RPTU GPU access (provided by the supervisor) as a backup |
| Shared hardware makes timings noisy | Token counts are the main cost metric, GPU time secondary; mention as a limitation |
| Gated models (Llama, Gemma) need licence approval | Resolved: access accepted on 07.11 |
| Optional models use different chat formats (Qwen3 thinking mode, Gemma without system role) | Handle these in `src/model.py`; check one generation per model before the full run |
| A weak model (e.g. Qwen3-0.6B) solves almost nothing | Report it as is: a floor effect means no setup differences can show; mention in the report |
| Generated code is harmful or hangs | Subprocess sandbox with timeout (D9) |

---

## 7. Open questions for the supervisor (Monday meeting)

Answered on 09.11.2026: 1 (partly), 2, 8. Meeting 16.11.2026: extra models are welcome (2); no answer on 3–7; RPTU GPU access has been granted (8).

1. `sanitized` or `full` MBPP config? **→ sanitized ✅.** Random 20 tasks, or a particular selection? *(not answered; keep the random draw with a fixed seed)*
2. One main model, or should all four candidate models be compared? **→ One main model; other models optional ✅**
3. Sampling with temperature (needed for run-to-run variance), or greedy decoding?
4. Is showing the test asserts in the prompt acceptable (it is the original paper's format)?
5. How should GPU time be measured and reported (generation time only, or GPU-seconds including model loading)?
6. Report format: a LaTeX template, or free form?
7. Can we use more than 20 tasks if compute allows?
8. Is running everything on Google Colab (T4) fine, or is Elwetritsch expected? **→ Colab is fine. The supervisor will provide RPTU GPU access; using it is optional ✅** Access granted (by 16.11). Not needed for the current scope; useful only for more tasks or a larger model (e.g. 7B), and then all setups must be rerun on that GPU so GPU times stay comparable
