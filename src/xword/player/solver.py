"""One persona's game: ask the model about clues, guess, and use the letters won."""

import re
from collections.abc import Collection, Sequence
from typing import NamedTuple

from xword.llm import LLM, LLMError
from xword.player.bm25 import BM25
from xword.player.chunks import Chunk, make_chunks
from xword.player.constants import MAX_TOKENS, NOTES_PER_CLUE, SEED, TEMPERATURE
from xword.player.prompts import SCHEMA, build_messages
from xword.types import Doc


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
