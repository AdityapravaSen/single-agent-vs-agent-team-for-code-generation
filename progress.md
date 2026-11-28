# Progress Log

Running record of work done, decisions made and next steps. Newest entries at the top.

**Working agreement:** every change to the project (files, code, git) is proposed first and made only after approval.

---

## Status overview

| Phase | Description | Status |
|---|---|---|
| 0 | Project setup (docs, git, environment) | ✅ Done |
| 1 | Data loading and test runner | ✅ Done |
| 2 | Setup A end to end on 5 tasks | ✅ Done (dev run 1 on Colab) |
| 3 | Setups B and C, plus logging | ✅ Done (prompt v3, dev run 3) |
| 4 | Experiment | ✅ Pilot (20 tasks) 15.11; stratified run (45 tasks, main result) 28.11; extra models optional |
| 5 | Analysis | ✅ Both runs analysed; notebook rewritten 28.11; case studies for both runs |
| 6 | Report | ⚪ Not started |
| 7 | Wrap up and talk (deadline 16.12.2026) | ⚪ Not started |

### Where to pick up next session
- **Phase 6, report** (presentation Monday 30.11): the stratified run is the main result, the 20-task run the pilot. Figures: `analysis/out/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a/`
- Optional, extra models (D8): Gemma dev run done (file still on Google Drive); its main run can use the same stratified tasks

---

## 2026-11-28 (Sat): Stratified run and new analysis notebook

### Stratified run (commit `71c152a`, Tesla T4, Qwen2.5-Coder-1.5B-Instruct)
- 3 setups × 45 tasks × 3 runs = **405 episodes**, 35.5 minutes. Results: `results/tasks_strat45-Qwen2.5-Coder-1.5B-Instruct-71c152a.jsonl`
- **Data quality:** all 405 episodes, one model, commit and GPU; 1 of 540 calls hit its token limit (C's planner, task 125, seed 2, a hard task failed by every setup); code from a python block 405/405; B planned 135/135; C's planner wrote code 8/135; tests pasted into the code A 4, B 7, C 34
- The 3 `NameError`s are missing imports (`math`, `itertools`) and one undefined variable, not renamed functions

| Setup | Pass rate | 95% CI | Std over seeds | Tokens per episode | GPU s per episode |
|---|---|---|---|---|---|
| A, single agent | **56.3%** (76/135) | 43.0–68.9 | 1.3 | 251 | 2.5 |
| B, plan then code | 52.6% (71/135) | 39.3–65.2 | 2.6 | 365 (1.5× A) | 5.5 (2.2× A) |
| C, planner + coder | 52.6% (71/135) | 40.0–65.2 | 1.3 | 697 (2.8× A) | 7.4 (3.0× A) |

| Comparison | All tasks: difference (95% CI) | Sign test p | Easy | Medium | Hard |
|---|---|---|---|---|---|
| C vs. A (RQ1) | −3.7 (−13.3 to 5.9) | 0.79 | −6.7 | −8.9 | +4.4 |
| C vs. B (RQ2) | 0.0 (−5.9 to 5.2) | 1.0 | 0.0 | +6.7 | −6.7 |
| B vs. A | −3.7 (−14.1 to 6.7) | 0.63 | −6.7 | **−15.6** (−28.9 to −4.4) | +11.1 (−2.2 to 24.4) |

| Group | A | B | C |
|---|---|---|---|
| easy | **82%** | 76% | 76% |
| medium | **49%** | 33% | 40% |
| hard | 38% | **49%** | 42% |

- **RQ1:** no evidence that the team beats the single agent; the CI is narrower than in the pilot (about 19 points instead of 28) and still contains 0
- **RQ2:** C and B are identical overall (71 vs. 71 passed): splitting the roles adds nothing beyond planning
- **RQ3:** C costs 60,197 more tokens and 667 more GPU seconds than A and passes 5 fewer episodes: no gain. Cost rises with difficulty for every setup (C: 625 tokens on easy, 764 on hard)
- **By difficulty:** A is best on easy and medium tasks, B on hard tasks. The only CI that excludes 0 is B vs. A on medium tasks; with 12 comparisons, one such result can be chance. Report as a trend, not as proof
- Results agree with the pilot: no overall gain from planning or from the team, at 1.5–3× the cost
- **Case studies** (`analysis/case_studies.md`, part 2): planning helped on task 14 (the plan names the triangle's area; A forgets the "/ 2" in all 3 runs), 140 (the plan spells out loops; A uses `sum(lst, [])`, which crashes on tuples) and 401 (nested tuples). Tasks 433 and 257 fail for B and C again, as in the pilot

### Analysis notebook rewritten (`analysis/analysis.ipynb`)
- 11 sections: 1 task selection (pool, difficulty measure, groups, sample, example tasks, histogram), 2 data quality, 3 pass rate, 4 pass rate by difficulty group, 5 statistical tests overall and per group with a forest plot, 6 per-task heatmap sorted by group, 7 variance, 8 cost overall, per group and per extra solved task, 9 failure types, 10 disagreements, 11 summary generated from the tables
- Only `FILE` needs to be set. The difficulty groups are recomputed from the MBPP pool with `src.data.stratify`, so the pilot file gets groups too (it has 9 easy, 2 medium, 9 hard tasks; the earlier "8 / 3 / 9" used value cut-offs instead of the rank-based groups)
- Tested on both runs in a scratch copy; the pilot's overall numbers match the 22.11 tables

### Difficulty measure: validation and literature (notebook section 1, `difficulty_validity.csv`)
- MBPP has no difficulty labels, so easy / medium / hard is our own operational definition. Checks on the stratified run:

| Check | Tasks | Spearman ρ | p |
|---|---|---|---|
| AST nodes vs. cyclomatic complexity | pool, 252 | 0.79 | < 0.001 |
| AST nodes vs. non-blank lines | pool, 252 | 0.80 | < 0.001 |
| **AST nodes vs. pass rate** | this run, 45 | **−0.32** | **0.03** |
| cyclomatic complexity vs. pass rate | this run, 45 | −0.13 | 0.38 |
| non-blank lines vs. pass rate | this run, 45 | −0.29 | 0.05 |

- Cutting the thirds by cyclomatic complexity instead puts 62% of pool tasks in the same group (cyclomatic complexity has only 10 distinct values, so many ties)
- Pass rate by group, all setups together: easy 78%, medium 41%, hard 43%. Easy is clearly easier; medium and hard are close. For A alone the rate falls with each group (82 / 49 / 38)
- **Literature** (search 28.11):
  - Halstead (1977), *Elements of Software Science*: program size from operator and operand counts; AST node count is a size metric of this kind
  - McCabe (1976), "A Complexity Measure", IEEE TSE SE-2(4): cyclomatic complexity
  - PythonSaga (Yadav et al., 2024, arXiv 2401.03855): human annotators rated MBPP 89.6% easy, 10.4% medium, 0% hard. So our groups are relative to MBPP: "hard" = the hardest third of MBPP, not hard in absolute terms
  - Sharifloo et al. (2025), "Where Do LLMs Still Struggle? An In-Depth Analysis of Code Generation Benchmarks", arXiv 2511.04355: uses the complexity of the ground-truth solution (cyclomatic complexity, code length, via the AST) to analyse benchmark difficulty
  - MHPP (arXiv 2405.11430): MBPP covers mostly basic tasks (simple arithmetic, standard library)
  - "Rethinking Code Complexity Through the Lens of Large Language Models" (arXiv 2602.07882): cyclomatic complexity misses much of what makes code hard for LLMs; consistent with our weaker cyclomatic correlation
  - AutoCodeBench (arXiv 2508.09101): an alternative, empirical difficulty from how many model samples pass; not used here, since it would depend on the model under test
- No paper found that stratifies MBPP by reference-solution size; this is stated as our choice in the report

---

## 2026-11-28 (Sat): Task selection: stratified by difficulty

### The problem
- The 20 tasks are a fair random draw (seed 42, no hand-picking), but 20 is a small sample: chance decides how many tasks where planning might help end up in it, and the CIs are about 30 points wide
- The random 20 are also unbalanced: 9 easy, 2 medium, 9 hard (by the measure below). Planning lost mostly on easy tasks (433, 240), so whether it helps on hard tasks is open
- Picking tasks by hand was rejected: it cannot be justified, and the 20-task results would bias the choice

### The fix (D12)
- **Difficulty measure:** number of AST nodes in MBPP's reference solution. Objective and reproducible; independent of any model or result. Range in the pool: 10 to 258, median 34
- **Pool:** the 257 sanitized test tasks minus the 5 dev tasks = 252, sorted by difficulty (ties by task ID) and cut into three groups of 84: easy (10–27 nodes), medium (27–48), hard (48–258)
- **Sample:** 15 tasks at random from each group, seed 42 → 45 tasks, `data/tasks_strat45.json`. Each task carries its `difficulty` and `group`
  - easy: 14, 85, 118, 161, 255, 257, 274, 309, 405, 427, 433, 435, 454, 460, 477
  - medium: 75, 104, 109, 124, 163, 226, 248, 260, 267, 295, 307, 409, 414, 446, 472
  - hard: 20, 100, 125, 126, 130, 140, 160, 166, 235, 297, 311, 395, 401, 407, 444
  - 6 tasks overlap with the 20-task run (100, 130, 257, 274, 433, 435); the draw does not exclude them
- The measure is imperfect (task 257, "return the pair swapped", counts as medium because its reference solution uses temporary variables), but one rule for every task keeps it fair
- All 252 tasks (`data/tasks_full.json`, about 3.5 hours on a T4) remain an option if there is time

### Changed
- `src/data.py`: `--stratify K` option (`difficulty()`, `stratify()`, `select_stratified()`). The plain selection is unchanged: it still gives the same 20 tasks. The stratified file is identical on every run
- `analysis/analysis.ipynb`: a `TASKS` setting; with a stratified task file it adds pass rate and C − A, C − B, B − A differences (bootstrap CI) per difficulty group, with a plot (`by_difficulty.csv`, `by_difficulty.png`). Tested on the main run (numbers unchanged) and on fake stratified results
- `notebooks/colab_run.ipynb`: the "Larger runs" cell takes a task file (`data/tasks_strat45.json` or `data/tasks_full.json`) and a model; the results file name carries both

---

## 2026-11-22 (Sun): Phase 5, analysis of the main run

### Written
- `analysis/analysis.ipynb`: reads one results file (`FILE` in the first code cell), shows the tables and plots, and saves them to `analysis/out/<results file>/` (7 CSV, 3 PNG). Tested on `results/main-5e7c865.jsonl`; the user ran it in VS Code
- `analysis/case_studies.md`: tasks 433, 65, 240, 257, 448
- `requirements-analysis.txt`: added `ipykernel==7.4.0` (VS Code needs it to run the notebook)
- Plot colours: three categorical colours that pass the colour-blind check; every bar and point also has a text label

### Statistics: what is tested and why
- **Main test: exact sign test on tasks.** Per task, which setup passed more of its 3 runs; ties dropped. The task is the unit because the 3 runs of one task are not independent
- **Secondary: exact McNemar on episodes** (same task and seed), as reported on 15.11. Its p-values are optimistic, because it treats the 3 runs as independent
- **95% bootstrap CIs** (10,000 resamples of the 20 tasks, seed 0) for each pass rate and each difference

### Results (main run, Qwen2.5-Coder-1.5B-Instruct, commit `5e7c865`)

| Setup | Pass rate | 95% CI | Std over seeds | Tasks solved 3/3 / 0/3 | Tokens per episode | GPU s per episode |
|---|---|---|---|---|---|---|
| A, single agent | **75.0%** | 58.3–90.0 | 8.7 | 12 / 2 | 260 | 2.6 |
| B, plan then code | 66.7% | 48.3–83.3 | 7.6 | 11 / 4 | 385 (1.5× A) | 5.9 (2.2× A) |
| C, planner + coder | 68.3% | 50.0–85.0 | 5.8 | 10 / 4 | 699 (2.7× A) | 7.0 (2.7× A) |

| Comparison | Difference (points) | 95% CI | Tasks better / worse / tie | Sign test p | McNemar p |
|---|---|---|---|---|---|
| C vs. A (RQ1) | −6.7 | −21.7 to 6.7 | 4 / 5 / 11 | 1.0 | 0.42 |
| C vs. B (RQ2) | +1.7 | −8.3 to 10.0 | 4 / 2 / 14 | 0.69 | 1.0 |
| B vs. A | −8.3 | −23.3 to 5.0 | 3 / 4 / 13 | 1.0 | 0.27 |

- **RQ1:** no evidence that the team solves more tasks than the single agent. The point estimate is lower and the CI includes 0
- **RQ2:** splitting the roles adds nothing measurable beyond planning: C and B are within 2 points
- **RQ3:** C uses 26,322 more tokens and 260 more GPU seconds than A over the 60 episodes and passes 4 fewer, so the extra cost buys no extra solved task. Over B: 1 more passed episode for 18,792 tokens and 64 GPU seconds
- **Variance:** the pass rate moves 6–9 points between seeds. Each CI is about 30 points wide, so with 20 tasks only a large effect would show

### Case studies (`analysis/case_studies.md`)
- In 4 of the 5 tasks the failures start in the plan, and the coder follows the plan faithfully:
  - 433: the plan inverts the condition (all 6 B and C runs)
  - 65: C's planner drops "flatten"
  - 240: the plans rewrite the task
  - 257: the plan adds a swap step, so the code swaps twice
- 448 (Perrin numbers): the model does not know the sequence, and no setup fixes that
- The coder never ignored a correct plan. Neither role checks the plan against the tests in the prompt

---

## 2026-11-16 (Mon) to 2026-11-21: Supervisor meeting, extra-model checks

### Supervisor meeting (16.11)
- Presented Phases 1–4 and the first main-run results
- Extra models: the supervisor said we can try them (D8)
- No answer on more tasks, the report format, sampling or GPU-time reporting (plan.md §7, Q3–Q7)
- RPTU GPU access has been granted. Not needed for the current scope (the main run took 15.8 minutes on a T4); useful only for more tasks or a larger model. If used, all setups must run on that GPU so GPU times stay comparable

### Gemma 3 1B-it on Colab
- `check_env.py --model google/gemma-3-1b-it`: fp16 works on the T4 (no overflow; fluent answer), 1.93 GB peak memory, 16.5 tok/s. No code change needed
- Dev run (commit `4d13b2e`, 3 setups × 5 dev tasks × 3 runs, same frozen prompts): A, B, C each 8/15 (53%); output tokens per episode A 139, B 172, C 183; no crashes or timeouts
- The results file `dev-gemma-4d13b2e.jsonl` is still on Google Drive. Before Gemma's main run, check it: B plans, the planner writes no code, nothing hits the token limit, and why A's answers on task 237 are so long (325–337 tokens)

---

## 2026-11-15 (Sun): Dev run 3 and main run (Phase 4)

### Dev run 3 (commit `5e7c865`, prompt v3): 3 setups × 5 dev tasks × 3 runs
- Results file: `results/dev-5e7c865.jsonl`. Passed: A 8/15, B 6/15, C 7/15
- **The new line "Use the function name exactly as written in the tests" did not fix task 237:** the model still renamed `check_occurences` to `check_occurrences` in 6 of 9 episodes
- This does not affect the main run: none of the 20 experiment tasks has a misspelled function name, and the main run has no function-name `NameError`. It goes into the report as a limitation of MBPP and of small models
- Prompt v3 was kept and frozen for the main run

### Main run (commit `5e7c865`, Tesla T4, Qwen2.5-Coder-1.5B-Instruct)
- 3 setups × 20 tasks × 3 runs (seeds 0, 1, 2) = **180 episodes**, all on one commit and one GPU. Results file: `results/main-5e7c865.jsonl`
- Episode time: 15.8 minutes in total, 15.4 of them generation (model loading not counted)
- **The data are clean:** no call hit its token limit; the code was extracted from a python block in 180/180 episodes; every episode appears exactly once

| Setup | Passed | Pass rate | Passed per seed (0/1/2) | Input tokens per episode | Output tokens per episode | GPU seconds per episode |
|---|---|---|---|---|---|---|
| A, single agent | 45/60 | **75%** | 14 / 17 / 14 | 189 | 71 | 2.6 |
| B, plan then code | 40/60 | 67% | 13 / 12 / 15 | 223 | 163 | 5.9 |
| C, planner + coder | 41/60 | 68% | 15 / 13 / 13 | 505 | 194 | 7.0 |

**Failure types**
| Setup | wrong_answer | load_error | test_error | syntax_error | timeout |
|---|---|---|---|---|---|
| A | 14 | 1 | 0 | 0 | 0 |
| B | 17 | 0 | 1 | 1 | 1 |
| C | 14 | 2 | 3 | 0 | 0 |

- All 3 `load_error`s are pasted tests plus a wrong solution, so they count as wrong answers
- `test_error`: B 228 called the function with the wrong number of arguments; C 274 missed `import math`; C 65 (twice) returned a list where a number was needed

**Format checks**
- B wrote a plan in 60/60 episodes
- C's planner wrote code in 2/60; the longest plan was 168 tokens (limit 256)
- Tests pasted into the code: 20/180 (A 3, B 5, C 12)

**Solved out of 3 runs, per task**
| Task | A | B | C |
|---|---|---|---|
| 61 | 2 | 2 | 3 |
| 62 | 3 | 3 | 3 |
| 64 | 2 | 3 | 3 |
| 65 | 3 | 3 | 1 |
| 97 | 3 | 3 | 3 |
| 100 | 0 | 0 | 0 |
| 105 | 3 | 3 | 3 |
| 113 | 3 | 3 | 3 |
| 130 | 2 | 3 | 2 |
| 228 | 0 | 0 | 0 |
| 240 | 3 | 1 | 2 |
| 242 | 3 | 3 | 3 |
| 245 | 1 | 1 | 2 |
| 250 | 3 | 3 | 3 |
| 257 | 3 | 1 | 2 |
| 274 | 1 | 2 | 2 |
| 277 | 3 | 3 | 3 |
| 433 | 3 | 0 | 0 |
| 435 | 3 | 3 | 3 |
| 448 | 1 | 0 | 0 |

- 11 tasks are solved in every run by every setup; 2 tasks (100, 228) by none. Only 7 tasks separate the setups

**Paired comparison (same task and seed), exact McNemar test**
| Comparison | Only the first passed | Only the second passed | p |
|---|---|---|---|
| A vs. B | 9 | 4 | 0.27 |
| A vs. C | 9 | 5 | 0.42 |

### First reading (to be confirmed in Phase 5)
- **RQ1 (C vs. A):** the team did not solve more tasks: 68% vs. 75%, not significant
- **RQ2 (C vs. B):** splitting the roles added nothing beyond planning: 41 vs. 40
- **RQ3 (cost):** C used about 2.7× A's output tokens and GPU time, and 2.7× its input tokens. With no extra tasks solved, the cost per extra solved task is not defined
- Example of planning hurting: on task 433 ("is the number greater than all elements?") A was right 3/3; B and C inverted the logic in all 6 runs

### Next steps
- [x] Phase 5: analysis script/notebook: tables, plots (pass rate, cost, per-task heatmap), statistics (McNemar, bootstrap confidence intervals), variance across seeds (22.11)
- [x] Case studies from the tasks where the setups disagree (22.11)
- [ ] Optional: the same experiment with another model (D8)

---

## 2026-11-15 (Sun): Dev run 2 and prompt version 3

### Dev run 2 (commit `9b93adb`, Tesla T4, prompt v2): 3 setups × 5 dev tasks × 3 runs
- Results file: `results/dev-9b93adb.jsonl`

| Setup | Passed | Output tokens per episode | GPU seconds per episode |
|---|---|---|---|
| A | 7/15 | 76 | 2.7 |
| B | 7/15 | 153 | 5.6 |
| C | 7/15 | 213 | 7.4 |

| Check | Dev run 1 | Dev run 2 |
|---|---|---|
| B writes a plan | 3/5 | **15/15** |
| C's planner writes code | 2/5 | **0/15** |
| C's planner hits its 256-token limit | 3/5 | **0/15** (longest plan 147 tokens) |
| Tests pasted into the code | 4/15 | 8/45 (6 in C, 1 in A, 1 in B) |

- Prompt v2 fixed the three setup problems
- Same pass rate for all setups on the dev tasks; C used 2.8× A's output tokens. With 5 tasks this is not a finding

### Remaining failures
- **Function name changed (task 237):** MBPP spells the function `check_occurences` (one "r") in the tests and in the reference solution of the sanitized dataset. The task text does not name the function. The model "corrected" the spelling to `check_occurrences` in 6 of 9 episodes (all setups), so the tests raised `NameError`
- **`load_error` (6, all in C):** the coder pasted the test asserts into its code despite the instruction. Its solution was wrong, so the asserts failed while the code loaded. These are wrong answers; pass/fail is unaffected
- Other failures: wrong logic on 430 (unusual expected formula) and 470 (list instead of tuple), one missing `import cmath`

### Changes (prompt version 3)
- `prompts/task.txt`: added "Use the function name exactly as written in the tests." It is part of the task block, so all setups get it equally
- Pasted tests are not removed from the model's code. In the analysis, a `load_error` caused by an `AssertionError` counts as a wrong answer
- Notebook: new main-run cell (20 tasks × 3 runs × 3 setups), guarded by `RUN_MAIN = False`, so the dev run is checked first. The dev-run output now shows one line per episode (`--full` on request)

### Next steps
- [ ] Dev run 3 with prompt v3: check that the function name is kept on task 237
- [ ] If it is: set `RUN_MAIN = True`, main run (180 episodes, about 30 minutes). Code and prompts are then frozen at that commit

---

## 2026-11-15 (Sun): First Colab dev run and prompt revision

### Dev run 1 (commit `c63a411`, Tesla T4): 3 setups × 5 dev tasks × 1 run
- Dev tasks (seed 0, outside the 20 experiment tasks): 237, 252, 430, 456, 470
- Results file: `results/dev-c63a411.jsonl`
- **The pipeline works with the real model.** The code was extracted from a python block in 15/15 episodes, and all 15 verdicts were checked by hand and are correct

| Setup | Passed | Output tokens per episode | GPU seconds per episode |
|---|---|---|---|
| A | 1/5 | 93 | 3.2 |
| B | 2/5 | 216 | 7.7 |
| C | 1/5 | 377 | 13.5 |

- With 5 tasks and 1 run, these pass rates say nothing about which setup is better
- Two dev tasks can hardly be solved from their text: 430 expects an unusual formula, and 237 needs each tuple sorted, which only the tests show
- Speed: about 27 tokens/s. Estimate for the main run (180 episodes): 25–30 minutes

### Why the 11 failed episodes failed
| Task | A | B | C |
|---|---|---|---|
| 237 count tuples | `wrong_answer`: counted tuples as written | `test_error`: renamed the function to `check_occurrences` | `test_error`: same rename, copied from the planner |
| 252 polar coordinates | `test_error`: `cmath` not imported | `test_error`: `math` not imported | `test_error`: planner's code returned undefined names; the coder copied it |
| 430 parabola directrix | `wrong_answer`: wrong formula | `load_error`: wrong formula, tests pasted into the code | `wrong_answer`: wrong formula |
| 456 reverse strings | pass | pass | pass |
| 470 pairwise add | `wrong_answer`: list instead of tuple | pass | `load_error`: list instead of tuple, tests pasted into the code |

- `test_error` (5): the tests raised `NameError`: a changed function name (2), a missing import (2), undefined names copied from the planner (1)
- `load_error` (2): the model pasted the asserts into its code and its solution was wrong, so the asserts failed while the code loaded. In the analysis these count as wrong answers
- `wrong_answer` (4): wrong logic or wrong return type
- Case-study candidate: on task 237 the coder followed the planner's renamed function instead of the name in the tests, so the planner's mistake was passed on

### Problems with the setups
1. **B skipped the plan in 2 of 5 episodes** (252, 470) and wrote only code. In those episodes B does the same as A
2. **C's planner wrote code in 2 of 5** (237, 252), although the prompt said not to. The coder copied it
3. **C's planner hit its 256-token limit in 3 of 5** (252, 430, 470). The plans rambled ("test the function", "document the function") and reached the coder cut off
4. The model pasted the tests or example calls into its code in 4 episodes

### Prompt revision (version 2)
- **B:** two labelled parts. "Plan:" with at most 5 numbered steps, one sentence each, no code; then "Code:" with the solution
- **C planner:** the same plan rule, plus "Reply with the plan only."
- **A, B and C coder:** added "Do not include the tests in the code."
- B and C still share the same plan rule (D7). The token budgets are unchanged
- The dev run now uses 3 runs per task (15 episodes per setup), to see how often the model follows the format

### Next steps
- [ ] Dev run 2 with the revised prompts. Check: B writes a plan every time; the planner writes no code and stays under its limit; no tests pasted into the code
- [ ] Freeze the code and prompts; main run (Phase 4)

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
- [x] Draw the dev tasks: `python -m src.data --n 5 --seed 0 --exclude data/tasks.json --out data/dev_tasks.json`
- [x] Colab dev run: 3 setups × 5 dev tasks × 1 run; read the outputs (see the entry above)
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
