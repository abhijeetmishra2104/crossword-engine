"""Turn finished boards into scored layouts, and keep a varied set of them."""

import re
import time
from collections.abc import Mapping, Sequence

from xword.grid.board import EMPTY, Board
from xword.grid.search import search
from xword.types import Layout
from xword.validate import SIZE, WORDS, derive_slots

MIN_DIFFERENT_WORDS = 2
# Once something is found, stop after this many starts in a row that add no new layout. A small
# pool runs out of different word sets long before the time does.
STALE_STARTS = 300


def score(board: Board) -> float:
    """More shared letters, an even split of across and down, and a well-filled square."""
    grid = board.grid()
    rows = [r for r in range(SIZE) if grid[r] != EMPTY * SIZE]
    cols = [c for c in range(SIZE) if any(row[c] != EMPTY for row in grid)]
    letters = sum(cell != EMPTY for row in grid for cell in row)
    crossed = sum(board.crossed().values()) / 2  # each shared cell counts for both its words
    across = sum(spot.direction == "across" for spot in board.placed)
    balance = 1 - abs(2 * across - len(board.placed)) / WORDS
    spread = (rows[-1] - rows[0] + 1) * (cols[-1] - cols[0] + 1) / SIZE**2
    return 2.0 * crossed / letters + 0.5 * balance + 0.5 * spread


def to_layout(board: Board) -> Layout:
    grid = board.grid()
    crossed = board.crossed()
    placements = derive_slots(grid)
    return Layout(
        grid=grid,
        placements=placements,
        crossed={slot.answer: crossed[slot.answer] for slot in placements},
        score=round(score(board), 6),
    )


def add_if_different(kept: list[Layout], new: Layout) -> bool:
    """Keep the layout if its words differ enough from all the others. True if the list grew.

    If it is too close to just one other layout and scores better, it takes that one's place.
    """
    close = [
        i for i, layout in enumerate(kept)
        if len(new.crossed.keys() - layout.crossed.keys()) < MIN_DIFFERENT_WORDS
    ]
    if not close:
        kept.append(new)
        return True
    if len(close) == 1 and new.score > kept[close[0]].score:
        kept[close[0]] = new
    return False


def generate_layouts(
    words: Sequence[str], *, max_layouts: int = 200, seed: int = 0,
    time_budget_s: float = 10.0, priority: Mapping[str, float] | None = None,
) -> list[Layout]:
    """Different valid layouts of exactly 8 of the words, best score first.

    `priority` says how readily a word is used: 1.0 if not given, never if 0. Words that are not
    3 to 9 letters are ignored. The result is the same every time unless the time budget cuts the
    search short. It can be shorter than `max_layouts`, and empty if no 8 words fit together.
    """
    deadline = time.monotonic() + time_budget_s
    given = {word.upper(): weight for word, weight in (priority or {}).items()}
    weights = {
        word: given.get(word, 1.0)
        for word in (word.upper() for word in words)
        if re.fullmatch(r"[A-Z]{3,9}", word) and given.get(word, 1.0) > 0
    }
    kept: list[Layout] = []
    if max_layouts < 1:
        return kept
    stale = 0
    for board in search(list(weights), weights, seed=seed, deadline=deadline):
        if board and add_if_different(kept, to_layout(board)):
            stale = 0
            if len(kept) == max_layouts:
                break
        elif kept:
            stale += 1
            if stale == STALE_STARTS:
                break
    return sorted(kept, key=lambda layout: -layout.score)
