# Shared contracts

Every agent reads this file. It fixes the design, the data types, the function signatures and who
owns which path, so agents working at the same time fit together without talking.

## 1. The design in one page

```
news day ──► content: mine answers, write clues at 3 levels ──┐
                                                              ▼
creator state (weights + playbook) ──► brain: plan 8 words ◄── grid: valid layouts
                                             │
                                             ▼
                                    puzzle (answers hidden)
                                             │
                    referee ◄──── player x 3 personas (fixed, sealed)
                       │
                       ▼
                 plays (who guessed what, who gave up)
                       │
                       ▼
        brain: refit solvability model ─┐
        loop: reflect, edit playbook  ──┴──► next creator state + improvement log entry
```

**How the creator improves.** It keeps two things in a state file and rewrites both after every
round, using only the `plays`:

1. **A solvability model**: a small Bayesian logistic regression that predicts, for each persona and
   each word, the chance it gets solved, from features the creator controls (is the word in the
   persona's topic, is the answer in a headline, clue level 1/2/3, proper noun or common word, share
   of crossed letters, length). It starts knowing nothing (every chance is 50%). Each round adds 24
   labelled examples (3 personas x 8 words) and the model is refit.
2. **A clue playbook**: up to 8 short rules for the clue writer, edited by an LLM reflection step
   that reads the guesses (wrong guesses show ambiguous clues) and must cite the words it learned
   from.

The next puzzle is then **planned against the model**: among hundreds of valid grids and all clue
level choices, pick the one that makes "every persona solves 5 or 6" most likely.

**Rejected:** testing a draft puzzle on the player before publishing (the creator would be using an
answer oracle, not learning); free-form prompt self-rewriting alone (unstable, cannot be verified);
fine-tuning a model (too slow and costly for 5 rounds); a paid or closed API (zero-cost rule).

## 2. Stack (already decided)

| Need | Choice | Why |
|---|---|---|
| Language | Python 3.12 with `uv` | fast installs, one lock file |
| Model | one open-weights instruct model served by vLLM on Modal, OpenAI-compatible | free credit, scale to zero, any reviewer can point the same code at Ollama |
| Model access | plain `httpx` to `/v1/chat/completions` with JSON-schema output | no SDK lock-in |
| Caching | SQLite, keyed by the exact request | reruns are free and identical |
| News | Indian Express daily sitemap first, other Indian sources as backup, `trafilatura` for text | dated, sectioned, free, verified working on 2026-12-31 |
| Retrieval for the player | BM25 written in-repo | no model download, deterministic |
| Learning | numpy logistic regression (MAP, Gaussian prior) | 120 data points; explainable |
| Data models | pydantic v2 | validation at every boundary |
| Tests | pytest; live tests marked | `make test` runs offline |

## 3. Repo layout and owners

```
assignment/                 official checker + sample           (nobody edits)
specs/                      this plan                           (coordinator)
infra/                      Modal model server                  spec 02
src/xword/types.py          shared data types                   spec 01
src/xword/config.py         settings                            spec 01
src/xword/llm.py            model client, cache, fake           spec 01
src/xword/validate.py       checker wrapper, numbering          spec 01
src/xword/referee.py        hides answers, counts misses        spec 01
src/xword/personas.py       who reads what                      spec 01
src/xword/cli.py            command entry point                 spec 01
fixtures/                   made-up news for offline tests      spec 01
src/xword/news/             fetch a day of news                 spec 03
src/xword/grid/             build valid layouts                 spec 04
src/xword/player/           the fixed player                    spec 05
src/xword/brain/            solvability model, planner, state   spec 06
src/xword/content/          answers, clues, puzzle assembly     spec 07
src/xword/loop/             rounds, reflection, training, final spec 08
src/xword/evals/            before/after evaluation             spec 09
web/                        playable page                       spec 10
tests/<same names>/         each spec owns its tests folder
outputs/                    rounds, final puzzles, logs         written by code (08, 09)
submission/                 the files that are emailed          spec 09
```

Each subpackage may add `src/xword/<pkg>/cli.py` with `def register(subparsers) -> None`.
`src/xword/cli.py` imports the fixed list `news, grid, player, brain, content, loop, evals, web` and
skips any that do not exist yet, so no agent ever edits `cli.py`, `Makefile` or another agent's files.

## 4. Settings

Read in this order: process environment, `./.env`, `~/.config/crossword-engine/env`.
The last file sits outside every worktree so all agents share one model endpoint.

| Variable | Meaning | Default |
|---|---|---|
| `LLM_BASE_URL` | OpenAI-compatible base, ends in `/v1` | none |
| `LLM_API_KEY` | bearer token | none |
| `LLM_MODEL` | served model name | none |
| `PLAYER_MODEL` | model the player uses | same as `LLM_MODEL` |
| `XWORD_CACHE_DIR` | news text and model cache | `~/.cache/crossword-engine` |
| `XWORD_CONCURRENCY` | parallel model requests | `8` |
| `XWORD_TRAIN_DATES` | 5 comma-separated days | `2026-12-24,...,2026-12-28` |
| `XWORD_VALID_DATES` | 3 comma-separated days | `2026-12-21,2026-12-22,2026-12-23` |
| `XWORD_STOP_USD` | total Modal cost of this project at which live calls are refused | `28.50` (never raise it) |
| `MODAL_PROFILE` | the Modal workspace every `modal` command uses | `mishrabhijeet2104` |
| `XWORD_GPU_USD_PER_HOUR` | all-in hourly cost of the running container | `1.10` (spec 02 writes the measured figure) |

## 5. Data types (`src/xword/types.py`, implemented by spec 01 exactly as written)

```python
from typing import Literal
from pydantic import BaseModel, Field

Topic = Literal["sports", "entertainment", "current_affairs", "other"]
PersonaId = Literal["sports_fan", "entertainment_fan", "current_affairs_fan"]
Direction = Literal["across", "down"]
Level = Literal[1, 2, 3]            # 1 gimme, 2 fair, 3 tough
Kind = Literal["proper", "common"]

class Persona(BaseModel):
    id: PersonaId
    topic: Topic                     # the one topic it reads in full
    miss_limit: int                  # 3, 4, 6

# ---- news -------------------------------------------------------------
class Article(BaseModel):
    id: str                          # first 12 hex chars of sha1(url)
    url: str
    title: str
    published_date: str              # YYYY-MM-DD in IST
    topic: Topic
    section: str                     # the publisher's own section, e.g. "sports/cricket"
    source: str                      # domain, e.g. "indianexpress.com"
    text: str                        # cleaned body, no title

class NewsDay(BaseModel):
    date: str
    articles: list[Article]

class Doc(BaseModel):                # what one persona may read
    article_id: str
    title: str
    text: str | None                 # None means headline only

# ---- creator side -----------------------------------------------------
class Candidate(BaseModel):
    answer: str                      # ^[A-Z]{3,9}$, unique within a day
    article_id: str
    topic: Topic
    kind: Kind
    in_headline: bool                # answer appears in ANY headline of that day
    evidence: str                    # sentence copied from the article that supports the clues
    salience: int = Field(ge=1, le=5)
    clues: dict[int, str] = {}       # level -> clue, filled by the clue writer

class Placement(BaseModel):
    id: str                          # "3A"
    answer: str
    direction: Direction
    row: int                         # 1-based
    col: int

class Layout(BaseModel):
    grid: list[str]                  # 9 strings of 9, A-Z or '#'
    placements: list[Placement]      # exactly 8, in id order as the checker numbers them
    crossed: dict[str, int]          # answer -> how many of its letters are shared
    score: float                     # layout quality, higher is better

class WordMeta(BaseModel):           # the creator's private notes about one word
    word_id: str
    answer: str
    article_id: str
    topic: Topic
    level: Level
    kind: Kind
    in_headline: bool
    length: int
    checked_ratio: float             # crossed letters / length

# ---- the submitted format (keys match the sample exactly) --------------
class Source(BaseModel):
    title: str
    url: str
    published_date: str

class Word(BaseModel):
    id: str
    direction: Direction
    row: int
    col: int
    answer: str
    clue: str
    topic: Topic
    source: Source

class Attempt(BaseModel):
    word: str
    guess: str

class Play(BaseModel):
    persona: PersonaId
    attempts: list[Attempt]
    gave_up: bool
    words_solved: int

class Puzzle(BaseModel):
    puzzle_id: str
    news_date: str
    grid: list[str]
    words: list[Word]
    plays: list[Play] = []

# ---- what the player sees ---------------------------------------------
class PublicWord(BaseModel):
    id: str
    direction: Direction
    row: int
    col: int
    length: int
    clue: str

class PublicPuzzle(BaseModel):
    puzzle_id: str
    news_date: str
    mask: list[str]                  # 9 strings of 9: '.' letter cell, '#' empty
    words: list[PublicWord]

class TraceStep(BaseModel):          # debugging only; the creator never reads this
    word: str
    guess: str
    correct: bool
    confidence: float
    pattern: str                     # e.g. "W_C__T"
    attempt_no: int

class PlayTrace(BaseModel):
    persona: PersonaId
    steps: list[TraceStep]
    llm_calls: int
    player_fingerprint: str
```

## 6. Function signatures

Signatures are fixed. Bodies belong to the owning spec.

```python
# xword.config (01)
def get_settings() -> Settings

# xword.llm (01)
class LLM(Protocol):
    model: str
    def chat(self, messages: list[dict], *, max_tokens: int = 512, temperature: float = 0.0,
             seed: int = 0, json_schema: dict | None = None) -> str: ...
    def chat_json(self, messages: list[dict], *, json_schema: dict, max_tokens: int = 512,
                  temperature: float = 0.0, seed: int = 0) -> dict: ...
    def map_json(self, batch: list[list[dict]], *, json_schema: dict, max_tokens: int = 512,
                 temperature: float = 0.0, seed: int = 0) -> list[dict | None]: ...
def get_llm(role: Literal["creator", "player"]) -> LLM
class FakeLLM:                       # tests: handler(messages, json_schema) -> str | dict
    def __init__(self, handler): ...

# xword.budget (01)
class BudgetExceeded(RuntimeError): ...
def spent() -> float                     # project total: Modal's own figure plus a local estimate of what it has not reported yet
def remaining() -> float                 # XWORD_STOP_USD - spent()
def check() -> None                      # raises BudgetExceeded at or past the stop line; no-op when LLM_BASE_URL is not a modal.run host
def record(start: float, end: float) -> None   # called by the model client around every live request

# xword.personas (01)
PERSONAS: dict[PersonaId, Persona]
def readable(day: NewsDay, persona: Persona) -> list[Doc]

# xword.validate (01)
def clue_leaks(answer: str, clue: str) -> bool            # the checker's rule 6, same result
def derive_slots(grid: list[str]) -> list[Placement]      # the checker's numbering, same result
def check_structure(puzzle: Puzzle) -> list[str]          # every rule except plays
def check_full(puzzle: Puzzle) -> list[str]               # runs the official check() itself

# xword.referee (01)
def public_view(puzzle: Puzzle) -> PublicPuzzle
class Referee:
    def __init__(self, puzzle: Puzzle, persona: Persona): ...
    def submit(self, word_id: str, guess: str) -> bool    # raises GameOver once over
    @property
    def over(self) -> bool                                # gave up, or all 8 solved
    def play(self) -> Play                                # the official record

# xword.news (03)
def load_day(date: str, *, refresh: bool = False) -> NewsDay

# xword.grid (04)
def generate_layouts(words: Sequence[str], *, max_layouts: int = 200, seed: int = 0,
                     time_budget_s: float = 10.0,
                     priority: Mapping[str, float] | None = None) -> list[Layout]

# xword.player (05)
def play(public: PublicPuzzle, docs: list[Doc], persona: Persona,
         submit: Callable[[str, str], bool], is_over: Callable[[], bool], llm: LLM) -> PlayTrace
def fingerprint() -> str                                  # hash of the player's code and prompts

# xword.brain (06)
class Rule(BaseModel): id: str; text: str; evidence: list[str]; added_round: int
class Observation(BaseModel): round: int; persona: PersonaId; meta: WordMeta; solved: bool
class CreatorState(BaseModel):
    version: int; weights: list[float]; observations: list[Observation]; playbook: list[Rule]
class Plan(BaseModel):
    layout: Layout; levels: dict[str, int]; metas: list[WordMeta]
    expected_solved: dict[PersonaId, float]; band_prob: dict[PersonaId, float]
    objective: float; mode: Literal["default", "model"]
def initial_state() -> CreatorState
def make_meta(cand: Candidate, layout: Layout, level: int) -> WordMeta
def predict(state: CreatorState, persona: PersonaId, meta: WordMeta) -> float
def plan(state: CreatorState, cands: Sequence[Candidate], layouts: Sequence[Layout], *,
         seed: int = 0, exclude: frozenset[str] = frozenset()) -> Plan
def update(state: CreatorState, round_no: int, metas: list[WordMeta],
           plays: list[Play]) -> tuple[CreatorState, list[str]]   # new state, plain-English changes
def load_state(path) -> CreatorState
def save_state(state: CreatorState, path) -> None

# xword.content (07)
def mine_candidates(day: NewsDay, llm: LLM) -> list[Candidate]
def write_clues(cands: list[Candidate], day: NewsDay, playbook: list[str], llm: LLM) -> list[Candidate]
def assemble(puzzle_id: str, day: NewsDay, plan_layout: Layout, levels: Mapping[str, int],
             cands: Sequence[Candidate]) -> Puzzle
def verify_clues(puzzle: Puzzle, day: NewsDay, llm: LLM) -> dict[str, str]   # word_id -> problem

# xword.loop (08)
def run_round(state: CreatorState, date: str, puzzle_id: str, *, learn: bool, round_no: int,
              seed: int = 0) -> RoundResult
def train(dates: list[str], out_dir) -> CreatorState
def final(state: CreatorState, dates: list[str], out_dir) -> list[Puzzle]
```

## 7. Behaviour every agent must respect

- **Persona reading.** `readable()` returns every article of the day: with `text` if the article's
  topic equals the persona's topic, with `text=None` otherwise. Topic `other` is headline-only for
  everyone.
- **Game rules.** The referee tells the player only "right" or "wrong" after each guess. Letters of
  a right word become known letters in crossing words. A guess of `""` is a miss. The game ends when
  the miss streak reaches the persona's limit or all 8 words are solved.
- **What the creator may read about a round:** the `Puzzle` including `plays`, and its own
  `WordMeta` list. Never `PlayTrace`.
- **Clue levels.** 1 = answerable from the headline alone. 2 = needs a detail from the article body.
  3 = needs a body detail and is phrased indirectly.
- **Determinism.** Temperature 0 and a fixed seed everywhere. Anything random takes an explicit
  `seed`. The same inputs give the same puzzle.
- **File outputs.** `outputs/rounds/round-N.json` and `outputs/final/final-N.json` are in the exact
  submission format and pass the checker. Private notes go beside them as `*.meta.json` and
  `*.trace.json`.

## 10. Spending cap

The owner's rule: **this project may use $30 of Modal credit in total and not a cent more.**

- The credit is on the Modal workspace **`mishrabhijeet2104`**: Starter plan, $30.00 of credit,
  $0.00 used when the build began, no apps. The owner has set Modal's own usage limit to $29.50 and
  the spend limit to $0, so Modal stops every workload before anything can be charged.
- This Mac's `modal` command also knows an older workspace, `abhijeetmishra2104`, which has almost
  no credit left. **Never deploy or run anything there.** Every `modal` command is run with
  `MODAL_PROFILE=mishrabhijeet2104`; before deploying, `modal profile current` must print that name.
- **Ceiling:** $30. **Modal's own stop:** $29.50. **Stop line in code:** $28.50.
  **Expected spend:** about $12. The rest is reserve for reruns.
- `xword.budget.spent()` = the sum of "Metered Cost" from `modal billing summary --for <month>` for
  every month from 2026-12 to the current one (the workspace is used for nothing else, so this is
  the project total; a new month's fresh credit does **not** raise the cap), cached for 10 minutes,
  **plus** a local estimate of GPU time since that reading. The local estimate comes from a ledger
  of live requests at `$XWORD_CACHE_DIR/gpu_ledger.jsonl`, shared by all worktrees: merge the
  request intervals, add 180 s of idle tail and 120 s of cold start to each stretch, multiply by
  `XWORD_GPU_USD_PER_HOUR`. If Modal's figure cannot be read, the local estimate since the start of
  the project is used alone.
- The model client calls `budget.check()` before every live request and `budget.record()` after.
  Cached answers cost nothing and are never blocked.
- When `check()` raises, stop live work. Do not retry, do not change the stop line, do not switch
  GPU or workspace. Finish what can be done offline and write in the handoff what is still to run.
  The owner decides what happens next.

**Live allowance per spec** (dollars of GPU time, measured with `xword budget` before and after):

| Spec | Allowance |
|---|---|
| 02 model server | 1.50 |
| 05 player | 1.50 |
| 07 content | 2.50 |
| 08 loop | 2.50 |
| 09 evaluation and final | 4.00 |
| reserve, released only by the owner | 16.50 |

An allowance is a limit, not a target. If your live step would pass it, stop and report.
Ways to stay inside it: develop against `FakeLLM`; rely on the cache (a repeated request is free);
batch live work into one sitting so the container is not woken many times (each wake-up costs
about two idle minutes); run `make llm-down` when a sitting ends.

## 8. Change rule

If a spec cannot be built without changing a type or signature above: make the smallest change, put
it in its own commit titled "Change contract: ...", update this file in the same commit, and list it
at the top of the handoff under "Contract changes" so later agents see it.

## 9. Definition of done for every spec

1. `make test` passes on the branch after rebasing on `origin/main`.
2. Every acceptance command in the spec was run, and its real output is pasted in the handoff.
3. Commits follow the spec's batch list and carry no AI credit.
4. `specs/handoff/NN.md` exists: what was built, how to call it, decisions taken, contract changes,
   known gaps, Modal dollars spent (if any).
5. Branch pushed and a pull request opened with `gh pr create --base main`. The agent does not merge.
