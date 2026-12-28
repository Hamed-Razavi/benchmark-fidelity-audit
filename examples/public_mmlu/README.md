# Example on public data: MMLU

An exploratory test of the tool, not a finding about synthetic benchmarks: MMLU questions are written by people.

- Items: 2,584 MMLU questions reviewed by MMLU-Redux 2.0; its published error labels act as the validator.
- Outcomes: stored answers of 20 models (Open LLM Leaderboard; MMLU-Pro repository). No model was run.
- Reference: 5,155 MMLU-Pro questions that do not come from MMLU.

| "Validator" | Variance | D [95% CI], pp | Result |
|---|---|---|---|
| `redux`: any annotated error rejects | group | -17.64 [-24.01, -11.26] | different |
| `redux` | pooled | -17.73 [-24.16, -11.30] | different |
| `redux_key`: only a faulty answer key rejects (63 questions) | group | -5.63 [-13.05, 1.79] | inconclusive |
| `redux_key` | pooled | -7.26 [-15.32, 0.80] | inconclusive |

Questions with errors look **closer** to the reference. They are not better: errors lower accuracy, and the reference is harder and has more answer options. The report warns that most of the distance is one common shift. Closeness to a reference is not quality.

`PLAN.md` was written before outcomes were read and records one deviation. `download.py` and `build.py` fetch the sources and build the two input tables; the source data are not copied here because each has its own licence.
