"""A fake model that answers from a table, and a way to play one persona's game with it."""

from collections.abc import Callable
from typing import NamedTuple

import pytest

from xword.llm import FakeLLM
from xword.personas import PERSONAS, readable
from xword.player import play
from xword.referee import Referee, public_view
from xword.types import Play, PlayTrace


class Asked(NamedTuple):
    clue: str
    pattern: str
    text: str  # the whole prompt


class TableLLM(FakeLLM):
    """`table` maps a clue to (answer, confidence) pairs, or to a function of the pattern."""

    def __init__(self, table: dict):
        super().__init__(self._answer)
        self.table = table
        self.asked: list[Asked] = []

    def _answer(self, messages, json_schema):
        user = messages[1]["content"]
        fields = dict(line.split(": ", 1) for line in user.splitlines()[:3])
        self.asked.append(
            Asked(fields["Clue"], fields["Pattern"], "\n".join(m["content"] for m in messages))
        )
        entry = self.table.get(fields["Clue"], [])
        pairs = entry(fields["Pattern"]) if callable(entry) else entry
        return {"candidates": [{"answer": a, "confidence": c} for a, c in pairs]}

    def patterns(self, clue: str) -> list[str]:
        return [asked.pattern for asked in self.asked if asked.clue == clue]


class Game(NamedTuple):
    record: Play
    trace: PlayTrace
    llm: TableLLM

    @property
    def guesses(self) -> list[tuple[str, str]]:
        return [(attempt.word, attempt.guess) for attempt in self.record.attempts]


@pytest.fixture
def run_game(news_day) -> Callable[..., Game]:
    def run(puzzle, persona_id, table) -> Game:
        persona = PERSONAS[persona_id]
        referee = Referee(puzzle, persona)
        llm = TableLLM(table)
        trace = play(public_view(puzzle), readable(news_day, persona), persona,
                     referee.submit, lambda: referee.over, llm)
        return Game(referee.play(), trace, llm)

    return run


@pytest.fixture
def by_id(sample_puzzle) -> dict:
    return {word.id: word for word in sample_puzzle.words}


@pytest.fixture
def knows_all(sample_puzzle) -> dict:
    return {word.clue: [(word.answer, 90)] for word in sample_puzzle.words}
