"""Clues are checked for leaks, shape and difficulty, and get one second chance."""

import pytest

from tests.content.conftest import ContentLLM, article
from xword.content import write_clues
from xword.content.clues import clue_problem
from xword.types import Candidate

HEADLINE = "Folk band The Paper Herons drops surprise album at midnight"
GOOD = {
    "level1": "Surprise midnight release from a folk band",
    "level2": "Eleven songs recorded in a boat shed",
    "level3": "Storm noise can be heard on three of its tracks",
}


@pytest.fixture
def cand(news_day) -> Candidate:
    return Candidate(
        answer="ALBUM", article_id=article(news_day, "Herons").id, topic="entertainment",
        kind="common", in_headline=True, evidence="It has eleven songs recorded in a boat shed.",
        salience=5,
    )


def write(cand, day, clue, playbook=()):
    llm = ContentLLM(clue=clue)
    return write_clues([cand], day, list(playbook), llm), llm


@pytest.mark.parametrize("answer,clue", [
    ("START", "Past art sale in the city"),
    ("WICKET", "The last wicket fell in the final over"),
    ("WICKET", "Many wickets fell on the last day"),
    ("BOWLERS", "Quick bowler pair who shared nine"),
    ("ALBUM", "Midnight band release"),
    ("ALBUM", " ".join(["song"] * 20)),
    ("ALBUM", "Eleven songs recorded\nin a boat shed"),
    ("ALBUM", "What did the band release at midnight?"),
    ("ALBUM", "The band released an ____ at midnight"),
    ("ALBUM", "What this word means to a band"),
    ("ALBUM", "The title of the new release"),
    ("KESTWICK", "The individual who hit four sixes"),
    ("ALBUM", "It was on Friday, 1 January 2099"),
])
def test_bad_clues_are_refused(answer, clue):
    assert clue_problem(answer, clue, 1, HEADLINE)


def test_only_level_1_may_restate_the_headline():
    clue = "Surprise midnight drop by folk band Paper Herons"
    assert clue_problem("ALBUM", clue, 1, HEADLINE) is None
    assert "headline" in clue_problem("ALBUM", clue, 2, HEADLINE)
    assert "headline" in clue_problem("ALBUM", clue, 3, HEADLINE)


def test_good_clues_need_one_call(news_day, cand):
    [done], llm = write(cand, news_day, lambda _: GOOD)
    assert done.clues == {1: GOOD["level1"], 2: GOOD["level2"], 3: GOOD["level3"]}
    assert llm.calls == 1
    assert cand.clues == {}


def test_a_failed_level_is_retried_once_with_the_reason_then_dropped(news_day, cand):
    [done], llm = write(cand, news_day, lambda _: {**GOOD, "level2": "The album they made at sea"})
    assert llm.calls == 2
    assert "contains the answer" in llm.asked[1][1]["content"]
    assert list(done.clues) == [1, 3]


def test_a_retry_mends_only_the_failed_level(news_day, cand):
    def clue(messages):
        if "rejected" in messages[1]["content"]:
            return {f"level{n}": f"A fresh new line number {'abc'[n - 1]} here" for n in (1, 2, 3)}
        return {**GOOD, "level3": "Too short"}

    [done], _ = write(cand, news_day, clue)
    assert done.clues == {1: GOOD["level1"], 2: GOOD["level2"], 3: "A fresh new line number c here"}


def test_a_level_may_not_repeat_another(news_day, cand):
    [done], _ = write(cand, news_day, lambda _: {**GOOD, "level3": GOOD["level2"]})
    assert list(done.clues) == [1, 2]


def test_a_candidate_with_no_clue_is_removed(news_day, cand):
    done, llm = write(cand, news_day, lambda _: dict.fromkeys(GOOD, "An album"))
    assert (done, llm.calls) == ([], 2)


def test_the_playbook_reaches_the_prompt(news_day, cand):
    _, llm = write(cand, news_day, lambda _: GOOD, ["Name the sport in every sports clue"])
    system = llm.asked[0][0]["content"]
    assert "Lessons from earlier puzzles" in system
    assert "Name the sport in every sports clue" in system
    _, llm = write(cand, news_day, lambda _: GOOD)
    assert "Lessons" not in llm.asked[0][0]["content"]
