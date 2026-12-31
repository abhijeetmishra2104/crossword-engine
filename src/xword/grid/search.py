"""Randomised search: grow a board one crossing word at a time, backing out of dead ends."""

import random
import time
from collections.abc import Callable, Iterator, Mapping, Sequence

from xword.grid.board import Board, Spot
from xword.types import Direction
from xword.validate import SIZE, WORDS

TRIES_PER_START = 40   # placements tried from one first word before starting again
SPOTS_PER_WORD = 2     # places tried for a word before moving on to another word
CROSSING_BONUS = 20.0  # how much likelier a place gets with each crossing beyond the first


def shuffled(words: Sequence[str], weights: Mapping[str, float], rng: random.Random) -> list[str]:
    """A weighted shuffle: heavier words tend to come first."""
    return sorted(words, key=lambda word: rng.expovariate(1.0) / weights[word])


def can_connect(words: Sequence[str]) -> bool:
    """False if no 8 of the words can be linked by shared letters, so searching is pointless."""
    groups: list[tuple[set[str], int]] = []  # letters of a linked group, and its word count
    for word in words:
        letters, count = set(word), 1
        separate = []
        for group in groups:
            if group[0] & letters:
                letters, count = letters | group[0], count + group[1]
            else:
                separate.append(group)
        groups = [*separate, (letters, count)]
    return any(count >= WORDS for _, count in groups)


def _first_spot(word: str, rng: random.Random) -> Spot:
    direction: Direction = rng.choice(("across", "down"))
    along, beside = rng.randint(1, SIZE + 1 - len(word)), rng.randint(1, SIZE)
    row, col = (beside, along) if direction == "across" else (along, beside)
    return Spot(word, row, col, direction)


def _pick_spots(board: Board, word: str, rng: random.Random) -> list[Spot]:
    """A few places for the word, favouring those that cross more than one word."""
    spots = board.crossing_spots(word)
    weight = {spot: CROSSING_BONUS ** (board.crossings(spot) - 1) for spot in spots}
    return sorted(spots, key=lambda spot: rng.expovariate(1.0) / weight[spot])[:SPOTS_PER_WORD]


def _grow(
    words: Sequence[str], weights: Mapping[str, float], rng: random.Random,
    out_of_time: Callable[[], bool],
) -> Board | None:
    """One start: a first word, then crossing words until there are 8, or None if it gets stuck."""
    order = shuffled(words, weights, rng)
    board = Board()
    board.place(_first_spot(order[0], rng))
    tries = TRIES_PER_START

    def extend() -> bool:
        nonlocal tries
        if len(board.placed) == WORDS:
            return True
        placed = {spot.word for spot in board.placed}
        for word in shuffled([w for w in words if w not in placed], weights, rng):
            for spot in _pick_spots(board, word, rng):
                if tries == 0 or out_of_time():
                    return False
                tries -= 1
                board.place(spot)
                # can_place is only a fast filter; the checker's own reading has the last word.
                if board.is_legal() and extend():
                    return True
                board.remove(spot)
        return False

    return board if extend() else None


def search(
    words: Sequence[str], weights: Mapping[str, float], *, seed: int, deadline: float
) -> Iterator[Board | None]:
    """Yield the result of one start after another, None for a failed one, until the deadline.

    `words` must be different, each 3 to 9 letters with a weight above 0. `deadline` is a
    `time.monotonic()` value. The caller decides when it has seen enough.
    """
    if len(words) < WORDS or not can_connect(words):
        return
    rng = random.Random(seed)

    def out_of_time() -> bool:
        return time.monotonic() >= deadline

    while not out_of_time():
        yield _grow(words, weights, rng, out_of_time)
