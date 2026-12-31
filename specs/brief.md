# The assignment, restated

Source: "Build a crossword engine that learns", dubdub, AI Engineer (Intern - Content Engine).
This file is the brief in our own words plus every rule the official checker enforces.
The checker (`assignment/check_puzzle.py`) and the sample (`assignment/sample_puzzle.json`) are the
final word. Never edit either file.

## What must exist

1. **Creator agent.** Turns one day's news into a crossword: 9x9 grid, exactly 8 words, all
   connected, every clue and answer taken from that day's news. It improves itself automatically.
2. **Player agent.** Plays every puzzle as three personas. All three play the same puzzle.

   | Persona | Reads full articles on | Everything else | Gives up after |
   |---|---|---|---|
   | `sports_fan` | cricket, football, other sports | headlines only | 3 misses in a row |
   | `entertainment_fan` | films, music, celebrities | headlines only | 4 misses in a row |
   | `current_affairs_fan` | politics, business, tech | headlines only | 6 misses in a row |

   The player has no memory between puzzles, never changes, and never sees the answers.
3. **Target.** Each persona solves 5 or 6 of the 8 words. Fewer is too hard, more is too easy.
4. **Self-improvement loop.** 5 rounds, each on a different day's news. After each round the creator,
   on its own: reads how each persona played, works out what to change, updates itself, creates the
   next puzzle. One command runs all 5 rounds. No hand edits to prompts, code or settings between
   rounds.
5. **Final run.** The final creator runs on 3 days of news it has not seen, including the day before
   submission. Those 3 puzzles are submitted.

## What the reviewers look at

- How the creator works and how it improves itself.
- Which tools, models and algorithms were chosen, and why.
- Whether the improvement is real.
- Whether they would enjoy playing the puzzles.

## What is sent

1. Repo link with steps to run.
2. 3 puzzle JSON files from the final run, including how each persona played.
3. Improvement log, written by the code: one entry per round with words solved per persona and what
   the creator changed.
4. One page: key choices, what was rejected, what the creator learned, whether it improved, where the
   player is unlike a real person.

Email subject, exactly: `Crossword Assignment - Your Full Name`. Every puzzle file must pass
`python check_puzzle.py file.json`. Files that fail are not reviewed.

## Puzzle file format

Same keys as `assignment/sample_puzzle.json`, nothing renamed:

- `puzzle_id`: `final-1`, `final-2`, `final-3` for the submitted files.
- `news_date`: `YYYY-MM-DD`, the day the news comes from.
- `grid`: 9 strings of 9 characters, `A-Z` or `#` (empty cell).
- `words[]`: `id`, `direction` (`across`/`down`), `row`, `col` (1-based start), `answer`, `clue`,
  `topic` (`sports`/`entertainment`/`current_affairs`/`other`),
  `source` {`title`, `url`, `published_date`}.
- `plays[]`: `persona`, `attempts[]` of {`word`, `guess`}, `gave_up`, `words_solved`.

## Rules the checker enforces (read from its code)

1. Grid is exactly 9 rows of 9 characters matching `[A-Z#]`.
2. **Every horizontal or vertical run of 2 or more letters is a word and must be listed.** So two
   letters may only touch if they belong to a listed word. There must be exactly 8 runs, and they
   must equal the 8 listed words in `direction`, `row`, `col` and `answer`.
3. Ids use standard crossword numbering: scan rows top to bottom, left to right; a cell that starts
   an across run or a down run gets the next number; a cell that starts both shares one number
   (`3A` and `3D`).
4. Ids are unique, answers are unique, every answer has at least 3 letters.
5. All letter cells form one 4-connected group.
6. **Clue leak rule:** lower-case the clue, delete every character that is not `a-z`, and the result
   must not contain the lower-cased answer. This spans word boundaries: the clue "Past art sale"
   leaks `START` because it collapses to `pastartsale`.
7. `source.url` starts with `http`; `source.published_date` equals `news_date` for every word.
8. `topic` is one of the four allowed values. `puzzle_id` is not empty.
9. `plays` has exactly one entry per persona.
10. Attempts are read in order. A guess counts only if it equals the answer exactly (capitals).
    A correct guess resets the miss streak; anything else, including `""`, adds one.
    No attempt may follow the moment the streak reaches the persona's limit.
    A word may be attempted more than once.
11. `gave_up` must equal "final streak is at or above the limit".
    `words_solved` must equal the number of distinct words guessed correctly.

## Dates for this build

All dates are Indian Standard Time.

- Validation days (never trained on, used to prove improvement): 2026-12-21, 22, 23.
- Training days (the 5 rounds): 2026-12-24, 25, 26, 27, 28.
- Final days: the three days ending the day before submission. Submitting on 2027-01-01 means
  2026-12-29, 30, 31. Submitting on 2027-01-02 means 2026-12-30, 31 and 2027-01-01.
