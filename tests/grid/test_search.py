import random
import time
from collections import Counter
from itertools import islice

import pytest

from xword.grid.board import Board
from xword.grid.search import can_connect, search, shuffled

SAMPLE = "TRAILER WICKET ALBUM BUDGET MEDAL MERGER ACTOR SINGER".split()
NO_SHARED_LETTERS = "ABC DEF GHI JKL MNO PQR STU VWX".split()


def boards(words: list[str], count: int, seed: int = 0, **weights: float) -> list[Board]:
    every = dict.fromkeys(words, 1.0) | weights
    results = search(words, every, seed=seed, deadline=time.monotonic() + 30)
    return list(islice((board for board in results if board), count))


def test_finished_boards_are_legal_and_linked(pool40):
    for board in boards(pool40, 50):
        assert len(board.placed) == 8
        assert board.is_legal()
        assert min(board.crossed().values()) >= 1


def test_seed_decides_the_result(pool40):
    first, again, other = (
        [board.grid() for board in boards(pool40, 20, seed=seed)] for seed in (3, 3, 4)
    )
    assert first == again
    assert first != other


def test_heavy_word_is_used_more(pool40):
    def uses(**weights: float) -> int:
        return sum("WICKET" in board.crossed() for board in boards(pool40, 60, **weights))

    assert uses(WICKET=50.0) > 45 > 25 > uses()


def test_shuffle_follows_the_weights():
    rng = random.Random(0)
    first = Counter(shuffled(["A", "B"], {"A": 3.0, "B": 1.0}, rng)[0] for _ in range(4000))
    assert first["A"] / 4000 == pytest.approx(0.75, abs=0.03)


def test_backs_out_of_dead_ends():
    """Only one set of words exists, so most orders of placing them get stuck."""
    assert boards(SAMPLE, 1)


def test_can_connect():
    assert can_connect(SAMPLE)
    assert not can_connect(SAMPLE[:7])
    assert not can_connect(NO_SHARED_LETTERS)
    # Two groups of 7 and 8 words with no letter in common: only the second is big enough.
    small = ["ABC", "BCA", "CAB", "ACB", "BAC", "CBA", "ABA"]
    assert not can_connect(small + ["XYZ"])
    assert can_connect(small + ["XYZ", "YZX", "ZXY", "XZY", "YXZ", "ZYX", "XYX", "YXY"])


def test_stops_at_the_deadline(pool40):
    weights = dict.fromkeys(pool40, 1.0)
    assert list(search(pool40, weights, seed=0, deadline=time.monotonic() - 1)) == []
    start = time.monotonic()
    list(search(pool40, weights, seed=0, deadline=start + 0.3))
    assert time.monotonic() - start < 0.6
