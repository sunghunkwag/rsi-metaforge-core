"""Exercise development record accounting with synthetic certificate reports."""
import unittest
from unittest.mock import patch

from rsi6.improver import development_audit as audit


DATA = (["train"], {"train", "pool"}, [str(i) for i in range(504)])
CHECKED = dict(proofs=12, refused_kernel=[], refused_independent=[])


def arm(name):
    scale, generations = (3, 1) if name == "QF" else (1, 3)
    rows = [{"label": "train", "try": 1, "proved": False, "units": 5}]
    if name != "B0":
        rows.extend([dict(rows[0], label="pool"), {**rows[0], "try": 2}])
    stage = dict(rows=rows, units=5 * len(rows), theorems=min(2, len(rows)), allowance=20000 * scale,
                 proofs={}, proved=0, cpu_seconds=1, builder_cpu_seconds=0)
    n = 12 if name == "F" else 0
    test = dict(rows=[dict(label=k, units=1, proved=i < n) for i, k in enumerate(DATA[2])],
                proofs={k: ["dummy"] for k in DATA[2][:n]}, of=504, units=504, proved=n,
                cpu_seconds=100 - generations)
    return dict(test=test, generations=[stage] * generations, scale=scale, cpu_seconds=100)


def record():
    names = ("F_vs_B0", "F_vs_QF")
    p = 2 / 4096
    return dict(stage="development", found="f" * 64, base=audit.BASE, generations=3, holds=True, need=6,
                arms={k: arm(k) for k in ("F", "B0", "QF")}, controls={}, void=dict(B0=False, QF=False),
                tests={k: dict(a=12, b=0, gained=12, lost=0, difference=12, p=p) for k in names},
                holm={k: dict(p=p, adjusted=2*p, rejected=True) for k in names})


class DevelopmentAudit(unittest.TestCase):
    def test_candidate_set_matches_plan(self):
        result = record()
        args = ["development", "--found", result["found"], "--base", audit.BASE, "--gens", "3", "--out", "out"]
        plan = dict(jobs=[dict(args=["screen"]), dict(module="rsi6.improver.run", args=args)])
        audit.check_plan(plan, [result])
        for records in ([], [result, result], [dict(result, found="e" * 64)]):
            self.assertRaises(ValueError, audit.check_plan, plan, records)
        args[6] = "1"
        self.assertRaises(ValueError, audit.check_plan, plan, [result])

    @patch.object(audit, "populations", return_value=DATA)
    @patch.object(audit.check, "load", side_effect=lambda _: record())
    @patch.object(audit.check, "check", return_value={"a": CHECKED, "b": CHECKED})
    def test_batch(self, check, load, populations):
        self.assertEqual(set(audit.audit(["a", "b"])), {"a", "b"})
        check.assert_called_once_with(["a", "b"])

    def test_pass_and_rejections(self):
        self.assertTrue(audit._verify(record(), DATA, CHECKED)["holds"])
        for key in ("refused_kernel", "refused_independent", "proofs"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit._verify(record(), DATA, {**CHECKED, key: 1})

    def test_tamper(self):
        for field in ("stage", "training", "retry", "order", "proof", "CPU", "tests", "holm"):
            r = record()
            run = r["arms"]["F"]
            rows, test = run["generations"][0]["rows"], run["test"]
            changes = {
                "stage": (r, "stage", "other"),
                "training": (rows[1], "label", "0"),
                "retry": (rows[2], "label", "pool"),
                "order": (test["rows"][0], "label", "1"),
                "proof": (test["proofs"], "0", []),
                "CPU": (run, "cpu_seconds", 101),
                "tests": (r["tests"]["F_vs_QF"], "lost", 4),
                "holm": (r["holm"]["F_vs_B0"], "adjusted", 0),
            }
            obj, key, value = changes[field]
            obj[key] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit._verify(r, DATA, CHECKED)

    def test_over_budget_with_consistent_total(self):
        result = record()
        final = result["arms"]["F"]["test"]
        final["rows"][0]["units"] += 20_000
        final["units"] += 20_000
        with self.assertRaisesRegex(ValueError, "test budget"):
            audit._verify(result, DATA, CHECKED)

    def test_cpu_first_match_and_void(self):
        arms = record()["arms"]
        arms["F"]["cpu_seconds"] = 70
        for seconds, void, valid in (([80, 91], False, True), ([91, 95], False, False),
                                     ([80], True, False), ([80] * 20, True, True), ([80] * 21, True, False)):
            scale, trials = 1., []
            for cpu in seconds:
                scale *= 1.1
                trials.append(dict(scale=scale, cpu_seconds=cpu, proved=12))
            run = dict(arms["F"], scale=scale, cpu_seconds=cpu)
            control = dict(arm="F", run=run, tried=trials, void=void)
            with self.subTest(seconds=seconds):
                if valid:
                    self.assertIs(audit.matched(arms, "B0", control)[1], void)
                else:
                    self.assertRaises(ValueError, audit.matched, arms, "B0", control)


if __name__ == "__main__":
    unittest.main()
