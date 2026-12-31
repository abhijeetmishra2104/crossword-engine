"""A small mutable 9x9 board that knows where a word may legally go."""

from typing import NamedTuple

from xword.types import Direction
from xword.validate import SIZE, derive_slots

EMPTY = "#"
# Rows and columns are 1-based, like the puzzle file. The board is stored flat with a border of
# empty cells around it, so looking one step past the edge needs no special case.
WIDTH = SIZE + 2
STEP: dict[Direction, int] = {"across": 1, "down": WIDTH}


class Spot(NamedTuple):
    word: str
    row: int
    col: int
    direction: Direction


class Board:
    def __init__(self) -> None:
        self.placed: list[Spot] = []
        self._letters = [EMPTY] * (WIDTH * WIDTH)
        # Which cells are covered by a word in each direction. Covered by both means crossed.
        self._covered: dict[Direction, set[int]] = {"across": set(), "down": set()}

    def can_place(self, word: str, row: int, col: int, direction: Direction) -> bool:
        """True if the word fits and creates no run of letters other than itself."""
        end = (col if direction == "across" else row) + len(word) - 1
        if row < 1 or col < 1 or row > SIZE or col > SIZE or end > SIZE:
            return False
        if any(spot.word == word for spot in self.placed):
            return False
        letters, covered = self._letters, self._covered[direction]
        step = STEP[direction]
        side = STEP["down" if direction == "across" else "across"]
        cell = row * WIDTH + col
        if letters[cell - step] != EMPTY or letters[cell + step * len(word)] != EMPTY:
            return False
        for letter in word:
            if letters[cell] == EMPTY:
                if letters[cell - side] != EMPTY or letters[cell + side] != EMPTY:
                    return False
            elif letters[cell] != letter or cell in covered:
                return False
            cell += step
        return True

    def place(self, spot: Spot) -> None:
        if not self.can_place(*spot):
            raise ValueError(f"{spot} does not fit")
        for cell, letter in zip(self._cells(spot), spot.word):
            self._letters[cell] = letter
            self._covered[spot.direction].add(cell)
        self.placed.append(spot)

    def remove(self, spot: Spot) -> None:
        """Take a word off, leaving the letters that a crossing word still uses."""
        self.placed.remove(spot)
        other = self._covered["down" if spot.direction == "across" else "across"]
        for cell in self._cells(spot):
            self._covered[spot.direction].remove(cell)
            if cell not in other:
                self._letters[cell] = EMPTY

    def crossings(self, spot: Spot) -> int:
        """How many of the spot's cells already hold a letter."""
        return sum(self._letters[cell] != EMPTY for cell in self._cells(spot))

    def crossing_spots(self, word: str) -> list[Spot]:
        """Every legal place for the word that crosses at least one word on the board."""
        across, down = self._covered["across"], self._covered["down"]
        found: dict[Spot, None] = {}  # a dict keeps the order fixed; a word may cross twice
        for cell in sorted(across ^ down):
            direction: Direction = "down" if cell in across else "across"
            letter = self._letters[cell]
            for offset, own in enumerate(word):
                if own != letter:
                    continue
                row, col = divmod(cell - offset * STEP[direction], WIDTH)
                if self.can_place(word, row, col, direction):
                    found[Spot(word, row, col, direction)] = None
        return list(found)

    def crossed(self) -> dict[str, int]:
        """For each placed word, how many of its letters are shared with another word."""
        shared = self._covered["across"] & self._covered["down"]
        return {spot.word: sum(c in shared for c in self._cells(spot)) for spot in self.placed}

    def grid(self) -> list[str]:
        return [
            "".join(self._letters[row * WIDTH + 1 : row * WIDTH + 1 + SIZE])
            for row in range(1, SIZE + 1)
        ]

    def is_legal(self) -> bool:
        """The checker's own reading of the grid finds the placed words and nothing else."""
        slots = [(s.answer, s.row, s.col, s.direction) for s in derive_slots(self.grid())]
        return sorted(slots) == sorted(self.placed)

    @staticmethod
    def _cells(spot: Spot) -> range:
        start, step = spot.row * WIDTH + spot.col, STEP[spot.direction]
        return range(start, start + step * len(spot.word), step)
