# 09 Proof, final run and submission pack

**Goal:** show with numbers whether the creator really improved, produce the three final puzzles,
and assemble everything that gets emailed: README with run steps, the improvement log, the one page.

**Needs:** 01 to 08. **Blocks:** nothing. Runs last.

**Owns:** `src/xword/evals/`, `tests/evals/`, `outputs/eval.json`, `outputs/eval.md`, `README.md`,
`docs/`, `submission/`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| How improvement is proved | A/B on days never trained on: the untrained creator (`creator_v0`) against the trained one (`creator_v5`), same days, same player, same seeds | quoting the 5 training rounds alone (each round is one puzzle on a different day: too noisy to prove anything by itself) |
| Evaluation days | the validation days 2026-12-21, 22, 23 | reusing training days |
| Repeats | 3 seeds per day per version: 2 versions x 3 days x 3 seeds = 18 puzzles, 54 persona games | one puzzle each |
| Metrics | share of persona games landing on 5 or 6; mean band distance per puzzle; mean solved per persona; Brier score of the creator's own pre-play predictions | a single headline number |
| Honesty | if v5 is not better, the report and the one page say so and say why | tuning until it looks good |
| Learning curve | also evaluate v1 to v4 on one seed per day (12 more puzzles) only if `uv run xword budget` shows more than $15 remaining after the main evaluation | always running it |
| Final dates | the three complete IST days before the day of submission; the owner confirms the date before you run | guessing |
| One page | Markdown, 450 to 550 words, written from the real numbers, plain first-person voice, no hype | a long report |

Evaluation never feeds back into the creator: `xword eval` loads states read-only and writes only
under `outputs/eval*`.

## Build steps

1. `evals/ab.py`: `evaluate(versions, dates, seeds) -> EvalReport` using `loop.run_round(...,
   learn=False)` with puzzle ids `eval-v{V}-{date}-s{seed}`; files go to `outputs/eval/`.
2. `evals/report.py`: `outputs/eval.json` and `outputs/eval.md`: a table per metric for v0 and v5
   (and v1 to v4 when run), the per-persona breakdown, and a paragraph stating the result in plain
   words. Add a bootstrap over puzzles (1,000 resamples, seeded) for the difference in band distance
   and print the 90% interval; say clearly when it includes zero.
3. `evals/cli.py`: `xword eval [--curve] [--seeds 3]`; `xword pack` (step 6).
4. **Fresh full run.** This spec's live work happens in January, on the renewed credit: check with
   `make budget` that this month's spend is under $10 before starting, and stop if it is not.
   Ask the owner one question: "Which day are you submitting?" Then
   `make llm-up`, fetch the final days, and run `uv run xword train --fresh && uv run xword final
   --dates D1 D2 D3 && uv run xword eval`. This is the run that is submitted. Check every file:
   `uv run python assignment/check_puzzle.py outputs/final/*.json outputs/rounds/*.json`.
5. **Read the three final puzzles as a player would.** For each: is every clue true to its article,
   fair, and pleasant? If a clue is wrong or embarrassing, do not edit the file. Find the cause
   (mining filter, clue rule, verifier), fix the code with a test, and rerun step 4 in full.
   At most two such reruns; after that list the remaining weak clues in the handoff.
6. `xword pack` builds `submission/`:
   - `final-1.json`, `final-2.json`, `final-3.json` (copies of `outputs/final/`, re-checked),
   - `improvement_log.md` and `improvement_log.json`,
   - `one_page.md`,
   - `README.md`: what each file is, and the repo link.
   It fails if any puzzle fails the official checker or if `puzzle_id`s are not `final-1..3`.
7. **`README.md` (repo root).** For a reviewer with 10 minutes:
   - what this is, in 4 sentences, and a small diagram of the loop;
   - results table copied by code from `outputs/eval.md` and the improvement log;
   - **Run it**: (a) `make setup && make test && make demo` with no keys, no network; (b) the real
     run: `make llm-up` with your own free Modal account, or any OpenAI-compatible server such as
     Ollama, then `make all`; expected time and cost;
   - how it works: creator, player, loop, each in a short paragraph, with file pointers;
   - the choices table: tool, model, algorithm, why, what was rejected;
   - where the outputs are.
8. **`docs/one_page.md`**, also copied to `submission/one_page.md`. Sections, in this order:
   key choices; what I rejected; what the creator learned (quote 2 or 3 real lines from the
   improvement log and the learned weights); did it improve (the A/B numbers, including the
   interval); where the player is unlike a real person. For the last section start from the list in
   `specs/handoff/05.md` and include at least: it reads every article in its topic and forgets
   nothing; it knows nothing of yesterday's news or long-running stories; reading is all-or-nothing
   by topic, real fans overlap; it gets right/wrong feedback instantly; its general knowledge is a
   language model's, broader and stranger than a person's; it is deterministic and never tired or
   lucky; "a miss streak" is its only reason to quit.
   Keep it to one page when printed (check with a word count: 550 words at most).
9. Write `submission/EMAIL.md`: the recipient, the exact subject line with the owner's name left as
   `<your full name>`, a 5-line body and the list of attachments. The owner sends it; you do not.
10. `make llm-down`. Report total Modal spend from the usage page or `modal` CLI.

## Tests (`tests/evals/`, offline with fakes)

- `evaluate` with two hand-made states and the simulated player returns one row per version, day
  and seed; never writes under `outputs/state/`; states are unchanged afterwards.
- Metrics on a hand-made set of results match numbers worked out by hand (band share, band
  distance, Brier).
- The bootstrap is seeded: same input, same interval.
- `report` writes a Markdown file containing every number in the JSON.
- `pack` on fixture outputs creates the 6 files; fails when a puzzle is broken; fails when a
  `puzzle_id` is `round-1`.
- The one page has 550 words or fewer (test reads `docs/one_page.md`; skip if the file is absent).
- The README's run commands exist as Makefile targets (parse both files).

## Acceptance

```
make test && make demo
uv run python assignment/check_puzzle.py submission/final-1.json submission/final-2.json submission/final-3.json   # 3 x PASS
cat outputs/eval.md
wc -w submission/one_page.md             # 550 or fewer
git status --short                       # clean; no article bodies, no .env
```

## Commit batches

1. "Add the before/after evaluation on days never trained on"
2. "Add evaluation metrics, bootstrap interval and report"
3. "Add the submission pack command with checks"
4. "Add the outputs of the submitted training, final and evaluation run"
5. "Write the README with run steps and results"
6. "Write the one page and the submission folder"
7. "Hand off agent 09" (handoff: the A/B table, the final three puzzles' solved counts, total
   Modal spend, anything the owner must look at before sending)

Then follow section 9 of the contracts. Making the repo public and sending the email are the
owner's steps in `specs/00-owner-setup.md`.
