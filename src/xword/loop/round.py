"""One round: make a puzzle from a day's news, let three personas play it, learn from the plays."""

from collections.abc import Sequence
from dataclasses import dataclass, field

from xword.brain import CreatorState, Plan, plan, update
from xword.content import assemble, verify_clues
from xword.grid import generate_layouts
from xword.loop.reflect import Reflection, reflect
from xword.loop.tools import PlayFn, Tools, live_tools
from xword.personas import PERSONAS, readable
from xword.referee import Referee, public_view
from xword.types import Candidate, Layout, NewsDay, Play, PlayTrace, Puzzle
from xword.validate import check_full

MAX_REPLANS = 5
SCARCE_BOOST = 3.0
LAYOUT_SECONDS = 60.0                # far above the usual 2, so that the clock never decides
MAIN_TOPICS = tuple(persona.topic for persona in PERSONAS.values())


@dataclass(frozen=True)
class Draft:
    """A puzzle nobody has played yet, and how the creator got to it."""

    plan: Plan
    puzzle: Puzzle
    problems: dict[str, str]         # word id -> what is still wrong with its clue
    excluded: dict[str, str]         # answers given up on the way -> why


@dataclass(frozen=True)
class RoundResult:
    puzzle: Puzzle                   # with its three plays
    plan: Plan
    problems: dict[str, str]
    excluded: dict[str, str]
    traces: list[PlayTrace]          # for people to read; the creator never does
    player_fingerprint: str
    before: CreatorState
    state: CreatorState              # `before` itself when the round did not learn
    model_changes: list[str] = field(default_factory=list)
    reflection: Reflection | None = None


def _priorities(cands: Sequence[Candidate]) -> list[dict[str, float] | None]:
    """Three ways to favour words: not at all, by salience, and by salience with the scarcest
    main topic pushed forward."""
    salience = {c.answer: float(c.salience) for c in cands}

    def supply(topic: str) -> tuple[int, float]:
        own = [c.salience for c in cands if c.topic == topic]
        return len(own), sum(own)

    scarcest = min(MAIN_TOPICS, key=supply)
    boosted = {
        c.answer: c.salience * (SCARCE_BOOST if c.topic == scarcest else 1.0) for c in cands
    }
    return [None, salience, boosted]


def make_layouts(cands: Sequence[Candidate], seed: int, max_layouts: int) -> list[Layout]:
    answers = [c.answer for c in cands]
    found: dict[tuple[str, ...], Layout] = {}
    for priority in _priorities(cands):
        for layout in generate_layouts(answers, max_layouts=max_layouts, seed=seed,
                                       time_budget_s=LAYOUT_SECONDS, priority=priority):
            found.setdefault(tuple(layout.grid), layout)
    return list(found.values())


def draft_puzzle(
    state: CreatorState, day: NewsDay, puzzle_id: str, seed: int, tools: Tools
) -> Draft:
    """Plan a puzzle and check its clues. A word with a bad clue is dropped and the rest planned
    again; if that never ends well, the draft with the fewest bad clues is used."""
    cands = tools.find_candidates(day, [rule.text for rule in state.playbook], tools.creator)
    layouts = make_layouts(cands, seed, tools.max_layouts)
    excluded: dict[str, str] = {}
    drafts: list[Draft] = []
    while len(drafts) <= MAX_REPLANS:
        try:
            try:
                chosen = plan(state, cands, layouts, seed=seed, exclude=frozenset(excluded))
            except ValueError:
                if not excluded:
                    raise
                left = [c for c in cands if c.answer not in excluded]
                layouts = make_layouts(left, seed, tools.max_layouts)
                chosen = plan(state, left, layouts, seed=seed)
        except ValueError:
            if not drafts:
                raise
            break  # too few words are left; settle for the best draft so far
        puzzle = assemble(puzzle_id, day, chosen.layout, chosen.levels, cands)
        problems = verify_clues(puzzle, day, tools.creator)
        drafts.append(Draft(chosen, puzzle, problems, dict(excluded)))
        if not problems:
            break
        excluded |= {w.answer: problems[w.id] for w in puzzle.words if w.id in problems}
    return min(drafts, key=lambda draft: len(draft.problems))


def play_all(puzzle: Puzzle, day: NewsDay, play: PlayFn) -> tuple[list[Play], list[PlayTrace]]:
    """The three personas, one after another, each with its own referee and nothing shared."""
    plays, traces = [], []
    for persona in PERSONAS.values():
        referee = Referee(puzzle, persona)
        traces.append(play(public_view(puzzle), readable(day, persona), persona,
                           referee.submit, lambda referee=referee: referee.over))
        plays.append(referee.play())
    return plays, traces


def play_round(
    state: CreatorState, date: str, puzzle_id: str, *, learn: bool, round_no: int, seed: int,
    tools: Tools,
) -> RoundResult:
    """`run_round` with the outside world passed in."""
    fingerprint = tools.fingerprint()
    day = tools.load_day(date)
    draft = draft_puzzle(state, day, puzzle_id, seed, tools)
    metas = draft.plan.metas
    plays, traces = play_all(draft.puzzle, day, tools.seat_player(metas, seed))
    puzzle = draft.puzzle.model_copy(update={"plays": plays})
    if errors := check_full(puzzle):
        raise RuntimeError(f"{puzzle_id} fails the official checker: {'; '.join(errors)}")

    after, model_changes, reflection = state, [], None
    if learn:
        after, model_changes = update(state, round_no, metas, puzzle.plays)
        reflection = reflect(after, puzzle, metas, tools.creator)
        after = reflection.state
    return RoundResult(
        puzzle=puzzle, plan=draft.plan, problems=draft.problems, excluded=draft.excluded,
        traces=traces, player_fingerprint=fingerprint, before=state, state=after,
        model_changes=model_changes, reflection=reflection,
    )


def run_round(
    state: CreatorState, date: str, puzzle_id: str, *, learn: bool, round_no: int, seed: int = 0
) -> RoundResult:
    """Create, play and check one puzzle; with `learn`, also return the next creator state.

    Nothing is written to disk and `state` is never changed.
    """
    return play_round(state, date, puzzle_id, learn=learn, round_no=round_no, seed=seed,
                      tools=live_tools())
