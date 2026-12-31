"""One persona's game: ask the model about clues, guess, and use the letters won."""

import re
from collections.abc import Callable, Collection, Sequence
from typing import NamedTuple

from xword.llm import LLM, LLMError
from xword.player.bm25 import BM25
from xword.player.chunks import Chunk, make_chunks
from xword.player.constants import (
    MAX_TOKENS,
    MAX_TRIES,
    MIN_CONFIDENCE,
    NOTES_PER_CLUE,
    SEED,
    TEMPERATURE,
)
from xword.player.fingerprint import fingerprint
from xword.player.prompts import SCHEMA, build_messages
from xword.types import Doc, Persona, PlayTrace, PublicPuzzle, PublicWord, TraceStep


class Candidate(NamedTuple):
    answer: str
    confidence: float  # 0 to 100


class Question(NamedTuple):
    """What the player asks itself about one word."""

    clue: str
    pattern: str  # "W_C__T"
    wrong: tuple[str, ...] = ()  # guesses already made and refused


class Notes:
    """The persona's reading, searchable by clue. Built afresh for every game."""

    def __init__(self, docs: Sequence[Doc]):
        self._chunks = make_chunks(docs)
        self._index = BM25([chunk.text for chunk in self._chunks])

    def about(self, clue: str) -> list[Chunk]:
        return [self._chunks[i] for i in self._index.top(clue, NOTES_PER_CLUE)]


def usable(reply: dict | None, pattern: str, wrong: Collection[str]) -> list[Candidate]:
    """The candidates that could go in the grid, most confident first."""
    items = reply.get("candidates") if reply else None
    fits = re.compile(pattern.replace("_", "[A-Z]"))
    found: list[Candidate] = []
    for item in items if isinstance(items, list) else []:
        try:
            answer = item["answer"].strip().upper()
            confidence = float(item["confidence"])
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        # A confidence of NaN fails the range test, so it is dropped too.
        if fits.fullmatch(answer) and answer not in wrong and 0 <= confidence <= 100:
            found.append(Candidate(answer, confidence))
    return sorted(found, key=lambda candidate: -candidate.confidence)


def propose(questions: Sequence[Question], notes: Notes, llm: LLM) -> list[list[Candidate]]:
    """Candidates for each question, in order: one model request each, sent together."""
    replies = llm.map_json(
        [build_messages(q.clue, q.pattern, notes.about(q.clue), q.wrong) for q in questions],
        json_schema=SCHEMA, max_tokens=MAX_TOKENS, temperature=TEMPERATURE, seed=SEED,
    )
    if len(replies) > 1 and all(reply is None for reply in replies):
        # A dead server must not be recorded as a player who knew nothing.
        raise LLMError("the model answered none of the player's questions")
    return [usable(reply, q.pattern, q.wrong) for reply, q in zip(replies, questions, strict=True)]


class Board:
    """The letters won so far. A letter of one word is also a letter of the word crossing it."""

    def __init__(self) -> None:
        self._letters: dict[tuple[int, int], str] = {}

    @staticmethod
    def _cells(word: PublicWord) -> list[tuple[int, int]]:
        down = word.direction == "down"
        return [(word.row + i * down, word.col + i * (not down)) for i in range(word.length)]

    def pattern(self, word: PublicWord) -> str:
        return "".join(self._letters.get(cell, "_") for cell in self._cells(word))

    def write(self, word: PublicWord, answer: str) -> None:
        self._letters.update(zip(self._cells(word), answer, strict=True))


def _id_order(word: PublicWord) -> tuple[int, str]:
    return int(word.id[:-1]), word.id[-1]


def play(
    public: PublicPuzzle, docs: list[Doc], persona: Persona,
    submit: Callable[[str, str], bool], is_over: Callable[[], bool], llm: LLM,
) -> PlayTrace:
    """Play one puzzle to its end. Everything learned on the way is dropped on return."""
    words = sorted(public.words, key=_id_order)
    notes = Notes(docs)
    board = Board()
    asked: dict[str, str] = {}  # word id -> the pattern it had when the model was last asked
    ideas: dict[str, list[Candidate]] = {word.id: [] for word in words}
    wrong: dict[str, list[str]] = {word.id: [] for word in words}
    solved: set[str] = set()
    steps: list[TraceStep] = []
    llm_calls = 0

    def attempt(word: PublicWord, guess: str, confidence: float) -> bool:
        pattern = board.pattern(word)
        correct = submit(word.id, guess)
        steps.append(TraceStep(
            word=word.id, guess=guess, correct=correct, confidence=confidence,
            pattern=pattern, attempt_no=len(wrong[word.id]) + 1,
        ))
        return correct

    while not is_over():
        changed = [
            word for word in words
            if word.id not in solved and len(wrong[word.id]) < MAX_TRIES
            and asked.get(word.id) != board.pattern(word)
        ]
        if changed:
            questions = [
                Question(word.clue, board.pattern(word), tuple(wrong[word.id])) for word in changed
            ]
            llm_calls += len(questions)
            for word, question, found in zip(
                changed, questions, propose(questions, notes, llm), strict=True
            ):
                asked[word.id] = question.pattern
                ideas[word.id] = found

        sure = [word for word in words if ideas[word.id]
                and ideas[word.id][0].confidence >= MIN_CONFIDENCE]
        if not sure:
            for word in words:
                if word.id not in solved and not wrong[word.id] and not is_over():
                    attempt(word, "", 0.0)
            break

        word = max(sure, key=lambda word: ideas[word.id][0].confidence)  # ties: first in id order
        guess, confidence = ideas[word.id][0]
        # Right or wrong, these ideas are spent: a second try has to wait for a new letter.
        ideas[word.id] = []
        if attempt(word, guess, confidence):
            solved.add(word.id)
            board.write(word, guess)
        else:
            wrong[word.id].append(guess)

    return PlayTrace(
        persona=persona.id, steps=steps, llm_calls=llm_calls, player_fingerprint=fingerprint()
    )
