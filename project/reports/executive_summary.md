# Fix the Android crashes, then launch the new welcome screen

**Cedarline Money | A/B test, Sep 14 to Oct 11, 2026 | 4,000 eligible new users** (fictional company, synthetic data)

**Decision: investigate before launch.** The new screen helps more people finish setup, but it may also crash more often. The test cannot rule out a crash increase above the agreed limit.

| Within 7 days of assignment | Control | New screen | Change (95% interval) | Limit | Result |
|---|---:|---:|---:|---:|---|
| **Setup completed** | 40.0% | 45.0% | +5.0 pts (+1.9 to +8.1) | above 0 | Improved |
| Users with a crash | 2.0% | 2.9% | +0.9 pts (−0.1 to +1.9) | +1.0 | **Not cleared** |
| Support tickets per user | 0.110 | 0.102 | −0.008 (−0.029 to +0.013) | +0.030 | Pass |
| Accounts canceled | 4.0% | 3.9% | −0.1 pts (−1.3 to +1.1) | +1.5 | Pass |

## Findings

- **The gain is unlikely to be chance, but its size is uncertain.** Completion rose by 12.5% in relative terms (p = 0.001). For every 10,000 new users, that is about 500 more finishing setup, with a plausible range of 190 to 810. The low end sits just under the 2-point gain we consider worth shipping.
- **The extra crashes are on Android.** There, users with a crash went from 2.0% to 4.0%. On iPhone the rate stayed at 2.0%. This split was not planned, so treat it as a strong lead and not as proof.
- **The gain shrank over time.** It was +7.1 points in week 1 and +0.8 in week 4. The trend could be chance (p = 0.09) or early novelty wearing off.
- **The test itself looks sound.** The split was even, the planned size and duration were reached, and the result holds under four other ways of counting users.

## Recommendation

1. **Hold the launch** and have engineering review the Android crash logs for the new screen.
2. **Rerun after the fix** with at least 3,077 eligible users per arm. At the current pace that takes about 43 days. This size gives an 80% chance of clearing the crash limit if the fix removes the difference.
3. **If crashes clear the limit, launch and keep 10% of new users on the old screen** for eight weeks, to see whether the gain lasts.

## Limits

- The test was sized for setup completion and was too small to settle a crash limit of 1 point.
- The data does not include crash logs, device models or app versions, so the cause is unknown.
- Seven days says nothing about long-term retention or revenue.
- The plan, limits and side-effect figures are assumptions added to a practice brief.
