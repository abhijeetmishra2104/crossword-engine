"""Pick the 8 words and their clue levels that best aim every persona at 5 or 6 solves."""

import random
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Literal, get_args

import numpy as np
from pydantic import BaseModel

from xword.brain.features import features, make_meta
from xword.brain.model import band_probability, expected_solved, predict_proba
from xword.brain.state import CreatorState
from xword.personas import PERSONAS
from xword.types import Candidate, Layout, Level, PersonaId, WordMeta

LEVELS: tuple[int, ...] = get_args(Level)
MAIN_TOPICS = tuple(persona.topic for persona in PERSONAS.values())
MAX_PER_TOPIC = 4
DEFAULT_LEVELS = (1, 1, 1, 2, 2, 2, 3, 3)
DEFAULT_MIN_PER_TOPIC = 2
FUN_WEIGHT = 0.15
SAME = 0.05                          # plans closer than this mean the model knows nothing yet
STARTS = 3
MAX_SWEEPS = 20


class Plan(BaseModel):
    layout: Layout
    levels: dict[str, int]           # answer -> clue level
    metas: list[WordMeta]            # in the layout's word order
    expected_solved: dict[PersonaId, float]
    band_prob: dict[PersonaId, float]
    objective: float
    mode: Literal["default", "model"]


def _levels_with_a_clue(cand: Candidate) -> list[int]:
    return [level for level in LEVELS if cand.clues.get(level)]


def _topic_counts(layout: Layout, pool: Mapping[str, Candidate]) -> Counter:
    return Counter(pool[p.answer].topic for p in layout.placements)


def _topics_present(layout: Layout, pool: Mapping[str, Candidate]) -> int:
    counts = _topic_counts(layout, pool)
    return sum(counts[topic] > 0 for topic in MAIN_TOPICS)


def _legal(layouts: Sequence[Layout], pool: Mapping[str, Candidate]) -> list[Layout]:
    """Layouts that meet the hard rules. If none has all three main topics, the most any has."""
    legal = [
        layout for layout in layouts
        if all(p.answer in pool for p in layout.placements)
        and max(_topic_counts(layout, pool).values()) <= MAX_PER_TOPIC
    ]
    if not legal:
        raise ValueError(
            f"none of the {len(layouts)} layouts can be used: each has a word that is excluded or "
            f"has no clue, or more than {MAX_PER_TOPIC} words from one topic"
        )
    most = max(_topics_present(layout, pool) for layout in legal)
    return [layout for layout in legal if _topics_present(layout, pool) == most]


def _fun(legal: Sequence[Layout], pool: Mapping[str, Candidate]) -> np.ndarray:
    """How pleasant each layout is, 0 to 1: news that matters, a good grid, a mix of topics."""
    salience = np.array([
        np.mean([pool[p.answer].salience for p in layout.placements]) / 5 for layout in legal
    ])
    scores = np.array([layout.score for layout in legal])
    spread = np.ptp(scores)
    quality = (scores - scores.min()) / spread if spread > 0 else np.ones(len(legal))
    topics = np.array([_topics_present(layout, pool) / len(MAIN_TOPICS) for layout in legal])
    return 0.5 * salience + 0.3 * quality + 0.2 * topics


def _aim(chances: np.ndarray) -> np.ndarray:
    """The part of the objective the model informs. `chances` is (..., persona, word)."""
    return np.log(band_probability(chances) + 1e-6).sum(axis=-1)


def _chances(
    state: CreatorState, legal: Sequence[Layout], pool: Mapping[str, Candidate]
) -> np.ndarray:
    """Every solve chance the search can need: (layout, persona, word, level)."""
    rows = []
    for layout in legal:
        metas = [
            [make_meta(pool[p.answer], layout, level) for level in LEVELS]
            for p in layout.placements
        ]
        rows.append([
            [[features(persona, meta) for meta in word] for word in metas] for persona in PERSONAS
        ])
    return predict_proba(state.weights, rows)


def _climb(
    chances: np.ndarray, allowed: np.ndarray, starts: np.ndarray
) -> tuple[np.ndarray, np.ndarray, float]:
    """Coordinate ascent over the clue levels, for every start at once.

    `chances` is (start, persona, word, level), `allowed` (start, word, level) and `starts`
    (start, word) as level indexes. Returns the levels reached, their aim, and the gap between the
    best and worst plan met on the way.
    """
    everyone = np.arange(len(starts))
    levels = starts.copy()

    def aim(levels: np.ndarray) -> np.ndarray:
        return _aim(np.take_along_axis(chances, levels[:, None, :, None], axis=3)[..., 0])

    current = aim(levels)
    best, worst = current.max(), current.min()
    for _ in range(MAX_SWEEPS):
        before = levels.copy()
        for word in range(levels.shape[1]):
            options = np.full((len(levels), len(LEVELS)), -np.inf)
            for level in range(len(LEVELS)):
                trial = levels.copy()
                trial[:, word] = level
                options[:, level] = aim(trial)
            met = options[allowed[:, word]]
            best, worst = max(best, met.max()), min(worst, met.min())
            options[~allowed[:, word]] = -np.inf
            choice = options.argmax(axis=1)
            better = options[everyone, choice] > current + 1e-12
            levels[better, word] = choice[better]
            current = np.where(better, options[everyone, choice], current)
        if (levels == before).all():
            break
    return levels, current, float(best - worst)


def _build(
    state: CreatorState, layout: Layout, levels: Mapping[str, int], fun: float,
    pool: Mapping[str, Candidate], mode: Literal["default", "model"],
) -> Plan:
    metas = [make_meta(pool[p.answer], layout, levels[p.answer]) for p in layout.placements]
    chances = {
        persona: predict_proba(state.weights, [features(persona, meta) for meta in metas])
        for persona in PERSONAS
    }
    return Plan(
        layout=layout,
        levels=dict(levels),
        metas=metas,
        expected_solved={persona: expected_solved(ps) for persona, ps in chances.items()},
        band_prob={persona: band_probability(ps) for persona, ps in chances.items()},
        objective=float(_aim(np.array(list(chances.values()))) + FUN_WEIGHT * fun),
        mode=mode,
    )


def _deal(allowed: Sequence[Sequence[int]], levels: tuple[int, ...]) -> list[int] | None:
    """Give each word one of `levels` that it has a clue for, in order where possible."""
    if not allowed:
        return []
    for i, level in enumerate(levels):
        if level in allowed[0] and level not in levels[:i]:
            rest = _deal(allowed[1:], levels[:i] + levels[i + 1:])
            if rest is not None:
                return [level, *rest]
    return None


def _default(
    state: CreatorState, legal: Sequence[Layout], fun: np.ndarray, pool: Mapping[str, Candidate],
    seed: int,
) -> Plan:
    """The plan of a creator that knows nothing: a good grid with a spread of clue levels."""

    def balanced(layout: Layout) -> bool:
        counts = _topic_counts(layout, pool)
        return all(counts[topic] >= DEFAULT_MIN_PER_TOPIC for topic in MAIN_TOPICS)

    shuffled = list(DEFAULT_LEVELS)
    random.Random(seed).shuffle(shuffled)
    order = sorted(
        range(len(legal)), key=lambda i: (not balanced(legal[i]), -legal[i].score)
    )
    for i in order:
        allowed = [_levels_with_a_clue(pool[p.answer]) for p in legal[i].placements]
        dealt = _deal(allowed, tuple(shuffled))
        if dealt is not None:
            break
    else:                            # too few clues for the full spread: stay as near as possible
        i = order[0]
        allowed = [_levels_with_a_clue(pool[p.answer]) for p in legal[i].placements]
        dealt = [
            min(able, key=lambda level: abs(level - wanted))
            for able, wanted in zip(allowed, shuffled, strict=True)
        ]
    answers = [p.answer for p in legal[i].placements]
    return _build(
        state, legal[i], dict(zip(answers, dealt, strict=True)), fun[i], pool, "default"
    )


def _pool(cands: Sequence[Candidate], exclude: frozenset[str]) -> dict[str, Candidate]:
    return {c.answer: c for c in cands if c.answer not in exclude and _levels_with_a_clue(c)}


def default_plan(
    state: CreatorState, cands: Sequence[Candidate], layouts: Sequence[Layout], *,
    seed: int = 0, exclude: frozenset[str] = frozenset(),
) -> Plan:
    """What the creator would publish if it had learned nothing, scored by what it knows now."""
    pool = _pool(cands, exclude)
    legal = _legal(layouts, pool)
    return _default(state, legal, _fun(legal, pool), pool, seed)


def plan(
    state: CreatorState, cands: Sequence[Candidate], layouts: Sequence[Layout], *,
    seed: int = 0, exclude: frozenset[str] = frozenset(),
) -> Plan:
    """The plan most likely to land every persona on 5 or 6, or the default if none stands out.

    Raises ValueError when no layout meets the hard rules.
    """
    pool = _pool(cands, exclude)
    legal = _legal(layouts, pool)
    fun = _fun(legal, pool)
    allowed = np.array([
        [[bool(pool[p.answer].clues.get(level)) for level in LEVELS] for p in layout.placements]
        for layout in legal
    ])
    # A random clue level that exists, for every word of every start.
    allowed = np.repeat(allowed, STARTS, axis=0)
    starts = np.where(allowed, np.random.default_rng(seed).random(allowed.shape), -1).argmax(axis=2)
    chances = np.repeat(_chances(state, legal, pool), STARTS, axis=0)

    levels, aim, spread = _climb(chances, allowed, starts)
    if spread < SAME:
        return _default(state, legal, fun, pool, seed)
    winner = int((aim + FUN_WEIGHT * np.repeat(fun, STARTS)).argmax())
    layout = legal[winner // STARTS]
    chosen = {
        p.answer: LEVELS[i] for p, i in zip(layout.placements, levels[winner], strict=True)
    }
    return _build(state, layout, chosen, fun[winner // STARTS], pool, "model")
