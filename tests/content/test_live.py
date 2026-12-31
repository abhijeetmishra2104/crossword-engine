"""Mining and clue writing with the real model on a real day."""

import pytest

from xword.content import assemble, candidates_for
from xword.content.text import has_word
from xword.grid import generate_layouts
from xword.llm import get_llm
from xword.news import load_day
from xword.personas import PERSONAS
from xword.validate import check_structure, clue_leaks

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def day():
    return load_day("2026-12-24")


@pytest.fixture
def pool(day):
    return candidates_for(day, [], get_llm("creator"))


def test_the_pool_is_big_and_balanced(pool):
    assert len(pool) >= 30
    for persona in PERSONAS.values():
        assert sum(c.topic == persona.topic for c in pool) >= 6


def test_every_answer_is_in_its_article_and_no_clue_leaks(day, pool):
    articles = {a.id: a for a in day.articles}
    for cand in pool:
        story = articles[cand.article_id]
        assert has_word(f"{story.title}\n{story.text}", cand.answer)
        assert not any(clue_leaks(cand.answer, clue) for clue in cand.clues.values())


def test_the_best_layout_becomes_a_valid_puzzle(day, pool):
    layout = generate_layouts([c.answer for c in pool])[0]
    clues = {c.answer: c.clues for c in pool}
    levels = {p.answer: min(clues[p.answer]) for p in layout.placements}
    assert check_structure(assemble("live-1", day, layout, levels, pool)) == []
