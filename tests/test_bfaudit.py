import csv, json, tempfile, unittest
from pathlib import Path
import numpy as np
from bfaudit import DataProblem, Settings, load, run_audit
from bfaudit.cli import main
from bfaudit.simulate import simulate, write_sample
from bfaudit.stats import bootstrap_weights, holm, residual_variance, tost

FAST = Settings(bootstrap=300, permutations=200)


def save(folder, items, outcomes):
    for n, rows in (("i", items), ("o", outcomes)):
        with open(f"{folder}/{n}.jsonl", "w") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in rows)
    return f"{folder}/i.jsonl", f"{folder}/o.jsonl"


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = t.name


class Formulas(unittest.TestCase):
    def test_holm(self):
        np.testing.assert_allclose(holm([.01, .04, .03]), [.03, .06, .06])

    def test_tost(self):
        self.assertAlmostEqual(tost(0, 1, 1.644854), .05, places=5)
        self.assertGreater(tost(4.9, 1, 5), .4)

    def test_bootstrap_weights(self):
        s = np.array([0, 0, 0, 0, 1])
        w = bootstrap_weights(s, 4000, np.random.default_rng(0))
        self.assertTrue((w[:, 4] == 1).all())
        np.testing.assert_allclose(w[:, :4].sum(1), 4)
        self.assertAlmostEqual(w[:, 0].var(), 1.0, delta=.1)           # (n/(n-1))^2 (n-1)(1/n)(1-1/n) = 1

    def test_residual_variance(self):
        y = np.array([[0.], [2.], [5.], [5.]])
        np.testing.assert_allclose(residual_variance(y, np.array([0, 0, 1, 1]), np.zeros(4, int)), [[1.]])


class ByHand(Base):
    def test_point_estimate(self):
        """One cell, one condition, no noise: accepted .2, rejected .5, reference .1 -> distances 10 and 40, D = 30."""
        items, out = [], []
        for n, s, v, a in ((3, "generated", .2, 1), (3, "generated", .5, 0), (3, "ref", .1, None)):
            for j in range(n):
                i = f"{s}{v}{j}"
                items.append(dict(item_id=i, set=s, cell="c", accept_x=a))
                out.append(dict(item_id=i, condition="k", value=v))
        r = run_audit(load(*save(self.dir, items, out)), FAST)
        g = r["gaps"][0]
        self.assertAlmostEqual(g["rmsd_accepted"], 10)
        self.assertAlmostEqual(g["rmsd_rejected"], 40)
        self.assertAlmostEqual(g["D"], 30)
        self.assertAlmostEqual(g["level_accepted"], 10)
        self.assertAlmostEqual(g["level_rejected"], 40)
        self.assertTrue(any("common shift" in w for w in r["warnings"]))
        self.assertAlmostEqual(r["bounds"][0]["rmsd_accepted_rejected"], 30)

    def test_overlap_weights(self):
        """Two configurations in one cell: weights a*r/(a+r) = 3/4 (1 accepted, 3 rejected) and 1 (2, 2)."""
        items, out = [dict(item_id="r1", set="ref", cell="c"), dict(item_id="r2", set="ref", cell="c")], [dict(item_id=x, condition="k", value=0) for x in ("r1", "r2")]
        for cfg, lab, val in (("a", [1, 0, 0, 0], [.8, .4, .4, .4]), ("b", [1, 1, 0, 0], [.1, .1, .3, .3])):
            for j, (l, v) in enumerate(zip(lab, val)):
                items.append(dict(item_id=f"{cfg}{j}", set="generated", cell="c", config=cfg, accept_x=l))
                out.append(dict(item_id=f"{cfg}{j}", condition="k", value=v))
        for x in items[:2]:
            x.update(config="", accept_x=None)
        for v in ("pooled", "group"):
            g = run_audit(load(*save(self.dir, items, out)), Settings(bootstrap=100, permutations=100, variance=v))["gaps"][0]
            if v == "group":                                          # no variation inside the groups, so no correction
                self.assertAlmostEqual(g["rmsd_accepted"], 100 * (.75 * .8 + .1) / 1.75)
                self.assertAlmostEqual(g["rmsd_rejected"], 100 * (.75 * .4 + .3) / 1.75)


class KnownAnswer(Base):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.data = load(*write_sample(d))
        cls.r = run_audit(cls.data, FAST)
        cls.g = {(x["validator"], x["reference"]): x for x in cls.r["gaps"]}

    def test_answers(self):
        for ref in ("broad", "narrow"):
            self.assertLess(abs(self.g["format", ref]["D"]), 5)
            self.assertGreater(self.g["format", ref]["p_permutation_holm"], .05)
        self.assertEqual(self.g["judge", "broad"]["conclusion"], "different")
        self.assertLess(self.g["judge", "broad"]["D"], 0)
        self.assertGreater(self.g["judge", "narrow"]["D"], 0)

    def test_reference_dependence_is_reported(self):
        t = {x["validator"]: x for x in self.r["reference_dependence"]}
        self.assertTrue(t["judge"]["sign_changes"])
        self.assertTrue(0 < t["judge"]["weight_on_reference_2_at_zero"] < 1)
        self.assertTrue(any("sign of D" in w for w in self.r["warnings"]))

    def test_bound(self):
        b = {x["validator"]: x for x in self.r["bounds"]}
        for ref in ("broad", "narrow"):
            self.assertLessEqual(abs(self.g["judge", ref]["D"]), b["judge"]["rmsd_accepted_rejected"] + 1.5)      # noise correction differs a little
        self.assertLess(b["format"]["upper95"], b["judge"]["rmsd_accepted_rejected"])

    def test_same_seed_same_result(self):
        self.assertEqual(json.dumps(run_audit(self.data, FAST), default=str), json.dumps(self.r, default=str))

    def test_coverage_adds_up(self):
        for c in self.r["coverage"]:
            self.assertEqual(c["accepted"] + c["rejected"], c["items"])
        self.assertGreater(self.r["coverage"][0]["strata_only_rejected"], 0)

    def test_swapping_labels_flips_the_sign(self):
        g = self.data.generated
        old = g.accept
        try:
            g.accept = {k: 1 - v for k, v in old.items()}
            for x in run_audit(self.data, FAST)["gaps"]:
                self.assertAlmostEqual(x["D"], -self.g[x["validator"], x["reference"]]["D"], places=8)
        finally:
            g.accept = old


class SmallDistance(Base):
    def test_no_equivalence_claim_near_zero(self):
        """Generated items equal to the reference: distances are about zero and the interval cannot be trusted."""
        rng = np.random.default_rng(3)
        items, out = [], []
        for s, n in (("generated", 60), ("ref", 60)):
            for c in range(4):
                for j in range(n):
                    i = f"{s}{c}-{j}"
                    items.append(dict(item_id=i, set=s, cell=c, accept_x=j % 2))
                    out += [dict(item_id=i, condition=k, value=int(rng.random() < .4)) for k in "ab"]
        g = run_audit(load(*save(self.dir, items, out)), FAST)["gaps"][0]
        self.assertTrue(g["distance_near_zero"])
        self.assertEqual(g["conclusion"], "inconclusive")


class BadInput(Base):
    def bad(self, change, text):
        items, out = simulate(per_stratum=3, per_reference_cell=3, runs=1)
        items, out = change(items, out)
        with self.assertRaisesRegex(DataProblem, text):
            load(*save(self.dir, items, out))

    def test_messages(self):
        gen = lambda i: [x for x in i if x["set"] == "generated"]
        self.bad(lambda i, o: (i + i[:1], o), "more than once")
        self.bad(lambda i, o: (gen(i), o), "no reference")
        self.bad(lambda i, o: ([x for x in i if x["set"] != "generated"], o), "no item has set")
        self.bad(lambda i, o: (i, o[1:]), "lack outcomes")
        self.bad(lambda i, o: (i, [dict(o[0], value="yes")] + o[1:]), "not a number")
        self.bad(lambda i, o: (i, [dict(o[0], value=float("nan"))] + o[1:]), "not finite")
        self.bad(lambda i, o: ([{k: v for k, v in x.items() if k != "cell"} for x in i], o), "missing column")
        self.bad(lambda i, o: ([dict(x, accept_judge="maybe") if x["set"] == "generated" else x for x in i], o), "acceptance must be")
        self.bad(lambda i, o: ([{k: v for k, v in x.items() if not k.startswith("accept_")} for x in i], o), "accept_<validator>")

    def test_items_without_outcomes_are_reported(self):
        items, out = simulate(per_stratum=3, per_reference_cell=3, runs=1)
        gone = next(x["item_id"] for x in items if x["set"] == "generated")
        d = load(*save(self.dir, items, [o for o in out if o["item_id"] != gone]))
        self.assertEqual(d.not_run, {"generated": 1})
        self.assertTrue(any("no outcomes" in n for n in d.notes))


class CommandLine(Base):
    def test_run_and_check(self):
        i, o = write_sample(self.dir + "/data", per_stratum=12, per_reference_cell=12)
        self.assertEqual(main(["check", str(i), str(o)]), 0)
        out = Path(self.dir, "out")
        self.assertEqual(main(["run", str(i), str(o), "-o", str(out), "--bootstrap", "100", "--permutations", "100", "--title", "A <b> title"]), 0)
        for f in ("report.md", "report.html", "results.json", "gaps.csv", "coverage.csv", "fig_difference.png", "fig_coverage.png", "fig_reference.png"):
            self.assertGreater((out / f).stat().st_size, 0, f)
        self.assertIn("A &lt;b&gt; title", (out / "report.html").read_text())
        rows = 0
        for block in (out / "report.md").read_text().split("\n\n"):
            if block.startswith("|"):
                self.assertEqual(len({line.count("|") for line in block.split("\n")}), 1, block)
                rows += 1
        self.assertGreaterEqual(rows, 6)
        with open(out / "gaps.csv") as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 4)

    def test_errors_give_code_2(self):
        self.assertEqual(main(["check", "missing.csv", "missing.csv"]), 2)


if __name__ == "__main__":
    unittest.main()
