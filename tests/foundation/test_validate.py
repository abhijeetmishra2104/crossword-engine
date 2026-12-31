import pytest

from xword.types import Puzzle
from xword.validate import check_full, check_raw, check_structure, clue_leaks, derive_slots


def set_cell(puzzle: Puzzle, row: int, col: int, letter: str) -> None:
    line = puzzle.grid[row - 1]
    puzzle.grid[row - 1] = line[: col - 1] + letter + line[col:]


def two_letters_touch(p: Puzzle) -> None:
    set_cell(p, 1, 2, "X")  # beside the T of TRAILER


def seven_words(p: Puzzle) -> None:
    p.words.pop()


def duplicate_answer(p: Puzzle) -> None:
    p.words[1].answer = p.words[0].answer


def disconnected(p: Puzzle) -> None:
    p.grid = ["#########"] * 9
    p.grid[0] = "CAT######"
    p.grid[8] = "######DOG"


def wrong_date(p: Puzzle) -> None:
    p.words[3].source.published_date = "2026-12-29"


def leaking_clue(p: Puzzle) -> None:
    p.words[2].clue = "Total bumper release"  # totAL BUMper


def bad_url(p: Puzzle) -> None:
    p.words[0].source.url = "example.com/story"


def empty_id(p: Puzzle) -> None:
    p.puzzle_id = ""


def bad_news_date(p: Puzzle) -> None:
    p.news_date = "30 December"
    for word in p.words:
        word.source.published_date = p.news_date


def short_grid(p: Puzzle) -> None:
    p.grid.pop()


BREAKS = {
    two_letters_touch: "grid has",
    seven_words: "need exactly 8 words",
    duplicate_answer: "duplicate answer",
    disconnected: "not all connected",
    wrong_date: "not from news_date",
    leaking_clue: "clue contains the answer",
    bad_url: "bad source url",
    empty_id: "puzzle_id is empty",
    bad_news_date: "is not a date",
    short_grid: "9 strings of 9",
}


def test_the_sample_is_valid(sample_puzzle):
    assert check_structure(sample_puzzle) == []
    assert check_full(sample_puzzle) == []


def test_slots_match_the_sample(sample_puzzle):
    def key(x):
        return (x.id, x.direction, x.row, x.col, x.answer)

    assert [key(s) for s in derive_slots(sample_puzzle.grid)] == [key(w) for w in sample_puzzle.words]


def test_a_cell_can_start_two_words():
    grid = ["CAT######", "A########", "R########"] + ["#########"] * 6
    assert [(s.id, s.answer) for s in derive_slots(grid)] == [("1A", "CAT"), ("1D", "CAR")]


@pytest.mark.parametrize(("answer", "clue", "leaks"), [
    ("START", "Past art sale", True),
    ("WICKET", "It fell on the last ball", False),
    ("ALBUM", "An ALBUM!", True),
])
def test_clue_leaks(answer, clue, leaks):
    assert clue_leaks(answer, clue) is leaks


@pytest.mark.parametrize(("mutate", "message"), BREAKS.items(), ids=lambda x: getattr(x, "__name__", ""))
def test_each_broken_rule_is_reported_and_the_checker_agrees(sample_puzzle, mutate, message):
    mutate(sample_puzzle)
    assert any(message in error for error in check_structure(sample_puzzle))
    assert check_full(sample_puzzle)


def test_harmless_changes_pass_both(sample_puzzle):
    sample_puzzle.words[0].clue = "A short look at a coming film"
    sample_puzzle.words[0].topic = "other"
    assert check_structure(sample_puzzle) == check_full(sample_puzzle) == []


def test_an_unplayed_puzzle_passes_structure_only(sample_puzzle):
    sample_puzzle.plays = []
    assert check_structure(sample_puzzle) == []
    assert check_full(sample_puzzle) == ["need one play per persona"]


def test_malformed_data_is_an_error_not_a_crash():
    assert check_raw({})[0].startswith("bad format: KeyError")
