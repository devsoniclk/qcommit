import os, json, unittest
from qcommit.model import demand_samples, plan_cost, optimise, compare
EX = os.path.join(os.path.dirname(__file__), "..", "examples", "config.json")


class T(unittest.TestCase):
    def test_cost(self):
        p = {"name": "x", "rate": 1, "overage_rate": 2}
        self.assertEqual(plan_cost(p, 100, 150)["cost"], 100 + 100)
        self.assertEqual(plan_cost(p, 100, 50)["wasted_units"], 50)

    def test_newsvendor_quantile(self):
        s = list(range(1, 1001))            # uniform demand 1..1000
        r = optimise({"name": "x", "rate": 1, "overage_rate": 4}, s)
        self.assertAlmostEqual(r["commit"], 750, delta=3)   # 1 - 1/4
        self.assertAlmostEqual(r["critical_ratio"], 0.75)

    def test_minimum_binds(self):
        r = optimise({"name": "x", "rate": 1, "overage_rate": 2, "min_commit": 5000}, [100] * 10)
        self.assertEqual(r["commit"], 5000)

    def test_payg(self):
        r = optimise({"name": "payg", "rate": 3, "commit": False}, [10, 20])
        self.assertEqual(r["commit"], 0); self.assertAlmostEqual(r["expected_cost"], 45)

    def test_lognormal_demand(self):
        s = demand_samples({"annual_90": [1000, 4000]}, 20000)
        self.assertAlmostEqual(sum(1 for x in s if x < 1000) / len(s), 0.05, delta=0.01)

    def test_example_ranks(self):
        cfg = json.load(open(EX))
        rows = compare(cfg["plans"], demand_samples(cfg["demand"], 5000))
        self.assertEqual(len(rows), 3)
        self.assertLessEqual(rows[0]["expected_cost"], rows[-1]["expected_cost"])

    def test_bad_inputs_raise_value_error(self):
        good = {"name": "x", "rate": 1, "overage_rate": 2}
        for plan in ({**good, "step": 0}, {**good, "rate": "1"}, {**good, "min_commit": -5},
                     {"rate": 1}, {**good, "name": ""}):
            with self.assertRaises(ValueError):
                optimise(plan, [10, 20])
        with self.assertRaises(ValueError):
            compare([], [10, 20])
        with self.assertRaises(ValueError):
            demand_samples({"annual_90": [100, 200]}, 0)
        with self.assertRaises(ValueError):
            demand_samples({"monthly_history": [1, 2], "annual_growth": -1}, 10)

    def test_pay_as_you_go_never_commits(self):
        payg = {"name": "payg", "rate": 0.1, "commit": False}
        for seed in range(40):
            s = demand_samples({"annual_90": [100.3, 2000.7]}, 500, seed)
            self.assertEqual(optimise(payg, s)["commit"], 0)

    def test_cli_reports_bad_config_without_traceback(self):
        import contextlib, io, tempfile
        from qcommit.cli import main
        cfgs = ([1, 2], {"demand": {"annual_90": [100, 200]}, "plans": [{"name": "x", "rate": 1, "step": 0}]})
        for cfg in cfgs:
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(cfg, f)
            err = io.StringIO()
            try:
                with contextlib.redirect_stderr(err):
                    self.assertEqual(main([f.name]), 2)
            finally:
                os.unlink(f.name)
            self.assertIn("error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
