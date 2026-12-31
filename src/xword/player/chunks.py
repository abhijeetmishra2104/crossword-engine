"""Cut a persona's reading into short notes that can be searched."""

import re
from collections.abc import Sequence
from typing import Literal, NamedTuple

from xword.player.constants import CHUNK_WORDS
from xword.types import Doc


class Chunk(NamedTuple):
    kind: Literal["HEADLINE", "ARTICLE"]
    text: str


def split_body(text: str, size: int = CHUNK_WORDS) -> list[str]:
    """Pieces of whole sentences, at most `size` words each. Longer sentences are cut."""
    pieces: list[str] = []
    current: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        words = sentence.split()
        if current and len(current) + len(words) > size:
            pieces.append(" ".join(current))
            current = []
        current += words
        while len(current) > size:
            pieces.append(" ".join(current[:size]))
            current = current[size:]
    if current:
        pieces.append(" ".join(current))
    return pieces


def make_chunks(docs: Sequence[Doc]) -> list[Chunk]:
    """One chunk per headline, plus the body in pieces where the persona may read it."""
    chunks: list[Chunk] = []
    for doc in docs:
        chunks.append(Chunk("HEADLINE", doc.title))
        chunks += [Chunk("ARTICLE", f"{doc.title}: {piece}") for piece in split_body(doc.text or "")]
    return chunks
