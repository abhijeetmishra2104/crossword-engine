"""What the creator believes, in a form a person can read."""

from xword.brain.state import CreatorState, predict
from xword.personas import PERSONAS
from xword.types import PersonaId, Topic, WordMeta


def typical_word(topic: Topic, level: int, **changes) -> WordMeta:
    """A six-letter common word with a third of its letters crossed."""
    values = dict(
        word_id="", answer="", article_id="", topic=topic, level=level, kind="common",
        in_headline=False, length=6, checked_ratio=1 / 3,
    )
    return WordMeta(**(values | changes))


def topic_for(persona: PersonaId, in_topic: bool) -> Topic:
    """The persona's own topic, or one that no persona reads in full."""
    return PERSONAS[persona].topic if in_topic else "other"


def table(state: CreatorState) -> str:
    """Predicted chance of a solve for 12 kinds of word, per persona."""
    lines = [
        f"Creator version {state.version}: chance of solving a typical six-letter word",
        f"{'topic':<8}{'in headline':<13}{'level':<7}" + "".join(f"{p:>21}" for p in PERSONAS),
    ]
    for in_topic in (True, False):
        for in_headline in (True, False):
            for level in (1, 2, 3):
                chances = [
                    predict(state, persona, typical_word(
                        topic_for(persona, in_topic), level, in_headline=in_headline
                    ))
                    for persona in PERSONAS
                ]
                lines.append(
                    f"{'own' if in_topic else 'other':<8}{'yes' if in_headline else 'no':<13}"
                    f"{level:<7}" + "".join(f"{chance:>21.0%}" for chance in chances)
                )
    return "\n".join(lines)
