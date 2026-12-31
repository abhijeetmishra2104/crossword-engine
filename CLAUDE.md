# Crossword engine that learns

Two agents: a creator that turns one day's Indian news into a 9x9, 8-word crossword and improves
itself from play results, and a fixed player that solves each puzzle as three personas.
The brief is in `specs/brief.md`. The design every agent builds to is `specs/shared/contracts.md`.

## How this repo is built

Each numbered file in `specs/` is one agent's whole job. `./specs/run.sh NN` starts that agent in its
own worktree and branch (`agent/NN`). The agent builds, tests, writes `specs/handoff/NN.md`, pushes
and opens a pull request. The owner merges with `./specs/run.sh merge NN`.

## Rules that are never broken

1. **Zero cost, and a hard cap.** No paid API, subscription or trial. Do not sign up for anything.
   The only compute that costs anything is the Modal GPU that serves the open model, paid from the
   $30 of free credit on the Modal workspace `mishrabhijeet2104`. That $30 is the absolute ceiling
   for the whole project, start to finish: the code stops itself at $28.50 (`xword.budget`,
   section 10 of the contracts) and Modal itself is set to stop at $29.50 with a $0 spend limit.
   Every `modal` command runs against that workspace and no other. Before any step that calls the live model run
   `uv run xword budget` and obey it. Never set `min_containers` above 0, never use a GPU other than
   L4 or A10G, never raise `max_containers` above 1, never raise or bypass the stop line.
2. **Commits are the owner's.** The global git identity is already correct. Never add
   `Co-Authored-By`, "Generated with" or any AI credit to a commit, pull request or file.
3. **Commit in batches.** Several commits per spec, each one a finished slice with its tests
   passing. Each spec lists its batches. Never one giant commit, never a commit per file.
   Messages are one plain sentence in the imperative: "Add the miss-streak referee and its tests".
4. **The player is sealed.** Code under `src/xword/player/` must not import `xword.content`,
   `xword.brain`, `xword.loop` or `xword.evals`. The player receives a `PublicPuzzle` (no answers,
   topics or sources) and learns right or wrong only through the referee. It has no state that
   outlives one puzzle. Nothing may change the player between rounds.
5. **The creator learns only from play.** The learning code may read a puzzle's `plays` and the
   creator's own notes about that puzzle. It must never read player traces, call the player, or
   test a puzzle on the player before publishing it.
6. **No hands between rounds.** Everything that changes between rounds is written by code into the
   creator state file. Nobody edits prompts, code or settings in the middle of a run.
7. **The official checker decides.** `assignment/check_puzzle.py` and `assignment/sample_puzzle.json`
   are never edited. Every puzzle file the code writes must pass the checker before it is saved.
8. **Shared types are frozen.** After spec 01 merges, `src/xword/types.py` and the function
   signatures in `specs/shared/contracts.md` change only by the change rule in that file.
9. **Stay in your lane.** Each spec lists the paths it owns. Do not edit files another spec owns.
10. **No secrets and no article bodies in git.** `.env`, API keys and fetched article text stay out.
    Headlines, links and dates may be committed.
11. **Report honestly.** If a test fails or a number is bad, say so in the handoff. The improvement
    log and write-up must show the numbers the code produced, including the bad ones.

## Commands

```
make setup      # install Python 3.12 and dependencies with uv
make test       # offline tests, no network, no GPU
make demo       # whole loop on made-up news with a fake model, a few seconds
make llm-up     # deploy the model on Modal        make llm-down   # stop it
make budget     # Modal dollars used this month and what is left before the stop line
make fetch      # download and cache the news days
make train      # the 5 rounds, one command
make final      # 3 final puzzles from the frozen creator
make eval       # before/after comparison on days never trained on
make all        # fetch + train + final + eval + checker on every output
```

## Code style

Python 3.12, `uv`, `src/` layout, type hints everywhere, pydantic v2 models for data that crosses a
module boundary, small pure functions, `pytest`. Prompts live in a `prompts.py` beside the code that
uses them. No notebooks. Tests that need the network or the GPU are marked `@pytest.mark.live` and
are skipped by `make test`.
