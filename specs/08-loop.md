# 08 The self-improvement loop

**Goal:** wire everything into the thing the assignment asks for. `make train` runs 5 rounds on 5
days with no human in between: create, play as three personas, read the plays, update the creator,
write the improvement log. `make final` runs the frozen creator on 3 unseen days. `make demo` shows
the whole loop offline in seconds.

**Needs:** 01 to 07. **Blocks:** 09.

**Owns:** `src/xword/loop/`, `tests/loop/`, `outputs/rounds/`, `outputs/state/`,
`outputs/improvement_log.json`, `outputs/improvement_log.md`, `outputs/final/`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| What changes between rounds | only `outputs/state/creator_vN.json` (model weights, observations, playbook), written by code | editing prompts, code or settings |
| What the update reads | the round's `Puzzle` with `plays`, and the creator's `WordMeta` | player traces, extra games, pre-testing |
| Reflection | one model call after each round proposes at most 3 playbook edits, each citing word ids from that round; code validates and applies them | free-form prompt rewriting |
| Playbook limits | at most 8 rules, each at most 30 words; an edit without valid evidence ids is discarded; if the call fails the playbook is unchanged and the log says so | unbounded growth |
| A bad clue at build time | if `verify_clues` reports a problem, replan with that answer excluded; up to 5 replans, then take the plan with the fewest problems and log it | publishing a known-bad clue silently |
| Final run | state is loaded read-only; no update, no reflection | learning on the final days |
| Seeds | round N uses seed N; final puzzle K uses seed 100 + K | unseeded randomness |
| Player proof | every round records `player.fingerprint()`; training fails loudly if it differs between rounds | trusting it |

## One round (`run_round`)

```
day      = news.load_day(date)
cands    = content.mine_candidates(day, creator_llm)
cands    = content.write_clues(cands, day, [r.text for r in state.playbook], creator_llm)
layouts  = union of grid.generate_layouts(answers, seed=s, priority=p) for 3 priority maps:
             uniform; salience-weighted; salience-weighted with the scarcest main topic boosted x3
plan     = brain.plan(state, cands, layouts, seed)          # replan loop around verify_clues
puzzle   = content.assemble(puzzle_id, day, plan.layout, plan.levels, cands)
for persona in sports_fan, entertainment_fan, current_affairs_fan:
    referee = Referee(puzzle, persona)
    trace   = player.play(public_view(puzzle), readable(day, persona), persona,
                          referee.submit, lambda: referee.over, player_llm)
    puzzle.plays.append(referee.play())
assert check_full(puzzle) == []                              # never save a failing file
save puzzle, metas (+ the plan's predictions), traces
if learn:
    new_state, model_changes = brain.update(state, round_no, plan.metas, puzzle.plays)
    new_state, playbook_changes, diagnosis = reflect(new_state, puzzle, plan.metas, creator_llm)
    append the improvement log entry; save new_state
```

The three personas play one after another on separate referees; nothing is shared between them.

## Reflection (`loop/reflect.py`)

Input to the model: for each of the 8 words: id, answer, clue, level, topic, in_headline, kind; for
each persona: solved or not and the guesses it made for that word, in order; whether the persona
gave up; the current playbook with rule ids. Nothing from the traces.

Ask for JSON: `{"diagnosis": string (at most 60 words), "edits": [{"op": "add"|"replace"|"remove",
"rule_id": string|null, "text": string|null, "evidence": [word ids]}]}`.

Guidance in the prompt: rules are about how to write clues (what made a clue too easy for readers
who only saw headlines, too hard for readers of the full article, or ambiguous because a wrong guess
fitted); do not write rules about topic mix or level counts, the statistical model handles those;
prefer replacing a rule over adding a near-duplicate.

## Improvement log

`outputs/improvement_log.json` is a list, one entry per round:

```json
{
  "round": 1, "news_date": "2026-12-24", "puzzle_id": "round-1",
  "creator_version_before": 0, "creator_version_after": 1,
  "plan_mode": "default",
  "solved": {"sports_fan": 7, "entertainment_fan": 4, "current_affairs_fan": 8},
  "gave_up": {"sports_fan": false, "entertainment_fan": true, "current_affairs_fan": false},
  "predicted_solved": {"sports_fan": 4.0, "entertainment_fan": 4.0, "current_affairs_fan": 4.0},
  "band_distance": 4,
  "diagnosis": "...",
  "changes": {
    "model": ["A level-2 clue outside the persona's topic: 50% to 21% chance of being solved.", "..."],
    "playbook": [{"op": "add", "rule_id": "r1", "text": "...", "evidence": ["3A", "5D"]}],
    "next_plan": "what the planner will now do differently, from brain.explain.table"
  },
  "player_fingerprint": "..."
}
```

`outputs/improvement_log.md` is rendered from it: a summary table (round, date, three solved
counts, band distance, predicted vs actual) and one short section per round with the diagnosis and
the changes. The numbers in this file come from the code and are never edited by hand.

## Commands (`loop/cli.py`)

- `xword train [--dates ...] [--fresh]`: starts from `initial_state()`, runs the 5 rounds, writes
  `outputs/rounds/round-N.{json,meta.json,trace.json}`, `outputs/state/creator_v0..v5.json` and the
  log. `--fresh` deletes those outputs first; without it, rounds already complete are skipped so a
  crash can resume. Prints one line per round.
- `xword final [--dates D1 D2 D3]`: loads `creator_v5.json`, writes `outputs/final/final-K.json`
  (and meta, trace). Default dates: the three complete IST days before today. Refuses dates that
  overlap the training or validation days.
- `xword demo`: the same `train` code path with the fixture days repeated 5 times, a scripted fake
  creator model and the simulated player from `xword.brain.sim`, writing to a temporary folder and
  printing the log table. No network, no GPU, under 10 seconds.

## Build steps

1. `round.py` (`run_round`, `RoundResult`), with the replan loop.
2. `reflect.py` and its prompt; `log.py` (entry building and Markdown rendering).
3. `train.py`, `final.py`, `cli.py`, resume logic.
4. `demo.py` with the scripted fakes.
5. **Live run.** `make budget`, then `make fetch && make train`. Expect about 5 to 10 minutes of GPU
   with a warm cache; your allowance is in section 10 of the contracts. If `BudgetExceeded` stops
   the run, it resumes where it stopped (rounds already saved are skipped) once the credit renews. Read all 5 puzzles and the log. If a round crashes, fix the code and rerun with `--fresh`:
   that is fixing a bug, not tuning between rounds. Do not hand-edit state, prompts or outputs to
   make numbers look better. If the creator does not improve, report that plainly in the handoff
   with your reading of why; spec 09 and the owner decide what to do.
6. Commit the real outputs of the last clean `--fresh` run.

## Tests (`tests/loop/`)

Offline with fakes (scripted creator model, `brain.sim` player or a `FakeLLM` player):

- `run_round` on a fixture day returns a puzzle for which `check_full` is empty, with 3 plays.
- A round with `learn=True` raises the state version by 1 and adds 24 observations; with
  `learn=False` the state object is unchanged (deep-compare).
- The update path never touches traces: run a round with the trace objects replaced by a class that
  raises on any attribute access after play, and the update still succeeds.
- Reflection: valid edits are applied; an edit citing an unknown word id is dropped; a 9th rule is
  refused; a 40-word rule is refused; an invalid JSON reply leaves the playbook unchanged and logs
  "no playbook change".
- Replan: when the fake verifier rejects one answer, the final puzzle does not contain it.
- `train` on 5 fixture rounds writes 5 puzzle files that pass the official checker, 6 state files,
  and a log with 5 entries whose `solved` equals each file's `words_solved`; rerunning without
  `--fresh` does no work; the player fingerprint is identical in all entries.
- `final` writes `final-1..3` with those exact `puzzle_id`s, does not write any state file, and
  refuses a training date.
- The Markdown log contains every number in the JSON log.
- `xword demo` exits 0.

Live (marked `live`): one full `run_round` on 2026-12-24 passes `check_full`.

## Acceptance

```
make test && make demo
make fetch && make train                 # 5 lines, one per round
uv run xword check outputs/rounds/*.json # 5 x PASS
cat outputs/improvement_log.md
```

## Commit batches

1. "Add one full round: create, play three personas, check, save"
2. "Add the reflection step that edits the clue playbook from play"
3. "Add the improvement log in JSON and Markdown"
4. "Add the train and final commands with resume"
5. "Add the offline demo of the whole loop"
6. "Add the outputs of the first full training run"
7. "Hand off agent 08" (handoff: the log table, minutes and dollars per full run, honest reading of
   whether it improved, the worst clue you saw)

Then follow section 9 of the contracts.
