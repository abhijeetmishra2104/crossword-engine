# Build plan

Ten agents build the project. Each spec file is one agent's whole job: the decisions are already
made, the tests are listed, the commit batches are listed.

## Start an agent

```
./specs/run.sh 01            # opens Claude Code in its own folder and branch, with the job loaded
./specs/run.sh status        # merged / in progress / ready / waiting
./specs/run.sh merge 01      # runs the offline tests, merges its pull request into main
```

Each agent works in `../crossword-engine-worktrees/NN` on branch `agent/NN`, so several can run at
once in separate terminal tabs. An agent ends by opening a pull request. Merge it, then the agents
that were waiting on it become `ready`.

To let agents run without asking permission for each command:
`CLAUDE_FLAGS="--permission-mode acceptEdits" ./specs/run.sh 01`

## Order

| Wave | Run together | Needs | What you get |
|---|---|---|---|
| 0 | `00-owner-setup.md` (you, 5 minutes) | | Modal spend is capped |
| 1 | **01** foundation, **02** model server | nothing | shared types, model client, referee, a live model |
| 2 | **03** news, **04** grid, **05** player, **06** brain, **10** play page | 01 (05 also needs 02) | the four independent parts |
| 3 | **07** content | 01 02 03 04 | answers and clues from real news |
| 4 | **08** loop | 01 to 07 | `make train` runs the 5 rounds |
| 5 | **09** evaluation and submission | 01 to 08 | proof of improvement, final 3 puzzles, write-up |

Spec 10 is optional. Start it only if wave 2 has a free terminal; nothing waits on it.

## Clock (36 hours, started 31 December about noon IST)

| When | Goal |
|---|---|
| 31 Dec, afternoon | waves 1 and 2 merged |
| 31 Dec, evening | 07 merged, 08 running |
| 31 Dec, night | 08 merged: five real rounds done, improvement log exists |
| 1 Jan, after midnight IST | 31 December's news is complete and can be fetched |
| 1 Jan, morning | 09: evaluation, final run on 29, 30, 31 December, checker passes |
| 1 Jan, afternoon | read the one page, play the three puzzles yourself, make the repo public, send the email |

**Modal credit shapes the clock.** Only about $3.50 of December's credit is left, enough for
roughly two hours of GPU today: the model smoke test, the player's live tuning, the clue quality
pass and one training run, each done in one sitting. Everything else today is built against the
fake model. The evaluation, the submitted run and any reruns happen on 1 January on the renewed
$30. If the guard stops a live step today, merge the agent anyway when its offline tests pass and
rerun the live step in the morning.

If one agent falls behind, the cuts in order are: spec 10, the second news source in 03, the
playbook reflection in 08 (the model alone still learns), extra seeds in 09.

## Specs

| File | Owns | Rough time |
|---|---|---|
| `01-foundation.md` | project skeleton, types, model client, checker wrapper, referee | 1.5 h |
| `02-llm-serving.md` | open model on Modal, cost guard | 1 h |
| `03-news.md` | one day of Indian news, by date, with topics | 2 h |
| `04-grid.md` | valid 9x9 layouts of 8 words | 1.5 h |
| `05-player.md` | the fixed three-persona player | 2.5 h |
| `06-brain.md` | solvability model, planner, creator state | 2.5 h |
| `07-content.md` | answers, clues at three levels, puzzle assembly | 2.5 h |
| `08-loop.md` | rounds, reflection, `make train`, `make final`, improvement log | 3 h |
| `09-eval-and-submission.md` | before/after proof, final run, README, one page | 3 h |
| `10-play-page.md` | a page where a person can play the puzzles | 1.5 h |
