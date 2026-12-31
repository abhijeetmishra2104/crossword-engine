"""Where a round's three files go: the puzzle, the creator's notes, and the player's trace."""

import json
from pathlib import Path

from pydantic import BaseModel

from xword.brain import Plan
from xword.loop.round import RoundResult
from xword.news.fetch import write_text
from xword.types import Puzzle


class RoundNotes(BaseModel):
    """`*.meta.json`: what the creator knew and expected when it published the puzzle."""

    puzzle_id: str
    news_date: str
    creator_version: int
    plan: Plan
    dropped_answers: dict[str, str]
    clue_problems: dict[str, str]


def save_round(result: RoundResult, folder: Path) -> None:
    """The puzzle in the exact submission format, with the private files beside it."""
    name = result.puzzle.puzzle_id
    notes = RoundNotes(
        puzzle_id=name, news_date=result.puzzle.news_date, creator_version=result.before.version,
        plan=result.plan, dropped_answers=result.excluded, clue_problems=result.problems,
    )
    traces = [trace.model_dump() for trace in result.traces]
    write_text(folder / f"{name}.meta.json", notes.model_dump_json(indent=2) + "\n")
    write_text(folder / f"{name}.trace.json",
               json.dumps(traces, indent=2, ensure_ascii=False) + "\n")
    write_text(folder / f"{name}.json", result.puzzle.model_dump_json(indent=2) + "\n")


def load_puzzle(path: Path) -> Puzzle:
    return Puzzle.model_validate_json(path.read_text(encoding="utf-8"))
