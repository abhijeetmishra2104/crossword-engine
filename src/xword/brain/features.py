"""What the creator looks at when it guesses whether a persona will solve a word."""

from xword.personas import PERSONAS
from xword.types import Candidate, Layout, PersonaId, WordMeta

FEATURE_NAMES = (
    "bias",
    "in_topic",
    "in_headline",
    "level2",
    "level3",
    "in_topic_x_body",
    "out_topic_x_headline",
    "proper",
    "checked_ratio",
    "long",
    "is_sports_fan",
    "is_entertainment_fan",
)


def is_in_topic(persona: PersonaId, meta: WordMeta) -> bool:
    return meta.topic == PERSONAS[persona].topic


def features(persona: PersonaId, meta: WordMeta) -> list[float]:
    """One number per name in FEATURE_NAMES, in that order."""
    in_topic = is_in_topic(persona, meta)
    return [
        1.0,
        float(in_topic),
        float(meta.in_headline),
        float(meta.level == 2),
        float(meta.level == 3),
        float(in_topic and meta.level >= 2),
        float(not in_topic and meta.in_headline),
        float(meta.kind == "proper"),
        meta.checked_ratio,
        (meta.length - 3) / 6,
        float(persona == "sports_fan"),
        float(persona == "entertainment_fan"),
    ]


def make_meta(cand: Candidate, layout: Layout, level: int) -> WordMeta:
    """The creator's notes about a candidate once it has a place in a layout and a clue level."""
    word_id = next((p.id for p in layout.placements if p.answer == cand.answer), None)
    if word_id is None:
        raise ValueError(f"{cand.answer} is not in this layout")
    return WordMeta(
        word_id=word_id,
        answer=cand.answer,
        article_id=cand.article_id,
        topic=cand.topic,
        level=level,
        kind=cand.kind,
        in_headline=cand.in_headline,
        length=len(cand.answer),
        checked_ratio=layout.crossed[cand.answer] / len(cand.answer),
    )
