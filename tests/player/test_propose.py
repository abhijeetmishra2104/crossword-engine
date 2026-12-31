import pytest

from xword.llm import FakeLLM, LLMError
from xword.player.chunks import Chunk
from xword.player.prompts import SCHEMA, build_messages
from xword.player.solver import Candidate, Notes, Question, propose, usable
from xword.types import Doc


def reply(*pairs):
    return {"candidates": [{"answer": a, "confidence": c} for a, c in pairs]}


@pytest.mark.parametrize(
    "bad", ["WICKETS", "WIN", "BUDGET", "WI KET", "WICK3T", "WÍCKET", "", "WINKET"]
)
def test_candidates_that_cannot_go_in_the_grid_are_dropped(bad):
    # wrong length (3), breaks the pattern, not letters (4), already tried
    found = usable(reply((bad, 99), ("WICKET", 40)), "W___ET", {"WINKET"})
    assert found == [Candidate("WICKET", 40)]


def test_candidates_are_cleaned_and_sorted_by_confidence():
    assert usable(reply((" medal ", 30), ("MODEL", 80)), "M____", ()) == [
        Candidate("MODEL", 80), Candidate("MEDAL", 30),
    ]


@pytest.mark.parametrize("junk", [
    None, {}, {"candidates": None}, {"candidates": ["MEDAL"]}, {"candidates": [{"answer": "MEDAL"}]},
    reply((None, 50)), reply(("MEDAL", None)), reply(("MEDAL", float("nan"))),
    reply(("MEDAL", 900)), reply(("MEDAL", -1)),
])
def test_malformed_replies_mean_no_idea(junk):
    assert usable(junk, "_____", ()) == []


def test_the_prompt_holds_everything_the_player_may_use():
    notes = [Chunk("HEADLINE", "Rain stops play"), Chunk("ARTICLE", "Rain stops play: It poured.")]
    system, user = build_messages("It fell all day", "R__N", notes, ["RUIN", "REIN"])
    assert system["role"] == "system" and "only what is in your reading notes" in system["content"]
    for part in ("It fell all day", "4 letters", "Pattern: R__N", "HEADLINE: Rain stops play\n",
                 "ARTICLE: Rain stops play: It poured.", "RUIN, REIN"):
        assert part in user["content"]


def test_propose_asks_once_per_word_and_keeps_the_order():
    def handler(messages, schema):
        assert schema == SCHEMA
        return reply(("RAIN", 90)) if "It fell" in messages[1]["content"] else reply(("SUN", 70))

    llm = FakeLLM(handler)
    notes = Notes([Doc(article_id="a", title="Rain stops play", text=None)])
    found = propose([Question("It fell", "____"), Question("Star", "___")], notes, llm)
    assert found == [[Candidate("RAIN", 90)], [Candidate("SUN", 70)]]
    assert llm.calls == 2


def test_one_failed_request_is_no_idea_but_a_dead_server_is_an_error():
    llm = FakeLLM(lambda messages, schema: "oops" if "Star" in messages[1]["content"]
                  else reply(("RAIN", 90)))
    questions = [Question("It fell", "____"), Question("Star", "___")]
    assert propose(questions, Notes([]), llm) == [[Candidate("RAIN", 90)], []]
    with pytest.raises(LLMError):
        propose(questions, Notes([]), FakeLLM(lambda messages, schema: "oops"))
