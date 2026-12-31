import json
from pathlib import Path

import pytest

from xword import cli
from xword.llm import FakeLLM
from xword.player import cli as player_cli
from xword.types import Puzzle
from xword.validate import check_structure

FIXTURE = Path(__file__).parent / "fixture_puzzle.json"
NEWS = Path(__file__).parents[2] / "fixtures/news/2099-01-01.json"


def test_the_fixture_puzzle_is_legal():
    assert check_structure(Puzzle.model_validate_json(FIXTURE.read_text())) == []


@pytest.fixture
def knows_mango(monkeypatch):
    def handler(messages, schema):
        hit = "Ice cream flavour" in messages[1]["content"]
        return {"candidates": [{"answer": "MANGO", "confidence": 90}] if hit else []}

    monkeypatch.setattr(player_cli, "get_llm", lambda role: FakeLLM(handler))


def test_play_prints_each_step_and_the_record(knows_mango, capsys):
    assert cli.main(["play", str(FIXTURE), "--news-file", str(NEWS)]) == 0
    out = capsys.readouterr().out
    records = [json.loads(line) for line in out.splitlines() if line.startswith("  {")]
    assert [(r["persona"], r["words_solved"], len(r["attempts"])) for r in records] == [
        ("sports_fan", 1, 4), ("entertainment_fan", 1, 5), ("current_affairs_fan", 1, 7),
    ]
    assert "1D  _____      MANGO      right  confidence 90, try 1" in out
    assert "player fingerprint " in out


def test_play_one_persona_reads_the_day_of_the_puzzle(knows_mango, monkeypatch, news_day, capsys):
    asked = []
    monkeypatch.setattr("xword.news.load_day", lambda date: asked.append(date) or news_day)
    assert cli.main(["play", str(FIXTURE), "--persona", "sports_fan"]) == 0
    assert cli.main(["play", str(FIXTURE), "--persona", "sports_fan", "--date", "2099-01-02"]) == 0
    assert asked == ["2099-01-01", "2099-01-02"]
    assert "entertainment_fan" not in capsys.readouterr().out
