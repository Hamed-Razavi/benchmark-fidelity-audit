"""Tables (CSV), results.json, figures (PNG) and a report in Markdown and HTML."""
from __future__ import annotations
import csv, html, json, re
from pathlib import Path
import numpy as np
from . import __version__

INK, SOFT, GRID, COLORS = "#191919", "#666666", "#e3e3e3", ("#257de0", "#f47230", "#00b894")


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else None
    return int(x) if isinstance(x, np.integer) else x


def write_csv(path, rows):
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def _axes(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=SOFT, length=0)
    ax.grid(axis="x", color=GRID, lw=.8)
    ax.set_axisbelow(True)


def figures(r, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "font.family": "sans-serif"})
    s, u, made = r["settings"], r["settings"]["unit"], []
    refs = list(r["references"])
    color = {k: COLORS[i] if len(refs) <= 3 else COLORS[0] for i, k in enumerate(refs)}
    g = r["gaps"]
    if g:
        fig, ax = plt.subplots(figsize=(8, 1.5 + .42 * len(g)))
        for i, x in enumerate(g):
            y = len(g) - 1 - i
            ax.plot([x["lo95"], x["hi95"]], [y, y], color=color[x["reference"]], lw=2, solid_capstyle="round", zorder=3)
            ax.plot(x["D"], y, "o", ms=9, mfc=color[x["reference"]], mec="white", mew=2, zorder=4)
        ax.axvline(0, color=SOFT, lw=1)
        for m in (-s["margin"], s["margin"]):
            ax.axvline(m, color=SOFT, lw=1.5, ls=(0, (4, 2.7)))
        ax.annotate(f"margin ±{s['margin']:g} {u}", (s["margin"], 1), xycoords=("data", "axes fraction"), xytext=(0, 4), textcoords="offset points", ha="center", color=SOFT, fontsize=9)
        ax.set_yticks(range(len(g)), [f"{x['validator']}, reference {x['reference']}" for x in g][::-1], color=INK)
        ax.set_ylim(-.6, len(g) - .4)
        big = 1.1 * max(s["margin"], *(max(abs(x["lo95"]), abs(x["hi95"])) for x in g))
        ax.set_xlim(-big, big)
        ax.set_xlabel(f"D with 95% interval ({u})\n← rejected items closer to the reference      accepted items closer →")
        _axes(ax)
        fig.savefig(out / "fig_difference.png", dpi=200, bbox_inches="tight")
        plt.close(fig)
        made.append(("fig_difference.png", "Difference between the distances of rejected and accepted items to each reference, with 95% intervals. Dashed lines: equivalence margin."))
    c = r["coverage"]
    if c:
        fig, ax = plt.subplots(figsize=(8, 1.4 + .75 * len(c)))
        ticks, names = [], []
        for i, x in enumerate(c):
            for j, side in enumerate(("accepted", "rejected")):
                y = -(i * 2.5 + j)
                a, n = x[side + "_used"], x[side]
                ax.barh(y, a, .62, color=COLORS[0], label="in the matched comparison" if not ticks else None)
                ax.barh(y, n - a, .62, left=a, color="#d5d5d5", edgecolor="white", lw=1.5, label="not comparable" if not ticks else None)
                ax.annotate(f"{100 * a / n:.0f}% used" if n else "none", (n, y), xytext=(5, 0), textcoords="offset points", va="center", color=INK, fontsize=9)
                ticks.append(y)
                names.append(f"{x['validator']}: {side}")
        ax.set_yticks(ticks, names, color=INK)
        ax.set_xlim(0, 1.15 * max(max(x["accepted"], x["rejected"]) for x in c))
        ax.set_xlabel("items")
        ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1), ncol=2, fontsize=9)
        _axes(ax)
        fig.savefig(out / "fig_coverage.png", dpi=200, bbox_inches="tight")
        plt.close(fig)
        made.append(("fig_coverage.png", "How many accepted and rejected items the matched comparison can use."))
    t = r["reference_dependence"]
    if t:
        pairs = list(dict.fromkeys((x["reference_1"], x["reference_2"]) for x in t))[:3]
        fig, axs = plt.subplots(1, len(pairs), figsize=(max(5.5, 4.2 * len(pairs)), 3.4), squeeze=False)
        for ax, (p, q) in zip(axs[0], pairs):
            rows = [x for x in t if (x["reference_1"], x["reference_2"]) == (p, q)]
            for i, x in enumerate(rows):
                ax.plot([0, 1], [x["msd_gap_1"], x["msd_gap_2"]], color=COLORS[i % 3] if len(rows) <= 3 else COLORS[0], lw=2, label=x["validator"])
            ax.axhline(0, color=SOFT, lw=1)
            ax.set_xticks([0, .5, 1], [f"all {p}", "half", f"all {q}"], color=INK)
            _axes(ax)
            ax.grid(axis="y", color=GRID, lw=.8)
            ax.set_ylabel(f"difference of squared distances ({u}²)")
            if len(rows) > 1:
                ax.legend(frameon=False, fontsize=9)
        fig.tight_layout()
        fig.savefig(out / "fig_reference.png", dpi=200, bbox_inches="tight")
        plt.close(fig)
        made.append(("fig_reference.png", "Rejected minus accepted squared distance when the reference is a mixture of two references. A line that crosses zero changes the direction of the result."))
    return made


def md_table(head, rows):
    return "\n".join(["| " + " | ".join(str(x).replace("|", "/") for x in head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in rows])


def markdown(r, made, title):
    s, u = r["settings"], r["settings"]["unit"]
    iv = lambda x: f"{x['D']:+.2f} [{x['lo95']:+.2f}, {x['hi95']:+.2f}]"
    pv = lambda p: "<0.001" if p < .001 else f"{p:.3f}"
    L = [f"# {title}", f"Made with bfaudit {__version__}. Seed {s['seed']}, {s['bootstrap']} bootstrap draws, {s['permutations']} permutations, variance estimate: {s['variance']}.",
         "**Question.** Are items that a validator accepts closer to a reference benchmark in the behaviour they cause than items it rejects?",
         f"D is the distance (RMSD) of rejected items minus the distance of accepted items, in {u}. Positive: accepted items are closer to the reference.", "## Result"]
    for x in r["gaps"]:
        L.append(f"- **{x['validator']}, reference {x['reference']}: {x['conclusion']}.** D = {iv(x)}; equivalent for every margin above {x['smallest_margin']:.2f} {u}." + (" A distance is too close to zero for a reliable interval." if x["distance_near_zero"] else ""))
    if not r["gaps"]:
        L.append("No comparison was possible.")
    if r["warnings"] or r["notes"]:
        L += ["## Read this first"] + [f"- {w}" for w in r["warnings"] + r["notes"]]
    pic = {f: f"![{c}]({f})\n\n*{c}*" for f, c in made}
    L += ["## Coverage", "Accepted and rejected items are compared only inside strata (configuration × cell) that hold both. Everything else is outside the result.",
          md_table(["Validator", "Accepted", "Rejected", "Acceptance", "Accepted used", "Rejected used", "Strata usable", "Only accepted", "Only rejected", "Cells usable"],
                   [[c["validator"], c["accepted"], c["rejected"], f"{c['acceptance_pct']:.1f}%", c["accepted_used"], c["rejected_used"], f"{c['strata_usable']}/{c['strata']}", c["strata_only_accepted"], c["strata_only_rejected"], f"{c['cells_usable']}/{c['cells']}"] for c in r["coverage"]]),
          pic.get("fig_coverage.png", ""), "## Difference between accepted and rejected items",
          md_table(["Validator", "Reference", "RMSD accepted", "RMSD rejected", "D [95%]", "90% interval", "p (permutation, Holm)", "p (D=0, Holm)", "Conclusion"],
                   [[x["validator"], x["reference"], f"{x['rmsd_accepted']:.2f}", f"{x['rmsd_rejected']:.2f}", iv(x), f"[{x['lo90']:+.2f}, {x['hi90']:+.2f}]", pv(x["p_permutation_holm"]), pv(x["p_wald_holm"]), x["conclusion"]] for x in r["gaps"]]),
          "Average difference from the reference (mean outcome minus reference mean). If it is close to the RMSD, the distance is mostly one common shift:",
          md_table(["Validator", "Reference", "Accepted", "Rejected"], [[x["validator"], x["reference"], f"{x['level_accepted']:+.1f}", f"{x['level_rejected']:+.1f}"] for x in r["gaps"]]),
          "The two p-values test different hypotheses. The permutation test asks whether acceptance is unrelated to behaviour inside the strata; it can be small although both groups are equally far from the reference. The other test asks whether D is zero, with a normal approximation. Holm's correction runs over the validators of one reference.",
          pic.get("fig_difference.png", ""), "## Equivalence at several margins", f"p-values of two one-sided tests, not corrected for the number of validators. The margin of the conclusion is {s['margin']:g} {u}; say why it is small enough for your use, and fix it before you see results."]
    ms = [k for k in (r["gaps"][0] if r["gaps"] else {}) if k.startswith("p_equivalence_")]
    L += [md_table(["Validator", "Reference"] + [f"±{k[14:]} {u}" for k in ms] + ["Smallest margin"], [[x["validator"], x["reference"]] + [pv(x[k]) for k in ms] + [f"{x['smallest_margin']:.2f}"] for x in r["gaps"]]),
          "## Dependence on the reference"]
    if r["reference_distances"]:
        L += ["Distance between the references themselves:", md_table(["Reference 1", "Reference 2", "Cells", "RMSD [95%]"], [[x["reference_1"], x["reference_2"], x["cells"], f"{x['rmsd']:.1f} [{x['lo95']:.1f}, {x['hi95']:.1f}]"] for x in r["reference_distances"]])]
        L += [md_table(["Validator", "References", "Sign changes", "Weight on the second reference where it changes"], [[x["validator"], f"{x['reference_1']} → {x['reference_2']}", "yes" if x["sign_changes"] else "no", "–" if x["weight_on_reference_2_at_zero"] is None else f"{x['weight_on_reference_2_at_zero']:.2f}"] for x in r["reference_dependence"]]),
              pic.get("fig_reference.png", "")]
    L += ["For **any** reference over the same cells and conditions, |D| cannot exceed the distance between accepted and rejected items. This bound needs no reference:",
          md_table(["Validator", "Largest possible size of D", "95% upper bound", "Equivalence holds for any reference?", "Mean outcome, rejected − accepted [95%]"],
                   [[x["validator"], f"{max(0, x['rmsd_accepted_rejected']):.1f}", f"{max(0, x['upper95']):.1f}", "yes" if x["upper95"] < s["margin"] else "not guaranteed", f"{x['mean_rejected_minus_accepted']:+.1f} [{x['lo95']:+.1f}, {x['hi95']:+.1f}]"] for x in r["bounds"]]),
          "## Limits of this audit",
          "- Fidelity is always relative to the references given. They are not the real world unless they were sampled from it.\n- Acceptance is not random. The result is an association inside strata, not an effect of the validator.\n- \"Inconclusive\" does not mean \"no difference\"; \"equivalent\" means only that differences of the margin or more are not compatible with the data.\n- The audit does not check whether items are correct, realistic or useful. Closer to the reference does not mean better: items with a wrong answer key can come closer to a harder reference.\n- Intervals use a normal approximation and are too narrow when distances are close to zero or strata are very small.",
          "## Settings", "```json\n" + json.dumps(dict(settings=s, conditions=r["conditions"], references=r["references"]), indent=1) + "\n```"]
    return "\n\n".join(x for x in L if x) + "\n"


def to_html(md, title):
    """Only the Markdown that this module writes."""
    def inline(t):
        t = html.escape(t, quote=False)
        t = re.sub(r"!\[(.*?)\]\((\S+?)\)", lambda m: f'<img src="{m[2]}" alt="{html.escape(html.unescape(m[1]), quote=True)}">', t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"(?<!\w)\*(?!\s)(.+?)\*(?!\w)", r"<em>\1</em>", t)
    body = []
    for b in md.strip().split("\n\n"):
        if b.startswith("#"):
            n = len(b) - len(b.lstrip("#"))
            body.append(f"<h{n}>{inline(b[n:].strip())}</h{n}>")
        elif b.startswith("```"):
            body.append(f"<pre>{html.escape(b.split(chr(10), 1)[1].rsplit(chr(10), 1)[0])}</pre>")
        elif b.startswith("|"):
            rows = [[c.strip() for c in l.strip("|").split("|")] for l in b.split("\n")]
            body.append("<div class=t><table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in x) + "</tr>" for x in rows[2:]) + "</table></div>")
        elif b.startswith("- "):
            body.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in b.split("\n")) + "</ul>")
        else:
            body.append(f"<p>{inline(b)}</p>")
    css = "body{font:16px/1.55 system-ui,sans-serif;color:#191919;background:#fff;max-width:60rem;margin:2rem auto;padding:0 1rem}table{border-collapse:collapse;font-size:.85rem}th,td{border-bottom:1px solid #e3e3e3;padding:.35rem .6rem;text-align:left;font-variant-numeric:tabular-nums}.t{overflow-x:auto}img{max-width:100%}pre{background:#f6f6f6;padding:1rem;overflow-x:auto}em{color:#666;font-style:normal;font-size:.9rem}"
    return f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(title)}</title><style>{css}</style></head><body>\n' + "\n".join(body) + "\n</body></html>\n"


def write(result, out, title="Benchmark Fidelity Audit", with_figures=True):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    r = clean(result)
    for name in ("coverage", "gaps", "bounds", "reference_distances", "reference_dependence", "cells"):
        write_csv(out / f"{name}.csv", r[name])
    (out / "results.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
    md = markdown(r, figures(r, out) if with_figures else [], title)
    (out / "report.md").write_text(md, encoding="utf-8")
    (out / "report.html").write_text(to_html(md, title), encoding="utf-8")
    return out / "report.html"
