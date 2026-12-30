"""Write ../web/index.html as one self-contained file. Only totals are embedded, never user rows."""
import base64
import json

import pandas as pd

import abtest as ab

STEPS = ["setup_started", "identity_verified", "bank_linked"]
OUT = ab.ROOT / "outputs"


def points(frame, *first):
    """Rows as [first columns..., difference, low, high], with the last three in percentage points."""
    return [[*(int(r[c]) for c in first), *(round(r[c] * 100, 3) for c in ("diff", "low", "high"))]
            for r in frame.to_dict("records")]


def main():
    users, events, _ = ab.clean(*ab.load_raw())
    u = ab.user_metrics(users, events)
    u = u[u.in_analysis]
    views = {}
    for name, s in [("all", u), *u.groupby("platform")]:
        views[name] = {
            "arms": {v: {"n": len(g), **{k: int(g[k].sum()) for k in [*STEPS, *ab.LABELS]}} for v, g in s.groupby("variant")},
            "tests": {m: {k: round(float(x), 6) for k, x in ab.compare(s, m).items()} for m in ab.LABELS},
        }
    facts = json.loads((OUT / "facts.json").read_text())
    data = dict(
        views=views, margins=ab.MARGINS,
        days=points(pd.read_csv(OUT / "cumulative.csv"), "day", "users"),
        weeks=points(pd.read_csv(OUT / "weekly.csv"), "week"),
        alarm=[facts["single_look_false_alarm"], facts["peeking_false_alarm"]],
        need=facts["crash_users_needed"], pace=len(u) / facts["days_enrolled"],
    )
    font = base64.b64encode((ab.ROOT / "src/assets/figtree.woff2").read_bytes()).decode()
    page = (ab.ROOT / "src/dashboard_template.html").read_text()
    page = page.replace("/*FONT*/", font).replace("/*DATA*/null", json.dumps(data, separators=(",", ":"), allow_nan=False))
    (ab.ROOT.parent / "web").mkdir(exist_ok=True)
    (ab.ROOT.parent / "web/index.html").write_text(page)


if __name__ == "__main__":
    main()
