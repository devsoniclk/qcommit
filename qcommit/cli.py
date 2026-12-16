"""qcommit: how much quantum compute time should you prepay?"""
import argparse, json, sys
from .model import demand_samples, compare


def main(argv=None):
    ap = argparse.ArgumentParser(prog="qcommit", description=__doc__)
    ap.add_argument("config", help="plans and demand JSON")
    ap.add_argument("--samples", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.config) as f:
            cfg = json.load(f)
        s = demand_samples(cfg["demand"], a.samples, a.seed)
        rows = compare(cfg["plans"], s)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if a.json:
        print(json.dumps({"demand_p10_p50_p90": [s[int(q * (len(s) - 1))] for q in (0.1, 0.5, 0.9)], "plans": rows}, indent=2)); return 0
    u, cur = cfg.get("unit", "units"), cfg.get("currency", "")
    print(f"annual demand ({u}): P10 {s[int(0.1 * (len(s) - 1))]:,.0f}  P50 {s[len(s) // 2]:,.0f}  P90 {s[int(0.9 * (len(s) - 1))]:,.0f}")
    print(f"{'plan':<16}{'commit':>10}{'expected':>14}{'P90 cost':>14}{'waste':>9}{'P(waste)':>10}{'overage':>9}")
    for r in rows:
        print(f"{r['plan']:<16}{r['commit']:>10,.0f}{r['expected_cost']:>14,.0f}{r['p90_cost']:>14,.0f}"
              f"{r['expected_waste_units']:>9,.0f}{r['prob_waste']:>10.0%}{r['expected_overage_units']:>9,.0f}")
    b = rows[0]
    print(f"best: {b['plan']} committing {b['commit']:,.0f} {u}, expected {b['expected_cost']:,.0f} {cur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
