"""The rules a puzzle must obey: the official checker itself, and the parts of it we need early."""

import importlib.util
import re
from collections import Counter
from collections.abc import Callable
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import get_args

from xword.types import Placement, Puzzle, Topic, grid_shape_ok

CHECKER = Path(__file__).resolve().parents[2] / "assignment/check_puzzle.py"
SIZE = 9
WORDS = 8


def clue_leaks(answer: str, clue: str) -> bool:
    """True if the answer hides in the clue once everything but letters is removed."""
    return answer.lower() in re.sub(r"[^a-z]", "", clue.lower())


def derive_slots(grid: list[str]) -> list[Placement]:
    """Every run of two or more letters, numbered the way the official checker numbers them."""

    def at(row: int, col: int) -> str:
        return grid[row][col] if 0 <= row < SIZE and 0 <= col < SIZE else "#"

    slots: list[Placement] = []
    number = 0
    for row in range(SIZE):
        for col in range(SIZE):
            if at(row, col) == "#":
                continue
            found = []
            for direction, down, right in (("across", 0, 1), ("down", 1, 0)):
                if at(row - down, col - right) != "#" or at(row + down, col + right) == "#":
                    continue
                answer, r, c = "", row, col
                while at(r, c) != "#":
                    answer += at(r, c)
                    r, c = r + down, c + right
                found.append((direction, answer))
            if found:
                number += 1
            for direction, answer in found:
                slots.append(Placement(
                    id=f"{number}{direction[0].upper()}", answer=answer,
                    direction=direction, row=row + 1, col=col + 1,
                ))
    return slots


def _connected(grid: list[str]) -> bool:
    cells = {(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c] != "#"}
    todo = [next(iter(cells))] if cells else []
    while todo:
        r, c = todo.pop()
        if (r, c) in cells:
            cells.remove((r, c))
            todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return not cells


def _is_date(text: str) -> bool:
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def check_structure(puzzle: Puzzle) -> list[str]:
    """Every rule except the plays, so an unplayed puzzle can be checked. Empty means valid."""
    if not grid_shape_ok(puzzle.grid):
        return ["grid must be 9 strings of 9 characters, A-Z or #"]
    errors: list[str] = []
    if not puzzle.puzzle_id:
        errors.append("puzzle_id is empty")
    if not _is_date(puzzle.news_date):
        errors.append(f"news_date {puzzle.news_date!r} is not a date")

    if len(puzzle.words) != WORDS:
        errors.append(f"need exactly {WORDS} words, found {len(puzzle.words)}")
    for name, values in (
        ("id", [word.id for word in puzzle.words]),
        ("answer", [word.answer for word in puzzle.words]),
    ):
        errors += [f"duplicate {name} {v}" for v, n in Counter(values).items() if n > 1]

    in_grid = {s.id: (s.direction, s.row, s.col, s.answer) for s in derive_slots(puzzle.grid)}
    listed = {w.id: (w.direction, w.row, w.col, w.answer) for w in puzzle.words}
    for slot in sorted(in_grid.keys() | listed.keys()):
        if in_grid.get(slot) != listed.get(slot):
            errors.append(f"{slot}: grid has {in_grid.get(slot)}, words has {listed.get(slot)}")
    if not _connected(puzzle.grid):
        errors.append("words are not all connected")

    for word in puzzle.words:
        if len(word.answer) < 3:
            errors.append(f"{word.id}: answer shorter than 3 letters")
        if clue_leaks(word.answer, word.clue):
            errors.append(f"{word.id}: clue contains the answer")
        if word.topic not in get_args(Topic):
            errors.append(f"{word.id}: unknown topic")
        if not word.source.url.startswith("http"):
            errors.append(f"{word.id}: bad source url")
        if word.source.published_date != puzzle.news_date:
            errors.append(f"{word.id}: source is not from news_date")
    return errors


@lru_cache(maxsize=1)
def _official_check() -> Callable[[dict], list[str]]:
    if not CHECKER.is_file():
        raise RuntimeError(f"the official checker is missing: {CHECKER}")
    spec = importlib.util.spec_from_file_location("official_check_puzzle", CHECKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check


def check_raw(data: object) -> list[str]:
    """The official check() on parsed JSON, with its exceptions reported the way its CLI does."""
    check = _official_check()
    try:
        return check(data)
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        return [f"bad format: {type(error).__name__}: {error}"]


def check_full(puzzle: Puzzle) -> list[str]:
    """The official check() on a finished puzzle, plays included. Empty means valid."""
    return check_raw(puzzle.model_dump())
