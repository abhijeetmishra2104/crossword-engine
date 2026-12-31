"""Everything the player says to the model."""

from collections.abc import Sequence

from xword.player.chunks import Chunk
from xword.player.constants import MAX_CANDIDATES

SYSTEM = (
    "You are solving a news crossword. You know only what is in your reading notes, plus ordinary "
    "general knowledge. You have not seen any other news. Answer with single words in capital "
    "letters and no spaces."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "candidates": {
            "type": "array",
            "maxItems": MAX_CANDIDATES,
            "items": {
                "type": "object",
                "properties": {
                    "answer": {"type": "string"},
                    "confidence": {"type": "number"},
                },
                "required": ["answer", "confidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["candidates"],
    "additionalProperties": False,
}


def build_messages(
    clue: str, pattern: str, notes: Sequence[Chunk], wrong: Sequence[str]
) -> list[dict]:
    """The question for one word. `pattern` has `_` for each unknown letter."""
    reading = "\n".join(f"{note.kind}: {note.text}" for note in notes) or "(nothing relevant)"
    user = f"""Clue: {clue}
Length: {len(pattern)} letters
Pattern: {pattern}

Reading notes:
{reading}

Already tried and wrong: {", ".join(wrong) or "none"}

Give up to {MAX_CANDIDATES} candidate answers that fit the pattern exactly, best first, each with \
a confidence from 0 to 100 that it is right. If the notes do not point to an answer, give your \
best general-knowledge guess with a low confidence, or no candidates."""
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
