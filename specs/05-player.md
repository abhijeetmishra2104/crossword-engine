# 05 The player

**Goal:** one fixed solver that plays a puzzle as a given persona: it reads only what that persona
reads, never sees an answer, learns right or wrong from the referee, uses crossing letters, and
stops when the persona would give up. The same code plays every round and never changes.

**Needs:** 01, 02. **Runs beside:** 03, 04, 06, 10. **Blocks:** 08.

**Owns:** `src/xword/player/`, `tests/player/`.

## Hard limits (rule 4 of `CLAUDE.md`)

- Nothing under `src/xword/player/` imports `xword.content`, `xword.brain`, `xword.loop`,
  `xword.evals` or `xword.news`. Inputs arrive only through `play(...)`.
- No file, global or cache written by the player may carry information from one puzzle to the next.
  (The model client's request cache is fine: it returns the same text the model would.)
- No knob of the player is read from creator state. Its constants live in `player/constants.py`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Kind of solver | retrieval plus the open model: find the persona's most relevant reading for a clue, ask the model for answers that fit the letter pattern | a pure keyword matcher (cannot use general knowledge or wordplay), a model with no reading (ignores the persona) |
| What a persona knows | its `Doc` list only: headlines of every article, full text for its own topic, plus the model's ordinary general knowledge. The model's training ends before these news days, so news facts can only come from the reading | giving every persona everything |
| Retrieval | BM25 written in-repo (about 40 lines), over chunks: each headline is a chunk; each readable body is split into chunks of about 100 words with the headline prefixed. Top 6 chunks per clue | embeddings (a model download, and nondeterminism) |
| Feedback | the referee says right or wrong after each guess; right letters become known letters of crossing words | a player that never learns whether it was right (then "misses in a row" could not exist) |
| Order of play | most confident word first, recomputed after every right answer | grid order |
| Retries | a word may be tried a second time only after it gained at least one new known letter; never more than 2 tries per word; never the same guess twice | unlimited retries |
| No idea | when no candidate fits, the word is left for last and submitted as `""` (a miss), as in the official sample | skipping it silently |
| Model settings | temperature 0, seed 0, `max_tokens` 200, JSON schema output | sampling |
| Guess threshold | guess if the best fitting candidate has confidence of 25 or more out of 100; below that, treat as no idea | always guessing (unlike a person, and floods the streak) |

## How one game runs

```
build the BM25 index from docs
state: known letters (from right answers), tries per word, guesses already made per word
repeat:
    for every unsolved word whose pattern changed since it was last asked (all words at start):
        ask the model (batched with llm.map_json)            -> up to 3 candidates with confidence
        keep candidates that are A-Z, the right length, match the known letters, not tried before
    choose the eligible word with the highest confidence
        (eligible: 0 tries, or 1 try and new letters since)
    if no word has a candidate at or above the threshold:
        submit "" for each word with 0 tries, in id order, until the referee says the game is over
        stop
    right = submit(word, guess)
    if right: write its letters into the crossing words' patterns
    if is_over(): stop
```

Each `submit` adds a `TraceStep`. `play` returns the `PlayTrace` with `fingerprint()`.

## The prompt (`player/prompts.py`)

System: "You are solving a news crossword. You know only what is in your reading notes, plus
ordinary general knowledge. You have not seen any other news. Answer with single words in capital
letters and no spaces."

User, per word: the clue; the length; the pattern with `_` for unknown letters; the reading notes
(the 6 chunks, each marked `HEADLINE` or `ARTICLE`); words already tried and wrong; then: "Give up
to 3 candidate answers that fit the pattern exactly, best first, each with a confidence from 0 to
100 that it is right. If the notes do not point to an answer, give your best general-knowledge
guess with a low confidence, or no candidates."

Schema: `{"candidates": [{"answer": string, "confidence": number}]}` with at most 3 items.

`fingerprint()` is the sha256 of the bytes of every `.py` file in `src/xword/player/`, sorted by name.

## Build steps

1. `bm25.py` and `chunks.py` with tests.
2. `prompts.py`, `constants.py`.
3. `solver.py`: `propose()` (one model call per word, batched) and the game loop above.
4. `__init__.py`: export `play` and `fingerprint` with the contract signatures.
5. `cli.py`: `xword play PUZZLE.json --date D [--persona P]` loads a full puzzle, builds the referee,
   plays, prints each step and the final `Play`. It needs `xword.news`; import it inside the command
   function and fall back to `--news-file` (a `NewsDay` JSON such as a fixture) so the player package
   itself never imports news.
6. Live tuning (one sitting, time-box 30 minutes, allowance in section 10 of the contracts; run
   `uv run xword budget` before and after): write 8 clues by hand for the fixture day
   (`fixtures/news/2099-01-01.json`) as a full puzzle saved at `tests/player/fixture_puzzle.json`,
   each with a known answer, mixing headline and body facts, and check that each persona
   solves the ones it should and misses the ones it should. Fix prompt wording, not thresholds, first.
   After this point the player is frozen. Record the fingerprint in the handoff.

## Tests (`tests/player/`)

Offline, with `FakeLLM` handlers that answer from a small table:

- BM25 ranks the chunk containing the clue's rare word first; headline-only docs produce one chunk.
- A persona's index contains no body text of other topics.
- Candidates of the wrong length, breaking the pattern, with non-letters, or already tried are dropped.
- Order: the highest-confidence word is tried first.
- Crossing letters: after a right answer, the next prompt for a crossing word contains the new
  pattern (inspect the fake's received messages).
- Retry: a word missed once is tried again only after a new letter arrives, and at most twice.
- Give up: with a fake that knows nothing, the sports fan submits exactly 3 `""` guesses and stops;
  the current affairs fan submits 6. The referee's `Play` then passes `check_full` inside the
  sample puzzle.
- A fake that knows everything solves 8 with 8 attempts.
- Sealing: a test walks the import graph of `xword.player` (parse the files with `ast`) and fails on
  any import of `xword.content`, `xword.brain`, `xword.loop`, `xword.evals`, `xword.news`.
- No memory: playing puzzle A then B gives the same trace for B as playing B alone.
- The prompt text never contains any answer of the puzzle unless it is a letter pattern already won
  (assert on the fake's received messages for a puzzle where nothing is solved).
- `fingerprint()` is stable across calls and changes when a byte of a player file changes
  (test on a temporary copy).

Live (marked `live`): the hand-made fixture puzzle from step 6; the sports fan solves every sports
body clue and no entertainment body clue; two runs give identical traces.

## Acceptance

```
make test
uv run pytest -q -m live tests/player          # needs the model endpoint
uv run xword play tests/player/fixture_puzzle.json --news-file fixtures/news/2099-01-01.json
```

## Commit batches

1. "Add BM25 retrieval over a persona's reading with tests"
2. "Add the player's prompt, candidate filtering and constants"
3. "Add the game loop with crossing letters, retries and giving up"
4. "Seal the player with import, memory and fingerprint tests"
5. "Add the play command and the live fixture puzzle"
6. "Hand off agent 05" (handoff: fingerprint, live results per persona, model calls per game, ways
   the player is unlike a person that you noticed; spec 09 needs that list)

Then follow section 9 of the contracts.
