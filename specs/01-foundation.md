# 01 Foundation

**Goal:** the skeleton every other agent builds on: project setup, the shared types, the model
client with a cache and a fake, the checker wrapper, the referee, persona reading, made-up news for
offline tests, the command entry point and the Makefile.

**Needs:** nothing. **Runs beside:** 02. **Blocks:** everything else, so finish this first and fast.

**Owns:** `pyproject.toml`, `uv.lock`, `.python-version`, `Makefile`, `.env.example`, `README.md`
(a 10-line placeholder; spec 09 writes the real one), `src/xword/{__init__,types,config,llm,budget,validate,
referee,personas,cli}.py`, `fixtures/`, `tests/conftest.py`, `tests/foundation/`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Python | 3.12 pinned with `uv python pin 3.12` (the Mac's system Python is 3.15, too new for some wheels) | system Python |
| Dependencies | `httpx`, `pydantic>=2`, `numpy`, `trafilatura`; dev group: `pytest`, `modal` | OpenAI SDK, LangChain, typer |
| CLI | standard-library `argparse` with subcommands | click/typer (one more dependency) |
| Model client | `httpx` POST to `{LLM_BASE_URL}/chat/completions` | provider SDKs |
| Structured output | `response_format = {"type": "json_schema", "json_schema": {"name": "out", "schema": ..., "strict": true}}`; on a parse failure retry once with the error appended, then raise `LLMError` | free-text parsing |
| Cache | SQLite at `$XWORD_CACHE_DIR/llm.sqlite`, key = sha256 of the JSON of `[model, messages, max_tokens, temperature, seed, json_schema]`, value = response text; thread-safe; `XWORD_NO_CACHE=1` bypasses | no cache (reruns would cost GPU time and drift) |
| Concurrency | `map_json` uses a thread pool of `XWORD_CONCURRENCY` (default 8), keeps input order, returns `None` for a request that failed twice | asyncio (harder for other agents to call) |
| Retries | 3 tries on timeout/5xx/429 with 2, 8, 30 second waits; request timeout 180 s (the first call may wait for a cold GPU) | failing fast |
| Checker reuse | import `check` from `assignment/check_puzzle.py` by file path with `importlib`; never copy its logic for the full check | re-implementing the checker |

## Build steps

1. **Project.** `uv init --package`, name `xword`, `src/` layout, script entry `xword = "xword.cli:main"`.
   Pytest config: `testpaths = ["tests"]`, marker `live`, default `-m "not live"`.
2. **`types.py`.** Copy section 5 of `specs/shared/contracts.md` exactly. Add validators:
   `Candidate.answer` matches `^[A-Z]{3,9}$`; `Layout.grid` is 9x9.
3. **`config.py`.** `Settings` (pydantic) with the variables in contracts section 4, read in the
   stated order. `get_settings()` is cached. Dates parse to lists of `YYYY-MM-DD`. Timezone constant
   `Asia/Kolkata`.
4. **`llm.py`.** `HttpLLM` (implements the protocol), `FakeLLM`, `LLMError`, `get_llm(role)`.
   `get_llm` raises a clear error naming the three variables if they are unset. `FakeLLM` calls its
   handler and JSON-encodes dict results; it also counts calls (`.calls`).
4b. **`budget.py`** (section 10 of the contracts; this is the hard $30 cap, treat it as safety code).
   - `modal_spend() -> float | None`: for each month from 2026-12 to the current UTC month, runs
     `modal billing summary --for YYYY-MM` as a subprocess (environment `MODAL_PROFILE` from
     settings, 20 s timeout), reads the number after "Metered Cost:" and sums them. Result cached
     with its timestamp in `$XWORD_CACHE_DIR/modal_spend.json` for 10 minutes. Any failure returns
     `None`.
   - `record(start, end)`: appends one JSON line to `$XWORD_CACHE_DIR/gpu_ledger.jsonl` (open in
     append mode; one `write` call per line so parallel worktrees do not interleave).
   - `local_estimate(since: float) -> float`: intervals after `since`, merged when less than 180 s
     apart, each stretch extended by 180 s tail and 120 s cold start, hours times
     `XWORD_GPU_USD_PER_HOUR`.
   - `spent()`, `remaining()`, `check()` as in the contracts. Months are UTC.
     `check()` prints a one-line warning to stderr when less than $1 remains.
   - `HttpLLM` calls `check()` before each live request and `record()` after it (cache hits skip
     both). `map_json` checks once per batch and stops submitting new requests once `check()` raises.
   - CLI: `xword budget` prints Modal's figure, the local estimate, the total, the stop line and
     what remains. Makefile target `budget`.
5. **`validate.py`.**
   - `clue_leaks(answer, clue)`: exactly `answer.lower() in re.sub(r"[^a-z]", "", clue.lower())`.
   - `derive_slots(grid)`: same scan as the checker; returns `Placement`s in id order.
   - `check_structure(puzzle)`: grid shape, 8 slots equal the 8 words, unique ids and answers,
     length >= 3, connected, clue leak, topic, url, published_date, puzzle_id.
   - `check_full(puzzle)`: `check(puzzle.model_dump())` from the official file, exceptions turned into
     a one-item error list the way the official `__main__` does.
6. **`personas.py`.** `PERSONAS` with topics `sports`, `entertainment`, `current_affairs` and limits
   3, 4, 6. `readable(day, persona)` per contracts section 7.
7. **`referee.py`.** `public_view` strips answers, topics and sources and builds the mask.
   `Referee.submit` upper-cases and strips the guess, appends the attempt, updates streak and solved
   set, returns right/wrong, raises `GameOver` if called when over. `play()` returns the `Play` with
   `gave_up = streak >= limit`.
8. **`cli.py`.** `main()` builds the parser, then for each name in
   `news, grid, player, brain, content, loop, evals, web` tries `importlib.import_module(f"xword.{name}.cli")`
   and calls `register(subparsers)`; missing modules are skipped silently. Built-in command:
   `xword check FILE...` runs `check_full` and exits non-zero on failure.
9. **`Makefile`** with every target named in `CLAUDE.md`, written now so nobody edits it later:
   ```
   setup:    uv sync
   test:     uv run pytest -q
   demo:     uv run xword demo
   llm-up:   uv run modal deploy infra/modal_llm.py
   llm-down: uv run modal app stop crossword-llm
   budget:   uv run xword budget
   fetch:    uv run xword fetch
   train:    uv run xword train
   final:    uv run xword final
   eval:     uv run xword eval
   all:      fetch train final eval, then uv run xword check outputs/final/*.json
   ```
10. **Fixtures.** `fixtures/news/2099-01-01.json` and `2099-01-02.json`: two made-up `NewsDay`s,
    12 articles each (4 sports, 4 entertainment, 3 current affairs, 1 other), bodies 80 to 150 words,
    clearly invented names and places, urls under `https://example.com/`. `fixtures/puzzle_valid.json`:
    a copy of the official sample. Add `tests/conftest.py` fixtures `news_day`, `sample_puzzle`.
11. **`.env.example`** listing the variables with comments, including the Ollama alternative
    (`LLM_BASE_URL=http://localhost:11434/v1`).

## Tests (`tests/foundation/`, all offline)

- `test_types.py`: the official sample loads into `Puzzle` and dumps back to an equal dict; a bad
  answer (`"ab"`, `"KOHLI2"`) is rejected.
- `test_validate.py`: `check_full(sample)` is empty; `derive_slots(sample.grid)` equals the sample's
  ids, rows, cols, answers; `clue_leaks("START", "Past art sale")` is true and
  `clue_leaks("WICKET", "It fell on the last ball")` is false; breaking each rule in turn (two
  letters touching, 7 words, duplicate answer, disconnected word, wrong date, leaking clue) makes
  `check_structure` report it; for 6 mutated puzzles `check_structure` and the official checker agree
  on pass/fail.
- `test_referee.py`: replaying each persona's attempts from the sample gives the same `Play`;
  the sports fan is over after 3 misses and a further `submit` raises; `""` is a miss; a lower-case
  right guess counts; `public_view` JSON contains none of the 8 answers and no `topic` or `source`.
- `test_personas.py`: sports fan gets text for sports articles only, titles for all.
- `test_llm.py`: with `httpx.MockTransport`: second identical call is served from cache (one HTTP
  call); a 500 then 200 succeeds; invalid JSON is retried once then raises; `map_json` keeps order
  and returns `None` for the failed item; `FakeLLM` round-trips a dict.
- `test_budget.py` (the `modal` subprocess and the clock are faked): "Metered Cost: 26.46" parses
  to 26.46; two requests 60 s apart make one stretch and two requests an hour apart make two; one
  10-minute stretch at $1.10 an hour costs (600 + 180 + 120) / 3600 x 1.10; December's 9.00 and
  January's 4.00 sum to 13.00 (a new month does not reset the total); `spent` adds the local
  estimate since the Modal reading and ignores ledger lines older than it; `check()` raises at 28.50
  and passes at 28.49; the subprocess is started with `MODAL_PROFILE=mishrabhijeet2104`; with Modal
  unreadable the local estimate alone is used;
  `check()` does nothing for `http://localhost:11434/v1`; `HttpLLM` makes no HTTP call when
  `check()` raises, but still serves a cached answer.
- `test_cli.py`: `xword check fixtures/puzzle_valid.json` exits 0; a broken copy exits 1.

## Acceptance

```
make setup && make test                      # all green
uv run xword check assignment/sample_puzzle.json   # PASS
uv run python -c "import xword.player" ; echo $?   # 1 is fine: the package does not exist yet
```

## Commit batches

1. "Set up the Python project, Makefile and settings"
2. "Add the shared data types"
3. "Add the checker wrapper and crossword numbering with tests"
4. "Add the referee and persona reading with tests"
5. "Add the model client with cache, retries and a fake"
5b. "Add the spending guard that stops live calls before the Modal credit runs out"
6. "Add made-up news fixtures and the command entry point"
7. "Hand off agent 01"

Then follow section 9 of the contracts (handoff, push, pull request).
