"""Check the results a second way.

Counts are rebuilt from the raw CSVs with the Python standard library only: no pandas and
no code shared with abtest.py. Statistics are compared with statsmodels and a permutation test.
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import confint_proportions_2indep, proportion_effectsize, proportions_ztest
from statsmodels.stats.weightstats import CompareMeans, DescrStatsW

ROOT = Path(__file__).resolve().parents[1]
checks = []


def check(name, got, expected, tol=0):
    ok = abs(got - expected) <= tol
    checks.append((name, got, expected, tol, ok))


def when(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ" if s.endswith("Z") else "%m/%d/%Y %H:%M:%S")


# ---------- independent recount ----------
arms, first, eligible = defaultdict(set), {}, {}
for r in csv.DictReader(open(ROOT / "data/raw/experiment_assignments.csv")):
    u, v, t = r["user_id"], r["variant"].lower().replace(" ", "_"), when(r["assigned_at"])
    arms[u].add(v)
    first[u] = min(first.get(u, t), t)
    eligible[u] = r["eligibility_flag"] == "1"
pop = {u: next(iter(v)) for u, v in arms.items() if len(v) == 1 and eligible[u]}

seen = defaultdict(set)                                  # (user, event) -> distinct times in the window
for r in csv.DictReader(open(ROOT / "data/raw/events.csv")):
    u = r["user_id"]
    if u in pop:
        t = when(r["event_timestamp"])
        if first[u] <= t <= first[u] + timedelta(days=7):
            seen[u, r["event_name"]].add(t)

n, tot = defaultdict(int), defaultdict(int)
tickets, activated = {"control": [], "new_screen": []}, {"control": [], "new_screen": []}
for u, v in pop.items():
    n[v] += 1
    activated[v].append(int(bool(seen.get((u, "setup_complete")))))
    tickets[v].append(len(seen.get((u, "support_ticket_opened"), ())))
    for m, e in [("activated_7d", "setup_complete"), ("crashed_7d", "app_crash"), ("canceled_7d", "account_canceled")]:
        tot[v, m] += bool(seen.get((u, e)))

# ---------- against the practice brief ----------
check("Brief: control users", n["control"], 2000)
check("Brief: new screen users", n["new_screen"], 2000)
check("Brief: control completions", tot["control", "activated_7d"], 800)
check("Brief: new screen completions", tot["new_screen", "activated_7d"], 900)
check("Brief: difference is 5 points", tot["new_screen", "activated_7d"] / 2000 - tot["control", "activated_7d"] / 2000, .05, 1e-12)
check("Brief: relative lift is 12.5%", tot["new_screen", "activated_7d"] / tot["control", "activated_7d"] - 1, .125, 1e-12)

# ---------- recount against the published tables ----------
res = pd.read_csv(ROOT / "outputs/results.csv").set_index("metric")
um = pd.read_csv(ROOT / "outputs/user_metrics.csv")
facts = json.loads((ROOT / "outputs/facts.json").read_text())
for v in ("control", "new_screen"):
    for m in ("activated_7d", "crashed_7d", "canceled_7d"):
        check(f"Recount: {m}, {v}", tot[v, m] / n[v], res.loc[m, v], 1e-6)
    check(f"Recount: tickets per user, {v}", sum(tickets[v]) / n[v], res.loc["tickets_7d", v], 1e-6)
check("One row per user in the user table", um.user_id.duplicated().sum(), 0)
check("No user is in both arms", sum(len(arms[u]) > 1 for u in um.user_id), 0)
check("Platforms add up to all users", um.platform.isin(["ios", "android"]).sum(), 4000)

# ---------- statistics against statsmodels ----------
for m in ("activated_7d", "crashed_7d", "canceled_7d"):
    x1, x0 = tot["new_screen", m], tot["control", m]
    lo, hi = confint_proportions_2indep(x1, 2000, x0, 2000, method="newcomb", compare="diff")
    check(f"statsmodels: lower bound, {m}", res.loc[m, "low"], lo, 1e-5)
    check(f"statsmodels: upper bound, {m}", res.loc[m, "high"], hi, 1e-5)
    check(f"statsmodels: p-value, {m}", res.loc[m, "p_value"], proportions_ztest([x1, x0], [2000, 2000])[1], 1e-5)
lo, hi = CompareMeans(DescrStatsW(tickets["new_screen"]), DescrStatsW(tickets["control"])).tconfint_diff(usevar="unequal")
check("statsmodels: lower bound, tickets", res.loc["tickets_7d", "low"], lo, 1e-5)
check("statsmodels: upper bound, tickets", res.loc["tickets_7d", "high"], hi, 1e-5)
es = proportion_effectsize(.40 + facts["detectable_effect"], .40)
check("statsmodels: power at the detectable effect", NormalIndPower().power(es, 2000, .05), .80, .01)

# ---------- permutation test: shuffle the arm labels ----------
rng = np.random.default_rng(11)
total = sum(activated["control"]) + sum(activated["new_screen"])
perm = rng.hypergeometric(total, 4000 - total, 2000, 200_000)      # completions landing in one arm
p_perm = np.mean(np.abs(perm - total / 2) >= 50)
check("Permutation test p-value", res.loc["activated_7d", "p_value"], p_perm, 5e-4)

lines = ["# Validation", "", "Counts are rebuilt from the raw CSVs without pandas and without the analysis code. "
         "Statistics are compared with statsmodels and a 200,000-draw permutation test.", "",
         f"**{sum(c[4] for c in checks)} of {len(checks)} checks pass.**", "",
         "| Check | Result | Expected | Tolerance | |", "|---|---:|---:|---:|---|"]
for name, got, exp, tol, ok in checks:
    lines.append(f"| {name} | {got:.6g} | {exp:.6g} | {tol:g} | {'pass' if ok else '**FAIL**'} |")
(ROOT / "reports/validation.md").write_text("\n".join(lines) + "\n")
print(lines[4])
for c in checks:
    if not c[4]:
        print("FAIL", c)
sys.exit(not all(c[4] for c in checks))
