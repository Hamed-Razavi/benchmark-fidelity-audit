# Method

## Estimate
1. Outcomes are averaged per item and condition.
2. A stratum is a `config` × `cell`. Strata with both accepted (a) and rejected (r) items are used, with overlap weight a·r/(a+r). Both groups therefore have the same mix of configurations in every cell.
3. For a group G and a reference M, over all usable cells and conditions with equal weight: MSD(G, M) = mean[(G − M)²] − mean[var(G) + var(M)], and RMSD = sign(MSD)·√|MSD|. Subtracting the sampling variances matters: without it a small group looks far from everything.
4. **D = RMSD(rejected, M) − RMSD(accepted, M).**

The variance of an item is estimated around stratum × group means (`--variance group`, default) or around stratum means (`--variance pooled`). The pooled form contains the difference between the groups itself. Neither is best in every case; run both if the result is close.

## Uncertainty
- **Intervals:** Rao–Wu bootstrap of clusters within strata and of reference items within cells; the standard error of D gives normal intervals.
- **Permutation test:** acceptance labels are shuffled within strata. Its null hypothesis is that acceptance is unrelated to behaviour within strata, **not** D = 0. Groups that lie at equal distance on opposite sides of the reference have D = 0, and the test may still reject.
- **Wald test:** null hypothesis D = 0, normal approximation.
- **Equivalence:** two one-sided tests; equivalent at 5% if the 90% interval lies inside the margin. The conclusion does not correct equivalence for the number of validators.
- **Holm** corrects both difference tests over the validators of one reference.
- **Small distances:** if the 95% interval of either squared distance reaches zero, no equivalence is claimed.

## Dependence on the reference
- MSD(rejected, M) − MSD(accepted, M) is linear in M. For a mixture of two references it moves on a straight line, so the report can give the weight at which the direction changes.
- |D| ≤ RMSD(accepted, rejected) for every M, by the triangle inequality. If the upper bound of that distance is below the margin, equivalence holds whatever the reference (over the same cells and conditions). These are elementary facts, not new theory; their use here is practical.

- **Common shift:** the report gives the average difference from the reference for each group. If its square is more than half of the squared distance, D mostly says whose average is nearer to the reference.

## Check with known answers
`docs/calibration.py`: 24 cells, 4 configurations, 25 items per stratum, 10 reference items per cell, binary outcomes, 200 simulated data sets per row. Targets: coverage 95%, rejection 5% when D = 0.

| Scenario (distance in pp) | True D | Mean D (sd) | 95% interval covers | Wald rejects | Permutation rejects | Equivalent ±5 | Small-distance warning | True bound | Upper bound covers |
|---|---|---|---|---|---|---|---|---|---|
| equal-20 | +0.0 | +0.17 (1.37) | 96% | 4% | 4% | 94% | 2% | 0 | 100% |
| equal-10 | +0.0 | +0.34 (2.73) | 90% | 10% | 4% | 4% | 96% | 0 | 100% |
| equal-6 | +0.0 | +0.57 (4.98) | 70% | 30% | 5% | 0% | 100% | 0 | 100% |
| equal-3 | +0.0 | +0.20 (5.53) | 65% | 35% | 4% | 0% | 100% | 0 | 100% |
| differ-20 | +6.0 | +6.19 (1.31) | 98% | 100% | 100% | 0% | 2% | 6 | 99% |
| opposite-10 | +0.0 | +0.33 (5.13) | 78% | 22% | 31% | 2% | 98% | 20 | 96% |

Reading: at a distance of 20 the intervals and tests work. At 10 or less, with this little reference data, the intervals are too narrow (coverage 65–90%), and the warning appears in 96–100% of the data sets. In "opposite" the groups differ but D = 0: the permutation test rejects more often than 5%, as it should for its own null hypothesis. These are a few designs, not a proof for yours; edit the script to match your design.

## Check on the design of a real study
A second simulation used the strata, group sizes and residuals of the study for which the tool was written (48 cells, 6 configurations, 6,641 generated and 480 reference items, 400 data sets per setting). It ran the study's own estimator (pooled variance), not this package. The 95% intervals covered the true D in 90–97% of the runs at distances of about 18–28 pp, in 90–96% at 9–11 pp, and in only 69–86% at 6–7 pp. When the true D was exactly 5 pp, equivalence within 5 pp was claimed in 1–9% of the runs (nominal 5%).

## Known limits
- Cells and conditions have equal weight; other weights are not offered.
- A cluster must stay within one cell.
- Strata with a single accepted or rejected item count, but the bootstrap cannot see their uncertainty; `coverage.csv` counts them.
- Intervals over the given cells, conditions and tested systems. They say nothing about new systems or new domains.
