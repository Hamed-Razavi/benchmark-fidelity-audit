"""Input: one table of items and one table of outcomes. Nothing here depends on a particular benchmark."""
from __future__ import annotations
import csv, json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

GENERATED = "generated"


class DataProblem(ValueError):
    """The input cannot be analysed as it is."""


def read_table(path):
    path = Path(path)
    if not path.exists():
        raise DataProblem(f"{path}: file not found")
    if path.suffix.lower() in (".jsonl", ".ndjson"):
        rows = []
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except ValueError as e:
                        raise DataProblem(f"{path}: line {n} is not valid JSON") from e
        return rows
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def _flag(value, where):
    s = str(value).strip().lower()
    if s in ("1", "1.0", "true", "yes", "accept", "accepted"):
        return 1.0
    if s in ("0", "0.0", "false", "no", "reject", "rejected"):
        return 0.0
    raise DataProblem(f"{where}: acceptance must be 0/1, true/false or accept/reject, got {value!r}")


@dataclass
class ItemSet:
    """Items of one set with the mean outcome per condition (items x conditions)."""
    ids: list
    y: np.ndarray
    cell: np.ndarray            # index into AuditData.cells
    config: np.ndarray          # matching group inside a cell (for example generator and method)
    cluster: np.ndarray         # resampling unit
    noise: np.ndarray           # items that share one sampling variance
    accept: dict = field(default_factory=dict)


@dataclass
class AuditData:
    cells: list
    conditions: list
    generated: ItemSet
    references: dict
    notes: list
    not_run: dict               # items without outcomes, per set


def load(items_path, outcomes_path, generated=GENERATED):
    """items: item_id, set, cell [, config, cluster, noise_group, accept_<validator> ...]. outcomes: item_id, condition, value (one row per episode, or a mean)."""
    items, outcomes = read_table(items_path), read_table(outcomes_path)
    for rows, need, name in ((items, ("item_id", "set", "cell"), items_path), (outcomes, ("item_id", "condition", "value"), outcomes_path)):
        if not rows:
            raise DataProblem(f"{name}: no rows")
        miss = [c for c in need if c not in rows[0]]
        if miss:
            raise DataProblem(f"{name}: missing column(s) {', '.join(miss)}")
    dup = [i for i, n in Counter(str(r["item_id"]) for r in items).items() if n > 1]
    if dup:
        raise DataProblem(f"{items_path}: {len(dup)} item_id value(s) occur more than once, for example {dup[0]!r}")
    known, total, count = {str(r["item_id"]) for r in items}, defaultdict(float), Counter()
    unknown = Counter()
    for n, r in enumerate(outcomes, 1):
        i, c = str(r["item_id"]), str(r["condition"])
        if i not in known:
            unknown[i] += 1
            continue
        try:
            v = float(r["value"])
        except (TypeError, ValueError):
            raise DataProblem(f"{outcomes_path}: row {n}: value {r['value']!r} is not a number") from None
        if not np.isfinite(v):
            raise DataProblem(f"{outcomes_path}: row {n}: value is not finite")
        total[i, c] += v
        count[i, c] += 1
    notes = []
    if unknown:
        notes.append(f"{sum(unknown.values())} outcome rows belong to {len(unknown)} items that are not in the item table and were ignored.")
    conditions = sorted({c for _, c in count})
    if not conditions:
        raise DataProblem("no outcome belongs to an item of the item table")
    lo, hi = min(count.values()), max(count.values())
    if lo != hi:
        notes.append(f"Items have between {lo} and {hi} outcome rows per condition; every item counts once whatever its number of rows.")
    has = {i for i, _ in count}
    partial = [i for i in has if any((i, c) not in count for c in conditions)]
    if partial:
        raise DataProblem(f"{len(partial)} item(s) lack outcomes for some condition, for example {partial[0]!r}. Every item needs every condition; remove the item or the condition on purpose instead of comparing different mixes.")
    validators = [c for c in items[0] if c.startswith("accept_")]
    cells = sorted({str(r["cell"]) for r in items})
    names = list(dict.fromkeys(str(r["set"]) for r in items))
    if generated not in names:
        raise DataProblem(f"no item has set = {generated!r}; sets found: {names}")
    if len(names) < 2:
        raise DataProblem("no reference set: give at least one set besides the generated items")
    if not validators:
        raise DataProblem("no accept_<validator> column in the item table")
    sets, not_run = {}, {}
    for s in names:
        rows = [r for r in items if str(r["set"]) == s]
        use = [r for r in rows if str(r["item_id"]) in has]
        if len(use) < len(rows):
            not_run[s] = len(rows) - len(use)
            notes.append(f"Set {s!r}: {len(rows) - len(use)} of {len(rows)} items have no outcomes and take no part. If rejected items were not run, the comparison is not possible for them.")
        if not use:
            raise DataProblem(f"set {s!r} has no item with outcomes")
        col = lambda name, default: np.unique([str(r.get(name) if r.get(name) not in (None, "") else default(r)) for r in use], return_inverse=True)[1]
        acc = {v[7:]: np.array([_flag(r.get(v), f"{items_path}, item {r['item_id']}, {v}") for r in use]) for v in validators} if s == generated else {}
        sets[s] = ItemSet([str(r["item_id"]) for r in use], np.array([[total[str(r["item_id"]), c] / count[str(r["item_id"]), c] for c in conditions] for r in use]),
                          np.array([cells.index(str(r["cell"])) for r in use]), col("config", lambda r: "all"), col("cluster", lambda r: r["item_id"]), col("noise_group", lambda r: "all"), acc)
    g = sets.pop(generated)
    first = {}
    for k, c in zip(g.cluster, g.cell):
        if first.setdefault(k, c) != c:
            raise DataProblem("a cluster contains items of different cells; clusters are resampled inside cells, so this is not supported")
    return AuditData(cells, conditions, g, sets, notes, not_run)
