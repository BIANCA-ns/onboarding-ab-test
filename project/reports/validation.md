# Validation

Counts are rebuilt from the raw CSVs without pandas and without the analysis code. Statistics are compared with statsmodels and a 200,000-draw permutation test.

**30 of 30 checks pass.**

| Check | Result | Expected | Tolerance | |
|---|---:|---:|---:|---|
| Brief: control users | 2000 | 2000 | 0 | pass |
| Brief: new screen users | 2000 | 2000 | 0 | pass |
| Brief: control completions | 800 | 800 | 0 | pass |
| Brief: new screen completions | 900 | 900 | 0 | pass |
| Brief: difference is 5 points | 0.05 | 0.05 | 1e-12 | pass |
| Brief: relative lift is 12.5% | 0.125 | 0.125 | 1e-12 | pass |
| Recount: activated_7d, control | 0.4 | 0.4 | 1e-06 | pass |
| Recount: crashed_7d, control | 0.02 | 0.02 | 1e-06 | pass |
| Recount: canceled_7d, control | 0.04 | 0.04 | 1e-06 | pass |
| Recount: tickets per user, control | 0.11 | 0.11 | 1e-06 | pass |
| Recount: activated_7d, new_screen | 0.45 | 0.45 | 1e-06 | pass |
| Recount: crashed_7d, new_screen | 0.029 | 0.029 | 1e-06 | pass |
| Recount: canceled_7d, new_screen | 0.039 | 0.039 | 1e-06 | pass |
| Recount: tickets per user, new_screen | 0.102 | 0.102 | 1e-06 | pass |
| One row per user in the user table | 0 | 0 | 0 | pass |
| No user is in both arms | 0 | 0 | 0 | pass |
| Platforms add up to all users | 4000 | 4000 | 0 | pass |
| statsmodels: lower bound, activated_7d | 0.019362 | 0.0193618 | 1e-05 | pass |
| statsmodels: upper bound, activated_7d | 0.080506 | 0.0805058 | 1e-05 | pass |
| statsmodels: p-value, activated_7d | 0.001382 | 0.00138161 | 1e-05 | pass |
| statsmodels: lower bound, crashed_7d | -0.000639 | -0.000639492 | 1e-05 | pass |
| statsmodels: upper bound, crashed_7d | 0.018841 | 0.0188408 | 1e-05 | pass |
| statsmodels: p-value, crashed_7d | 0.065627 | 0.0656265 | 1e-05 | pass |
| statsmodels: lower bound, canceled_7d | -0.013195 | -0.0131955 | 1e-05 | pass |
| statsmodels: upper bound, canceled_7d | 0.011183 | 0.0111833 | 1e-05 | pass |
| statsmodels: p-value, canceled_7d | 0.87103 | 0.87103 | 1e-05 | pass |
| statsmodels: lower bound, tickets | -0.02873 | -0.0287304 | 1e-05 | pass |
| statsmodels: upper bound, tickets | 0.01273 | 0.0127304 | 1e-05 | pass |
| statsmodels: power at the detectable effect | 0.801114 | 0.8 | 0.01 | pass |
| Permutation test p-value | 0.001382 | 0.00153 | 0.0005 | pass |
