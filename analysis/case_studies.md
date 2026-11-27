# Case studies: tasks where the setups disagree

Main run: Qwen2.5-Coder-1.5B-Instruct, commit `5e7c865`, `results/main-5e7c865.jsonl`.
Read with `python scripts/show_results.py results/main-5e7c865.jsonl --full --task <id>`.

The setups disagree on only 10 of the 20 tasks (`analysis/out/main-5e7c865/disagreements.csv`). The five tasks below have the largest spread or show a clear failure cause.

## Runs passed, out of 3

| Task | What it asks | A | B | C | Main cause of the failures |
|---|---|---|---|---|---|
| 433 | Is the number greater than all elements of the array? | 3 | 0 | 0 | The plan inverts the condition; the code follows the plan |
| 65 | Flatten a nested list and sum it | 3 | 3 | 1 | C's planner drops "flatten" from the task |
| 240 | Replace the last element of list 1 with all elements of list 2 | 3 | 1 | 2 | The plans rewrite the task and invent rules |
| 257 | Return (second, first) | 3 | 1 | 2 | The plan adds a "swap" step, so the code swaps twice |
| 448 | Sum of Perrin numbers | 1 | 0 | 0 | The model does not know the sequence; planning cannot add that knowledge |

The pattern is the same throughout: **the coder follows the plan faithfully, and the plan is where the error enters.** On these tasks A writes the code straight from the task and its tests. B and C first restate the task in their own words, and the restatement is sometimes wrong. Nowhere did the coder ignore a correct plan.

---

## Task 433: the plan inverts the logic (A 3, B 0, C 0)

Tests: `check_greater([1, 2, 3, 4, 5], 4) == False`, `check_greater([2, 3, 4, 5, 6], 8) == True`.

A, all 3 runs (correct):
```python
for value in arr:
    if value > num:
        return False
return True
```

The plans in all 6 B and C runs say the opposite, for example C, seed 0:
> 3. If any element is greater than the given number, return `True`.
> 4. If none of the elements are greater than the given number, return `False`.

The code then does exactly that:
```python
for element in arr:
    if element > num:
        return True
return False
```

- Cause: **bad plan.** The task wording ("greater than the elements") is slightly ambiguous; the tests are not. The planner, who also sees the tests, resolved the wording the wrong way, and the coder never checked the plan against the tests.
- Extra bug in two B runs: `for num in arr: if num > num` overwrites the input `num`, so the comparison is always false.

## Task 65: the planner drops part of the task (A 3, B 3, C 1)

Tests: `recursive_list_sum([1, 2, [3,4],[5,6]]) == 21`.

A and B write the standard recursion in all 6 runs (`if isinstance(item, list): total += recursive_list_sum(item)`). C's planner did this once. In seeds 1 and 2 it planned a head + tail recursion instead:
> 2. If the list is empty, return 0.
> 3. Otherwise, sum the first element with the sum of the rest of the list.

The coder followed this to the letter:
```python
if not lst:
    return 0
return lst[0] + recursive_list_sum(lst[1:])
```
This fails as soon as an element is itself a list: `TypeError: can only concatenate list (not "int") to list`.

- Cause: **incomplete plan.** The plan solves "sum a list" and forgets "flatten". B, whose plan says "flatten" in step 1, kept it.

## Task 240: the plan rewrites the task (A 3, B 1, C 2)

Tests: `replace_list([1, 3, 5, 7, 9, 10], [2, 4, 6, 8]) == [1, 3, 5, 7, 9, 2, 4, 6, 8]`.

A uses the one-line slice in all 3 runs: `l1[-1:] = l2`. The failing plans change what the task asks:
- B, seed 1: "replace the last element of `list1` with the first element of `list2`", then invents rules for lists of different lengths.
- C, seed 2: "replace the last element of the first list with the first element of the second list". The code does `lst1[-1] = lst2[0]`.
- B, seed 2: a vague plan ("replace the last element with the elements of the second list"); the code does `lst1[-1] = lst2`, which puts a list inside the list.

Even the passing plans add steps nobody asked for: B seed 0 raises a `ValueError` if list 2 is longer, and C seed 1 only pops when `len(list1) > 1`. They pass because the tests do not cover those cases.

- Cause: **bad plan** (misread task) plus **over-engineering**: the plan format pushes the model to write several steps for a one-line task.

## Task 257: the plan adds a step that cancels the answer (A 3, B 1, C 2)

Tests: `swap_numbers(10, 20) == (20, 10)`.

A: `return (b, a)` in all 3 runs. B seeds 0 and 1 and C seed 1 planned two steps:
> 2. Swap the values of the two parameters.
> 3. Return a tuple containing the second parameter and the first parameter.

The code does both, so it swaps twice and returns the inputs unchanged:
```python
num1, num2 = num2, num1
return (num2, num1)
```
C seed 1 also pasted the tests into its code, so the wrong answer shows up as a `load_error` (`AssertionError`). It still counts as a wrong answer.

- Cause: **bad plan.** "Swap" in the task's name becomes its own plan step, on top of the step that already returns the swapped pair. The runs whose plan has only the return step pass.

## Task 448: missing knowledge (A 1, B 0, C 0)

Tests: `cal_sum(9) == 49`, i.e. P(0) + … + P(9) with P(0..2) = 3, 0, 2 and P(n) = P(n−2) + P(n−3).

Results on the three tests, per run (correct: 49, 66, 88):

| Run | A | B | C |
|---|---|---|---|
| seed 0 | 24, 33, 45 | 34, 46, 62 | 83, 112, 151 |
| seed 1 | **49, 66, 88** | 191, 351, 645 | 191, 351, 645 |
| seed 2 | 191, 351, 645 | 346, 640, 1181 | 63, 85, 114 |

- The errors are a wrong recurrence (sum of all three previous numbers, or Fibonacci-like `a + b`), wrong start values (B seed 0: 1, 1, 2), and off-by-one sums (A seed 0 skips P(0); C seed 0 has the right recurrence but sums the wrong terms).
- C seed 2's plan lists the updates one by one (`p0 = p1`, `p1 = p2`, `p2 = p0 + p1`), so the last line uses values that were already overwritten. The coder copied that.
- Cause: **missing domain knowledge.** The model does not reliably know the Perrin sequence, and a plan written by the same model cannot add that knowledge. A's single pass looks like luck: its other two runs are wrong in two different ways.

---

## Failure causes across the five tasks

| Cause | Where |
|---|---|
| Plan misreads or inverts the task | 433 (B, C), 240 (B, C), 257 (B, C) |
| Plan leaves out part of the task | 65 (C) |
| Model lacks the knowledge (no setup helps) | 448 |
| Coder ignores a correct plan | not seen |
| Wrong function name | not seen in the main run (seen on dev task 237) |

**Takeaway for the report.** With a 1.5B model, a plan is one more chance to misread the task. The coder treats the plan as the specification, so a wrong plan becomes wrong code. The tests in the prompt would catch most of these errors, but neither the planner nor the coder checks the plan against them. Planning helped on a few tasks (61, 64, 245: at most 1 more run passed), but those gains are smaller than these losses.
