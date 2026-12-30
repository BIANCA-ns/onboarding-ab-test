"""Create and execute notebooks/ab_test_analysis.ipynb."""
import nbformat as nbf
from nbclient import NotebookClient

import abtest as ab

M, C = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
M("""# Does the new welcome screen help people finish setup?

**Cedarline Money** is a fictional US finance app. It changed the first screen shown after sign-up and randomized new users between the old and the new version. All data is synthetic.

**Answer:** setup completion rose from 40% to 45%, but crashes on Android also seem to have risen. Investigate those before launching.

The plan, including limits and the decision rule, is in `reports/test_plan.md`. The functions used here are in `src/abtest.py`."""),
C("""import sys
from pathlib import Path
ROOT = Path.cwd() if (Path.cwd() / "src").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from IPython.display import Image
import abtest as ab
import analyze
pd.options.display.float_format = "{:.4f}".format"""),
M("## 1. The raw data\nOne table says who was assigned to which screen. The other lists what they did."),
C("assignments, events = ab.load_raw()\nassignments.head(3)"),
C("events[['user_id', 'event_name', 'ts', 'platform']].head(3)"),
C("events.event_name.value_counts()"),
M("## 2. Cleaning\nEach rule was fixed in the plan, before looking at outcomes. Eligibility is decided at assignment, so excluding ineligible users does not depend on what they did later."),
C("users, clean_events, log = ab.clean(assignments, events)\nlog"),
C("""everyone = ab.user_metrics(users, clean_events)
u = everyone[everyone.in_analysis].copy()
assert u.user_id.is_unique
u.groupby('variant').size()"""),
M("## 3. Can we trust the test?\nBefore reading the result, check the split. A very small p-value here would mean that assignment or logging is broken, and the result should not be used. The check uses everyone randomized, before exclusions."),
C("""n = everyone.variant.value_counts()
print(n.to_dict(), " split check p =", round(ab.srm(n['control'], n['new_screen']), 3))
pd.crosstab(u.variant, u.exposure, normalize='index')"""),
C("""print("Days enrolled:", u.day.max(), "of", ab.PLANNED_DAYS)
print("Smallest change detectable with 80% power:", round(ab.detectable(.40, ab.PLANNED_PER_ARM) * 100, 1), "points")
pd.crosstab(u.variant, u.platform, normalize='index')"""),
M("## 4. The main result\nEveryone assigned counts, including the few who never saw the screen. The interval is Newcombe's, which also works for rare events such as crashes."),
C("""r = analyze.run()
r['results']"""),
C("Image(ROOT / 'images/01_primary_effect.png')"),
M("""The interval excludes zero, so the gain is unlikely to be chance. Its low end is about 1.9 points, just under the 2 points considered worthwhile. The gain is most likely useful, but a small one is still possible.

## 5. Side effects
A guardrail passes only when the **whole interval** is below its limit. "Not significantly worse" is not enough, because a small test can miss real harm."""),
C("Image(ROOT / 'images/02_guardrails.png')"),
M("Support and cancellations pass. Crashes do not: the interval reaches about +1.9 points against a limit of +1.0. Under the plan, this alone blocks the launch.\n\n### Where are the crashes?\nThis split was not planned, so it is exploratory. `p_holm` adjusts for looking at four results."),
C("r['segments']"),
C("Image(ROOT / 'images/04_by_platform.png')"),
C("print('Is the crash effect different on Android and iPhone? p =', round(r['facts']['crash_platform_gap_p'], 3))"),
M("## 6. Why not stop early?\nBelow is what the team would have seen by checking every day. On most days the result looked significant, and early on it looked much larger than the final 5 points."),
C("Image(ROOT / 'images/03_effect_over_time.png')"),
C("""f = r['facts']
print(f"Days with p < 0.05: {f['days_significant']} of 28")
print(f"False alarms if the screen had no effect: one look {f['single_look_false_alarm']:.1%}, daily looks {f['peeking_false_alarm']:.1%}")"""),
M("Stopping at the first good day would have turned a 5% false-alarm rate into about 27%, and would have overstated the gain.\n\n### Is the effect fading?"),
C("print('Trend across weeks: p =', round(r['facts']['weekly_trend_p'], 3))\nr['weekly']"),
M("The weekly gain falls from about 7 points to about 1. With this many users the trend could be chance, but novelty wearing off would look the same. A holdback group after launch would settle it.\n\n## 7. Does the answer depend on our choices?"),
C("r['sensitivity']"),
M("Every valid version gives a gain of 4.4 to 5.1 points. The first row shows what skipping the cleaning does: both rates are too high and the gain looks smaller than it is. Its rows are not independent users, so it has no valid interval."),
M("## 8. Where people drop off\nDescriptive only. Share of assigned users reaching each step within 7 days."),
C("r['funnel']"),
M("## 9. Decision"),
C("r['facts']['decision']"),
M("""1. Hold the launch and review the Android crash logs for the new screen.
2. Rerun after the fix with at least 3,077 eligible users per arm, sized for the crash limit.
3. If crashes clear the limit, launch and keep 10% of new users on the old screen for eight weeks.

**Limits:** there are no crash logs or app versions here, so the cause is unknown. Seven days says nothing about long-term retention. The guardrail figures and the plan are assumptions added to a practice brief."""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
for i, c in enumerate(nb.cells):
    c["id"] = f"cell-{i:02d}"
path = ab.ROOT / "notebooks/ab_test_analysis.ipynb"
path.parent.mkdir(exist_ok=True)
NotebookClient(nb, timeout=120, resources={"metadata": {"path": str(ab.ROOT)}}).execute()
nbf.write(nb, path)
