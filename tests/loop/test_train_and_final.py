import json
import sys
from dataclasses import replace
from datetime import date

import pytest

from xword.brain import initial_state, load_state
from xword.loop import cli
from xword.loop.fakes import demo_dates, demo_tools
from xword.loop.final import check_dates, default_dates, run_final
from xword.loop.log import read_log
from xword.loop.train import clear, run_training
from xword.validate import check_raw

FINAL_DAYS = ["2099-01-01", "2099-01-02"]


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    out = tmp_path_factory.mktemp("trained")
    return out, run_training(demo_dates(), out, demo_tools())


def snapshot(folder):
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_five_rounds_leave_puzzles_states_and_a_log(trained):
    out, state = trained
    log = read_log(out / "improvement_log.json")
    assert [entry.round for entry in log] == [1, 2, 3, 4, 5]
    for entry in log:
        data = json.loads((out / "rounds" / f"round-{entry.round}.json").read_text())
        assert check_raw(data) == []
        assert entry.solved == {p["persona"]: p["words_solved"] for p in data["plays"]}
    assert sorted(p.name for p in (out / "state").iterdir()) == [
        f"creator_v{n}.json" for n in range(6)
    ]
    assert state == load_state(out / "state/creator_v5.json")
    assert state.version == 5 and len(state.observations) == 120
    assert len({entry.player_fingerprint for entry in log}) == 1


def test_a_second_run_does_no_work(trained, tools):
    out, state = trained
    before = snapshot(out)

    def refuse(date):
        raise AssertionError("a finished round was played again")

    assert run_training(demo_dates(), out, replace(tools, load_day=refuse)) == state
    assert snapshot(out) == before


def test_a_crash_resumes_to_the_same_result(trained, tools, tmp_path):
    out, state = trained
    loads = []

    def crash_on_third(date):
        loads.append(date)
        if len(loads) == 3:
            raise RuntimeError("crash")
        return tools.load_day(date)

    with pytest.raises(RuntimeError, match="crash"):
        run_training(demo_dates(), tmp_path, replace(tools, load_day=crash_on_third))
    assert len(read_log(tmp_path / "improvement_log.json")) == 2
    assert run_training(demo_dates(), tmp_path, tools) == state
    assert {p.name: data for p, data in snapshot(tmp_path).items()} == {
        p.name: data for p, data in snapshot(out).items()
    }


def test_other_days_need_a_fresh_start(trained, tools):
    with pytest.raises(ValueError, match="--fresh"):
        run_training(["2099-01-02"] * 5, trained[0], tools)


def test_a_changed_player_stops_training(tools, tmp_path):
    prints = iter(["same", "other"])
    changing = replace(tools, fingerprint=lambda: next(prints))
    with pytest.raises(RuntimeError, match="player changed"):
        run_training(demo_dates(), tmp_path, changing)
    assert not (tmp_path / "state/creator_v2.json").exists()


def test_clear_removes_only_training_outputs(tools, tmp_path):
    for name in ("rounds/round-1.json", "state/creator_v0.json", "improvement_log.md",
                 "final/final-1.json", "news_index/2099-01-01.json"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text("x")
    clear(tmp_path)
    assert {p.name for p in snapshot(tmp_path)} == {"final-1.json", "2099-01-01.json"}


def test_final_writes_puzzles_and_no_state(tools, tmp_path, monkeypatch):
    # The fixtures have two days; the third is the first one under another date.
    def load(date):
        day = tools.load_day("2099-01-01" if date == "2099-01-03" else date)
        articles = [a.model_copy(update={"published_date": date}) for a in day.articles]
        return day.model_copy(update={"date": date, "articles": articles})

    state = initial_state()
    puzzles = run_final(state, [*FINAL_DAYS, "2099-01-03"], tmp_path,
                        replace(tools, load_day=load))
    assert [p.puzzle_id for p in puzzles] == ["final-1", "final-2", "final-3"]
    for number in (1, 2, 3):
        data = json.loads((tmp_path / f"final/final-{number}.json").read_text())
        assert data["puzzle_id"] == f"final-{number}" and check_raw(data) == []
    assert state == initial_state()
    assert not (tmp_path / "state").exists()
    assert not (tmp_path / "improvement_log.json").exists()


@pytest.mark.parametrize("seen", ["2026-12-24", "2026-12-21"])
def test_final_refuses_days_already_used(tools, tmp_path, seen):
    with pytest.raises(ValueError, match=seen):
        run_final(initial_state(), [*FINAL_DAYS, seen], tmp_path, tools)
    assert not list(tmp_path.iterdir())


def test_default_final_days_are_the_three_before_today(monkeypatch):
    # By module name: `xword.loop.final` itself is the function.
    monkeypatch.setattr(sys.modules["xword.loop.final"], "_today", lambda: date(2027, 1, 1))
    assert default_dates() == ["2026-12-29", "2026-12-30", "2026-12-31"]
    check_dates(default_dates())


def test_final_command_needs_a_trained_creator(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "OUT_DIR", tmp_path)
    from xword.cli import main

    assert main(["final", "--dates", "2026-12-29", "2026-12-30", "2026-12-31"]) == 1
    assert "xword train" in capsys.readouterr().err
