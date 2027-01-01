"""The last check names the words whose clues are wrong."""

import pytest

from tests.content.conftest import ContentLLM, field
from xword.content import verify_clues
from xword.llm import FakeLLM, LLMError
from xword.types import Puzzle, Source


@pytest.fixture
def puzzle(news_day, sample_puzzle) -> Puzzle:
    """The sample's words, each given a source among the fixture day's articles."""
    for word, story in zip(sample_puzzle.words, news_day.articles, strict=False):
        word.source = Source(title=story.title, url=story.url, published_date=news_day.date)
    return sample_puzzle


def judge(**bad):
    """All fine, except the answers named here."""
    def verdict(messages):
        answer = field(messages, "Answer").split()[0]
        return {"supported": True, "unique": True, "tasteful": True, "problem": "", **bad.get(answer, {})}
    return ContentLLM(verdict=verdict)


def test_all_fine_is_empty(news_day, puzzle):
    llm = judge()
    assert verify_clues(puzzle, news_day, llm) == {}
    assert llm.calls == 8
    assert news_day.articles[0].text in llm.asked[0][1]["content"]


def test_unsupported_and_ambiguous_clues_are_named(news_day, puzzle):
    llm = judge(WICKET={"supported": False, "problem": "It was a run"}, ACTOR={"unique": False})
    assert verify_clues(puzzle, news_day, llm) == {
        "2D": "It was a run", "7A": "another answer fits as well",
    }


def test_a_tasteless_clue_is_named(news_day, puzzle):
    llm = judge(WICKET={"tasteful": False, "problem": "It names an illness"},
                ACTOR={"tasteful": False})
    assert verify_clues(puzzle, news_day, llm) == {
        "2D": "It names an illness", "7A": "it makes a game of someone's misfortune",
    }


def test_a_clue_that_prints_another_answer_is_named(news_day, puzzle):
    puzzle.words[0].clue = "Preview shown before the album came out"
    assert verify_clues(puzzle, news_day, judge()) == {"1D": "the clue gives away 3A"}


def test_a_dead_model_is_an_error(news_day, puzzle):
    with pytest.raises(LLMError):
        verify_clues(puzzle, news_day, FakeLLM(lambda *_: "nonsense"))
