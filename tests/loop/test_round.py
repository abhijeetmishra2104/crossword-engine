import re
from dataclasses import replace

import pytest

from tests.loop.conftest import DAY, with_model
from xword.brain import initial_state
from xword.content.prompts import VERIFY_SCHEMA
from xword.loop import run_round
from xword.loop.files import save_round
from xword.loop.round import MAX_REPLANS, play_round
from xword.personas import PERSONAS
from xword.types import Puzzle
from xword.validate import check_full

FINE = {"supported": True, "unique": True, "tasteful": True, "problem": ""}


def test_a_round_gives_a_valid_puzzle_with_three_plays(play_one):
    result = play_one()
    assert check_full(result.puzzle) == []
    assert [play.persona for play in result.puzzle.plays] == list(PERSONAS)
    assert len(result.traces) == 3


def test_learning_adds_one_version_and_24_observations(play_one):
    result = play_one()
    assert (result.before.version, result.state.version) == (0, 1)
    assert len(result.state.observations) == 24
    assert result.before == initial_state()


def test_without_learning_the_state_is_untouched(play_one):
    state = play_one().state
    copy = state.model_copy(deep=True)
    result = play_one(learn=False, state=state)
    assert result.state == state == copy
    assert result.model_changes == []


def test_the_update_never_touches_a_trace(play_one, tools):
    class Untouchable:
        def __getattribute__(self, name):
            raise AssertionError(f"something read {name} of a trace")

    def seat(metas, seed):
        play = tools.seat_player(metas, seed)

        def sealed(*args):
            play(*args)
            return Untouchable()

        return sealed

    assert play_one(tools=replace(tools, seat_player=seat)).state.version == 1


def test_a_word_with_a_bad_clue_is_replaced(play_one, tools):
    bad = play_one().puzzle.words[0].answer

    def verdict(messages):
        wrong = f"Answer: {bad} " in messages[1]["content"]
        return {**FINE, "supported": False, "problem": "not true"} if wrong else FINE

    result = play_one(tools=with_model(tools, VERIFY_SCHEMA, verdict))
    assert bad not in {word.answer for word in result.puzzle.words}
    assert result.excluded[bad] == "not true"
    assert result.problems == {}


def test_when_nothing_passes_the_draft_with_the_fewest_problems_is_used(play_one, tools):
    asked = []

    def verdict(messages):
        asked.append(re.search(r"Answer: (\w+)", messages[1]["content"])[1])
        # Only the first word of each draft is wrong, except in the first draft, where two are.
        place = (len(asked) - 1) % 8
        wrong = place == 0 or (len(asked) <= 8 and place == 1)
        return {**FINE, "supported": False, "problem": "not true"} if wrong else FINE

    result = play_one(tools=with_model(tools, VERIFY_SCHEMA, verdict))
    assert 8 < len(asked) <= 8 * (MAX_REPLANS + 1)
    assert list(result.problems.values()) == ["not true"]
    assert check_full(result.puzzle) == []


def test_the_same_seed_gives_the_same_round(play_one):
    assert play_one() == play_one()


def test_saved_files_are_in_the_submission_format(play_one, tmp_path):
    result = play_one()
    save_round(result, tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {
        "round-1.json", "round-1.meta.json", "round-1.trace.json"
    }
    saved = Puzzle.model_validate_json((tmp_path / "round-1.json").read_text())
    assert saved == result.puzzle


def test_an_illegal_puzzle_stops_the_round(tools, monkeypatch):
    monkeypatch.setattr("xword.loop.round.check_full", lambda puzzle: ["broken"])
    with pytest.raises(RuntimeError, match="broken"):
        play_round(initial_state(), DAY, "x", learn=False, round_no=1, seed=1, tools=tools)


@pytest.mark.live
def test_a_real_round():
    result = run_round(initial_state(), "2026-12-24", "live-1", learn=True, round_no=1, seed=1)
    assert check_full(result.puzzle) == []
    assert result.state.version == 1
