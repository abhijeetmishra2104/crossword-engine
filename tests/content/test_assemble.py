"""A layout over the fixture day's pool becomes a puzzle the official checker accepts."""

import pytest

from xword.content import assemble, mine_candidates, write_clues
from xword.grid import generate_layouts
from xword.personas import PERSONAS
from xword.referee import Referee
from xword.validate import check_full, check_structure


@pytest.fixture
def parts(news_day, full_llm):
    pool = write_clues(mine_candidates(news_day, full_llm), news_day, [], full_llm)
    layout = generate_layouts([c.answer for c in pool], max_layouts=20)[0]
    return layout, {p.answer: 1 + i % 3 for i, p in enumerate(layout.placements)}, pool


def test_the_puzzle_is_valid_and_sourced(news_day, parts):
    layout, levels, pool = parts
    puzzle = assemble("round-1", news_day, layout, levels, pool)
    assert check_structure(puzzle) == []
    assert (len(puzzle.words), puzzle.plays, puzzle.news_date) == (8, [], news_day.date)
    by_answer = {c.answer: c for c in pool}
    articles = {a.id: a for a in news_day.articles}
    for word in puzzle.words:
        cand = by_answer[word.answer]
        story = articles[cand.article_id]
        assert word.clue == cand.clues[levels[word.answer]]
        assert (word.topic, word.source.title, word.source.url) == (cand.topic, story.title, story.url)
        assert word.source.published_date == news_day.date


def test_with_plays_the_official_checker_passes(news_day, parts):
    puzzle = assemble("round-1", news_day, *parts)
    for persona in PERSONAS.values():
        referee = Referee(puzzle, persona)
        while not referee.over:
            referee.submit(puzzle.words[0].id, "")
        puzzle.plays.append(referee.play())
    assert check_full(puzzle) == []


def test_faults_are_raised(news_day, parts):
    layout, levels, pool = parts
    answer = layout.placements[0].answer
    with pytest.raises(ValueError, match="not among the candidates"):
        assemble("x", news_day, layout, levels, [c for c in pool if c.answer != answer])
    with pytest.raises(ValueError, match="no clue at level None"):
        assemble("x", news_day, layout, {}, pool)
    leaky = [c.model_copy(update={"clues": dict.fromkeys((1, 2, 3), f"{c.answer} is here now")})
             for c in pool]
    with pytest.raises(ValueError, match="clue contains the answer"):
        assemble("x", news_day, layout, levels, leaky)
