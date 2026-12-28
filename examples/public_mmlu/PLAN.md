# Test of bfaudit on public data: plan written before any outcome was read (25 Dec 2026)
Exploratory. Not part of the registered study. No model is run: all answers were published by others.

- **Audited items:** the 5,700 MMLU questions reviewed in MMLU-Redux 2.0 (CC-BY-4.0). They are written by people, not synthetic. The tool does not need synthetic items; this limits what the test says about synthetic benchmarks.
- **Validator decisions (published labels of that project, not new annotation):**
  - `redux`: accepted if `error_type` is `ok`.
  - `redux_key`: rejected only if the answer key is at fault (`wrong_groundtruth`, `no_correct_answer`, `multiple_correct_answers`); unclear wording or options alone do not reject.
- **Reference:** MMLU-Pro test questions whose source is not MMLU (`src` does not start with `ori_mmlu`), so that no audited question is in the reference. Exact duplicates of audited questions are removed as well.
- **Cells:** MMLU-Pro categories. Each MMLU subject goes to one category (map from the MMLU-Pro paper's 14 categories, in `build.py`). Categories with fewer than 20 reference questions, and "other", are dropped.
- **Config (matching):** MMLU subject.
- **Conditions:** every model with stored answers in both the Open LLM Leaderboard (archived v1, 5-shot MMLU) and the MMLU-Pro repository (5-shot): 20 candidates. The last run with all 57 subjects is used; models without one are dropped.
- **Outcome:** correct (1) or not (0). An MMLU-Pro answer that could not be parsed counts as wrong.
- **Settings:** margin 5 pp, 2,000 bootstrap draws, 2,000 permutations, seed 1, both variance options.
- **Known problems:** MMLU has 4 options and is scored by log-likelihood; MMLU-Pro has up to 10 and is scored from generated text. Distances will be large and partly due to format. D compares accepted and rejected items under the same difference.

## Deviation, recorded 25 Dec 2026
The first build kept only 174 audited questions: the last archived run of Llama-2-7B is a trial with 10 questions per subject. Its results were seen (output discarded: D -13.5 and -18.5, both inconclusive, 12 and 8 rejected questions). "Last run with all 57 subjects" was then made precise: the last run that answered every question (135 in anatomy). Nothing else changed.
