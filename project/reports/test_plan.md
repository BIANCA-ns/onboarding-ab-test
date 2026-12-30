# Test plan

The practice brief asks for a decision "considering the plan and duration of the test" but gives no plan. This is the plan assumed for the project. It was written together with the synthetic data, so it shows how a plan is used and is not evidence of a real pre-registration.

| Item | Choice | Why |
|---|---|---|
| Question | Should every new user get the new welcome screen? | One decision for one test |
| Unit | User | The same person must always see the same screen |
| Population | New US customers with `eligibility_flag = 1` at assignment | The flag is set before anyone sees a screen, so it cannot be affected by it |
| Split | 50/50 | Gives the most precision for a fixed number of users |
| Analysis | Everyone assigned, in the arm they were assigned to (intention to treat) | Dropping people who did not see the screen can break the randomization |
| Primary metric | Share of users with `setup_complete` within 7 days (168 hours) of assignment | Named in the brief |
| Size | 2,000 eligible users per arm | 80% power to detect a change from 40% to 44.4% |
| Duration | 28 days of enrollment, then 7 days of follow-up | Four full weeks balance weekdays and weekends |
| Looks at the result | One, after the last 7-day window closes | Repeated checks raise the false-alarm rate |
| Smallest worthwhile gain | 2 points | Below this the change is not worth maintaining |
| Error level | Two-sided 5%, 95% intervals | Standard |

## Guardrails

A guardrail passes only if the **upper end** of its 95% interval is below the limit. A non-significant increase is not a pass: it may only mean that the test was too small to see the harm.

| Guardrail, within 7 days | Limit on the increase |
|---|---:|
| Users with at least one crash | 1.0 point |
| Support tickets per user | 0.030 |
| Users who cancel their account | 1.5 points |

## Decision rule

1. Primary interval includes zero or is negative: **do not launch**.
2. Primary interval is above zero and all three guardrails pass: **launch**.
3. Primary interval is above zero and any guardrail does not pass: **investigate before launch**.

## Several metrics, one decision

There is one primary metric, so it needs no correction. All guardrails must pass together, so testing three of them does not make a wrong launch easier. Platform results are exploratory: their four p-values are adjusted with the Holm method and cannot change the decision.

## Exclusions fixed in advance

- Users not eligible at assignment.
- Users who appear in both arms. The sensitivity table shows the result with them included.
- Repeated rows: the first assignment is kept, and exact repeats of an event count once.
