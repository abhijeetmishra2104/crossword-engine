import pytest

from xword.brain.features import FEATURE_NAMES, features, make_meta
from xword.types import Candidate, Layout, WordMeta
from xword.validate import derive_slots


def meta(**changes) -> WordMeta:
    values = dict(
        word_id="1A", answer="WICKET", article_id="a", topic="sports", level=1, kind="common",
        in_headline=False, length=6, checked_ratio=0.5,
    )
    return WordMeta(**(values | changes))


def named(persona, word) -> dict[str, float]:
    return dict(zip(FEATURE_NAMES, features(persona, word), strict=True))


def test_there_are_twelve_features_with_the_plain_ones_right():
    row = named("sports_fan", meta(kind="proper", length=9, level=3, in_headline=True))
    assert len(row) == 12
    assert row["bias"] == row["in_topic"] == row["in_headline"] == row["proper"] == 1
    assert (row["level2"], row["level3"]) == (0, 1)
    assert row["checked_ratio"] == 0.5
    assert row["long"] == 1
    assert named("sports_fan", meta(length=3))["long"] == 0


@pytest.mark.parametrize(
    "persona, flags",
    [("sports_fan", (1, 0)), ("entertainment_fan", (0, 1)), ("current_affairs_fan", (0, 0))],
)
def test_persona_flags(persona, flags):
    row = named(persona, meta())
    assert (row["is_sports_fan"], row["is_entertainment_fan"]) == flags


@pytest.mark.parametrize(
    "persona, topic, level, in_headline, in_topic_x_body, out_topic_x_headline",
    [
        ("sports_fan", "sports", 1, True, 0, 0),
        ("sports_fan", "sports", 2, False, 1, 0),
        ("entertainment_fan", "entertainment", 3, True, 1, 0),
        ("sports_fan", "entertainment", 2, True, 0, 1),
        ("current_affairs_fan", "sports", 3, False, 0, 0),
        ("current_affairs_fan", "other", 1, True, 0, 1),
    ],
)
def test_interactions(
    persona, topic, level, in_headline, in_topic_x_body, out_topic_x_headline
):
    row = named(persona, meta(topic=topic, level=level, in_headline=in_headline))
    assert row["in_topic_x_body"] == in_topic_x_body
    assert row["out_topic_x_headline"] == out_topic_x_headline


def test_make_meta_reads_the_placement(sample_puzzle):
    layout = Layout(
        grid=sample_puzzle.grid, placements=derive_slots(sample_puzzle.grid),
        crossed={w.answer: 2 for w in sample_puzzle.words}, score=1.0,
    )
    word = sample_puzzle.words[0]
    cand = Candidate(
        answer=word.answer, article_id="a1", topic="sports", kind="proper", in_headline=True,
        evidence="", salience=3,
    )
    made = make_meta(cand, layout, 2)
    assert (made.word_id, made.level, made.length) == (word.id, 2, len(word.answer))
    assert made.checked_ratio == 2 / len(word.answer)
    with pytest.raises(ValueError, match="ABSENT"):
        make_meta(cand.model_copy(update={"answer": "ABSENT"}), layout, 1)
