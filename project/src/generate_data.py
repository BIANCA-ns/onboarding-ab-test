"""Generate the synthetic raw tables for the Cedarline Money welcome-screen test.

Everything here is invented. The seed is fixed, so the files are identical on every run.
Totals for eligible users are set on purpose to match the practice brief:
control 800 / 2,000 and new screen 900 / 2,000. The guardrail totals, the platform split
and the data-quality problems are assumptions of this project, not part of the brief.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20260914
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
START = pd.Timestamp("2026-09-14 04:00", tz="UTC")  # midnight in New York
DAYS = 28
H = 3600

# Fixed totals among the 4,000 clean, eligible users
PLAN = {
    "control":    dict(done=800, late=88, canceled=80, tickets=(184, 18), crash={"ios": 22, "android": 18}, start=.66),
    "new_screen": dict(done=900, late=76, canceled=78, tickets=(172, 16), crash={"ios": 23, "android": 35}, start=.74),
}
VIEW = {"control": "welcome_v1_viewed", "new_screen": "welcome_v2_viewed"}

rng = np.random.default_rng(SEED)


def ids(n):
    return ["u_%07d" % i for i in rng.choice(9_000_000, n, replace=False) + 1_000_000]


def assign_times(n):
    weekday = np.array([1.08, 1.10, 1.06, 1.02, .98, .86, .90])
    w = np.tile(weekday, DAYS // 7)
    day = rng.choice(DAYS, n, p=w / w.sum())
    sec = np.clip(rng.normal(15.0, 4.2, n), 0, 23.99) * H      # local time of day
    return START + pd.to_timedelta(day * 86400 + sec.astype(int), unit="s")


def pick(weights, k):
    """Choose exactly k positions, with probability related to the weights."""
    w = np.asarray(weights, float)
    return rng.choice(len(w), k, replace=False, p=w / w.sum())


def simulate(users, arm, plan):
    """Return the event rows for one arm. Offsets are seconds after assignment."""
    n = len(users)
    android = (users.platform == "android").to_numpy()
    seen = rng.random(n) < .97
    rows = []

    def add(i, name, sec):
        rows.append((users.user_id.iat[i], name, users.assigned_at.iat[i] + pd.Timedelta(seconds=int(sec)), users.platform.iat[i]))

    crash = np.zeros(n, bool)
    for p, k in plan["crash"].items():
        pool = np.flatnonzero(users.platform == p)
        crash[rng.choice(pool, k, replace=False)] = True

    weight = np.where(android, .85, 1.0) * np.where(seen, 1, .3) * np.where(crash, .6, 1)
    done = np.zeros(n, bool)
    done[pick(weight, plan["done"])] = True
    late = np.zeros(n, bool)
    late[pick(np.where(done, 0, 1.0), plan["late"])] = True
    canceled = np.zeros(n, bool)
    canceled[pick(np.where(done, .25, 1.0) * ~late, plan["canceled"])] = True

    for i in range(n):
        add(i, "account_created", -rng.integers(4, 60))
        add(i, "session_start", 0)
        if seen[i]:
            add(i, VIEW[arm], rng.integers(1, 9))
        for _ in range(rng.poisson(2.2)):
            add(i, "session_start", rng.uniform(1, 10 * 24) * H)

        steps = ["setup_started", "identity_verified", "bank_linked", "setup_complete"]
        if done[i] or late[i]:
            end = min(rng.lognormal(np.log(4), 1.5) * H + 200, 167.8 * H) if done[i] else rng.uniform(168.3, 330) * H
            for name, f in zip(steps, [.12, .45, .8, 1]):
                add(i, name, 12 + (end - 12) * f)
        elif seen[i]:
            t = 15.0
            for name, p in zip(steps[:3], [plan["start"] * .62, .55, .35]):
                if rng.random() > p:
                    break
                t += rng.lognormal(np.log(1200), 1)
                add(i, name, min(t, 160 * H))
        if crash[i]:
            for _ in range(1 + rng.binomial(2, .2)):
                add(i, "app_crash", rng.uniform(.01, 160) * H)
        elif rng.random() < .008:
            add(i, "app_crash", rng.uniform(170, 330) * H)      # outside the 7-day window
        if canceled[i]:
            add(i, "account_canceled", rng.uniform(20, 167) * H)
        elif rng.random() < .015:
            add(i, "account_canceled", rng.uniform(170, 330) * H)

    one, two = plan["tickets"]
    who = rng.choice(n, one + two, replace=False)
    for j, i in enumerate(who):
        for _ in range(2 if j < two else 1):
            add(i, "support_ticket_opened", rng.uniform(.2, 165) * H)
    return rows


def cohort(n, arm, eligible=1):
    return pd.DataFrame({
        "user_id": ids(n), "variant": arm, "assigned_at": assign_times(n), "eligibility_flag": eligible,
        "platform": rng.choice(["ios", "android"], n, p=[.55, .45]),
    })


def main():
    frames, events = [], []
    for arm, plan in PLAN.items():
        clean = cohort(2000, arm)
        events += simulate(clean, arm, plan)
        # Not eligible: returning customers and unsupported app versions. Same process in both arms.
        k = {"control": 121, "new_screen": 112}[arm]
        out = cohort(k, arm, 0)
        events += simulate(out, arm, dict(done=int(k * .62), late=3, canceled=3, tickets=(9, 1), crash={"ios": 1, "android": 1}, start=.8))
        frames += [clean, out]

    # 14 users who were assigned to both arms after reinstalling the app
    both = cohort(14, "control")
    events += simulate(both, "control", dict(done=6, late=1, canceled=0, tickets=(1, 0), crash={"ios": 0, "android": 0}, start=.7))
    second = both.copy()
    second["variant"] = "new_screen"
    second["assigned_at"] += pd.to_timedelta(rng.integers(2 * H, 90 * H, 14), unit="s")
    swap = rng.random(14) < .5                                   # half saw the new screen first
    both.loc[swap, "variant"], second.loc[swap, "variant"] = "new_screen", "control"
    events += [(u, VIEW[v], t + pd.Timedelta(seconds=4), p)
               for u, v, t, p in zip(second.user_id, second.variant, second.assigned_at, second.platform)]
    assigned = pd.concat(frames + [both, second], ignore_index=True)

    # Retry rows: the same user and arm logged again seconds later
    retry = assigned.iloc[rng.choice(4000, 63, replace=False)].copy()
    retry["assigned_at"] += pd.to_timedelta(rng.integers(1, 90, len(retry)), unit="s")
    assigned = pd.concat([assigned, retry], ignore_index=True)
    # Two spellings of the new arm
    alt = (assigned.variant == "new_screen") & (rng.random(len(assigned)) < .08)
    assigned.loc[alt, "variant"] = "New Screen"

    ev = pd.DataFrame(events, columns=["user_id", "event_name", "event_timestamp", "platform"])
    # Fallback: a few people in the new arm were served the old screen
    v2 = ev.index[ev.event_name == "welcome_v2_viewed"]
    ev.loc[rng.choice(v2, 21, replace=False), "event_name"] = "welcome_v1_viewed"
    # Events from users who were never in the test
    orphan = pd.DataFrame({"user_id": ids(150), "event_name": rng.choice(["session_start", "setup_complete"], 150, p=[.7, .3]),
                           "event_timestamp": assign_times(150), "platform": rng.choice(["ios", "android"], 150)})
    ev = pd.concat([ev, orphan, ev.sample(420, random_state=SEED)], ignore_index=True)   # + exact duplicates
    ev.loc[rng.random(len(ev)) < .012, "platform"] = None
    # One Android export writes US-style timestamps (still UTC)
    us = (ev.platform == "android") & (rng.random(len(ev)) < .06)
    ev = ev.assign(_t=ev.event_timestamp, _us=us).sort_values(["_t", "user_id", "event_name"], kind="stable")
    ev["event_timestamp"] = np.where(ev._us, ev._t.dt.strftime("%m/%d/%Y %H:%M:%S"), ev._t.dt.strftime("%Y-%m-%dT%H:%M:%SZ"))

    assigned = assigned.sort_values(["assigned_at", "user_id"], kind="stable")
    assigned["assigned_at"] = assigned.assigned_at.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    RAW.mkdir(parents=True, exist_ok=True)
    assigned[["user_id", "variant", "assigned_at", "eligibility_flag"]].to_csv(RAW / "experiment_assignments.csv", index=False)
    ev[["user_id", "event_name", "event_timestamp", "platform"]].to_csv(RAW / "events.csv", index=False)
    print(f"assignments: {len(assigned):,} rows | events: {len(ev):,} rows")


if __name__ == "__main__":
    main()
