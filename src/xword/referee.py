"""Hides the answers from the player, judges its guesses and keeps the official record."""

from xword.types import Attempt, Persona, Play, PublicPuzzle, PublicWord, Puzzle


class GameOver(RuntimeError):
    """A guess was submitted after the game had ended."""


def public_view(puzzle: Puzzle) -> PublicPuzzle:
    """The puzzle as a player sees it: no answers, topics or sources."""
    return PublicPuzzle(
        puzzle_id=puzzle.puzzle_id,
        news_date=puzzle.news_date,
        mask=["".join("#" if cell == "#" else "." for cell in row) for row in puzzle.grid],
        words=[
            PublicWord(
                id=word.id, direction=word.direction, row=word.row, col=word.col,
                length=len(word.answer), clue=word.clue,
            )
            for word in puzzle.words
        ],
    )


class Referee:
    """One persona's game on one puzzle."""

    def __init__(self, puzzle: Puzzle, persona: Persona):
        self._answers = {word.id: word.answer for word in puzzle.words}
        self._persona = persona
        self._attempts: list[Attempt] = []
        self._solved: set[str] = set()
        self._streak = 0

    def submit(self, word_id: str, guess: str) -> bool:
        """Record a guess and say whether it is right. An empty guess is a miss."""
        if self.over:
            raise GameOver(f"{self._persona.id} has already finished this puzzle")
        if word_id not in self._answers:
            raise ValueError(f"no word {word_id!r} in this puzzle")
        guess = guess.strip().upper()
        self._attempts.append(Attempt(word=word_id, guess=guess))
        correct = guess == self._answers[word_id]
        if correct:
            self._solved.add(word_id)
            self._streak = 0
        else:
            self._streak += 1
        return correct

    @property
    def _gave_up(self) -> bool:
        return self._streak >= self._persona.miss_limit

    @property
    def over(self) -> bool:
        return self._gave_up or len(self._solved) == len(self._answers)

    def play(self) -> Play:
        """The record in the submission format."""
        return Play(
            persona=self._persona.id,
            attempts=[attempt.model_copy() for attempt in self._attempts],
            gave_up=self._gave_up,
            words_solved=len(self._solved),
        )
