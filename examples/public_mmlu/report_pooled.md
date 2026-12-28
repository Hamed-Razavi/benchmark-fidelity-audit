# MMLU questions checked by MMLU-Redux 2.0, against MMLU-Pro (pooled variance)

Made with bfaudit 0.1.0. Seed 1, 2000 bootstrap draws, 2000 permutations, variance estimate: pooled.

**Question.** Are items that a validator accepts closer to a reference benchmark in the behaviour they cause than items it rejects?

D is the distance (RMSD) of rejected items minus the distance of accepted items, in pp. Positive: accepted items are closer to the reference.

## Result

- **redux, reference mmlu_pro_new: different.** D = -17.73 [-24.16, -11.30]; equivalent for every margin above 23.12 pp.

- **redux_key, reference mmlu_pro_new: inconclusive.** D = -7.26 [-15.32, +0.80]; equivalent for every margin above 14.02 pp.

## Read this first

- redux, reference mmlu_pro_new: more than half of a squared distance is one common shift (mean outcome minus reference: accepted +30.5, rejected +2.9). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.

- redux_key: the comparison uses 1533 of 2521 accepted and 63 of 63 rejected items. Strata with one side only cannot be matched, so the result does not describe them.

- redux_key, reference mmlu_pro_new: more than half of a squared distance is one common shift (mean outcome minus reference: accepted +28.3, rejected -10.6). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.

- Only one reference: the result may depend on this choice. Look at the reference-free bound, or add a second reference.

## Coverage

Accepted and rejected items are compared only inside strata (configuration × cell) that hold both. Everything else is outside the result.

| Validator | Accepted | Rejected | Acceptance | Accepted used | Rejected used | Strata usable | Only accepted | Only rejected | Cells usable |
|---|---|---|---|---|---|---|---|---|---|
| redux | 2463 | 121 | 95.3% | 2175 | 121 | 23/26 | 3 | 0 | 9/9 |
| redux_key | 2521 | 63 | 97.6% | 1533 | 63 | 16/26 | 10 | 0 | 8/9 |



*How many accepted and rejected items the matched comparison can use.*

## Difference between accepted and rejected items

| Validator | Reference | RMSD accepted | RMSD rejected | D [95%] | 90% interval | p (permutation, Holm) | p (D=0, Holm) | Conclusion |
|---|---|---|---|---|---|---|---|---|
| redux | mmlu_pro_new | 35.17 | 17.44 | -17.73 [-24.16, -11.30] | [-23.12, -12.33] | <0.001 | <0.001 | different |
| redux_key | mmlu_pro_new | 32.52 | 25.26 | -7.26 [-15.32, +0.80] | [-14.02, -0.50] | 0.124 | 0.077 | inconclusive |

Average difference from the reference (mean outcome minus reference mean). If it is close to the RMSD, the distance is mostly one common shift:

| Validator | Reference | Accepted | Rejected |
|---|---|---|---|
| redux | mmlu_pro_new | +30.5 | +2.9 |
| redux_key | mmlu_pro_new | +28.3 | -10.6 |

The two p-values test different hypotheses. The permutation test asks whether acceptance is unrelated to behaviour inside the strata; it can be small although both groups are equally far from the reference. The other test asks whether D is zero, with a normal approximation. Holm's correction runs over the validators of one reference.



*Difference between the distances of rejected and accepted items to each reference, with 95% intervals. Dashed lines: equivalence margin.*

## Equivalence at several margins

p-values of two one-sided tests, not corrected for the number of validators. The margin of the conclusion is 5 pp; say why it is small enough for your use, and fix it before you see results.

| Validator | Reference | ±1 pp | ±2 pp | ±3 pp | ±4 pp | ±5 pp | Smallest margin |
|---|---|---|---|---|---|---|---|
| redux | mmlu_pro_new | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 23.12 |
| redux_key | mmlu_pro_new | 0.936 | 0.900 | 0.850 | 0.786 | 0.709 | 14.02 |

## Dependence on the reference

For **any** reference over the same cells and conditions, |D| cannot exceed the distance between accepted and rejected items. This bound needs no reference:

| Validator | Largest possible size of D | 95% upper bound | Equivalence holds for any reference? | Mean outcome, rejected − accepted [95%] |
|---|---|---|---|---|
| redux | 29.5 | 36.2 | not guaranteed | -27.6 [-34.5, -20.7] |
| redux_key | 41.2 | 46.9 | not guaranteed | -38.9 [-48.2, -29.5] |

## Limits of this audit

- Fidelity is always relative to the references given. They are not the real world unless they were sampled from it.
- Acceptance is not random. The result is an association inside strata, not an effect of the validator.
- "Inconclusive" does not mean "no difference"; "equivalent" means only that differences of the margin or more are not compatible with the data.
- The audit does not check whether items are correct, realistic or useful. Closer to the reference does not mean better: items with a wrong answer key can come closer to a harder reference.
- Intervals use a normal approximation and are too narrow when distances are close to zero or strata are very small.

## Settings

```json
{
 "settings": {
  "margin": 5.0,
  "margins": [
   1,
   2,
   3,
   4,
   5
  ],
  "alpha": 0.05,
  "bootstrap": 2000,
  "permutations": 2000,
  "seed": 1,
  "variance": "pooled",
  "scale": 100.0,
  "unit": "pp"
 },
 "conditions": [
  "Llama-2-13b-hf",
  "Llama-2-70b-hf",
  "Llama-2-7b-hf",
  "Meta-Llama-3-70B",
  "Meta-Llama-3-70B-Instruct",
  "Meta-Llama-3-8B",
  "Meta-Llama-3-8B-Instruct",
  "Mistral-7B-Instruct-v0.1",
  "Mistral-7B-Instruct-v0.2",
  "Mistral-7B-v0.1",
  "Mixtral-8x7B-Instruct-v0.1",
  "Mixtral-8x7B-v0.1",
  "Phi-3-mini-4k-instruct",
  "Qwen1.5-110B",
  "Qwen1.5-14B-Chat",
  "Qwen1.5-72B-Chat",
  "Qwen1.5-7B-Chat",
  "Yi-34B",
  "Yi-6B",
  "gemma-7b"
 ],
 "references": {
  "mmlu_pro_new": 5155
 }
}
```
