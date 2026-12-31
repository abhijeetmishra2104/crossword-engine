# 06 The creator's brain

**Goal:** the part of the creator that learns. A small model that predicts whether a persona will
solve a word, a planner that picks the 8 words and clue levels most likely to land every persona on
5 or 6, and the state file the creator rewrites after each round. Pure Python and numpy: no model
calls, no network.

**Needs:** 01. **Runs beside:** 03, 04, 05, 10. **Blocks:** 08.

**Owns:** `src/xword/brain/`, `tests/brain/`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Learner | Bayesian logistic regression, MAP fit by Newton steps in numpy, Gaussian prior mean 0 and standard deviation 2 on every weight, refit on all observations after each round | bandit over whole puzzle recipes (too few rounds), neural net (120 data points), LLM-only reflection (cannot be verified) |
| Starting knowledge | all weights 0, so every prediction is 50%. The creator starts knowing nothing about the personas | hand-set priors (that would be us teaching it, not it learning) |
| Label | per persona and word: solved or not. A word never attempted because the persona gave up counts as not solved | dropping unattempted words |
| Objective | maximise `sum over personas of log(P(5 or 6 solved) + 1e-6) + 0.15 * fun` | minimising squared distance from 5.5 (allows 4 and 7) |
| P(5 or 6) | exact Poisson-binomial distribution over the 8 words' probabilities (dynamic programme) | normal approximation |
| Search | for each layout: coordinate ascent over the 8 clue levels from 3 seeded starts; keep the best plan over all layouts | brute force 3^8 per layout (slow), random search |
| Before it knows anything | if the best and worst candidate plans differ by less than 0.05 in objective (true at version 0), use the default plan: best-scoring layout that has at least 2 words from each main topic, levels `[1,1,1,2,2,2,3,3]` shuffled by seed. This spread also gives the first refit something to learn from | all level 2 (teaches nothing about levels) |
| Exploration after that | none beyond the prior; 5 rounds is too few to spend on it | Thompson sampling (adds variance we cannot afford) |
| State | one JSON file per version: `version`, `weights`, `observations`, `playbook`. Written by code only | prompts or settings edited by hand |

## Features

`features(persona, meta) -> list[float]`, in this order, with `FEATURE_NAMES` exported:

| # | Name | Value |
|---|---|---|
| 0 | `bias` | 1 |
| 1 | `in_topic` | 1 if `meta.topic` is the persona's topic |
| 2 | `in_headline` | 1 if the answer appears in a headline of the day |
| 3 | `level2` | 1 if level is 2 |
| 4 | `level3` | 1 if level is 3 |
| 5 | `in_topic_x_body` | 1 if in topic and level is 2 or 3 |
| 6 | `out_topic_x_headline` | 1 if not in topic and `in_headline` |
| 7 | `proper` | 1 if the answer is a proper noun |
| 8 | `checked_ratio` | crossed letters / length |
| 9 | `long` | (length - 3) / 6 |
| 10 | `is_sports_fan` | 1 for that persona |
| 11 | `is_entertainment_fan` | 1 for that persona |

## Build steps

1. `features.py`: the table above; `make_meta(cand, layout, level)` builds a `WordMeta` from a
   candidate and its placement (`checked_ratio = layout.crossed[answer] / len(answer)`).
2. `model.py`: `fit(X, y, prior_sd=2.0) -> weights` (Newton with a ridge term; stop at 50 steps or
   when the step is under 1e-6; must not overflow on separable data), `predict_proba(weights, x)`,
   `band_probability(ps) -> P(5 or 6 of 8)`, `expected_solved(ps)`.
3. `state.py`: `Rule`, `Observation`, `CreatorState`, `initial_state()`, `load_state`, `save_state`
   (pretty JSON, stable key order).
4. `planner.py`: `plan(state, cands, layouts, seed=0, exclude=frozenset())`.
   - Only candidates that have a clue for a level may use that level.
   - Hard rules: at least 1 word from each main topic when the pool allows; at most 4 words from one
     topic; no answer in `exclude`.
   - `fun` in 0..1: mean salience / 5 (weight 0.5), layout score scaled to 0..1 (0.3), share of main
     topics present (0.2).
   - Returns `Plan` with `mode` `"default"` or `"model"`, per-persona `expected_solved` and `band_prob`.
5. `learn.py`: `update(state, round_no, metas, plays) -> (new_state, changes)`.
   - Builds 24 observations from `plays` (solved = the word id has a right guess; needs the answers,
     which the creator knows from `metas`; compare `attempt.guess` with `meta.answer`).
   - Refits on all observations, `version + 1`.
   - `changes`: plain sentences for the 3 weights that moved most, with before and after
     probabilities for a readable example, such as "A level-2 clue outside the persona's topic: 50%
     to 21% chance of being solved." Also one line of raw counts, such as "Out-of-topic body clues
     solved 1 of 9 so far."
   - Does not touch `playbook` (spec 08 edits it).
6. `explain.py`: `table(state) -> str`: a small text table of predicted solve chance for the 12
   archetypes (in or out of topic x headline or not x level 1, 2, 3) per persona. Spec 08 puts it in
   the improvement log.
7. `sim.py`: a **simulated player** for tests and the offline demo: it solves a word with a hidden
   true probability from fixed secret weights (strong positive `in_topic`, negative `level3`,
   negative out-of-topic body, a give-up rule that honours each miss limit, seeded). Also
   `fake_candidates(seed, n=45)` and `fake_layouts(cands, seed)` (hand-rolled, no dependence on
   spec 04; random `crossed` counts and a legal fixed grid are enough).
8. `cli.py`: `xword brain-sim --rounds 5 --seeds 30` runs the simulated loop and prints mean distance
   from the 5-to-6 band per round.

## Tests (`tests/brain/`, offline)

- `fit` on data generated from known weights (2,000 rows) recovers each weight within 0.3;
  with zero rows it returns zeros; perfectly separable data stays finite.
- `band_probability` equals brute-force enumeration over all 256 outcomes for 5 random vectors;
  eight 0.7s gives about 0.55.
- `features` returns 12 numbers; the persona flags are right; `in_topic_x_body` and
  `out_topic_x_headline` are right for 6 hand cases.
- Version 0: every prediction is exactly 0.5 and the plan's `mode` is `"default"` with the level
  spread `[1,1,1,2,2,2,3,3]`.
- Planner hard rules hold for 20 random pools; `exclude` is honoured; a level without a clue is
  never chosen; same seed, same plan.
- With weights that say "in-topic is easy, out-of-topic body clues are impossible", the planner
  chooses level 1 for most out-of-topic words and its `band_prob` beats the default plan's.
- `update` adds exactly 24 observations, bumps the version, returns at least one change sentence,
  and counts a never-attempted word as unsolved.
- State round-trips through `save_state` and `load_state` unchanged.
- **The learning test.** Run the whole loop against `sim.py` for 30 seeds and 5 rounds: plan, let
  the simulated personas play, update. Assert that the mean distance from the band in rounds 4 and 5
  is lower than in round 1, and that the mean Brier score of the pre-play predictions falls from
  round 1 to round 5. Print the per-round table; paste it in the handoff. If this test cannot be
  made to pass honestly, do not weaken it: report the numbers and what you tried.

Band distance for one persona: 0 if solved is 5 or 6, else the gap to the nearer edge. For a
puzzle: the sum over the 3 personas.

## Acceptance

```
make test
uv run xword brain-sim --rounds 5 --seeds 30     # distance falls across rounds
```

## Commit batches

1. "Add solvability features and the logistic model with tests"
2. "Add the creator state file and the band probability maths"
3. "Add the planner that aims every persona at 5 or 6"
4. "Add the update step that refits from play and explains what moved"
5. "Add a simulated player and prove the loop improves on it"
6. "Hand off agent 06" (handoff: the simulation table, planner time for 200 layouts, anything about
   the prior you tuned and why)

Then follow section 9 of the contracts.
