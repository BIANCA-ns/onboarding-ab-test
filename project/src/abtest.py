"""Cleaning, metrics and statistics for the welcome-screen test."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
ARMS = ["control", "new_screen"]
WINDOW = pd.Timedelta(days=7)
ALPHA = 0.05
PLANNED_PER_ARM = 2000
PLANNED_DAYS = 28
MIN_WORTHWHILE = 0.02          # smallest activation gain worth shipping
MARGINS = {"crashed_7d": 0.010, "tickets_7d": 0.030, "canceled_7d": 0.015}
LABELS = {
    "activated_7d": "Setup completed within 7 days",
    "crashed_7d": "Users with a crash",
    "tickets_7d": "Support tickets per user",
    "canceled_7d": "Accounts canceled",
}
EXPOSURE = {"control": "welcome_v1_viewed", "new_screen": "welcome_v2_viewed"}


# ---------- data ----------
def load_raw(root=ROOT):
    a = pd.read_csv(root / "data/raw/experiment_assignments.csv")
    e = pd.read_csv(root / "data/raw/events.csv")
    a["variant"] = a.variant.str.strip().str.lower().str.replace(" ", "_")
    a["assigned_at"] = pd.to_datetime(a.assigned_at, utc=True)
    iso = e.event_timestamp.str.endswith("Z")
    ts = pd.Series(pd.NaT, index=e.index, dtype="datetime64[ns, UTC]")
    ts[iso] = pd.to_datetime(e.event_timestamp[iso], format="%Y-%m-%dT%H:%M:%SZ", utc=True)
    ts[~iso] = pd.to_datetime(e.event_timestamp[~iso], format="%m/%d/%Y %H:%M:%S", utc=True)
    e["ts"], e["us_format"] = ts, ~iso
    return a, e


def clean(a, e):
    """One row per randomized user, plus a log of every rule applied."""
    first = a.sort_values("assigned_at", kind="stable").drop_duplicates(["user_id", "variant"])
    arms = first.groupby("user_id").variant.nunique()
    crossed = set(arms.index[arms > 1])
    users = first.drop_duplicates("user_id").copy()              # first assignment
    users["crossed"] = users.user_id.isin(crossed)
    users["in_analysis"] = users.eligibility_flag.eq(1) & ~users.crossed

    ev = e.drop_duplicates(["user_id", "event_name", "ts"])
    known = ev.user_id.isin(users.user_id)
    log = pd.DataFrame([
        ("Assignment rows received", len(a)),
        ("Repeated assignment rows removed (kept the first)", len(a) - len(first)),
        ("Randomized users", len(users)),
        ("Users found in both arms, excluded", len(crossed)),
        ("Users not eligible at assignment, excluded", int((users.eligibility_flag.eq(0) & ~users.crossed).sum())),
        ("Users in the analysis", int(users.in_analysis.sum())),
        ("Event rows received", len(e)),
        ("Repeated event rows removed", len(e) - len(ev)),
        ("Event rows from users outside the test, ignored", int((~known).sum())),
        ("Event rows with a US-style timestamp, parsed", int(e.us_format.sum())),
        ("Event rows without a platform, filled from the user", int(e.platform.isna().sum())),
    ], columns=["check", "count"])
    return users, ev[known].copy(), log


def user_metrics(users, ev):
    """Attach outcomes measured from assignment to assignment + 7 days."""
    u = users.set_index("user_id").copy()
    u["platform"] = ev.dropna(subset=["platform"]).sort_values("ts").groupby("user_id").platform.first()
    m = ev.join(u[["assigned_at", "variant"]], on="user_id")
    dt = m.ts - m.assigned_at
    inwin = m[(dt >= pd.Timedelta(0)) & (dt <= WINDOW)]

    def count(name, frame=inwin):
        return frame[frame.event_name == name].groupby("user_id").size().reindex(u.index, fill_value=0)

    u["activated_7d"] = count("setup_complete").gt(0).astype(int)
    u["activated_14d"] = count("setup_complete", m[(dt >= pd.Timedelta(0)) & (dt <= 2 * WINDOW)]).gt(0).astype(int)
    u["crashed_7d"] = count("app_crash").gt(0).astype(int)
    u["tickets_7d"] = count("support_ticket_opened")
    u["canceled_7d"] = count("account_canceled").gt(0).astype(int)
    for s in ["setup_started", "identity_verified", "bank_linked"]:
        u[s] = count(s).gt(0).astype(int)
    v1, v2 = count("welcome_v1_viewed").gt(0), count("welcome_v2_viewed").gt(0)
    own = np.where(u.variant == "control", v1, v2)
    other = np.where(u.variant == "control", v2, v1)
    u["exposure"] = np.select([other, own], ["wrong screen", "assigned screen"], "no screen logged")
    u["day"] = ((u.assigned_at.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
                 - pd.Timestamp("2026-09-14")).dt.days + 1)
    return u.reset_index()


# ---------- statistics ----------
def wilson(x, n, alpha=ALPHA):
    z = stats.norm.ppf(1 - alpha / 2)
    p, d = x / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return mid - half, mid + half


def compare_rates(x0, n0, x1, n1):
    """Difference of two proportions: Newcombe interval and pooled z test."""
    p0, p1 = x0 / n0, x1 / n1
    (l0, h0), (l1, h1) = wilson(x0, n0), wilson(x1, n1)
    diff = p1 - p0
    pool = (x0 + x1) / (n0 + n1)
    se = np.sqrt(pool * (1 - pool) * (1 / n0 + 1 / n1))
    z = diff / se if se else 0.0
    return dict(control=p0, new_screen=p1, diff=diff,
                low=diff - np.hypot(p1 - l1, h0 - p0), high=diff + np.hypot(h1 - p1, p0 - l0),
                p_value=2 * stats.norm.sf(abs(z)))


def compare_means(a, b):
    """Difference of two means: Welch interval and test."""
    r = stats.ttest_ind(b, a, equal_var=False)
    ci = r.confidence_interval(1 - ALPHA)
    return dict(control=a.mean(), new_screen=b.mean(), diff=b.mean() - a.mean(), low=ci.low, high=ci.high, p_value=r.pvalue)


def compare(u, metric):
    a, b = (u.loc[u.variant == v, metric] for v in ARMS)
    if metric == "tickets_7d":
        return compare_means(a, b)
    return compare_rates(int(a.sum()), len(a), int(b.sum()), len(b))


def lift_interval(x0, n0, x1, n1):
    """Relative lift with a log-ratio interval."""
    r = (x1 / n1) / (x0 / n0)
    half = stats.norm.ppf(1 - ALPHA / 2) * np.sqrt(1 / x1 - 1 / n1 + 1 / x0 - 1 / n0)
    return r - 1, r * np.exp(-half) - 1, r * np.exp(half) - 1


def srm(n0, n1):
    """Sample-ratio check against a 50/50 split."""
    return stats.chisquare([n0, n1]).pvalue


def detectable(p0, n, power=.80):
    """Smallest increase over p0 that n users per arm detects."""
    k = stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(power)
    grid = np.arange(.0005, .2, .0001)
    need = k ** 2 * (p0 * (1 - p0) + (p0 + grid) * (1 - p0 - grid)) / grid ** 2
    return grid[np.argmax(need <= n)]


def users_for_margin(p, margin, power=.80):
    """Users per arm to clear a guardrail margin when the true difference is zero."""
    k = stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(power)
    return int(np.ceil(k ** 2 * 2 * p * (1 - p) / margin ** 2))


def holm(p):
    p = np.asarray(p, float)
    order, out, worst = np.argsort(p), np.empty(len(p)), 0
    for i, j in enumerate(order):
        worst = max(worst, min(1, (len(p) - i) * p[j]))
        out[j] = worst
    return out


def cumulative(u):
    """The result as it stood each time a new daily group finished its 7 days."""
    g = u.groupby(["day", "variant"]).activated_7d.agg(["sum", "size"]).unstack(fill_value=0).cumsum()
    rows = []
    for d, r in g.iterrows():
        c = compare_rates(r["sum", "control"], r["size", "control"], r["sum", "new_screen"], r["size", "new_screen"])
        rows.append(dict(day=d, users=int(r["size"].sum()), diff=c["diff"], low=c["low"], high=c["high"], p_value=c["p_value"]))
    return pd.DataFrame(rows)


def peeking_error(u, sims=20000, seed=7):
    """False-alarm rate if there were no effect and someone stopped at the first p < 0.05."""
    rng = np.random.default_rng(seed)
    n = u.groupby(["day", "variant"]).size().unstack()[ARMS].to_numpy()
    p = u.activated_7d.mean()
    x = rng.binomial(n, p, size=(sims, *n.shape)).cumsum(axis=1)
    cn = n.cumsum(axis=0)
    pool = x.sum(2) / cn.sum(1)
    z = (x[..., 1] / cn[:, 1] - x[..., 0] / cn[:, 0]) / np.sqrt(pool * (1 - pool) * (1 / cn[:, 0] + 1 / cn[:, 1]))
    hit = np.abs(z) > stats.norm.ppf(1 - ALPHA / 2)
    return hit.any(1).mean(), hit[:, -1].mean()


def decide(primary, guards):
    """The rule written in reports/test_plan.md."""
    if primary["low"] <= 0:
        return "Do not launch"
    return "Launch" if guards.status.eq("Pass").all() else "Investigate before launch"
