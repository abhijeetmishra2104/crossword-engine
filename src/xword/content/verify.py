"""A last check of the 8 chosen clues: is each one true, does it point to one answer, and is
it fit to play with?"""

from xword.content.mine import ask_all
from xword.content.prompts import VERIFY_SCHEMA, verify_messages
from xword.content.text import has_word
from xword.llm import LLM
from xword.types import NewsDay, Puzzle

MAX_TOKENS = 150


def _spoilers(puzzle: Puzzle) -> dict[str, str]:
    """Clues that print another answer of the same puzzle."""
    return {
        word.id: f"the clue gives away {other.id}"
        for word in puzzle.words for other in puzzle.words
        if other.id != word.id and has_word(word.clue, other.answer)
    }


def verify_clues(puzzle: Puzzle, day: NewsDay, llm: LLM) -> dict[str, str]:
    """Word id to what is wrong with its clue. Empty when all 8 are fine.

    The clue is held against the whole article, which the word's source link identifies.
    """
    articles = {article.url: article for article in day.articles}
    replies = ask_all(
        llm,
        [verify_messages(articles[w.source.url], w.clue, w.answer) for w in puzzle.words],
        VERIFY_SCHEMA, MAX_TOKENS,
    )
    problems = _spoilers(puzzle)
    for word, reply in zip(puzzle.words, replies, strict=True):
        if reply is None:
            problems[word.id] = "the clue could not be checked"
        elif not reply["supported"]:
            problems[word.id] = reply["problem"] or "the article does not support the clue"
        elif not reply["unique"]:
            problems[word.id] = reply["problem"] or "another answer fits as well"
        elif not reply["tasteful"]:
            problems[word.id] = reply["problem"] or "it makes a game of someone's misfortune"
    return problems
