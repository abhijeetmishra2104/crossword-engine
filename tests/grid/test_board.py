import random

import pytest

from xword.grid.board import Board, Spot


@pytest.fixture
def board() -> Board:
    """ALBUM across row 3, with TRAILER down column 1 crossing its A."""
    board = Board()
    board.place(Spot("ALBUM", 3, 1, "across"))
    board.place(Spot("TRAILER", 1, 1, "down"))
    return board


def test_grid_and_crossed(board: Board) -> None:
    assert board.grid()[:4] == ["T########", "R########", "ALBUM####", "I########"]
    assert board.crossed() == {"ALBUM": 1, "TRAILER": 1}
    assert board.is_legal()


@pytest.mark.parametrize(
    ("word", "row", "col", "direction"),
    [
        ("BUDGET", 3, 3, "down"),   # crosses the B of ALBUM
        ("MEDAL", 3, 5, "down"),    # crosses the M, the last letter
        ("ELEVEN", 6, 1, "across"),  # crosses the E of TRAILER
        ("SINGER", 9, 4, "across"),  # touches nothing, still a legal place
    ],
)
def test_allowed(board: Board, word: str, row: int, col: int, direction: str) -> None:
    assert board.can_place(word, row, col, direction)
    board.place(Spot(word, row, col, direction))
    assert board.is_legal()


@pytest.mark.parametrize(
    ("word", "row", "col", "direction"),
    [
        ("WICKET", 1, 5, "across"),    # runs off the right edge
        ("WICKET", 5, 5, "down"),      # runs off the bottom
        ("ACTOR", 0, 1, "across"),     # starts off the board
        ("ACTOR", 3, 0, "down"),
        ("ACTOR", 2, 3, "across"),     # lies on top of ALBUM's side
        ("ACTOR", 4, 2, "across"),     # end to end with TRAILER's I
        ("CUP", 1, 6, "down"),         # its last letter touches the end of ALBUM
        ("SAT", 4, 4, "down"),         # starts right under ALBUM
        ("MEDAL", 3, 3, "down"),       # wrong letter at the crossing
        ("ALBUMS", 3, 1, "across"),    # written over a word in the same direction
        ("BUM", 3, 3, "across"),
        ("ALBUM", 9, 1, "across"),     # already on the board
    ],
)
def test_refused(board: Board, word: str, row: int, col: int, direction: str) -> None:
    before = board.grid()
    assert not board.can_place(word, row, col, direction)
    with pytest.raises(ValueError):
        board.place(Spot(word, row, col, direction))
    assert board.grid() == before


def test_remove_keeps_shared_letters(board: Board) -> None:
    board.remove(Spot("ALBUM", 3, 1, "across"))
    assert "".join(row[0] for row in board.grid()) == "TRAILER##"
    assert board.crossed() == {"TRAILER": 0}
    board.remove(Spot("TRAILER", 1, 1, "down"))
    assert board.grid() == ["#########"] * 9


def test_crossing_spots_finds_every_legal_crossing(board: Board) -> None:
    for word in ("BUDGET", "MERGER", "TRIAL", "RUB", "OXO"):
        expected = {
            spot
            for row in range(1, 10)
            for col in range(1, 10)
            for direction in ("across", "down")
            if board.can_place(*(spot := Spot(word, row, col, direction))) and board.crossings(spot)
        }
        spots = board.crossing_spots(word)
        assert set(spots) == expected
        assert len(spots) == len(expected)


def test_fast_filter_never_accepts_an_illegal_place() -> None:
    """On random boards, can_place never says yes to something the checker would refuse."""
    rng = random.Random(1)
    words = ["CAT", "TAX", "ACTOR", "RATE", "TEA", "STAR", "EAT", "OAR", "CART", "TREAT", "SEAT"]
    accepted = 0
    for _ in range(4000):
        board = Board()
        for word in rng.sample(words, 5):
            spot = Spot(word, rng.randint(1, 9), rng.randint(1, 9), rng.choice(["across", "down"]))
            if board.can_place(*spot):
                board.place(spot)
                accepted += 1
                assert board.is_legal()
    assert accepted > 4000
