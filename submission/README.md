# Submission: a crossword engine that learns

Repo, with steps to run: https://github.com/abhijeetmishra2104/crossword-engine

| File | What it is |
|---|---|
| `final-1.json`, `final-2.json`, `final-3.json` | the three final puzzles, one per unseen news day, with how each persona played |
| `improvement_log.md` | the log the code wrote: one entry per training round, with words solved and what the creator changed |
| `improvement_log.json` | the same log as data |
| `one_page.md` | key choices, what was rejected, what the creator learned, whether it improved |

Check the puzzles from the repo root:

    python assignment/check_puzzle.py submission/final-1.json submission/final-2.json submission/final-3.json
