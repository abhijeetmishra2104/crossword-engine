# The thirty-day test

Written by `xword prove`. The rules are in `specs/11-proof.md` and were committed before any of these days was downloaded. The creators are the submitted files, unchanged.

Over 30 news days the trained creator was 1.433 words off target per puzzle against 2.833 for the untrained one: a difference of -1.4, with a 95% interval from -2.367 to -0.467. The whole interval is below zero, so the improvement is proven by the rule set in advance.

| Measure | Untrained (v0) | Trained (v5) | Better is |
|---|---|---|---|
| Words off target per puzzle | 2.833 | 1.433 | lower |
| Games on 5 or 6 | 44.4% | 61.1% | higher |
| Prediction error (Brier) | 0.25 | 0.148 | lower |
| Mean words solved, sports fan | 4.567 | 5.233 | 5 to 6 |
| Mean words solved, entertainment fan | 4.5 | 5.667 | 5 to 6 |
| Mean words solved, current affairs fan | 4.667 | 4.6 | 5 to 6 |

The trained creator was closer on 18 days, level on 7 and further off on 5. Sign-flip test: p = 0.00803.

## Every day

Words solved by the sports, entertainment and current affairs fans, then words off target.

| Day | Untrained | Off | Trained | Off |
|---|---|---|---|---|
| 2026-11-21 | 8, 7, 7 | 4 | 6, 5, 6 | 0 |
| 2026-11-22 | 6, 3, 3 | 4 | 6, 7, 4 | 2 |
| 2026-11-23 | 6, 7, 6 | 1 | 5, 5, 5 | 0 |
| 2026-11-24 | 5, 4, 7 | 2 | 7, 7, 6 | 2 |
| 2026-11-25 | 5, 5, 6 | 0 | 4, 4, 3 | 4 |
| 2026-11-26 | 4, 5, 4 | 2 | 4, 5, 4 | 2 |
| 2026-11-27 | 5, 2, 6 | 3 | 6, 6, 4 | 1 |
| 2026-11-28 | 5, 6, 4 | 1 | 5, 5, 5 | 0 |
| 2026-11-29 | 3, 4, 5 | 3 | 4, 4, 3 | 4 |
| 2026-11-30 | 3, 3, 3 | 6 | 6, 7, 5 | 1 |
| 2026-12-01 | 3, 2, 4 | 6 | 5, 5, 5 | 0 |
| 2026-12-02 | 5, 3, 2 | 5 | 7, 7, 6 | 2 |
| 2026-12-03 | 5, 4, 5 | 1 | 5, 5, 5 | 0 |
| 2026-12-04 | 5, 4, 4 | 2 | 3, 5, 4 | 3 |
| 2026-12-05 | 5, 3, 4 | 3 | 6, 7, 7 | 2 |
| 2026-12-06 | 6, 4, 6 | 1 | 6, 5, 4 | 1 |
| 2026-12-07 | 5, 7, 7 | 2 | 4, 6, 4 | 2 |
| 2026-12-08 | 6, 6, 4 | 1 | 6, 7, 5 | 1 |
| 2026-12-09 | 2, 3, 6 | 5 | 5, 6, 5 | 0 |
| 2026-12-10 | 2, 4, 2 | 7 | 5, 4, 2 | 4 |
| 2026-12-11 | 5, 4, 3 | 3 | 5, 6, 5 | 0 |
| 2026-12-12 | 5, 5, 6 | 0 | 3, 5, 3 | 4 |
| 2026-12-13 | 3, 4, 4 | 4 | 6, 6, 6 | 0 |
| 2026-12-14 | 5, 5, 2 | 3 | 4, 6, 5 | 1 |
| 2026-12-15 | 4, 5, 6 | 1 | 6, 6, 5 | 0 |
| 2026-12-16 | 5, 7, 5 | 1 | 6, 6, 4 | 1 |
| 2026-12-17 | 5, 6, 5 | 0 | 4, 6, 5 | 1 |
| 2026-12-18 | 0, 2, 2 | 11 | 5, 4, 3 | 3 |
| 2026-12-19 | 6, 7, 7 | 2 | 7, 7, 5 | 2 |
| 2026-12-20 | 5, 4, 5 | 1 | 6, 6, 5 | 0 |

## Days left out

None.
