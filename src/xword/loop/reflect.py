"""The model proposes playbook edits from the plays; code decides which of them are allowed."""

from collections.abc import Collection, Sequence
from typing import Literal, NamedTuple

from pydantic import BaseModel, ValidationError

from xword.brain import CreatorState, Rule
from xword.llm import LLM, LLMError, LLMSetupError
from xword.loop.prompts import (
    MAX_DIAGNOSIS_WORDS,
    MAX_EDITS,
    MAX_RULE_WORDS,
    MAX_RULES,
    REFLECT_SCHEMA,
    reflect_messages,
)
from xword.types import Puzzle, WordMeta

MAX_TOKENS = 700


class Edit(BaseModel):
    op: Literal["add", "replace", "remove"]
    rule_id: str | None = None
    text: str | None = None
    evidence: list[str]


class PlaybookChange(BaseModel):
    op: Literal["add", "replace", "remove"]
    rule_id: str
    text: str | None                 # None for a removed rule
    evidence: list[str]
    old_text: str | None = None      # what a replaced or removed rule used to say


class Reflection(NamedTuple):
    state: CreatorState
    changes: list[PlaybookChange]
    diagnosis: str
    refused: list[str]               # edits the code did not allow, and why


def _same(text: str) -> str:
    return " ".join(text.casefold().split()).rstrip(".")


def _problem(edit: Edit, rules: Sequence[Rule], word_ids: Collection[str]) -> str | None:
    """Why this edit is not allowed, or None."""
    if not edit.evidence:
        return "it cites no words"
    if unknown := [word for word in edit.evidence if word not in word_ids]:
        return f"it cites {', '.join(unknown)}, not in this puzzle"
    if edit.op != "add" and edit.rule_id not in {rule.id for rule in rules}:
        return f"there is no rule {edit.rule_id}"
    if edit.op == "remove":
        return None
    if not edit.text:
        return "it has no text"
    if (length := len(edit.text.split())) > MAX_RULE_WORDS:
        return f"the rule has {length} words, more than {MAX_RULE_WORDS}"
    if _same(edit.text) in {_same(rule.text) for rule in rules}:
        return "the playbook already says this"
    if edit.op == "add" and len(rules) >= MAX_RULES:
        return f"the playbook already has {MAX_RULES} rules"
    return None


def apply_edits(
    playbook: Sequence[Rule], proposed: Sequence[object], word_ids: Collection[str], round_no: int
) -> tuple[list[Rule], list[PlaybookChange], list[str]]:
    """The new playbook, what changed, and the refused edits. Edits apply in the order given."""
    rules = list(playbook)
    changes: list[PlaybookChange] = []
    refused: list[str] = []
    next_id = 1 + max((int(rule.id[1:]) for rule in rules), default=0)
    for raw in proposed[:MAX_EDITS]:
        try:
            edit = Edit.model_validate(raw)
        except ValidationError:
            refused.append("an edit was not in the agreed form")
            continue
        if edit.text is not None:
            edit.text = " ".join(edit.text.split())
        if problem := _problem(edit, rules, word_ids):
            refused.append(f"{edit.op} {edit.rule_id or 'a rule'}: {problem}")
            continue
        if edit.op == "add":
            rule = Rule(id=f"r{next_id}", text=edit.text, evidence=edit.evidence,
                        added_round=round_no)
            next_id += 1
            rules.append(rule)
            changes.append(PlaybookChange(op="add", rule_id=rule.id, text=rule.text,
                                          evidence=rule.evidence))
            continue
        at = next(i for i, rule in enumerate(rules) if rule.id == edit.rule_id)
        old = rules[at]
        if edit.op == "remove":
            del rules[at]
        else:
            rules[at] = Rule(id=old.id, text=edit.text, evidence=edit.evidence,
                             added_round=round_no)
        changes.append(PlaybookChange(
            op=edit.op, rule_id=old.id, text=edit.text if edit.op == "replace" else None,
            evidence=edit.evidence, old_text=old.text,
        ))
    return rules, changes, refused


def _shorten(text: str) -> str:
    words = text.split()
    return " ".join(words[:MAX_DIAGNOSIS_WORDS]) + (
        " ..." if len(words) > MAX_DIAGNOSIS_WORDS else ""
    )


def reflect(
    state: CreatorState, puzzle: Puzzle, metas: Sequence[WordMeta], llm: LLM
) -> Reflection:
    """`state` with an edited playbook. It reads the puzzle with its plays and the creator's notes.

    `state` is the one `update` just returned, so its version is the number of the round played.
    If the model gives no usable answer the playbook stays as it is and the diagnosis says so.
    """
    try:
        reply = llm.chat_json(
            reflect_messages(puzzle, metas, state.playbook),
            json_schema=REFLECT_SCHEMA, max_tokens=MAX_TOKENS,
        )
        if not isinstance(reply["diagnosis"], str) or not isinstance(reply["edits"], list):
            raise LLMError("the answer was not in the agreed form")
    except LLMSetupError:
        raise  # a wrong key or address is not something to learn around
    except LLMError as error:
        return Reflection(state, [], f"No playbook change: the reflection failed ({error}).", [])
    rules, changes, refused = apply_edits(
        state.playbook, reply["edits"], {word.id for word in puzzle.words}, state.version
    )
    new_state = state.model_copy(deep=True, update={"playbook": rules})
    return Reflection(new_state, changes, _shorten(reply["diagnosis"]), refused)
