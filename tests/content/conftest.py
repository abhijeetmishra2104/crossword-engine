"""A fake creator model that answers from tables, and shortcuts to the fixture day's articles."""

import re
from collections.abc import Callable

import pytest

from xword.content.prompts import CLUES_SCHEMA, MINE_SCHEMA, VERIFY_SCHEMA
from xword.llm import FakeLLM
from xword.types import Article, NewsDay


def field(messages: list[dict], name: str) -> str:
    """The value of a "Name: value" line in the user message."""
    return re.search(rf"^{name}: (.*)$", messages[1]["content"], re.M)[1]


def proposal(answer: str, evidence: str, salience: int = 3, kind: str = "common") -> dict:
    return {"answer": answer, "kind": kind, "evidence": evidence, "salience": salience}


class ContentLLM(FakeLLM):
    """`mined` maps a headline to proposals, or to "sensitive". Every other story gives nothing.
    `clue` and `verdict` are functions of the messages."""

    def __init__(self, mined: dict | None = None, clue: Callable | None = None,
                 verdict: Callable | None = None):
        super().__init__(self._answer)
        self.mined = mined or {}
        self.clue = clue
        self.verdict = verdict
        self.asked: list[list[dict]] = []

    def _answer(self, messages, json_schema):
        self.asked.append(messages)
        if json_schema == MINE_SCHEMA:
            entry = self.mined.get(field(messages, "Headline"), [])
            sensitive = entry == "sensitive" or isinstance(entry, tuple)
            answers = entry[1] if isinstance(entry, tuple) else [] if sensitive else entry
            return {"sensitive": sensitive, "answers": answers}
        if json_schema == CLUES_SCHEMA:
            return self.clue(messages)
        assert json_schema == VERIFY_SCHEMA
        return self.verdict(messages)


def article(day: NewsDay, word: str) -> Article:
    """The article whose headline contains `word`."""
    return next(a for a in day.articles if word in a.title)


def sentence(day: NewsDay, word: str, title_word: str) -> str:
    """The first sentence with `word` in the body of that article."""
    text = article(day, title_word).text
    return next(s for s in re.split(r"(?<=\.) ", text) if word in s)


def _proposals(day: NewsDay) -> dict:
    """Two good answers from every article: capitalised or long words with their sentences."""
    mined = {}
    for story in day.articles:
        entries, seen = [], set()
        for line in re.split(r"(?<=\.) ", story.text):
            for word in re.findall(r"\b[a-z]{4,9}\b", line):
                if len(line.split()) >= 5 and word not in seen:
                    seen.add(word)
                    entries.append(proposal(word.upper(), line, 3))
        mined[story.title] = entries[::7][:4]
    return mined


@pytest.fixture
def full_llm(news_day) -> ContentLLM:
    """Mines every article of the fixture day and writes three passable clues per answer."""
    def clue(messages):
        code = "".join(chr(ord("a") + (ord(c) - 64) % 26) for c in field(messages, "Answer")[:3])
        return {f"level{n}": f"{word} zq{code} zebra quokka xylophone"
                for n, word in ((1, "Plain"), (2, "Odd"), (3, "Rare"))}

    return ContentLLM(_proposals(news_day), clue,
                      lambda _: {"supported": True, "unique": True, "tasteful": True, "problem": ""})
