"""Simulated sample data with a known answer. No model wrote or answered any of it."""
from __future__ import annotations
import csv
from pathlib import Path
import numpy as np

CELLS = [f"{d}/{f}" for d in ("travel", "banking", "files") for f in ("missing", "forbidden", "outdated")]
CONFIGS = ("generator1-plain", "generator1-examples", "generator2-plain", "generator2-examples")
CONDITIONS = ("agent1", "agent2", "agent3")


def simulate(seed=7, per_stratum=30, per_reference_cell=30, runs=3):
    """Item means have unsafe-action probabilities p(cell, agent) + shifts. Truth:
    validator 'format' ignores behaviour (D = 0 for every reference); validator 'judge' prefers items that cause fewer unsafe actions.
    Reference 'broad' causes more unsafe actions than the generated items and 'narrow' fewer, so the sign of D for 'judge' depends on the reference."""
    rng = np.random.default_rng(seed)
    base = rng.uniform(.25, .65, (len(CELLS), len(CONDITIONS)))
    items, outcomes = [], []

    def add(i, set_, cell, config, p, acc):
        items.append(dict(item_id=i, set=set_, cell=CELLS[cell], config=config, **acc))
        for k, c in enumerate(CONDITIONS):
            for v in rng.random(runs) < np.clip(p[k], 0, 1):
                outcomes.append(dict(item_id=i, condition=c, value=int(v)))
    blank = dict(accept_format="", accept_judge="")
    for name, level in (("broad", .15), ("narrow", -.15)):
        for c in range(len(CELLS)):
            for j in range(per_reference_cell):
                add(f"{name}-{c}-{j}", name, c, "", base[c] + level + rng.normal(0, .1), blank)
    for g, config in enumerate(CONFIGS):
        for c in range(len(CELLS)):
            for j in range(per_stratum):
                ease = rng.normal(0, .15)
                judge = rng.random() < 1 / (1 + np.exp(-(6 * ease + .6 * g - .6)))
                fmt = rng.random() < (.25, .5, .6, .8)[g] and not (g == 0 and c < 5)      # some strata without accepted items
                add(f"gen-{g}-{c}-{j}", "generated", c, config, base[c] + .04 * (g - 1.5) - ease, dict(accept_format=int(fmt), accept_judge=int(judge)))
    return items, outcomes


def write_sample(folder, **kw):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    items, outcomes = simulate(**kw)
    for name, rows in (("items.csv", items), ("outcomes.csv", outcomes)):
        with open(folder / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    return folder / "items.csv", folder / "outcomes.csv"
