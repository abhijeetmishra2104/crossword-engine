"""Read how a puzzle was played, refit the model on everything seen so far, say what moved."""

from collections.abc import Callable

from xword.brain.explain import topic_for, typical_word
from xword.brain.features import FEATURE_NAMES, features, is_in_topic
from xword.brain.model import fit
from xword.brain.state import CreatorState, Observation, predict
from xword.personas import PERSONAS
from xword.types import PersonaId, Play, WordMeta

CHANGES_SHOWN = 3


def _example(in_topic: bool, level: int = 1, **changes) -> Callable[[PersonaId], WordMeta]:
    return lambda persona: typical_word(topic_for(persona, in_topic), level, **changes)


ALL = tuple(PERSONAS)
# For each weight: a clue that uses it, in words, who it is asked about, and the clue itself.
EXAMPLES: dict[str, tuple[str, tuple[PersonaId, ...], Callable[[PersonaId], WordMeta]]] = {
    "bias": ("A level-1 clue outside the persona's topic", ALL, _example(False)),
    "in_topic": ("A level-1 clue in the persona's topic", ALL, _example(True)),
    "in_headline": (
        "A level-1 clue in the persona's topic with the answer in a headline",
        ALL, _example(True, in_headline=True),
    ),
    "level2": ("A level-2 clue outside the persona's topic", ALL, _example(False, 2)),
    "level3": ("A level-3 clue outside the persona's topic", ALL, _example(False, 3)),
    "in_topic_x_body": ("A level-2 clue in the persona's topic", ALL, _example(True, 2)),
    "out_topic_x_headline": (
        "A level-1 clue outside the persona's topic with the answer in a headline",
        ALL, _example(False, in_headline=True),
    ),
    "proper": (
        "A level-1 clue outside the persona's topic whose answer is a name",
        ALL, _example(False, kind="proper"),
    ),
    "checked_ratio": (
        "A level-1 clue outside the persona's topic with every letter crossed",
        ALL, _example(False, checked_ratio=1.0),
    ),
    "long": (
        "A level-1 clue outside the persona's topic with a nine-letter answer",
        ALL, _example(False, length=9),
    ),
    "is_sports_fan": (
        "A level-1 clue outside the sports fan's topic", ("sports_fan",), _example(False),
    ),
    "is_entertainment_fan": (
        "A level-1 clue outside the entertainment fan's topic",
        ("entertainment_fan",), _example(False),
    ),
}


def _observe(round_no: int, metas: list[WordMeta], plays: list[Play]) -> list[Observation]:
    """One row per persona and word. A word never attempted counts as not solved."""
    if sorted(play.persona for play in plays) != sorted(PERSONAS):
        raise ValueError("an update needs exactly one play from each persona")
    observations = []
    for play in plays:
        right = {(attempt.word, attempt.guess) for attempt in play.attempts}
        observations += [
            Observation(
                round=round_no, persona=play.persona, meta=meta,
                solved=(meta.word_id, meta.answer) in right,
            )
            for meta in metas
        ]
    return observations


def _moved(before: CreatorState, after: CreatorState) -> list[str]:
    """A sentence for each of the weights that moved most."""
    moves = {
        name: abs(new - old)
        for name, old, new in zip(FEATURE_NAMES, before.weights, after.weights, strict=True)
    }
    sentences = []
    for name in sorted(moves, key=moves.get, reverse=True)[:CHANGES_SHOWN]:
        words, personas, example = EXAMPLES[name]
        old, new = (
            sum(predict(state, persona, example(persona)) for persona in personas) / len(personas)
            for state in (before, after)
        )
        sentences.append(f"{words}: {old:.0%} to {new:.0%} chance of being solved.")
    return sentences


def _count(observations: list[Observation], *, in_topic: bool) -> str:
    body = [
        o.solved for o in observations
        if o.meta.level >= 2 and is_in_topic(o.persona, o.meta) == in_topic
    ]
    return f"{'in' if in_topic else 'out-of'}-topic body clues solved {sum(body)} of {len(body)}"


def update(
    state: CreatorState, round_no: int, metas: list[WordMeta], plays: list[Play]
) -> tuple[CreatorState, list[str]]:
    """The next creator, and what changed in plain English. The playbook is left as it is."""
    observations = state.observations + _observe(round_no, metas, plays)
    weights = fit(
        [features(o.persona, o.meta) for o in observations], [o.solved for o in observations]
    )
    new_state = state.model_copy(deep=True, update={
        "version": state.version + 1, "weights": weights, "observations": observations,
    })
    counts = "; ".join(_count(observations, in_topic=side) for side in (False, True))
    return new_state, [*_moved(state, new_state), f"{counts[0].upper()}{counts[1:]} so far."]
