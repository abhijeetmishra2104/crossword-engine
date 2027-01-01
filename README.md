# Crossword engine that learns

A **creator** agent turns one day of Indian news into a 9x9, 8-word crossword. A fixed **player**
solves it as three personas: a sports fan, an entertainment fan and a current affairs fan. The aim is
that each of them solves 5 or 6 of the 8 words. After every puzzle the creator reads how it was
played, updates itself and makes the next one, five rounds in a row, with no hand edits.

```
one day's news --> answers, each with an easy, a fair and a tough clue
                                  |
creator state ----------> planner: 8 words, grid, clue levels --> puzzle
(weights + playbook)                                                |
      ^                                                             v
      |                                         player x 3 personas, sealed off,
      +---- refit weights, edit playbook <----- told only "right" or "wrong"
```

## Results

**Training helped.** On 30 news days never used before, one puzzle per creator per day:

| Measure | untrained (v0) | trained (v5) | Better is |
|---|---|---|---|
| Words off target per puzzle | 2.833 | 1.433 | lower |
| Games on 5 or 6 | 44.4% | 61.1% | higher |
| Prediction error (Brier) | 0.25 | 0.148 | lower |

The difference is -1.4 words with a 95% interval from -2.367 to -0.467. The trained creator was closer
on 18 days, level on 7 and worse on 5. The current affairs fan did not gain (4.667 words solved before,
4.6 after). The [rules](specs/11-proof.md) were committed before any of those days was downloaded, and
the test was run once. Every day is listed in [outputs/proof.md](outputs/proof.md).

The first, smaller test used three days and could not settle it. Its results, and the training rounds, are below.

Copied here by `xword pack` from `outputs/eval.md` and `outputs/improvement_log.json`.

<!-- results:start -->
**Untrained against trained creator, on days never trained on**

| Measure | untrained (v0) | trained (v5) | Better is |
|---|---|---|---|
| Puzzles | 9 | 9 |  |
| Persona games | 27 | 27 |  |
| Games on 5 or 6 | 0.407 (40.7%) | 0.407 (40.7%) | higher |
| Words off target per puzzle | 3.0 | 1.778 | lower |
| Prediction error (Brier) | 0.25 | 0.161 | lower |

The trained creator (version 5) was closer to the target than the untrained one (version 0): 1.778 words off per puzzle against 3.0, a difference of -1.222 with a 90% interval from -2.444 to 0.0. The interval includes zero, so this evaluation does not prove that training moved the puzzles towards or away from the target. It put 40.7% of games on 5 or 6, against 40.7%. The error of its own predictions (Brier score, lower is better, 0.25 is a coin flip) was 0.161 against 0.25.

**The five training rounds** (words solved out of 8, the creator's prediction in brackets)

| Round | News day | sports fan | entertainment fan | current affairs fan | Words off target | Plan |
|---|---|---|---|---|---|---|
| 1 | 2026-12-24 | 6 (4.0) | 6 (4.0) | 5 (4.0) | 0 | default |
| 2 | 2026-12-25 | 6 (5.7) | 4 (5.6) gave up | 8 (5.4) | 3 | model |
| 3 | 2026-12-26 | 2 (5.4) gave up | 2 (5.0) gave up | 2 (5.5) gave up | 9 | model |
| 4 | 2026-12-27 | 3 (5.4) gave up | 5 (5.1) | 3 (5.4) | 4 | model |
| 5 | 2026-12-28 | 6 (5.6) | 6 (4.8) | 5 (5.1) | 0 | model |
<!-- results:end -->

Every puzzle and the per-persona numbers are in [outputs/eval.md](outputs/eval.md). What the creator
changed after each round is in [outputs/improvement_log.md](outputs/improvement_log.md).

## Run it

You need [uv](https://docs.astral.sh/uv/). First, without keys, GPU or model:

```
make setup      # Python 3.12 and dependencies
make test       # the offline tests, about a minute
make demo       # the whole loop on made-up news with a simulated player, a few seconds
```

To play the final puzzles, open `web/index.html` in a browser. No server is needed.

![The play page: a part-solved crossword, its clues, and solved words in the colour of their topic](docs/play-page.png)

For the real run you need a model behind an OpenAI-compatible address. Either:

- **Modal**, with your own account (its free monthly credit is enough). Follow the first-time steps in
  [infra/README.md](infra/README.md), then run `make llm-up MODAL_PROFILE=<your profile>`.
- **Ollama** or any other server: set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`, as in
  [.env.example](.env.example). Slower, and the answers will differ from the recorded ones.

Then:

```
make fetch                       # download the training and validation news days
uv run xword train --fresh       # the 5 rounds in one command; --fresh replaces the recorded run
make final                       # 3 puzzles for the three days before today
make eval                        # untrained against trained creator
make all                         # all of the above, keeping training rounds that are already done
uv run xword prove               # the thirty-day test, about two and a half hours, mostly slow downloads
make llm-down                    # stop the Modal server
```

The submitted finals use 30 and 31 December 2026 and 1 January 2027. To make those again on any later
day, run `uv run xword final --dates 2026-12-30 2026-12-31 2027-01-01` in place of `make final`.

Expect under an hour and about $1 of GPU time from an empty cache. Model answers are cached, so a repeated run is free and gives the same files.
`make budget` shows what has been spent; live calls stop by themselves at a fixed limit.

## How it works

**Creator.** The model proposes answers from each article, and code keeps only those it can find in
the text with a quoted sentence as evidence ([content/mine.py](src/xword/content/mine.py)). It then
writes a clue at each of three levels ([content/clues.py](src/xword/content/clues.py)). A search builds
hundreds of legal grids ([grid/search.py](src/xword/grid/search.py)), and the planner picks the grid
and clue levels most likely to put every persona on 5 or 6
([brain/planner.py](src/xword/brain/planner.py)). Before publishing, each clue is checked against its
article for truth, a single answer and taste; a word that fails is dropped and the puzzle planned
again ([content/verify.py](src/xword/content/verify.py)).

**Player.** Each persona has the full articles of its own topic and only the headlines of the rest. It
looks up the notes that match a clue, asks the model for candidates that fit the known letters, plays
the surest word first, and quits after its limit of misses in a row
([player/solver.py](src/xword/player/solver.py)). It never sees answers, keeps nothing between puzzles,
and a test stops its code from importing the creator's. Its fingerprint is logged every round to show
it did not change.

**Loop.** After each round a small Bayesian logistic regression is refit on every (persona, word,
solved) result so far ([brain/learn.py](src/xword/brain/learn.py)), and the model may edit a playbook of
at most 8 clue-writing rules, citing the words it learned from
([loop/reflect.py](src/xword/loop/reflect.py)). It learns only from recorded plays. It never sees the
player's reasoning and never tries a puzzle on the player first.

## Choices

| Need | Choice | Why | Rejected |
|---|---|---|---|
| Learning | logistic regression with a Gaussian prior | works on 24 to 120 examples, can be read and explained | fine-tuning: too slow and too little data |
| Clue style | rule playbook edited by the model, checked by code | turns wrong guesses into advice, stays short | free rewriting of the prompt: unstable |
| Choosing a puzzle | plan against the learned model | the creator has to understand its readers | trying drafts on the player: that is an answer key, not learning |
| Model | Gemma 4 26B-A4B, 4-bit, on vLLM | open weights, Apache 2.0, quick on one 24 GB GPU | paid or closed APIs: the project runs at zero cost |
| Hosting | Modal, scaling to zero | free credit, costs nothing when idle | an always-on GPU |
| Grid | seeded random search with backtracking | hundreds of legal grids in seconds | asking the model to draw a grid |
| Player's lookup | BM25 | repeatable, nothing to download | embeddings |
| News | Indian Express daily sitemap | dated, sectioned, free to read | news APIs: they need sign-up or lack full text |
| Proof | A/B on 30 unseen days, same seeds, rules fixed first | five training rounds are too few and too noisy to prove anything | quoting the training rounds alone |

## Where things are

| Path | What |
|---|---|
| `submission/` | the files that were sent |
| `outputs/final/` | the three final puzzles, with the creator's notes and the player's trace beside each |
| `outputs/rounds/`, `outputs/state/` | the five training puzzles, and the creator before and after each |
| `outputs/improvement_log.md` | what changed after each round, written by the code |
| `outputs/eval.md`, `outputs/eval/` | the before and after comparison, and its puzzles |
| `outputs/proof.md`, `outputs/proof/` | the thirty-day test, and its puzzles |
| `docs/one_page.md` | the one-page write-up |
| `specs/` | the design, and a handoff note for each part |

Article text is never committed, only headlines, links and dates.
