# 04 Grid builder

**Goal:** given a pool of 30 to 60 answer words, return many different valid 9x9 layouts of exactly
8 of them, each one already legal under the official checker. Pure algorithm: no model, no network.

**Needs:** 01. **Runs beside:** 03, 05, 06, 10. **Blocks:** 07.

**Owns:** `src/xword/grid/`, `tests/grid/`.

## The rules a layout must meet (from the checker)

- 9x9, letters `A-Z`, `#` for empty.
- Every horizontal or vertical run of 2 or more letters is a word. The grid must contain exactly 8
  runs and they must be the 8 placed words. So a placed word may not create any other run: no word
  may sit directly beside or end-to-end with another unless every touching cell is a real crossing.
- All letters are one connected group; with the rule above this means every word crosses another.
- Words are 3 to 9 letters, all different.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Method | randomised constructive search with backtracking: place a first word, then repeatedly place a word that crosses a letter already on the board | integer programming or SAT (heavy for 8 words), filling a fixed black-square template (needs every cell checked, impossible with news words) |
| Legality test | after each tentative placement run `derive_slots(grid)` from `xword.validate` and require its answers to equal the placed words; this is the checker's own definition, so nothing can drift | hand-written neighbour rules alone (use them only as a fast pre-filter) |
| Word choice | sample the next word by `priority` weight (default 1.0) among words that share a letter with the board | uniform choice |
| Diversity | a layout is kept only if its set of 8 words differs from every kept layout by at least 2 words | many near-copies |
| Speed target | 200 layouts from a 40-word pool in under 10 seconds on this Mac, single thread, pure Python | numpy/numba |
| Score | `score = 2.0 * (crossed letters / total letters) + 0.5 * balance + 0.5 * spread` where balance is `1 - abs(across - down)/8` and spread is (bounding box area / 81) | area alone |
| Minimum quality | every word crosses at least 1 other (the official sample has 7 crossings, the minimum for 8 connected words, so 7 is legal); the score rewards more crossings and loops, it does not require them | rejecting every layout without a loop (too few layouts from news words) |

## Build steps

1. `board.py`: a small mutable 9x9 board with `can_place(word, row, col, direction)`,
   `place`, `remove`, and a fast pre-filter (cells before and after the word are empty or off-board;
   a new letter's side neighbours are empty unless that cell is a crossing with the same letter).
2. `search.py`: the randomised search. Seeded `random.Random(seed)`. Restart when stuck. Try the
   first word in several positions, both directions. Stop at `max_layouts` or `time_budget_s`.
3. `layout.py`: turn a finished board into a `Layout`: grid strings, `placements` from
   `derive_slots` (so ids, rows and cols are the checker's), `crossed` per answer, `score`.
   Return layouts sorted by score, best first.
4. `__init__.py`: export `generate_layouts` with the contract signature. Input words are upper-cased,
   de-duplicated, and anything not matching `^[A-Z]{3,9}$` is ignored. Fewer than 8 usable words
   returns `[]`.
5. `cli.py`: `xword grid WORD WORD ...` prints the best layout as 9 lines plus its slots, for
   debugging.

## Tests (`tests/grid/`, offline)

- For 5 seeds and a fixed 40-word list of real news-like words (mix of lengths 3 to 9), every
  returned layout: has 8 placements; `derive_slots(grid)` answers equal the placement answers;
  wrapping it in a `Puzzle` with dummy clues and sources makes `check_structure` return no errors;
  all letters are connected; no answer repeats.
- Property test (plain loops, no extra library): 30 random pools drawn from a 300-word list; all
  layouts legal as above.
- Same seed gives identical output; different seeds give at least one different layout.
- `priority={"WICKET": 50}` makes `WICKET` appear in most layouts; a word with priority 0 never
  appears.
- Diversity: no two layouts share more than 6 words.
- Speed: 200 layouts from 40 words inside 10 seconds (skip with a marker on CI-slow machines, but
  run it here and paste the time in the handoff).
- Edge cases: 7 words returns `[]`; a pool where no 8 words can connect (all words share no
  letters) returns `[]` within the time budget; words longer than 9 are ignored.
- The official sample's 8 words alone produce at least one legal layout.

## Acceptance

```
make test
uv run xword grid TRAILER WICKET ALBUM BUDGET MEDAL MERGER ACTOR SINGER KOHLI SENSEX
```

## Commit batches

1. "Add the crossword board with placement rules and tests"
2. "Add the randomised layout search with seeds and priorities"
3. "Score and diversify layouts, and add the grid command"
4. "Hand off agent 04" (handoff: measured speed, layouts per second, average crossings)

Then follow section 9 of the contracts.
