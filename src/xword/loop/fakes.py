"""Offline stand-ins for the demo and the tests: made-up news, a scripted creator model and the
simulated player of `xword.brain.sim`."""

import re
from collections.abc import Sequence
from pathlib import Path

from xword.brain.sim import play_through
from xword.content import mine_candidates, write_clues
from xword.content.clues import has_stem
from xword.content.prompts import CLUES_SCHEMA, MINE_SCHEMA, VERIFY_SCHEMA
from xword.content.text import stop_words
from xword.llm import LLM, FakeLLM
from xword.loop.prompts import REFLECT_SCHEMA
from xword.loop.tools import PlayFn, Tools
from xword.types import Candidate, NewsDay, PlayTrace, WordMeta

NEWS = Path(__file__).resolve().parents[3] / "fixtures/news"
ROUNDS = 5
MAX_LAYOUTS = 40


def demo_dates() -> list[str]:
    """The fixture days, repeated until there are enough."""
    days = sorted(path.stem for path in NEWS.glob("*.json"))
    return [days[i % len(days)] for i in range(ROUNDS)]


def _field(messages: list[dict], name: str) -> str:
    return re.search(rf"^{name}: (.*)$", messages[1]["content"], re.M)[1]


def _mine(messages: list[dict]) -> dict:
    """Two names and two ordinary words, from the sentences that hold them."""
    headline = _field(messages, "Headline")
    body = messages[1]["content"].split("Body:\n", 1)[1]
    found: dict[str, list[dict]] = {"proper": [], "common": []}
    seen = set()
    for sentence in re.split(r"(?<=\.)\s+", body):
        if len(sentence.split()) < 5:
            continue
        for word in re.findall(r"\b[A-Za-z]{4,9}\b", sentence.split(" ", 1)[1]):
            if word.lower() in stop_words() or word.lower() in seen:
                continue
            seen.add(word.lower())
            found["proper" if word[0].isupper() else "common"].append({
                "answer": word.upper(), "evidence": sentence,
                "kind": "proper" if word[0].isupper() else "common",
                "salience": 4 if word.lower() in headline.lower() else 3,
            })
    # A pool of 24 long words rarely fits a grid, so words of about five letters come first.
    for items in found.values():
        items.sort(key=lambda item: abs(len(item["answer"]) - 5))
    return {"sensitive": False, "answers": found["proper"][:2] + found["common"][:2]}


def _clues(messages: list[dict]) -> dict:
    """Pieces of the headline and the evidence with the answer cut out. Not good, but legal."""
    answer = _field(messages, "Answer").split()[0]

    def piece(text: str) -> list[str]:
        return [word for word in re.findall(r"[\w'-]+", text) if not has_stem(answer, word)]

    evidence = piece(_field(messages, "Evidence"))
    return {
        "level1": "In the news: " + " ".join(piece(_field(messages, "Headline"))[:6]),
        "level2": "A detail here: " + " ".join(evidence[:7]),
        "level3": "Think of this: " + " ".join(evidence[-5:]),
    }


def _reflect(messages: list[dict]) -> dict:
    """One rule about the word fewest readers solved; a second round rewrites it."""
    text = messages[1]["content"]
    blocks = re.findall(r"^(\d+[AD]) \w+ \| level (\d)(.*?)(?=^\d+[AD] |\nPlaybook)", text,
                        re.M | re.S)
    word_id, level, _ = min(blocks, key=lambda block: block[2].count(": solved"))
    known = re.findall(r"^(r\d+): ", text, re.M)
    return {
        "diagnosis": f"Scripted demo answer: {word_id}, at level {level}, beat the most readers.",
        "edits": [{
            "op": "replace" if known else "add",
            "rule_id": known[0] if known else None,
            "text": f"Give a level-{level} clue one concrete hook that names what the answer did.",
            "evidence": [word_id],
        }],
    }


def scripted_answer(messages: list[dict], json_schema: dict | None) -> dict:
    if json_schema == MINE_SCHEMA:
        return _mine(messages)
    if json_schema == CLUES_SCHEMA:
        return _clues(messages)
    if json_schema == VERIFY_SCHEMA:
        return {"supported": True, "unique": True, "tasteful": True, "problem": ""}
    if json_schema == REFLECT_SCHEMA:
        return _reflect(messages)
    raise ValueError("the demo model has no script for this request")


def _find_candidates(day: NewsDay, playbook: Sequence[str], llm: LLM) -> list[Candidate]:
    """Not the cached way: the demo leaves nothing behind."""
    return write_clues(mine_candidates(day, llm), day, list(playbook), llm)


def _seat_player(metas: list[WordMeta], seed: int) -> PlayFn:
    """The simulated player cannot read, so it must be told what kind of word each one is."""
    def play(_public, _docs, persona, submit, is_over) -> PlayTrace:
        play_through(persona.id, metas, submit, is_over, seed)
        return PlayTrace(persona=persona.id, steps=[], llm_calls=0, player_fingerprint="simulated")

    return play


def demo_tools() -> Tools:
    return Tools(
        load_day=lambda date: NewsDay.model_validate_json(
            (NEWS / f"{date}.json").read_text(encoding="utf-8")
        ),
        creator=FakeLLM(scripted_answer),
        find_candidates=_find_candidates,
        seat_player=_seat_player,
        fingerprint=lambda: "simulated",
        max_layouts=MAX_LAYOUTS,
    )
