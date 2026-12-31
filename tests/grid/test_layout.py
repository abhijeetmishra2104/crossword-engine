import os
import random
import time
from itertools import combinations

import pytest

from xword import cli
from xword.grid import generate_layouts
from xword.grid.board import Board, Spot
from xword.grid.layout import add_if_different, score, to_layout
from xword.types import Layout, Puzzle, Source, Word
from xword.validate import check_structure, derive_slots

DATE = "2099-01-01"
SOURCE = Source(title="A story", url="https://example.com/a-story", published_date=DATE)
SAMPLE = "TRAILER WICKET ALBUM BUDGET MEDAL MERGER ACTOR SINGER".split()


def linked(grid: list[str]) -> bool:
    cells = {(r, c) for r in range(9) for c in range(9) if grid[r][c] != "#"}
    todo = [min(cells)]
    while todo:
        r, c = todo.pop()
        if (r, c) in cells:
            cells.remove((r, c))
            todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return not cells


def shared_letters(grid: list[str]) -> dict[str, int]:
    """Counted from the grid alone, without the board's own bookkeeping."""
    cells: dict[str, set[tuple[int, int]]] = {}
    for slot in derive_slots(grid):
        down = slot.direction == "down"
        cells[slot.answer] = {
            (slot.row + i * down, slot.col + i * (not down)) for i in range(len(slot.answer))
        }
    return {
        word: sum(any(cell in cells[o] for o in cells if o != word) for cell in own)
        for word, own in cells.items()
    }


def assert_legal(layout: Layout, pool: list[str]) -> None:
    answers = [slot.answer for slot in layout.placements]
    assert len(answers) == len(set(answers)) == 8
    assert set(answers) <= set(pool)
    assert derive_slots(layout.grid) == layout.placements
    assert linked(layout.grid)
    assert layout.crossed == shared_letters(layout.grid)
    assert min(layout.crossed.values()) >= 1
    words = [
        Word(**slot.model_dump(), clue="?", topic="other", source=SOURCE)
        for slot in layout.placements
    ]
    puzzle = Puzzle(puzzle_id="test", news_date=DATE, grid=layout.grid, words=words)
    assert check_structure(puzzle) == []


def assert_varied(layouts: list[Layout]) -> None:
    assert all(len(a.crossed.keys() & b.crossed.keys()) <= 6 for a, b in combinations(layouts, 2))


@pytest.mark.parametrize("seed", range(5))
def test_every_layout_is_legal_varied_and_sorted(pool40, seed):
    layouts = generate_layouts(pool40, max_layouts=100, seed=seed)
    assert len(layouts) == 100
    for layout in layouts:
        assert_legal(layout, pool40)
    assert_varied(layouts)
    scores = [layout.score for layout in layouts]
    assert scores == sorted(scores, reverse=True)


def test_random_pools_give_legal_layouts(news_words):
    rng = random.Random(0)
    for seed in range(30):
        pool = rng.sample(news_words, rng.randint(30, 60))
        layouts = generate_layouts(pool, max_layouts=10, seed=seed)
        assert len(layouts) == 10
        for layout in layouts:
            assert_legal(layout, pool)
        assert_varied(layouts)


def test_same_seed_same_layouts(pool40):
    first, again, other = (
        generate_layouts(pool40, max_layouts=30, seed=seed) for seed in (1, 1, 2)
    )
    assert first == again
    assert first != other


def test_priority(pool40):
    layouts = generate_layouts(pool40, max_layouts=60, priority={"wicket": 50, "KOHLI": 0})
    assert len(layouts) == 60
    assert sum("WICKET" in layout.crossed for layout in layouts) > 30
    assert not any("KOHLI" in layout.crossed for layout in layouts)


def test_words_are_cleaned():
    messy = [word.lower() for word in SAMPLE] + ["ALBUM", "PARLIAMENT", "GO", "T20", "NEW DELHI", ""]
    layouts = generate_layouts(messy)
    assert layouts and all(set(layout.crossed) == set(SAMPLE) for layout in layouts)


def test_official_sample_words_fit_together():
    start = time.monotonic()
    layouts = generate_layouts(SAMPLE)
    assert len(layouts) == 1  # one set of 8 words can only be kept once
    assert_legal(layouts[0], SAMPLE)
    assert time.monotonic() - start < 9  # it gives up looking for more before the budget ends


def test_nothing_to_build():
    assert generate_layouts([]) == []
    assert generate_layouts(SAMPLE[:7]) == []
    assert generate_layouts([*SAMPLE[:7], SAMPLE[0], "PARLIAMENT"]) == []
    assert generate_layouts(SAMPLE, priority={"ALBUM": 0}) == []
    assert generate_layouts(SAMPLE, max_layouts=0) == []


def test_words_that_cannot_connect():
    start = time.monotonic()
    assert generate_layouts("ABC DEF GHI JKL MNO PQR STU VWX".split(), time_budget_s=1) == []
    # These share only the A at each end, so at most four of them fit, framing the board.
    ends_only = ["A" + letter * 7 + "A" for letter in "BCDEFGHI"]
    assert generate_layouts(ends_only, time_budget_s=1) == []
    assert time.monotonic() - start < 2


def test_score():
    board = Board()
    board.place(Spot("ALBUM", 3, 1, "across"))
    board.place(Spot("TRAILER", 1, 1, "down"))
    board.place(Spot("MEDAL", 3, 5, "down"))
    # 15 letters, 2 shared; 1 across and 2 down; a box of 7 rows by 5 columns.
    assert score(board) == pytest.approx(2 * 2 / 15 + 0.5 * (1 - 1 / 8) + 0.5 * 35 / 81)


def test_better_near_copy_takes_the_place_of_a_worse_one(pool40):
    old = generate_layouts(pool40, max_layouts=1)[0]
    kept = [old]
    worse, better = (old.model_copy(update={"score": old.score + d}) for d in (-0.1, 0.1))
    assert not add_if_different(kept, worse)
    assert kept == [old]
    assert not add_if_different(kept, better)
    assert kept == [better]


def test_to_layout_orders_words_as_the_checker_numbers_them():
    board = Board()
    board.place(Spot("ALBUM", 3, 1, "across"))
    board.place(Spot("TRAILER", 1, 1, "down"))
    layout = to_layout(board)
    assert [slot.id for slot in layout.placements] == ["1D", "2A"]
    assert layout.crossed == {"TRAILER": 1, "ALBUM": 1}


@pytest.mark.skipif("XWORD_SKIP_SPEED" in os.environ, reason="this machine is known to be slow")
def test_speed(pool40):
    start = time.monotonic()
    assert len(generate_layouts(pool40)) == 200
    assert time.monotonic() - start < 10


def test_command(capsys):
    assert cli.main(["grid", *SAMPLE, "KOHLI", "SENSEX"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert all(len(line) == 9 for line in lines[:9])
    assert len(derive_slots(lines[:9])) == 8
    assert [line.split()[0] for line in lines[10:18]] == [s.id for s in derive_slots(lines[:9])]
    assert cli.main(["grid", "ONE", "TWO"]) == 1
