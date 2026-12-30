# Does the new welcome screen help people finish setup?

An A/B test analysis for **Cedarline Money**, a fictional US finance app. Built with **Python** (pandas, SciPy, statsmodels, matplotlib). All data is synthetic.

**[Open the interactive dashboard](https://bianca-ns.github.io/onboarding-ab-test/web/)** (runs in the browser, nothing to install)

[![Two phones compare the old and new welcome screens: setup completion rises from 40% to 45%, while users with a crash rise by 0.9 points](project/images/dashboard-1-is-it-better.png)](https://bianca-ns.github.io/onboarding-ab-test/web/)

*The gain and the risk get equal space. Amber marks only the risk.*

**Question.** The app changed the first screen people see after signing up and tested it on 4,000 new users. Does it help more people finish setup, and is it safe to launch?

**Answer.** It helps. Completion within 7 days rose from 40.0% to 45.0%, a gain of 5.0 points (95% interval: 1.9 to 8.1). But users with a crash also went from 2.0% to 2.9%, and the increase could be as high as 1.9 points, above the 1-point limit in the plan. The extra crashes are on Android.

**Recommendation.** Do not launch yet. Investigate the Android crashes, fix them, and rerun the test with at least 3,077 users per group, enough to settle the crash question. The Android split was not planned, so it is a lead and not proof.

## Where to look

| If you have | Open |
|---|---|
| 1 minute | [One-page summary (PDF)](project/reports/executive_summary.pdf) |
| 5 minutes | [Full write-up: scope, metric definitions, data problems, method](project/README.md) |
| 10 minutes | [Test plan: sample size, limits and decision rule](project/reports/test_plan.md) |
| Time for the code | [Notebook with outputs](project/notebooks/ab_test_analysis.ipynb) and [analysis functions](project/src/abtest.py) |

## Can the numbers be trusted?

- All 30 checks pass in a [separate recount](project/reports/validation.md) from the raw files. It shares no code with the analysis and also compares the statistics with statsmodels and a permutation test.
- The split between the two groups was even: 2,127 and 2,120 users before exclusions.
- Four other valid ways of counting users give a gain of 4.4 to 5.1 points.
- Cleaning matters: without it, the same data shows a gain of 3.8 points instead of 5.0.

## Why not stop the test early?

After day 1 the gain looked like 16 points. If the screen had no effect at all, checking every day and stopping at the first good result would raise a false alarm 27% of the time instead of 5%. The "Launch now?" page of the dashboard lets you drag the day and see it.

The company, the plan and its limits, and the crash, support and cancellation figures are my assumptions, and the Android pattern was built into the data. The [full write-up](project/README.md#what-comes-from-the-brief-and-what-i-assumed) lists them.

## Folders

- `project/` has the analysis: Python, notebook, data, summary, test plan and charts.
- `web/` has the source of the [interactive dashboard](https://bianca-ns.github.io/onboarding-ab-test/web/), a single HTML file.

To rebuild everything, run the commands in [Run it](project/README.md#run-it) from inside `project/`.
