"""Estimators. Notation: a, r = weighted cell means of accepted and rejected items, m = cell means of a reference, all over the same cells x conditions.

RMSD(a, m)^2 = mean[(a - m)^2] minus the sampling variance of a and of m (so pure noise gives about 0, and a negative value is possible).
D = RMSD(r, m) - RMSD(a, m); positive: accepted items are closer to the reference.

Two facts used for the choice of the reference:
  linearity: MSD(r, m) - MSD(a, m) is linear in m, so along a mixture of two references it moves on a straight line;
  bound:     |D| <= RMSD(a, r) for every m (triangle inequality), a statement that needs no reference at all."""
from __future__ import annotations
import math
import warnings
import numpy as np

root = lambda x: np.sign(x) * np.sqrt(np.abs(x))
phi = lambda z: 0.5 * math.erfc(-z / math.sqrt(2))
def mean_ok(x):
    """Mean without NaN; NaN if nothing is left (possible in a bootstrap draw of very small data)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(x)


Z95, Z90 = 1.959964, 1.644854


def holm(p):
    p = np.asarray(p, float)
    order, out, top = np.argsort(p, kind="stable"), np.empty(len(p)), 0.0
    for i, k in enumerate(order):
        top = max(top, (len(p) - i) * p[k])
        out[k] = min(1.0, top)
    return out


def bootstrap_weights(stratum, draws, rng):
    """Rao-Wu: n-1 units drawn with replacement in every stratum, rescaled by n/(n-1). A stratum with one unit keeps weight 1."""
    w = np.ones((draws, len(stratum)))
    for s in np.unique(stratum):
        i = np.flatnonzero(stratum == s)
        if len(i) > 1:
            w[:, i] = rng.multinomial(len(i) - 1, np.full(len(i), 1 / len(i)), draws) * len(i) / (len(i) - 1)
    return w


def group_sums(index, values, n):
    return np.stack([np.bincount(index, values[:, k], n) for k in range(values.shape[1])], 1)


def residual_variance(y, groups, noise):
    """Per noise group and condition: variance around the group means, with n - (number of groups) degrees of freedom."""
    u, g = np.unique(groups, return_inverse=True)
    n = np.bincount(g)
    r2 = (y - (group_sums(g, y, len(u)) / n[:, None])[g]) ** 2
    owner = np.zeros(len(u), int)
    owner[g] = noise
    out = np.full((noise.max() + 1, y.shape[1]), np.nan)
    for k in range(noise.max() + 1):
        df = (noise == k).sum() - (owner == k).sum()
        if df > 0:
            out[k] = r2[noise == k].sum(0) / df
    if np.isnan(out).any():                                   # a noise group without replication borrows the overall variance
        df = len(y) - len(u)
        out[np.isnan(out[:, 0])] = r2.sum(0) / df if df > 0 else 0.0
    return out


class Reference:
    def __init__(self, items, ncell):
        self.y, self.cell, self.n = items.y, items.cell, ncell
        count = np.bincount(items.cell, minlength=ncell)
        self.count, self.have = count, count > 0
        s2 = residual_variance(items.y, items.cell, items.noise)[items.noise]
        with np.errstate(all="ignore"):
            self.mean = self.means(np.ones(len(items.y)))
            self.var = group_sums(items.cell, s2, ncell) / count[:, None] ** 2

    def means(self, w):
        with np.errstate(all="ignore"):
            return group_sums(self.cell, w[:, None] * self.y, self.n) / np.bincount(self.cell, w, self.n)[:, None]


class Comparison:
    """Accepted against rejected items, matched inside strata = config x cell with overlap weights a*r/(a+r)."""

    def __init__(self, items, accept, ncell, variance="group"):
        self.y, self.cell, self.lab, self.n = items.y, items.cell, accept, ncell
        self.strata, self.s = np.unique(items.config * ncell + items.cell, return_inverse=True)
        self.scell, self.ns = self.strata % ncell, len(self.strata)
        a, r = np.bincount(self.s, accept, self.ns), np.bincount(self.s, 1 - accept, self.ns)
        self.accepted, self.rejected, self.usable = a, r, (a > 0) & (r > 0)
        if variance == "group":
            g, k = self.s * 2 + accept.astype(int), items.noise * 2 + accept.astype(int)
            self.item_var = residual_variance(items.y, g, np.unique(k, return_inverse=True)[1])[np.unique(k, return_inverse=True)[1]]
        elif variance == "pooled":
            self.item_var = residual_variance(items.y, self.s, items.noise)[items.noise]
        else:
            raise ValueError("variance must be 'group' or 'pooled'")
        self.support = np.bincount(self.scell, self.usable, ncell) > 0

    def sides(self, w, lab=None):
        """(cell means, variance of the cell means) of accepted, then of rejected items"""
        lab = self.lab if lab is None else lab
        A, R = np.bincount(self.s, w * lab, self.ns), np.bincount(self.s, w * (1 - lab), self.ns)
        ok = (A > 1e-9) & (R > 1e-9)
        with np.errstate(all="ignore"):
            over = np.where(ok, A * R / (A + R), 0.0)
            out = []
            for l, t in ((lab, A), (1 - lab, R)):
                u = w * l * np.where(ok, over / t, 0.0)[self.s]
                d = np.bincount(self.cell, u, self.n)[:, None]
                out.append((group_sums(self.cell, u[:, None] * self.y, self.n) / d, group_sums(self.cell, (u * u)[:, None] * self.item_var, self.n) / d ** 2))
        return out


def msd(side, mean, var, cells):
    m, v = side
    q = ((m - mean) ** 2 - v - var)[cells]
    return mean_ok(q)                               # a bootstrap draw can empty a cell; it is then left out of that draw


def between(a, r, cells):
    return mean_ok(((a[0] - r[0]) ** 2 - a[1] - r[1])[cells])


def tost(d, se, margin):
    return max(phi(-(d + margin) / se), phi((d - margin) / se)) if se > 0 else float(abs(d) >= margin)
