"""Find a day's answers: the model proposes, the code checks every claim against the article."""

import re
from collections import Counter
from collections.abc import Sequence

from xword.content.prompts import MAX_ANSWERS, MINE_SCHEMA, mine_messages
from xword.content.text import flat, fold, has_word, illness_words, is_initials, stop_words
from xword.llm import LLM, LLMError
from xword.personas import PERSONAS
from xword.types import Article, Candidate, NewsDay

POOL_MIN = 36
POOL_MAX = 48
MAX_PER_ARTICLE = 2
MAX_OTHER = 6                        # nobody reads topic "other" in full, so a few are plenty
MIN_EVIDENCE_WORDS = 5
MAX_TOKENS = 1200
MAIN_TOPICS = tuple(persona.topic for persona in PERSONAS.values())
FAILED = "model request failed"


def usable(article: Article) -> bool:
    """Exam quizzes hold deliberately false statements, so they are never evidence."""
    return "upsc" not in article.section


def ask_all(llm: LLM, batch: list[list[dict]], schema: dict, max_tokens: int) -> list[dict | None]:
    """One answer per request, None where one failed. Raises if every one of them failed."""
    replies = llm.map_json(batch, json_schema=schema, max_tokens=max_tokens)
    if batch and all(reply is None for reply in replies):
        raise LLMError(f"the model answered none of {len(batch)} requests")
    return replies


def _problem(answer: str, evidence: str, article: Article, headlines: str) -> str | None:
    if not re.fullmatch(r"[A-Z]{3,9}", answer):
        return "not one word of 3 to 9 letters"
    if answer.lower() in stop_words():
        return "on the stop-list"
    if answer.lower() in illness_words():
        return "an illness or suffering"
    if not has_word(f"{article.title}\n{article.text}", answer):
        return "answer not in the article"
    if is_initials(f"{article.title}\n{article.text}", answer) and not has_word(headlines, answer):
        return "initials that no headline uses"
    if len(evidence.split()) < MIN_EVIDENCE_WORDS or flat(evidence) not in flat(article.text):
        return "evidence not in the article"
    if not has_word(evidence, answer):
        return "evidence does not name the answer"
    return None


def _candidates(
    article: Article, reply: dict, headlines: str, tally: Counter[str]
) -> list[Candidate]:
    if reply["sensitive"]:
        tally["sensitive article"] += 1
        return []
    found = []
    for item in reply["answers"][:MAX_ANSWERS]:
        tally["proposed"] += 1
        answer = fold(item["answer"].strip()).upper()
        evidence = " ".join(item["evidence"].split())
        if problem := _problem(answer, evidence, article, headlines):
            tally[problem] += 1
            continue
        found.append(Candidate(
            answer=answer, article_id=article.id, topic=article.topic, kind=item["kind"],
            in_headline=has_word(headlines, answer), evidence=evidence,
            salience=min(5, max(1, int(item["salience"]))),
        ))
    return found


def _rank(cand: Candidate) -> tuple[int, str, str]:
    return -cand.salience, cand.answer, cand.article_id


def _distinct(found: Sequence[Candidate], tally: Counter[str]) -> list[Candidate]:
    """Best first, without repeats, forms of one word (WIN, WINNER) or a third from one article.

    An article gives its best name and its best ordinary word before two of either, because a
    grid of surnames is no fun.
    """
    kept: list[Candidate] = []
    per_article: Counter[str] = Counter()
    kinds: Counter[tuple[str, str]] = Counter()
    order = []
    for cand in sorted(found, key=_rank):
        order.append((kinds[cand.article_id, cand.kind], _rank(cand), cand))
        kinds[cand.article_id, cand.kind] += 1
    for _, _, cand in sorted(order, key=lambda entry: entry[:2]):
        if any(cand.answer.startswith(k.answer) or k.answer.startswith(cand.answer) for k in kept):
            tally["repeat or form of a better answer"] += 1
        elif per_article[cand.article_id] >= MAX_PER_ARTICLE:
            tally["third answer from one article"] += 1
        else:
            per_article[cand.article_id] += 1
            kept.append(cand)
    return sorted(kept, key=_rank)


def _alternate(ranked: Sequence[Candidate]) -> list[Candidate]:
    """One seen in a headline, one only in a body, and so on: every persona reads all headlines, so
    a pool without body answers would leave the planner nothing to tell the personas apart with."""
    seen = [c for c in ranked if c.in_headline]
    hidden = [c for c in ranked if not c.in_headline]
    pairs = [c for pair in zip(seen, hidden, strict=False) for c in pair]
    shorter = min(len(seen), len(hidden))
    return pairs + seen[shorter:] + hidden[shorter:]


def _balance(ranked: Sequence[Candidate], tally: Counter[str]) -> list[Candidate]:
    """At most POOL_MAX, dealt one main topic at a time so that none crowds out another."""
    queues = {
        topic: _alternate([c for c in ranked if c.topic == topic]) for topic in MAIN_TOPICS
    }
    other = [c for c in ranked if c.topic not in MAIN_TOPICS]
    room = POOL_MAX - min(MAX_OTHER, len(other))
    pool: list[Candidate] = []
    while len(pool) < room and any(queues.values()):
        for topic in MAIN_TOPICS:
            if queues[topic] and len(pool) < room:
                pool.append(queues[topic].pop(0))
    pool += other[:max(MAX_OTHER, POOL_MIN - len(pool))]
    tally["over the pool size"] += len(ranked) - len(pool)
    return sorted(pool, key=_rank)


def mine(day: NewsDay, llm: LLM, tally: Counter[str]) -> list[Candidate]:
    """`mine_candidates`, counting in `tally` what was dropped and why."""
    articles = [article for article in day.articles if usable(article)]
    replies = ask_all(llm, [mine_messages(a) for a in articles], MINE_SCHEMA, MAX_TOKENS)
    headlines = "\n".join(article.title for article in day.articles)
    found: list[Candidate] = []
    for article, reply in zip(articles, replies, strict=True):
        if reply is None:
            tally[FAILED] += 1
        else:
            found += _candidates(article, reply, headlines, tally)
    return _balance(_distinct(found, tally), tally)


def mine_candidates(day: NewsDay, llm: LLM) -> list[Candidate]:
    """The day's pool of answers, best first, without clues yet."""
    return mine(day, llm, Counter())
