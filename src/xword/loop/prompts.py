"""What the creator is asked after each round: what did these games teach you about clues?"""

from collections.abc import Sequence

from xword.brain import Rule
from xword.personas import PERSONAS
from xword.types import Play, Puzzle, WordMeta

MAX_EDITS = 3
MAX_RULES = 8
MAX_RULE_WORDS = 30
MAX_DIAGNOSIS_WORDS = 60

_TEXT = {"type": "string"}
_TEXT_OR_NULL = {"anyOf": [{"type": "string"}, {"type": "null"}]}

REFLECT_SCHEMA = {
    "type": "object",
    "properties": {
        "diagnosis": _TEXT,
        "edits": {
            "type": "array",
            "maxItems": MAX_EDITS,
            "items": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "enum": ["add", "replace", "remove"]},
                    "rule_id": _TEXT_OR_NULL,
                    "text": _TEXT_OR_NULL,
                    "evidence": {"type": "array", "items": _TEXT},
                },
                "required": ["op", "rule_id", "text", "evidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["diagnosis", "edits"],
    "additionalProperties": False,
}

REFLECT_SYSTEM = f"""You improve the clue-writing playbook of a daily news crossword. Three \
readers have just played one puzzle of 8 words. Each reads the full articles of one topic and only \
the headlines of everything else. The aim is that each reader solves 5 or 6 of the 8 words: 7 or 8 \
means the clues were too easy, 4 or fewer means they were too hard.

Every answer has a clue at one of three levels: 1 can be answered from the headline alone, 2 needs \
a detail from the article, 3 needs such a detail and is told indirectly.

Study who solved what and every wrong guess. Then write:
- "diagnosis": at most {MAX_DIAGNOSIS_WORDS} words on what the clues did to these three readers.
- "edits": at most {MAX_EDITS} changes to the playbook. An empty list is right when the games \
teach nothing new.

Each edit:
- "op": "add" a rule, "replace" the text of a rule, or "remove" a rule.
- "rule_id": the rule to replace or remove, null for "add".
- "text": the rule, at most {MAX_RULE_WORDS} words, null for "remove".
- "evidence": the ids of the words in this puzzle that taught you this, such as "3A". Never empty.

Rules are advice to the clue writer about how to write clues:
- what made a clue too easy for readers who had seen only the headline,
- what made a clue too hard for the reader who had the full article,
- what made a clue ambiguous, because a wrong guess fitted it.
A rule must help with tomorrow's news, so never name an answer, a person or a story in it. Do not \
write rules about the mix of topics or how many clues of each level to use: a statistical model \
handles those. The playbook holds at most {MAX_RULES} rules. Prefer replacing a rule over adding \
one that says nearly the same."""


def _game(word_id: str, answer: str, play: Play) -> str:
    guesses = [attempt.guess for attempt in play.attempts if attempt.word == word_id]
    if not guesses:
        return "never tried"
    listed = ", ".join(guess or "(blank)" for guess in guesses)
    return f"{'solved' if answer in guesses else 'not solved'}, guesses: {listed}"


def reflect_messages(
    puzzle: Puzzle, metas: Sequence[WordMeta], playbook: Sequence[Rule]
) -> list[dict]:
    notes = {meta.word_id: meta for meta in metas}
    lines = ["Readers:"]
    for play in puzzle.plays:
        lines.append(
            f"- {play.persona} (full articles on {PERSONAS[play.persona].topic}): solved "
            f"{play.words_solved} of {len(puzzle.words)}, "
            f"{'gave up' if play.gave_up else 'did not give up'}"
        )
    lines.append("\nWords:")
    for word in puzzle.words:
        meta = notes[word.id]
        lines.append(
            f"{word.id} {word.answer} | level {meta.level} | topic {word.topic} | "
            f"{'in a headline' if meta.in_headline else 'only in an article body'} | "
            f"{meta.kind} word\n  clue: {word.clue}"
        )
        lines += [
            f"  {play.persona}: {_game(word.id, word.answer, play)}" for play in puzzle.plays
        ]
    lines.append("\nPlaybook now:")
    lines += [f"{rule.id}: {rule.text}" for rule in playbook] or ["(empty)"]
    return [
        {"role": "system", "content": REFLECT_SYSTEM},
        {"role": "user", "content": "\n".join(lines)},
    ]
