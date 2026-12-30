# Does the new welcome screen help people finish setup?

**Python | product analytics | A/B testing**

Cedarline Money is a fictional US finance app. It changed the first screen shown after sign-up and tested it on 4,000 new users. This project evaluates the test and recommends whether to launch.

> **All data here is synthetic.** It comes from [`src/generate_data.py`](src/generate_data.py) with a fixed seed. No real company or customer appears.

![Dashboard: is it better?](images/dashboard-1-is-it-better.png)

## The answer

**Investigate the Android crashes before launching.**

- **More people finish setup.** Completion within 7 days rose from 40.0% to 45.0%: +5.0 points, 95% interval +1.9 to +8.1, a relative lift of 12.5%.
- **Crashes are not cleared.** Users with a crash went from 2.0% to 2.9%. The increase could be as high as 1.9 points, above the 1-point limit in the plan. Support tickets and cancellations pass.
- **The extra crashes are on Android:** 2.0% to 4.0%, against no change on iPhone. This split was not planned, so it is a lead and not proof.
- **Checking every day would have misled the team.** The gain looked like 16 points after day 1. If the screen had no effect, stopping at the first significant day would raise a false alarm 27% of the time instead of 5%.

One-page summary: [PDF](reports/executive_summary.pdf) or [Markdown](reports/executive_summary.md). Full analysis: [notebook](notebooks/ab_test_analysis.ipynb).

![Guardrails](images/02_guardrails.png)

## Explore it

Open [`../web/index.html`](../web/index.html) in a browser. It is one file and needs no server. It has three pages, one per question:

- **Is it better?** Switch between everyone, iPhone and Android. The gain and the crash risk get equal space.
- **Is it safe?** Each dot is a person who had a crash.
- **Launch now?** Drag the day to see what the team would have concluded by stopping early.

![Dashboard: is it safe?](images/dashboard-2-is-it-safe.png)

![Dashboard: launch now?](images/dashboard-3-launch-now.png)

## Scope and definitions

Users were enrolled from September 14 to October 11, 2026 (Eastern Time) and followed for 7 days each.

| Term | Definition |
|---|---|
| Eligible | `eligibility_flag = 1` at assignment, and never assigned to both screens |
| Setup completion | Eligible users with `setup_complete` within 168 hours of assignment / all eligible users assigned |
| Difference | New screen rate - control rate, in percentage points |
| Relative lift | Difference / control rate |
| Crash rate | Users with at least one crash within 7 days / users assigned |
| Support tickets per user | Tickets opened within 7 days / users assigned |
| Cancellation | Users who cancel within 7 days / users assigned |

Everyone is counted in the arm they were assigned to, even if they never saw the screen. The [test plan](reports/test_plan.md) has the sample size, limits and decision rule.

## Data

| File | One row is |
|---|---|
| `data/raw/experiment_assignments.csv` | one logged assignment: user, screen, time, eligibility |
| `data/raw/events.csv` | one app event: user, name, time, platform |

The raw files contain planted problems:

| Problem | Treatment |
|---|---|
| 63 repeated assignment rows | keep the first |
| 14 users assigned to both screens | exclude, and test the effect of including them |
| 233 users not eligible | exclude |
| 420 repeated event rows | count once |
| 150 events from users outside the test | ignore |
| 889 timestamps in US format, 401 missing platforms, two spellings of the new arm | standardize or fill |
| Setup completed, crashed or canceled after day 7 | not counted |

Without these steps, the same data gives 46.5% against 50.4%, a gain of 3.8 points instead of 5.0.

### What comes from the brief and what I assumed

This project adapts a practice brief written for a different market. The brief sets the two field lists, the metrics, and the main result: 800 of 2,000 against 900 of 2,000.

I added the rest: the company, the plan and its limits, the size and dates of the test, all crash, support and cancellation figures, the platform split, and the data problems. The Android crash pattern is something I built into the data, so finding it demonstrates the method and is not a discovery about a real product. The brief has exactly 2,000 users per arm. A real test would rarely be that even, so the split check uses everyone randomized: 2,127 and 2,120.

## Method

- **Difference in rates:** Newcombe interval and two-sided z test. **Tickets per user:** Welch interval.
- **Guardrails:** pass only if the upper end of the interval is below the limit.
- **Exploratory splits:** Holm adjustment across four comparisons.
- **Daily checking:** 20,000 simulated tests with no effect, using the real daily enrollment.
- **Sensitivity:** four other valid ways of counting users give +4.4 to +5.1 points.

## Validation

`src/validate.py` recounts every metric from the raw CSVs with the Python standard library only, sharing no code with the analysis. It compares the counts with the brief, and the statistics with statsmodels and a permutation test. All 30 checks pass: [reports/validation.md](reports/validation.md).

## Run it

```bash
pip install -r requirements.txt
bash run_all.sh
```

This rebuilds the data, results, charts, dashboard, summary and notebook. The PDF step needs Chrome and is skipped without it.

## Files

```
data/raw/     synthetic assignments and events
src/          generator, analysis functions, validation and build scripts
notebooks/    the full analysis with outputs
outputs/      result tables as CSV
../web/       interactive HTML dashboard
reports/      one-page summary, test plan and validation
images/       dashboard pages and charts for the README and portfolio page
```

## Limits and next step

- The test was sized for setup completion. It was too small to settle a 1-point crash limit, which needs about 3,077 users per arm.
- There are no crash logs, device models or app versions, so the cause is unknown.
- The weekly gain fell from 7.1 points to 0.8. That could be chance (p = 0.09) or novelty wearing off.
- Seven days says nothing about retention or revenue.

**Next step:** fix the Android crashes, rerun with 3,077 or more eligible users per arm, and keep 10% of new users on the old screen after launch to see whether the gain lasts.

The dashboard and charts use the [Figtree](https://github.com/erikdkennedy/figtree) typeface, under the SIL Open Font License.
