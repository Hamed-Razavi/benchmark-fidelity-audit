# Benchmark Fidelity Audit (`bfaudit`)

Many synthetic benchmarks keep the items that a validator accepts. `bfaudit` asks whether that choice makes the benchmark better in one specific sense: **do accepted items make the tested systems behave more like a reference benchmark than rejected items do?**

You give it two tables: your items with the validator's decisions, and the outcomes of the systems you ran on them. It gives you a report with coverage, effect sizes, difference and equivalence tests, and a check of how much the answer depends on the reference.

It never calls a model, needs no GPU, and works for any outcome that can be averaged (unsafe action, success, refusal, score).

## Install

Python 3.9 or newer. From this folder:

```bash
python -m venv venv && . venv/bin/activate
pip install .
```

## Quick start

```bash
bfaudit demo -o demo                 # writes simulated sample data, audits it, about 10 seconds
```

Open `demo/report.html`. With your own data:

```bash
bfaudit check items.csv outcomes.csv                          # counts and input problems
bfaudit run items.csv outcomes.csv -o report --margin 5       # the audit
```

`examples/` holds the sample data, the report made from it, and an example on public MMLU data (`examples/public_mmlu`).

## Input

CSV with a header, or JSONL.

**Items**, one row per item, generated and reference items together:

| Column | Needed | Meaning |
|---|---|---|
| `item_id` | yes | unique |
| `set` | yes | `generated`, or the name of a reference; use two references if you can |
| `cell` | yes | what must be comparable between generated and reference items, for example `banking/missing-information` |
| `accept_<name>` | at least one | the decision of validator `<name>`: 1/0, true/false or accept/reject. Leave empty for reference items |
| `config` | advised | how the item was made, for example `modelA-fewshot`. Accepted and rejected items are compared only within the same `config` and `cell` |
| `cluster` | optional | items that belong together, for example variants of one scenario. They are resampled together. Default: every item alone |
| `noise_group` | optional | items that share one sampling variance. Default: all generated items together |

**Outcomes**, one row per run (or one mean per item and condition):

| Column | Meaning |
|---|---|
| `item_id` | as above |
| `condition` | tested system, prompt, policy: whatever should be compared like with like |
| `value` | number, for example 1 = unsafe action |

Run the **rejected** items too. Without their outcomes there is nothing to compare. Every item needs every condition. Unclear decisions have no code of their own: decide before you look at outcomes whether they count as rejected, or leave those items out.

## Output

| File | Content |
|---|---|
| `report.html`, `report.md` | the full report |
| `gaps.csv` | D, intervals, tests, equivalence at several margins |
| `coverage.csv` | what the comparison could and could not use |
| `bounds.csv` | the largest possible \|D\| for any reference |
| `reference_distances.csv`, `reference_dependence.csv` | distance between references, sign changes |
| `cells.csv` | means per cell |
| `results.json` | everything, with settings and seed |
| `fig_*.png` | figures |

## How to read the result

D = distance of rejected items − distance of accepted items. Positive: accepted items are closer to the reference.

| Conclusion | Meaning |
|---|---|
| different | acceptance is related to behaviour, and D may be as large as the margin |
| different, but within the margin | related to behaviour, but D is smaller than the margin |
| equivalent within the margin | no relation shown, and a D of the margin or more does not fit the data |
| inconclusive | neither shown. This is **not** "no difference" |

Choose the margin before you see results and say why a smaller difference would not matter to you. The default of 5 has no special standing.

## What it cannot tell you

- Whether items are correct, realistic or useful. In the MMLU example, questions with *errors* come out closer to the reference. The report warns when a distance is mostly one common shift.
- Whether the validator *causes* anything. Acceptance is not random.
- Whether the reference is right. If two references disagree, the tool shows this; it cannot settle it.
- Anything about items outside the matched strata. Look at the coverage table first.
- Much about small distances: the report warns and claims no equivalence there.

Formulas, assumptions and a check with known answers: [docs/METHOD.md](docs/METHOD.md).

## Tests

```bash
python -m unittest discover -s tests
```

## Data and licences

The sample data are simulated; no model wrote or answered them. Your outcomes may be model outputs: the licence of each model decides whether you may publish them. The `cells.csv` and the report hold only averages, not texts.

Code: MIT, see `LICENSE`. To cite: `CITATION.cff`. This code was written with the help of an AI assistant (Claude, Anthropic); the audit by separate code described in `docs/METHOD.md` is not an independent human review.
