# 11 Proof of improvement

**Goal:** a clear answer to "is the trained creator better than the untrained one?". The first
comparison (spec 09) used three news days and its interval reached zero. This one uses thirty.

**Needs:** 09. **Runs beside:** 12. **Owns:** `src/xword/evals/proof.py`, its tests, `outputs/proof.*`,
`outputs/proof/`. It may also edit `evals/cli.py`, `evals/ab.py`, `docs/one_page.md`, `README.md` and
`submission/`.

## The rules, fixed before any result is seen

This file is committed and pushed before the first of these news days is downloaded.

| Question | Answer |
|---|---|
| What is tested | the submitted creator, unchanged: version 5 against version 0 |
| Creator files (SHA-256) | v0 `173680c6bcb6892efa3e457d7ca6afc673599e962e146b453aba79a02bc57a51`, v5 `92109a843c05781be0a4b15c7a4e81f10bd2e19e93bc3a0dd93a5608bf9a3e6c` |
| News days | the 30 days 2026-11-21 to 2026-12-20. None was used for training, tuning or an earlier test |
| Puzzles | one per creator and day, seed 1, so 60 puzzles and 180 games |
| Main measure | words off target per puzzle (the distance from 5 or 6, added over the three readers) |
| Comparison | v5 minus v0 on the same day, averaged over days |
| Interval | 95%, bootstrap over days, 10,000 resamples, seed 0 |
| "Proven" means | the whole interval lies below zero |
| Second check | sign-flip test over days, two-sided, 100,000 draws, seed 0. Reported, does not decide |
| Also reported | games on 5 or 6, prediction error (Brier), days better, equal and worse |
| A day is left out only if | its news cannot be downloaded, or a main topic has fewer than 6 articles. It is listed and not replaced |

- The test is run **once**. A crash may be resumed, because finished answers are cached. Nothing is
  rerun because of its result.
- Nothing in the creator, player, prompts or settings changes before or after.
- The result is published whatever it says. If the interval reaches zero, the write-up says that this
  larger test did not prove it either.
- The three-day result and the three earlier full runs stay in the write-up.

Why thirty days: in the three-day test the daily differences had a standard deviation of about 2.2
words. Thirty days give an interval of about 0.8 words each way, enough to see a gain of 1.2.

## Build steps

1. `evals/proof.py`: the constants above, the check of both creator files, the statistics, and
   `outputs/proof.json` and `outputs/proof.md` with every day listed.
2. `xword prove`. It refuses to run if a creator file does not match.
3. `uv run xword budget`, `make llm-up`, `uv run xword prove`, `make llm-down`. Allowance: $5.00.
4. Put the result in the README, the one page (550 words at most) and `submission/EMAIL.md`.

## Tests

- The interval and the sign-flip test on made-up differences: clear gain, no gain, same input same answer.
- A changed creator file is refused. A thin day is listed and left out.
- The report calls the gain proven only when the whole interval is below zero.

## Commit batches

1. "Fix the rules of the thirty-day test before running it"
2. "Add the thirty-day test"
3. "Add the result of the thirty-day test"
4. "Hand off spec 11"
