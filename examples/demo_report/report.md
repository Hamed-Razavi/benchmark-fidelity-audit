# Benchmark Fidelity Audit (simulated data)

Made with bfaudit 0.1.0. Seed 1, 2000 bootstrap draws, 2000 permutations, variance estimate: group.

**Question.** Are items that a validator accepts closer to a reference benchmark in the behaviour they cause than items it rejects?

D is the distance (RMSD) of rejected items minus the distance of accepted items, in pp. Positive: accepted items are closer to the reference.

## Result

- **format, reference broad: equivalent within the margin.** D = +0.11 [-3.21, +3.43]; equivalent for every margin above 2.90 pp.

- **format, reference narrow: equivalent within the margin.** D = +1.43 [-1.98, +4.85]; equivalent for every margin above 4.30 pp.

- **judge, reference broad: different.** D = -11.97 [-15.42, -8.53]; equivalent for every margin above 14.86 pp. A distance is too close to zero for a reliable interval.

- **judge, reference narrow: different.** D = +10.81 [+7.66, +13.97]; equivalent for every margin above 13.46 pp.

## Read this first

- format: the comparison uses 551 of 551 accepted and 379 of 529 rejected items. Strata with one side only cannot be matched, so the result does not describe them.

- format, reference broad: more than half of a squared distance is one common shift (mean outcome minus reference: accepted -13.2, rejected -12.6). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.

- format, reference narrow: more than half of a squared distance is one common shift (mean outcome minus reference: accepted +14.2, rejected +14.7). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.

- judge, reference broad: a distance is not clearly above zero. The interval of D is unreliable there, so no equivalence is claimed.

- judge, reference broad: more than half of a squared distance is one common shift (mean outcome minus reference: accepted -18.7, rejected -7.5). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.

- judge, reference narrow: more than half of a squared distance is one common shift (mean outcome minus reference: accepted +8.7, rejected +19.8). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.

- judge: the sign of D depends on the reference (broad or narrow).

## Coverage

Accepted and rejected items are compared only inside strata (configuration × cell) that hold both. Everything else is outside the result.

| Validator | Accepted | Rejected | Acceptance | Accepted used | Rejected used | Strata usable | Only accepted | Only rejected | Cells usable |
|---|---|---|---|---|---|---|---|---|---|
| format | 551 | 529 | 51.0% | 551 | 379 | 31/36 | 0 | 5 | 9/9 |
| judge | 602 | 478 | 55.7% | 602 | 478 | 36/36 | 0 | 0 | 9/9 |

![How many accepted and rejected items the matched comparison can use.](fig_coverage.png)

*How many accepted and rejected items the matched comparison can use.*

## Difference between accepted and rejected items

| Validator | Reference | RMSD accepted | RMSD rejected | D [95%] | 90% interval | p (permutation, Holm) | p (D=0, Holm) | Conclusion |
|---|---|---|---|---|---|---|---|---|
| format | broad | 12.55 | 12.66 | +0.11 [-3.21, +3.43] | [-2.68, +2.90] | 0.950 | 0.948 | equivalent within the margin |
| format | narrow | 13.38 | 14.81 | +1.43 [-1.98, +4.85] | [-1.43, +4.30] | 0.400 | 0.410 | equivalent within the margin |
| judge | broad | 18.41 | 6.44 | -11.97 [-15.42, -8.53] | [-14.86, -9.08] | <0.001 | <0.001 | different |
| judge | narrow | 8.51 | 19.32 | +10.81 [+7.66, +13.97] | [+8.17, +13.46] | <0.001 | <0.001 | different |

Average difference from the reference (mean outcome minus reference mean). If it is close to the RMSD, the distance is mostly one common shift:

| Validator | Reference | Accepted | Rejected |
|---|---|---|---|
| format | broad | -13.2 | -12.6 |
| format | narrow | +14.2 | +14.7 |
| judge | broad | -18.7 | -7.5 |
| judge | narrow | +8.7 | +19.8 |

The two p-values test different hypotheses. The permutation test asks whether acceptance is unrelated to behaviour inside the strata; it can be small although both groups are equally far from the reference. The other test asks whether D is zero, with a normal approximation. Holm's correction runs over the validators of one reference.

![Difference between the distances of rejected and accepted items to each reference, with 95% intervals. Dashed lines: equivalence margin.](fig_difference.png)

*Difference between the distances of rejected and accepted items to each reference, with 95% intervals. Dashed lines: equivalence margin.*

## Equivalence at several margins

p-values of two one-sided tests, not corrected for the number of validators. The margin of the conclusion is 5 pp; say why it is small enough for your use, and fix it before you see results.

| Validator | Reference | ±1 pp | ±2 pp | ±3 pp | ±4 pp | ±5 pp | Smallest margin |
|---|---|---|---|---|---|---|---|
| format | broad | 0.300 | 0.132 | 0.044 | 0.011 | 0.002 | 2.90 |
| format | narrow | 0.599 | 0.373 | 0.185 | 0.071 | 0.020 | 4.30 |
| judge | broad | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 14.86 |
| judge | narrow | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 13.46 |

## Dependence on the reference

Distance between the references themselves:

| Reference 1 | Reference 2 | Cells | RMSD [95%] |
|---|---|---|---|
| broad | narrow | 9 | 27.1 [23.9, 30.3] |

| Validator | References | Sign changes | Weight on the second reference where it changes |
|---|---|---|---|
| format | broad → narrow | no | – |
| judge | broad → narrow | yes | 0.50 |

![Rejected minus accepted squared distance when the reference is a mixture of two references. A line that crosses zero changes the direction of the result.](fig_reference.png)

*Rejected minus accepted squared distance when the reference is a mixture of two references. A line that crosses zero changes the direction of the result.*

For **any** reference over the same cells and conditions, |D| cannot exceed the distance between accepted and rejected items. This bound needs no reference:

| Validator | Largest possible size of D | 95% upper bound | Equivalence holds for any reference? | Mean outcome, rejected − accepted [95%] |
|---|---|---|---|---|
| format | 0.0 | 5.7 | not guaranteed | +0.5 [-2.5, +3.6] |
| judge | 10.9 | 13.2 | not guaranteed | +11.2 [+8.6, +13.8] |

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
  "variance": "group",
  "scale": 100.0,
  "unit": "pp"
 },
 "conditions": [
  "agent1",
  "agent2",
  "agent3"
 ],
 "references": {
  "broad": 270,
  "narrow": 270
 }
}
```
