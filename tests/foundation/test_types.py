import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from xword.types import Candidate, Layout, Puzzle

SAMPLE = Path(__file__).resolve().parents[2] / "assignment/sample_puzzle.json"


def candidate(answer: str) -> Candidate:
    return Candidate(
        answer=answer, article_id="a", topic="sports", kind="proper",
        in_headline=True, evidence="Kohli scored.", salience=3,
    )


def test_the_official_sample_round_trips():
    raw = json.loads(SAMPLE.read_text())
    assert Puzzle.model_validate(raw).model_dump() == raw


def test_a_good_answer_is_accepted():
    assert candidate("KOHLI").clues == {}


@pytest.mark.parametrize("answer", ["ab", "AB", "KOHLI2", "kohli", "TENLETTERS", "KOHLI\n"])
def test_bad_answers_are_rejected(answer):
    with pytest.raises(ValidationError):
        candidate(answer)


@pytest.mark.parametrize("grid", [["#" * 9] * 8, ["#" * 8] * 9, ["." * 9] * 9])
def test_a_layout_grid_must_be_9x9(grid):
    with pytest.raises(ValidationError):
        Layout(grid=grid, placements=[], crossed={}, score=0)
