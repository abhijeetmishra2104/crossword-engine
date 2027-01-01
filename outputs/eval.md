# Before and after, on days never trained on

Written by `xword eval`. The untrained and the trained creator each made a puzzle for the same days (2026-12-21, 2026-12-22, 2026-12-23) with the same seeds (1, 2, 3), and the same frozen player played them all. Nothing here is fed back to the creator.

## Result

The trained creator (version 5) was closer to the target than the untrained one (version 0): 1.778 words off per puzzle against 3.0, a difference of -1.222 with a 90% interval from -2.444 to 0.0. The interval includes zero, so this evaluation does not prove that training moved the puzzles towards or away from the target. It put 40.7% of games on 5 or 6, against 40.7%. The error of its own predictions (Brier score, lower is better, 0.25 is a coin flip) was 0.161 against 0.25.

## The two creators

| Measure | untrained (v0) | trained (v5) | Better is |
|---|---|---|---|
| Puzzles | 9 | 9 |  |
| Persona games | 27 | 27 |  |
| Games on 5 or 6 | 0.407 (40.7%) | 0.407 (40.7%) | higher |
| Words off target per puzzle | 3.0 | 1.778 | lower |
| Prediction error (Brier) | 0.25 | 0.161 | lower |

Difference in words off target, v5 minus v0: **-1.222**, 90% interval **-2.444 to 0.0** (1000 seeded resamples of 9 pairs matched by day and seed). The interval includes zero.

The 9 pairs come from only 3 news days, and puzzles from one day share the same pool of answers, so the true uncertainty is larger than the interval shows.

## By persona

| Persona | Creator | Mean words solved | Games on 5 or 6 |
|---|---|---|---|
| sports fan | v0 | 4.889 | 0.556 (55.6%) |
| sports fan | v5 | 5.222 | 0.556 (55.6%) |
| entertainment fan | v0 | 5.111 | 0.333 (33.3%) |
| entertainment fan | v5 | 6.0 | 0.333 (33.3%) |
| current affairs fan | v0 | 4.778 | 0.333 (33.3%) |
| current affairs fan | v5 | 5.111 | 0.333 (33.3%) |

## Every version

One puzzle per day, seed 1 only, so each line is very noisy.

| Creator | Puzzles | Games | Games on 5 or 6 | Words off target | Brier | sports fan: mean solved, on 5 or 6 | entertainment fan: mean solved, on 5 or 6 | current affairs fan: mean solved, on 5 or 6 |
|---|---|---|---|---|---|---|---|---|
| v0 | 3 | 9 | 0.444 (44.4%) | 2.333 | 0.25 | 4.667, 0.667 | 5.667, 0.333 | 4.667, 0.333 |
| v1 | 3 | 9 | 0.667 (66.7%) | 1.0 | 0.107 | 6.0, 0.667 | 6.0, 0.667 | 6.0, 0.667 |
| v2 | 3 | 9 | 0.556 (55.6%) | 2.0 | 0.175 | 4.667, 0.667 | 6.333, 0.667 | 4.0, 0.333 |
| v3 | 3 | 9 | 0.556 (55.6%) | 1.667 | 0.102 | 6.0, 0.667 | 6.667, 0.667 | 5.667, 0.333 |
| v4 | 3 | 9 | 0.111 (11.1%) | 3.333 | 0.143 | 7.0, 0.0 | 7.667, 0.0 | 6.333, 0.333 |
| v5 | 3 | 9 | 0.444 (44.4%) | 1.667 | 0.166 | 5.0, 0.667 | 6.667, 0.333 | 5.333, 0.333 |

## Every puzzle

Words solved out of 8, with the creator's own prediction in brackets.

| Puzzle | Creator | Day | Seed | Plan | sports fan | entertainment fan | current affairs fan | Words off target | Brier | Open clue problems |
|---|---|---|---|---|---|---|---|---|---|---|
| eval-v0-2026-12-21-s1 | v0 | 2026-12-21 | 1 | default | 3 (4.0) gave up | 5 (4.0) | 4 (4.0) | 3 | 0.25 | 0 |
| eval-v5-2026-12-21-s1 | v5 | 2026-12-21 | 1 | model | 5 (5.1) gave up | 7 (5.2) | 4 (5.3) | 2 | 0.244 | 0 |
| eval-v0-2026-12-21-s2 | v0 | 2026-12-21 | 2 | default | 5 (4.0) gave up | 3 (4.0) gave up | 1 (4.0) gave up | 6 | 0.25 | 0 |
| eval-v5-2026-12-21-s2 | v5 | 2026-12-21 | 2 | model | 4 (5.2) gave up | 7 (5.1) | 4 (5.6) | 3 | 0.211 | 0 |
| eval-v0-2026-12-21-s3 | v0 | 2026-12-21 | 3 | default | 4 (4.0) | 2 (4.0) gave up | 2 (4.0) gave up | 7 | 0.25 | 0 |
| eval-v5-2026-12-21-s3 | v5 | 2026-12-21 | 3 | model | 6 (5.1) | 7 (5.0) | 4 (5.3) | 2 | 0.161 | 0 |
| eval-v0-2026-12-22-s1 | v0 | 2026-12-22 | 1 | default | 5 (4.0) gave up | 8 (4.0) | 4 (4.0) | 3 | 0.25 | 0 |
| eval-v5-2026-12-22-s1 | v5 | 2026-12-22 | 1 | model | 4 (5.2) gave up | 7 (5.1) | 5 (5.0) | 2 | 0.135 | 0 |
| eval-v0-2026-12-22-s2 | v0 | 2026-12-22 | 2 | default | 4 (4.0) gave up | 5 (4.0) | 5 (4.0) | 1 | 0.25 | 0 |
| eval-v5-2026-12-22-s2 | v5 | 2026-12-22 | 2 | model | 4 (5.4) gave up | 6 (5.3) | 4 (5.5) | 2 | 0.198 | 0 |
| eval-v0-2026-12-22-s3 | v0 | 2026-12-22 | 3 | default | 7 (4.0) | 7 (4.0) | 8 (4.0) | 4 | 0.25 | 0 |
| eval-v5-2026-12-22-s3 | v5 | 2026-12-22 | 3 | model | 5 (4.9) gave up | 6 (5.3) | 5 (5.6) | 0 | 0.073 | 0 |
| eval-v0-2026-12-23-s1 | v0 | 2026-12-23 | 1 | default | 6 (4.0) | 4 (4.0) | 6 (4.0) | 1 | 0.25 | 0 |
| eval-v5-2026-12-23-s1 | v5 | 2026-12-23 | 1 | model | 6 (5.3) | 6 (5.1) | 7 (5.5) | 1 | 0.12 | 0 |
| eval-v0-2026-12-23-s2 | v0 | 2026-12-23 | 2 | default | 5 (4.0) gave up | 7 (4.0) | 7 (4.0) | 2 | 0.25 | 0 |
| eval-v5-2026-12-23-s2 | v5 | 2026-12-23 | 2 | model | 7 (5.4) | 4 (5.0) | 7 (5.6) | 3 | 0.168 | 0 |
| eval-v0-2026-12-23-s3 | v0 | 2026-12-23 | 3 | default | 5 (4.0) gave up | 5 (4.0) | 6 (4.0) | 0 | 0.25 | 0 |
| eval-v5-2026-12-23-s3 | v5 | 2026-12-23 | 3 | model | 6 (5.2) | 4 (5.1) gave up | 6 (5.4) | 1 | 0.138 | 0 |
| eval-v1-2026-12-21-s1 | v1 | 2026-12-21 | 1 | model | 7 (5.8) | 5 (5.6) | 5 (5.2) | 1 | 0.158 | 0 |
| eval-v2-2026-12-21-s1 | v2 | 2026-12-21 | 1 | model | 5 (5.6) gave up | 6 (5.4) | 5 (5.7) | 0 | 0.141 | 0 |
| eval-v3-2026-12-21-s1 | v3 | 2026-12-21 | 1 | model | 5 (5.4) gave up | 6 (5.1) | 4 (5.3) | 1 | 0.132 | 0 |
| eval-v4-2026-12-21-s1 | v4 | 2026-12-21 | 1 | model | 7 (4.9) | 7 (4.8) | 5 (5.3) | 2 | 0.165 | 0 |
| eval-v1-2026-12-22-s1 | v1 | 2026-12-22 | 1 | model | 6 (5.4) | 7 (5.5) | 7 (5.5) | 2 | 0.113 | 0 |
| eval-v2-2026-12-22-s1 | v2 | 2026-12-22 | 1 | model | 3 (5.6) gave up | 7 (5.4) | 3 (5.7) | 5 | 0.195 | 0 |
| eval-v3-2026-12-22-s1 | v3 | 2026-12-22 | 1 | model | 7 (5.6) | 8 (5.1) | 7 (5.6) | 4 | 0.128 | 0 |
| eval-v4-2026-12-22-s1 | v4 | 2026-12-22 | 1 | model | 7 (5.2) | 8 (5.0) | 7 (5.1) | 4 | 0.148 | 0 |
| eval-v1-2026-12-23-s1 | v1 | 2026-12-23 | 1 | model | 5 (5.7) gave up | 6 (5.6) | 6 (5.5) | 0 | 0.049 | 0 |
| eval-v2-2026-12-23-s1 | v2 | 2026-12-23 | 1 | model | 6 (5.5) | 6 (5.2) | 4 (5.6) | 1 | 0.188 | 0 |
| eval-v3-2026-12-23-s1 | v3 | 2026-12-23 | 1 | model | 6 (5.4) | 6 (4.9) | 6 (5.7) | 0 | 0.045 | 0 |
| eval-v4-2026-12-23-s1 | v4 | 2026-12-23 | 1 | model | 7 (5.5) | 8 (5.2) | 7 (5.1) | 4 | 0.116 | 0 |

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`
