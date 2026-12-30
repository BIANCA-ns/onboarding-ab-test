"""Run the full analysis and write outputs/ and images/."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from scipy import stats

import abtest as ab

OUT, IMG = ab.ROOT / "outputs", ab.ROOT / "images"
# Same look as the dashboard: gray for the old screen, indigo for the new one, amber only for risk
INK, MUTED, PEARL, TRACK = "#23262d", "#5d616b", "#ececef", "#dddee2"
OLD, NEW, NEW_SOFT, AMBER, AMBER_DARK, GRAY = "#4a4e57", "#4338ca", "#c9c5f3", "#f7b32b", "#8b5c00", "#bfc1c9"
for font in (ab.ROOT / "src/assets").glob("*.ttf"):
    font_manager.fontManager.addfont(font)
plt.rcParams.update({"font.family": ["Figtree", "DejaVu Sans"], "font.size": 12, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRAY, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.titleweight": "bold", "axes.titlesize": 17,
                     "axes.titlelocation": "left", "axes.titlepad": 14, "ytick.major.size": 0, "savefig.dpi": 160,
                     "savefig.bbox": "tight", "savefig.pad_inches": .3, "figure.facecolor": PEARL, "axes.facecolor": PEARL})


def run():
    a, e = ab.load_raw()
    users, ev, log = ab.clean(a, e)
    everyone = ab.user_metrics(users, ev)
    u = everyone[everyone.in_analysis].copy()

    results = pd.DataFrame([{"metric": m, **ab.compare(u, m)} for m in ab.LABELS])
    results["margin"] = results.metric.map(ab.MARGINS)
    guards = results[results.margin.notna()].copy()
    guards["status"] = np.where(guards.high < guards.margin, "Pass",
                                np.where(guards.low > 0, "Worse", "Not cleared"))
    results["status"] = guards.status
    primary = results.iloc[0]

    seg = []
    for metric in ["activated_7d", "crashed_7d"]:
        for p in ["ios", "android"]:
            s = u[u.platform == p]
            n = s.variant.value_counts()
            seg.append({"metric": metric, "platform": p, "n_control": n["control"], "n_new_screen": n["new_screen"], **ab.compare(s, metric)})
    seg = pd.DataFrame(seg)
    seg["p_holm"] = ab.holm(seg.p_value)

    # How much does the answer depend on our choices?
    raw_done = e[e.event_name == "setup_complete"]
    ra = a.merge(raw_done.groupby("user_id").size().rename("k"), on="user_id", how="left").fillna({"k": 0})
    rg = ra.groupby("variant").k.agg(["sum", "size"])
    p0, p1 = rg["sum"] / rg["size"]
    sens = [{"analysis": "Raw rows, no cleaning and no 7-day window", "n_control": rg["size"]["control"], "n_new_screen": rg["size"]["new_screen"],
             "control": p0, "new_screen": p1, "diff": p1 - p0}]
    for name, s, m in [
        ("Planned analysis", u, "activated_7d"),
        ("Keep users seen in both arms (first arm)", everyone[everyone.eligibility_flag == 1], "activated_7d"),
        ("Include users who were not eligible", everyone[~everyone.crossed], "activated_7d"),
        ("Only users who saw their assigned screen", u[u.exposure == "assigned screen"], "activated_7d"),
        ("14-day window instead of 7", u, "activated_14d"),
    ]:
        n = s.variant.value_counts()
        sens.append({"analysis": name, "n_control": n["control"], "n_new_screen": n["new_screen"], **ab.compare(s, m)})
    sens = pd.DataFrame(sens)

    week = pd.DataFrame([{"week": w, **ab.compare(s, "activated_7d")} for w, s in u.groupby((u.day - 1) // 7 + 1)])
    # Does the effect change with the enrollment week, and does the crash effect differ by platform?
    se = (week.high - week.low) / (2 * 1.96)
    w = 1 / se ** 2
    centered = week.week - np.average(week.week, weights=w)
    slope = (w * centered * week["diff"]).sum() / (w * centered ** 2).sum()
    trend_p = 2 * stats.norm.sf(abs(slope * np.sqrt((w * centered ** 2).sum())))
    c = seg[seg.metric == "crashed_7d"].set_index("platform")
    gap_se = np.sqrt(sum(q[v] * (1 - q[v]) / q[f"n_{v}"] for _, q in c.iterrows() for v in ab.ARMS))
    gap_p = 2 * stats.norm.sf(abs(c["diff"]["android"] - c["diff"]["ios"]) / gap_se)

    steps = ["setup_started", "identity_verified", "bank_linked", "activated_7d"]
    funnel = u.groupby("variant")[steps].mean().T.rename_axis("step").reset_index()
    cum = ab.cumulative(u)
    peek_any, peek_end = ab.peeking_error(u)
    x = u.groupby("variant").activated_7d.sum()
    n = u.variant.value_counts()
    lift = ab.lift_interval(x["control"], n["control"], x["new_screen"], n["new_screen"])
    rand = everyone.variant.value_counts()
    facts = dict(
        decision=ab.decide(primary, guards), lift=lift[0], lift_low=lift[1], lift_high=lift[2],
        randomized_control=int(rand["control"]), randomized_new=int(rand["new_screen"]),
        srm_p=ab.srm(rand["control"], rand["new_screen"]),
        days_enrolled=int(u.day.max()), detectable_effect=ab.detectable(.40, ab.PLANNED_PER_ARM),
        crash_users_needed=ab.users_for_margin(.02, ab.MARGINS["crashed_7d"]),
        peeking_false_alarm=peek_any, single_look_false_alarm=peek_end,
        days_significant=int((cum.p_value < .05).sum()), first_significant_day=int(cum.day[cum.p_value < .05].min()),
        weekly_slope=slope, weekly_trend_p=trend_p, crash_platform_gap_p=gap_p,
        exposure={v: g.exposure.value_counts().to_dict() for v, g in u.groupby("variant")},
        last_window_closes=str((u.assigned_at.max() + ab.WINDOW).tz_convert("America/New_York").date()),
    )
    return dict(users=u, log=log, results=results, segments=seg, sensitivity=sens, weekly=week, funnel=funnel,
                cumulative=cum, facts={k: (float(v) if isinstance(v, np.floating) else v) for k, v in facts.items()})


def pp(v, d=1):
    s = f"{v * 100:+.{d}f}"
    return s.lstrip("+-") if float(s) == 0 else s.replace("-", "\u2212")


def band(ax, r, y, soft, dark, k=1.0):
    """One result: a band for the 95% interval, with exact ends, and a ring for the best estimate."""
    ax.plot([r.low * k, r.high * k], [y, y], color=soft, lw=13, solid_capstyle="butt", zorder=2)
    ax.plot(r["diff"] * k, y, "o", ms=14, color="white", mec=dark, mew=4, zorder=3)


def fig_primary(r):
    p = r["results"].iloc[0]
    f, ax = plt.subplots(figsize=(8.6, 2.5))
    ax.axvline(0, color=INK, lw=1.4)
    ax.axvline(ab.MIN_WORTHWHILE * 100, color=INK, lw=1.2, ls=(0, (3, 3)))
    band(ax, p, 0, NEW_SOFT, NEW, 100)
    ax.text(p["diff"] * 100, .34, pp(p["diff"]), ha="center", weight="bold", fontsize=22, color=NEW)
    ax.text(p.low * 100 - .3, -.07, pp(p.low, 2), ha="right", weight="bold")
    ax.text(p.high * 100 + .3, -.07, pp(p.high, 2), ha="left", weight="bold")
    ax.text(.12, .95, "no effect", color=MUTED)
    ax.text(2.12, .95, "smallest gain worth shipping", color=MUTED)
    ax.set(ylim=(-.5, 1.2), xlim=(-1, 9.6), yticks=[], xlabel="Change in setup completion, percentage points (95% interval)",
           title="More people finish setup with the new screen")
    f.savefig(IMG / "01_primary_effect.png"); plt.close(f)


def fig_guards(r):
    g = r["results"].iloc[1:].iloc[::-1].reset_index(drop=True)
    f, ax = plt.subplots(figsize=(8.6, 3.2))
    ax.vlines([0, 1], -.4, 2.4, color=INK, lw=1.4)
    for i, q in g.iterrows():
        ok = q.status == "Pass"
        ax.plot([-1.15, 2.05], [i, i], color=TRACK, lw=13, solid_capstyle="butt", zorder=0)
        band(ax, q, i, *((GRAY, OLD) if ok else (AMBER, AMBER_DARK)), 1 / q.margin)
        ax.text(2.22, i, "\u2713 Within limit" if ok else "! Not ruled out", va="center", weight="bold")
    ax.text(0, 2.55, "no change", ha="center", color=MUTED)
    ax.text(1, 2.55, "limit", ha="center", color=MUTED)
    ax.set(yticks=range(3), yticklabels=[ab.LABELS[m] for m in g.metric], ylim=(-.5, 2.8), xlim=(-1.25, 3.1), xticks=[],
           title="Crashes are the side effect the test could not clear")
    ax.spines["bottom"].set_visible(False)
    f.savefig(IMG / "02_guardrails.png"); plt.close(f)


def fig_peek(r):
    c = r["cumulative"]
    f, ax = plt.subplots(figsize=(8.6, 3.8))
    ax.axhline(0, color=INK, lw=1.4)
    ax.fill_between(c.day, c.low * 100, c.high * 100, color=NEW_SOFT, alpha=.75, lw=0)
    ax.plot(c.day, c["diff"] * 100, color=NEW, lw=3.5, solid_capstyle="round")
    for d, dx, dy, ha in [(3, 10, 12, "left"), (28, 6, 30, "right")]:
        v = c["diff"][c.day == d].iloc[0] * 100
        ax.plot(d, v, "o", ms=13, color=NEW, mec="white", mew=3, zorder=3, clip_on=False)
        ax.annotate(f"{pp(v / 100)} on day {d}", (d, v), xytext=(dx, dy), textcoords="offset points", ha=ha, weight="bold", fontsize=14)
    ax.set(xlim=(1, 28.4), xticks=[1, 7, 14, 21, 28], yticks=[0, 10, 20, 30], xlabel="Enrollment day (each group followed for 7 days)",
           ylabel="Gain so far, points", title="Stopping early would have overstated the gain")
    f.savefig(IMG / "03_effect_over_time.png"); plt.close(f)


def fig_platform(r):
    s = r["segments"]
    f, axs = plt.subplots(1, 2, figsize=(8.6, 2.8), sharey=True)
    for ax, m, t in zip(axs, ["activated_7d", "crashed_7d"], ["Setup completed", "Users with a crash"]):
        ax.axvline(0, color=INK, lw=1.4)
        for i, (_, q) in enumerate(s[s.metric == m].iloc[::-1].iterrows()):
            colors = (NEW_SOFT, NEW) if m == "activated_7d" else (AMBER, AMBER_DARK) if q.platform == "android" else (GRAY, OLD)
            band(ax, q, i, *colors, 100)
            ax.text(q["diff"] * 100, i + .32, pp(q["diff"]), ha="center", weight="bold", fontsize=15,
                    bbox=dict(fc=PEARL, ec="none", pad=1), zorder=4)
        ax.set(title=t, ylim=(-.5, 1.8), yticks=[0, 1], yticklabels=["Android", "iPhone"], xlabel="Change, points (95% interval)")
    f.tight_layout(w_pad=3)
    f.savefig(IMG / "04_by_platform.png"); plt.close(f)


def main():
    OUT.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
    r = run()
    for k in ["log", "results", "segments", "sensitivity", "weekly", "funnel", "cumulative"]:
        r[k].to_csv(OUT / f"{k if k != 'log' else 'cleaning_log'}.csv", index=False, float_format="%.6f")
    (OUT / "facts.json").write_text(json.dumps(r["facts"], indent=2))
    cols = ["user_id", "variant", "platform", "day", "exposure", *ab.LABELS]
    r["users"][cols].to_csv(OUT / "user_metrics.csv", index=False)
    for f in (fig_primary, fig_guards, fig_peek, fig_platform):
        f(r)
    pd.set_option("display.width", 200, "display.max_columns", 30)
    for k in ["log", "results", "segments", "sensitivity", "weekly", "funnel"]:
        print(f"\n== {k}\n", r[k].to_string(index=False))
    print(r["cumulative"].iloc[::3].to_string(index=False))
    print(json.dumps(r["facts"], indent=1))


if __name__ == "__main__":
    main()
