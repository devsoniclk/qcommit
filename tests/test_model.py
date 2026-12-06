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


if __name__ == "__main__":
    unittest.main()
