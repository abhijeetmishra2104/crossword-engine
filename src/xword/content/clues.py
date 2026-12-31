"""Write three clues per answer, and refuse the ones that leak, ramble or repeat the headline."""

import re
from collections import Counter
from collections.abc import Sequence
from typing import get_args

from xword.content.mine import FAILED, ask_all
from xword.content.prompts import CLUES_SCHEMA, clue_messages
from xword.content.text import content_words, is_only_a_date, tokens
from xword.llm import LLM
from xword.types import Candidate, Level, NewsDay
from xword.validate import clue_leaks

LEVELS: tuple[int, ...] = get_args(Level)
MIN_WORDS, MAX_WORDS = 4, 14
MAX_HEADLINE_SHARE = 0.7
MAX_TOKENS = 250
BANNED = re.compile(
    r"\b(this (person|word|answer|name)|the (answer|headline|article|evidence))\b", re.I
)
EMPTY_LABEL = re.compile(
    r"^(the |an? )?(individual|person|official|(title|name|surname|term|word) (of|for|used)\b)", re.I
)


def tidy(clue: str) -> str:
    """Drop outer spaces and a closing full stop, which the model adds now and then."""
    clue = clue.strip()
    return clue[:-1] if clue.endswith(".") and not clue.endswith("..") else clue


def has_stem(answer: str, clue: str) -> bool:
    """True if a word of the clue starts like the answer, so WICKET is not clued with "wickets"."""
    stem = answer[:max(4, len(answer) - 2)].lower()
    return any(word.startswith(stem) for word in tokens(clue))


def clue_problem(answer: str, clue: str, level: int, headline: str) -> str | None:
    """Why this clue cannot be used, in words the model can act on, or None."""
    if "\n" in clue:
        return "it is more than one line"
    if not MIN_WORDS <= len(clue.split()) <= MAX_WORDS:
        return f"it must have {MIN_WORDS} to {MAX_WORDS} words"
    if clue_leaks(answer, clue) or has_stem(answer, clue):
        return "it contains the answer or a form of it"
    if "?" in clue or "__" in clue:
        return "it has a question mark or a blank"
    if BANNED.search(clue):
        return "it talks about the puzzle or the article instead of the story"
    if EMPTY_LABEL.search(clue):
        return "it opens with an empty label; name the real role or start with the action"
    if is_only_a_date(clue):
        return "a date is its only hook"
    words = content_words(clue)
    known = set(content_words(headline))
    if level > 1 and sum(w in known for w in words) >= MAX_HEADLINE_SHARE * len(words):
        return "it only repeats the headline; use a detail from the evidence"
    return None


def _sort(
    cand: Candidate, reply: dict | None, wanted: Sequence[int], headline: str,
    tally: Counter[str],
) -> dict[int, tuple[str, str]]:
    """Put the clues that pass into `cand` and return the failed levels with the reasons."""
    failed = {}
    for level in wanted:
        if reply is None:
            tally[FAILED] += 1
            failed[level] = ("", FAILED)
            continue
        tally["clues checked"] += 1
        clue = tidy(str(reply[f"level{level}"]))
        problem = clue_problem(cand.answer, clue, level, headline)
        if problem is None and clue.lower() in {c.lower() for c in cand.clues.values()}:
            problem = "it repeats another level"
        if problem:
            tally[problem] += 1
            failed[level] = (clue, problem)
        else:
            cand.clues[level] = clue
    return failed


def clue_all(
    cands: Sequence[Candidate], day: NewsDay, playbook: Sequence[str], llm: LLM,
    tally: Counter[str],
) -> list[Candidate]:
    """`write_clues`, counting in `tally` what was rejected and why."""
    headlines = {article.id: article.title for article in day.articles}
    cands = [cand.model_copy(update={"clues": {}}) for cand in cands]
    replies = ask_all(
        llm, [clue_messages(c, headlines[c.article_id], playbook) for c in cands],
        CLUES_SCHEMA, MAX_TOKENS,
    )
    again = []
    for cand, reply in zip(cands, replies, strict=True):
        if failed := _sort(cand, reply, LEVELS, headlines[cand.article_id], tally):
            again.append((cand, failed))
    # Not ask_all: if every retry fails, the clues that already passed are still good.
    replies = llm.map_json(
        [
            clue_messages(c, headlines[c.article_id], playbook,
                          {level: why for level, why in failed.items() if why[1] != FAILED})
            for c, failed in again
        ],
        json_schema=CLUES_SCHEMA, max_tokens=MAX_TOKENS,
    )
    for (cand, failed), reply in zip(again, replies, strict=True):
        tally["levels dropped"] += len(
            _sort(cand, reply, list(failed), headlines[cand.article_id], tally)
        )
    for cand in cands:
        cand.clues = dict(sorted(cand.clues.items()))
    return [cand for cand in cands if cand.clues]


def write_clues(
    cands: list[Candidate], day: NewsDay, playbook: list[str], llm: LLM
) -> list[Candidate]:
    """The candidates with their clues, without those for which no clue passed the checks."""
    return clue_all(cands, day, playbook, llm, Counter())
