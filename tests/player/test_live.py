"""The player with the real model, on a puzzle written by hand for the made-up news day."""

from pathlib import Path

import pytest

from xword.llm import get_llm
from xword.personas import PERSONAS, readable
from xword.player import play
from xword.referee import Referee, public_view
from xword.types import Play, PlayTrace, Puzzle

FIXTURE = Path(__file__).parent / "fixture_puzzle.json"

# Clues whose answer is only in the body of an article on that topic.
BODY_CLUES = {
    "sports_fan": {"MANGO", "LIBRARY"},
    "entertainment_fan": {"BRICK", "WELD"},
    "current_affairs_fan": {"PILOT"},
}


def run(news_day, persona_id) -> tuple[Play, PlayTrace, set[str]]:
    puzzle = Puzzle.model_validate_json(FIXTURE.read_text())
    persona = PERSONAS[persona_id]
    referee = Referee(puzzle, persona)
    trace = play(public_view(puzzle), readable(news_day, persona), persona,
                 referee.submit, lambda: referee.over, get_llm("player"))
    answers = {word.id: word.answer for word in puzzle.words}
    return referee.play(), trace, {answers[step.word] for step in trace.steps if step.correct}


@pytest.mark.live
@pytest.mark.parametrize("persona_id", BODY_CLUES)
def test_each_persona_solves_the_body_clues_of_its_own_topic(news_day, persona_id):
    assert BODY_CLUES[persona_id] <= run(news_day, persona_id)[2]


@pytest.mark.live
def test_the_sports_fan_solves_no_entertainment_body_clue(news_day):
    assert not BODY_CLUES["entertainment_fan"] & run(news_day, "sports_fan")[2]


@pytest.mark.live
def test_two_runs_are_identical(news_day):
    assert run(news_day, "sports_fan") == run(news_day, "sports_fan")
