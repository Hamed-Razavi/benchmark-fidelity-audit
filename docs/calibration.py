"""Check of the intervals and tests with a known truth. Usage: python docs/calibration.py <scenario> [replicates]
Cells: 24, four strata per cell, 3 conditions, 25 items per stratum, 10 reference items per cell, binary outcomes, 40% accepted."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bfaudit import AuditData, Settings, run_audit
from bfaudit.data import ItemSet
SC = {"equal-20": (.20, 0, 0), "equal-10": (.10, 0, 0), "equal-6": (.06, 0, 0), "equal-3": (.03, 0, 0), "differ-20": (.20, .06, 0), "opposite-10": (None, .20, 0)}
name, R = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 200
dist, diff, _ = SC[name]
rng = np.random.default_rng(11)
nc, k, cfg, n = 24, 3, 4, 25
base = rng.uniform(.35, .65, (nc, k))
sign = rng.choice([-1, 1], (nc, k))
if dist is None:                       # accepted 10 above and rejected 10 below the reference: different groups, D = 0
    acc, rej, ref = base + .1, base - .1, base
else:                                  # accepted at `dist`, rejected at `dist + diff`
    ref, acc, rej = base, base + sign * dist, base + sign * (dist + diff)
truth = 100 * (np.sqrt(((rej - ref) ** 2).mean()) - np.sqrt(((acc - ref) ** 2).mean()))
bound = 100 * np.sqrt(((acc - rej) ** 2).mean())
cell, conf = np.repeat(np.arange(nc), cfg * n), np.tile(np.repeat(np.arange(cfg), n), nc)
rc = np.repeat(np.arange(nc), 10)
out = []
for i in range(R):
    lab = (rng.random(len(cell)) < .4).astype(float)
    y = (rng.random((len(cell), k)) < np.where(lab[:, None] == 1, acc[cell], rej[cell])).astype(float)
    z = (rng.random((len(rc), k)) < ref[rc]).astype(float)
    mk = lambda y, c, g, a: ItemSet([str(j) for j in range(len(y))], y, c, g, np.arange(len(y)), np.zeros(len(y), int), a)
    d = AuditData([str(c) for c in range(nc)], ["a", "b", "c"], mk(y, cell, conf, {"v": lab}), {"r": mk(z, rc, np.zeros(len(rc), int), {})}, [], {})
    r = run_audit(d, Settings(bootstrap=200, permutations=100, seed=i))
    g, b = r["gaps"][0], r["bounds"][0]
    out.append((g["D"], g["lo95"] <= truth <= g["hi95"], g["p_wald"] < .05, g["p_permutation"] < .05, g["equivalent"], g["distance_near_zero"], max(0, b["upper95"]) >= bound))
o = np.array(out, float)
print(f"| {name} | {truth:+.1f} | {o[:, 0].mean():+.2f} ({o[:, 0].std():.2f}) | {o[:, 1].mean():.0%} | {o[:, 2].mean():.0%} | {o[:, 3].mean():.0%} | {o[:, 4].mean():.0%} | {o[:, 5].mean():.0%} | {bound:.0f} | {o[:, 6].mean():.0%} |")
