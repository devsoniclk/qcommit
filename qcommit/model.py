"""Choose a quantum computing plan and commitment size under uncertain demand.

Providers sell QPU time pay-as-you-go or as prepaid commitments with a lower
unit rate, a minimum purchase and an expiry: unused units are lost, extra use is
billed at an overage rate. Committing too little wastes the discount;
committing too much wastes prepaid units. This is the newsvendor problem: with
unit rate r and overage rate o, the cost-minimising commitment is the demand
quantile at 1 - r / o (when unused units are worthless), floored at the plan
minimum.

Demand: annual units, simulated by bootstrapping your monthly history (with a
growth rate) or from a lognormal fitted to a 90% interval.
"""
import math, random


def _number(value, what, minimum=0.0, strict=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or math.isnan(value):
        raise ValueError(f"{what} must be a number, got {value!r}")
    if value < minimum or (strict and value == minimum):
        sign = ">" if strict else ">="
        raise ValueError(f"{what} must be {sign} {minimum:g}, got {value!r}")
    return value


def _check_plan(plan):
    if not isinstance(plan, dict):
        raise ValueError(f"each plan must be an object, got {plan!r}")
    name = plan.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError(f"each plan needs a name, got {plan!r}")
    _number(plan.get("rate"), f"plan {name}: rate")
    if "overage_rate" in plan:
        _number(plan["overage_rate"], f"plan {name}: overage_rate")
    for key in ("upfront", "min_commit"):
        if key in plan:
            _number(plan[key], f"plan {name}: {key}")
    if "step" in plan:
        _number(plan["step"], f"plan {name}: step", strict=True)


def demand_samples(cfg, n=20000, seed=1):
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"number of samples must be at least 1, got {n!r}")
    rng = random.Random(seed)
    if "monthly_history" in cfg:
        hist = cfg["monthly_history"]
        if not hist:
            raise ValueError("monthly_history is empty")
        for x in hist:
            _number(x, "monthly_history values")
        growth = _number(cfg.get("annual_growth", 0), "annual_growth", minimum=-1, strict=True)
        g = (1 + growth) ** (1 / 12)
        out = []
        for _ in range(n):
            out.append(sum(rng.choice(hist) * g ** (m + 1) for m in range(12)))
        return sorted(out)
    lo, hi = cfg["annual_90"]
    _number(lo, "annual_90 low"); _number(hi, "annual_90 high")
    if lo <= 0 or hi < lo:
        raise ValueError("annual_90 needs 0 < low <= high")
    mu = (math.log(lo) + math.log(hi)) / 2
    sd = (math.log(hi) - math.log(lo)) / (2 * 1.6448536) if hi > lo else 0
    return sorted(rng.lognormvariate(mu, sd) if sd else lo for _ in range(n))


def plan_cost(plan, commit, demand):
    """Cost for one demand value. plan: rate, overage_rate, upfront (fixed fee)."""
    used_prepaid = min(commit, demand)
    over = max(0.0, demand - commit)
    return {"cost": plan.get("upfront", 0) + commit * plan["rate"] + over * plan.get("overage_rate", plan["rate"]),
            "wasted_units": commit - used_prepaid, "overage_units": over}


def _stats(plan, commit, samples):
    cs = [plan_cost(plan, commit, d) for d in samples]
    costs = sorted(c["cost"] for c in cs)
    n = len(costs)
    return {"plan": plan["name"], "commit": commit, "expected_cost": sum(costs) / n,
            "p90_cost": costs[int(0.9 * (n - 1))], "expected_waste_units": sum(c["wasted_units"] for c in cs) / n,
            "expected_overage_units": sum(c["overage_units"] for c in cs) / n,
            "prob_waste": sum(1 for c in cs if c["wasted_units"] > 0) / n}


def optimise(plan, samples, step=None):
    """Newsvendor quantile, rounded to the purchase step, then checked against neighbours."""
    _check_plan(plan)
    if not samples:
        raise ValueError("no demand samples")
    mn = plan.get("min_commit", 0)
    no_discount = plan.get("commit", True) is False or plan["rate"] >= plan.get("overage_rate", plan["rate"])
    if no_discount:
        c0 = mn
    else:
        crit = 1 - plan["rate"] / plan["overage_rate"]
        c0 = max(mn, samples[min(len(samples) - 1, int(crit * len(samples)))])
    step = step or plan.get("step", 1)
    _number(step, "step", strict=True)
    c0 = max(mn, math.ceil(c0 / step) * step)
    best = _stats(plan, c0, samples)
    # Without a discount, committing more than the minimum never lowers the
    # cost; skip the neighbours so float noise cannot pick a larger commit.
    for c in (() if no_discount else (c0 - step, c0 + step)):
        if c >= mn:
            s = _stats(plan, c, samples)
            if s["expected_cost"] < best["expected_cost"]:
                best = s
    best["critical_ratio"] = (1 - plan["rate"] / plan["overage_rate"]) if plan.get("overage_rate", 0) > plan["rate"] else None
    return best


def compare(plans, samples):
    if not isinstance(plans, list) or not plans:
        raise ValueError("plans must be a non-empty list")
    rows = [optimise(p, samples) for p in plans]
    return sorted(rows, key=lambda r: r["expected_cost"])
