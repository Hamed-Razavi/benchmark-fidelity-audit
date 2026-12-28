"""Command line: bfaudit check | run | demo"""
from __future__ import annotations
import argparse, sys
from . import __version__
from .audit import Settings, run_audit
from .data import DataProblem, load


def build():
    p = argparse.ArgumentParser(prog="bfaudit", description="Compare the behaviour caused by accepted and rejected benchmark items with a reference benchmark.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    for name, text in (("check", "check the input and show the counts"), ("run", "run the audit and write the report"), ("demo", "write simulated sample data and audit it")):
        q = sub.add_parser(name, help=text)
        if name != "demo":
            q.add_argument("items", help="CSV or JSONL: item_id, set, cell, [config, cluster, noise_group], accept_<validator>")
            q.add_argument("outcomes", help="CSV or JSONL: item_id, condition, value")
            q.add_argument("--generated", default="generated", help="value of 'set' that marks the generated items")
        if name != "check":
            q.add_argument("-o", "--out", default="audit_report", help="output folder")
            q.add_argument("--title", default="Benchmark Fidelity Audit")
            q.add_argument("--margin", type=float, default=5.0, help="equivalence margin of the conclusion")
            q.add_argument("--margins", type=float, nargs="+", default=[1, 2, 3, 4, 5], help="margins of the margin table")
            q.add_argument("--bootstrap", type=int, default=2000)
            q.add_argument("--permutations", type=int, default=2000)
            q.add_argument("--seed", type=int, default=1)
            q.add_argument("--variance", choices=("group", "pooled"), default="group")
            q.add_argument("--scale", type=float, default=100.0, help="multiplies outcomes; 100 turns shares into percentage points")
            q.add_argument("--unit", default="pp")
            q.add_argument("--no-figures", action="store_true")
    return p


def main(argv=None):
    a = build().parse_args(argv)
    try:
        if a.command == "demo":
            from .simulate import write_sample
            a.items, a.outcomes = write_sample(a.out + "/sample_data")
            a.generated = "generated"
            a.title += " (simulated data)"
        data = load(a.items, a.outcomes, a.generated)
        if a.command == "check":
            g = data.generated
            print(f"{len(g.ids)} generated items, {len(data.cells)} cells, {len(data.conditions)} conditions; references: " + ", ".join(f"{k} ({len(v.ids)})" for k, v in data.references.items()))
            for v, l in g.accept.items():
                print(f"  {v}: {int(l.sum())} accepted, {int((1 - l).sum())} rejected")
            for n in data.notes:
                print("note:", n)
            return 0
        from .report import write
        s = Settings(margin=a.margin, margins=tuple(a.margins), bootstrap=a.bootstrap, permutations=a.permutations, seed=a.seed, variance=a.variance, scale=a.scale, unit=a.unit)
        r = run_audit(data, s, lambda m: print(m, file=sys.stderr))
        path = write(r, a.out, a.title, not a.no_figures)
        for x in r["gaps"]:
            print(f"{x['validator']:>12}  reference {x['reference']}: D = {x['D']:+.2f} [{x['lo95']:+.2f}, {x['hi95']:+.2f}]  {x['conclusion']}")
        print(f"{len(r['warnings'])} warning(s). Report: {path}")
        return 0
    except (DataProblem, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
