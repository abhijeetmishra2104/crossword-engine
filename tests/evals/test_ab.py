import json
from dataclasses import replace

import pytest

from xword.brain import initial_state, save_state
from xword.evals.ab import evaluate
from xword.loop.fakes import demo_tools
from xword.validate import check_raw

DAYS = ["2099-01-01", "2099-01-02"]


@pytest.fixture
def out(tmp_path):
    """Two hand-made creators: one knows nothing, one believes level 3 is hopeless."""
    trained = initial_state().model_copy(deep=True)
    trained.version = 5
    trained.weights[0], trained.weights[4] = 1.0, -2.0
    save_state(initial_state(), tmp_path / "state/creator_v0.json")
    save_state(trained, tmp_path / "state/creator_v5.json")
    return tmp_path


def states(out):
    return {p.name: p.read_bytes() for p in (out / "state").iterdir()}


def test_one_row_per_version_day_and_seed_and_states_untouched(out):
    before = states(out)
    rows = evaluate([0, 5], DAYS, [1, 2], out_dir=out, tools=demo_tools())
    assert {(r.version, r.news_date, r.seed) for r in rows} == {
        (v, d, s) for v in (0, 5) for d in DAYS for s in (1, 2)
    }
    assert len(rows) == 8
    assert states(out) == before
    assert {p.name for p in out.iterdir()} == {"state", "eval"}
    for row in rows:
        data = json.loads((out / f"eval/{row.puzzle_id}.json").read_text())
        assert check_raw(data) == []
        assert row.solved == {p["persona"]: p["words_solved"] for p in data["plays"]}
        if row.version == 0:
            assert row.brier == 0.25 and row.plan_mode == "default"


def test_a_missing_version_is_named(out):
    with pytest.raises(ValueError, match="creator_v3.json"):
        evaluate([0, 3], DAYS, [1], out_dir=out, tools=demo_tools())
    assert not (out / "eval").exists()


def test_a_changed_player_stops_the_evaluation(out):
    prints = iter(["same", "other"])
    with pytest.raises(RuntimeError, match="player changed"):
        evaluate([0, 5], DAYS, [1], out_dir=out,
                 tools=replace(demo_tools(), fingerprint=lambda: next(prints)))
