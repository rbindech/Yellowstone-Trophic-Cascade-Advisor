# Evaluation summary

| Category | Cases | Passed | Engines agree |
|---|---|---|---|
| query | 13 | 13 | 13 |
| removal | 20 | 20 | 20 |
| law | 13 | 13 | 13 |
| robustness | 3 | 3 | 3 |
| **total** | 49 | 49 | 49 |

## Literature validation

| Statement | Observed | Model | Verdict |
|---|---|---|---|
| After wolves returned, elk numbers decreased | decrease | decrease | match |
| After wolves returned, willow and other woody browse grew taller and more numerous along streams | increase | increase | match |
| Without wolves, aspen recruitment almost disappeared; it recovered in some places once wolves returned | increase | increase | match |
| After wolves returned, beaver numbers increased | increase | decrease | contradiction |
| After wolves returned, the coyote population decreased by as much as 50% | decrease | decrease | match |
| NPS suggests red fox numbers increased after wolves returned, because coyote competition fell | increase | none | not predicted |

4 match, 1 contradiction, 1 not predicted (accuracy when predicted 0.8, coverage 0.83).

## Failed cases

none
