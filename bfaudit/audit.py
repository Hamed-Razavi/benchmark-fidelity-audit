"""Runs the whole audit and returns plain dictionaries (easy to write as CSV or JSON)."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import numpy as np
from .stats import (Comparison, Reference, Z90, Z95, between, bootstrap_weights, holm, mean_ok, msd, phi, root, tost)


@dataclass
class Settings:
    margin: float = 5.0          # equivalence margin, in units of `scale`
    margins: tuple = (1.0, 2.0, 3.0, 4.0, 5.0)
    alpha: float = 0.05
    bootstrap: int = 2000
    permutations: int = 2000
    seed: int = 1
    variance: str = "group"      # noise variance estimated within accepted / rejected ("group") or pooled over both ("pooled")
    scale: float = 100.0         # 100: outcomes are shares, results in percentage points
    unit: str = "pp"


def conclusion(holm_p, equivalent, alpha):
    if holm_p <= alpha:
        return "different, but within the margin" if equivalent else "different"
    return "equivalent within the margin" if equivalent else "inconclusive"


def run_audit(data, settings=None, progress=lambda *_: None):
    s = settings or Settings()
    if s.bootstrap < 100 or s.permutations < 100:
        raise ValueError("use at least 100 bootstrap draws and 100 permutations")
    if s.margin <= 0 or min(s.margins) <= 0:
        raise ValueError("margins must be positive")
    g, nc, rng = data.generated, len(data.cells), np.random.default_rng(s.seed)
    refs = {k: Reference(v, nc) for k, v in data.references.items()}
    cl, first = np.unique(g.cluster, return_index=True)
    whole = all(len(set(g.config[g.cluster == k])) == 1 for k in cl) if len(cl) < len(g.y) else True
    unit_stratum = g.config[first] * nc + g.cell[first] if whole else g.cell[first]      # a cluster that spans configurations is drawn inside its cell
    WG = bootstrap_weights(unit_stratum, s.bootstrap, rng)[:, np.searchsorted(cl, g.cluster)]
    WR = {k: bootstrap_weights(v.cell, s.bootstrap, rng) for k, v in data.references.items()}
    RM = {k: [refs[k].means(w) for w in WR[k]] for k in refs}
    one, sc = np.ones(len(g.y)), s.scale
    gaps, bounds, coverage, warnings, tilt, cellrows = [], [], [], [], [], []
    for v, lab in g.accept.items():
        progress(f"validator {v}")
        c = Comparison(g, lab, nc, s.variance)
        used = c.usable[c.s]
        cov = dict(validator=v, items=len(lab), accepted=int(lab.sum()), rejected=int((1 - lab).sum()), acceptance_pct=100 * lab.mean(),
                   accepted_used=int(lab[used].sum()), rejected_used=int((1 - lab)[used].sum()), strata=c.ns, strata_usable=int(c.usable.sum()),
                   strata_only_accepted=int(((c.accepted > 0) & (c.rejected == 0)).sum()), strata_only_rejected=int(((c.accepted == 0) & (c.rejected > 0)).sum()),
                   strata_single=int((c.usable & (np.minimum(c.accepted, c.rejected) == 1)).sum()), cells=nc, cells_usable=int(c.support.sum()))
        coverage.append(cov)
        if not c.usable.any():
            warnings.append(f"{v}: no stratum holds both accepted and rejected items; nothing can be compared.")
            continue
        if cov["accepted_used"] < 0.8 * cov["accepted"] or cov["rejected_used"] < 0.8 * cov["rejected"]:
            warnings.append(f"{v}: the comparison uses {cov['accepted_used']} of {cov['accepted']} accepted and {cov['rejected_used']} of {cov['rejected']} rejected items. Strata with one side only cannot be matched, so the result does not describe them.")
        a, r = c.sides(one)
        boots = [c.sides(w) for w in WG]
        # reference-free part
        b0 = root(between(a, r, c.support)) * sc
        bb = np.array([root(between(x, y, c.support)) for x, y in boots]) * sc
        shift = (r[0] - a[0])[c.support].mean() * sc
        sb = np.nanstd([mean_ok((y[0] - x[0])[c.support]) for x, y in boots]) * sc
        bounds.append(dict(validator=v, cells=int(c.support.sum()), rmsd_accepted_rejected=b0, upper95=float(np.nanquantile(bb, .95)), mean_rejected_minus_accepted=shift, lo95=shift - Z95 * sb, hi95=shift + Z95 * sb))
        rows, line = [], {}
        for k, ref in refs.items():
            cells = c.support & ref.have
            if not cells.any():
                warnings.append(f"{v}, reference {k}: no common cell.")
                continue
            ma, mr = msd(a, ref.mean, ref.var, cells), msd(r, ref.mean, ref.var, cells)
            ba = np.array([msd(x, m, ref.var, cells) for (x, _), m in zip(boots, RM[k])])
            br = np.array([msd(y, m, ref.var, cells) for (_, y), m in zip(boots, RM[k])])
            d, se = (root(mr) - root(ma)) * sc, float(np.nanstd(root(br) - root(ba)) * sc)
            if np.isnan(ba + br).mean() > .01:
                warnings.append(f"{v}, reference {k}: {np.isnan(ba + br).mean():.0%} of the bootstrap draws had no usable stratum; the data are too small for a reliable interval.")
            stat, hit = abs(mr - ma), 0
            order = np.argsort(c.s, kind="stable")
            for _ in range(s.permutations):
                p = np.empty_like(lab)
                p[order] = lab[np.lexsort((rng.random(len(lab)), c.s))]
                x, y = c.sides(one, p)
                hit += abs(msd(y, ref.mean, ref.var, cells) - msd(x, ref.mean, ref.var, cells)) >= stat - 1e-12
            weak = bool(min(ma - Z95 * np.nanstd(ba), mr - Z95 * np.nanstd(br)) <= 0)
            row = dict(validator=v, reference=k, cells=int(cells.sum()), rmsd_accepted=root(ma) * sc, rmsd_rejected=root(mr) * sc, D=d, se=se, lo95=d - Z95 * se, hi95=d + Z95 * se, lo90=d - Z90 * se, hi90=d + Z90 * se,
                       p_permutation=(1 + hit) / (1 + s.permutations), p_wald=2 * phi(-abs(d) / se) if se > 0 else 1.0, smallest_margin=abs(d) + Z90 * se, distance_near_zero=weak, mostly_level=False,
                       level_accepted=float((a[0] - ref.mean)[cells].mean() * sc), level_rejected=float((r[0] - ref.mean)[cells].mean() * sc))
            row.update({f"p_equivalence_{m:g}": tost(d, se, m) for m in dict.fromkeys((*s.margins, s.margin))})
            rows.append(row)
            line[k] = (mr - ma, cells)
            for j in np.flatnonzero(cells):
                cellrows.append(dict(validator=v, reference=k, cell=data.cells[j], accepted=a[0][j].mean() * sc, rejected=r[0][j].mean() * sc, reference_mean=ref.mean[j].mean() * sc))
            if weak:
                warnings.append(f"{v}, reference {k}: a distance is not clearly above zero. The interval of D is unreliable there, so no equivalence is claimed.")
            share = [row["level_" + z] ** 2 / row["rmsd_" + z] ** 2 if row["rmsd_" + z] > 0 else 0 for z in ("accepted", "rejected")]
            if max(share) > .5:
                row["mostly_level"] = True
                warnings.append(f"{v}, reference {k}: more than half of a squared distance is one common shift (mean outcome minus reference: accepted {row['level_accepted']:+.1f}, rejected {row['level_rejected']:+.1f}). D then mostly says whose average is nearer to the reference. Faulty items can come nearer to a harder reference; this is not better quality.")
            if ref.count[cells].min() < 2:
                warnings.append(f"Reference {k}: some cells hold one item; their noise is borrowed from other cells.")
        gaps += rows
        ks = list(line)
        for i, p in enumerate(ks):                            # linearity: where along the mixture of two references does the sign change?
            for q in ks[i + 1:]:
                both = line[p][1] & line[q][1]
                if both.any():
                    x, y = (msd(r, refs[z].mean, refs[z].var, both) - msd(a, refs[z].mean, refs[z].var, both) for z in (p, q))
                    tilt.append(dict(validator=v, reference_1=p, reference_2=q, cells=int(both.sum()), msd_gap_1=x * sc ** 2, msd_gap_2=y * sc ** 2, sign_changes=bool(x * y < 0), weight_on_reference_2_at_zero=float(-x / (y - x)) if x * y < 0 else None))
                    if x * y < 0:
                        warnings.append(f"{v}: the sign of D depends on the reference ({p} or {q}).")
    for k in refs:                                            # Holm over the validators, separately for every reference
        z = [x for x in gaps if x["reference"] == k]
        for name in ("p_permutation", "p_wald"):
            for x, h in zip(z, holm([x[name] for x in z])):
                x[name + "_holm"] = float(h)
        for x in z:
            x["equivalent"] = bool(x["lo90"] > -s.margin and x["hi90"] < s.margin and not x["distance_near_zero"])
            x["conclusion"] = conclusion(x["p_permutation_holm"], x["equivalent"], s.alpha)
    distances, names = [], list(refs)
    for i, p in enumerate(names):
        for q in names[i + 1:]:
            both = refs[p].have & refs[q].have
            if both.any():
                f = lambda x, y: np.nanmean(((x - y) ** 2 - refs[p].var - refs[q].var)[both])
                e, b = root(f(refs[p].mean, refs[q].mean)) * sc, np.array([root(f(x, y)) for x, y in zip(RM[p], RM[q])]) * sc
                # a bootstrap draw carries the sampling noise twice
                extra = np.nanmean((refs[p].var + refs[q].var)[both])
                b = root((np.sign(b) * (b / sc) ** 2) - extra) * sc
                distances.append(dict(reference_1=p, reference_2=q, cells=int(both.sum()), rmsd=e, lo95=e - Z95 * np.nanstd(b), hi95=e + Z95 * np.nanstd(b)))
    if len(refs) == 1:
        warnings.append("Only one reference: the result may depend on this choice. Look at the reference-free bound, or add a second reference.")
    return dict(settings=asdict(s), conditions=data.conditions, references={k: len(v.ids) for k, v in data.references.items()}, notes=data.notes, coverage=coverage, gaps=gaps, bounds=bounds,
                reference_distances=distances, reference_dependence=tilt, cells=cellrows, warnings=list(dict.fromkeys(warnings)))
