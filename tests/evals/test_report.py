import json

import pytest

from xword.evals import cli
from xword.evals.metrics import bootstrap, summarise
from xword.evals.report import build_report, read_report, write_report


def numbers(value):
    if isinstance(value, dict):
        return [n for v in value.values() for n in numbers(v)]
    if isinstance(value, list):
        return [n for v in value for n in numbers(v)]
    return [value] if isinstance(value, (int, float)) and not isinstance(value, bool) else []


def test_metrics_match_the_hand_count(rows):
    old, new = summarise(rows, 0), summarise(rows, 5)
    assert (old.puzzles, old.games) == (2, 6)
    assert (old.band_share, new.band_share) == (0.5, 0.667)
    assert (old.band_distance, new.band_distance) == (2.5, 2.0)
    assert (old.brier, new.brier) == (0.25, 0.175)
    assert old.mean_solved == {
        "sports_fan": 4.5, "entertainment_fan": 4.5, "current_affairs_fan": 7,
    }
    assert new.persona_band_share == {
        "sports_fan": 1, "entertainment_fan": 1, "current_affairs_fan": 0,
    }


def test_bootstrap_is_seeded_and_paired(rows):
    diff = bootstrap(rows, 0, 5)
    assert diff == bootstrap(rows, 0, 5)
    # The two pairs differ by -3 and +2, so every resample mean is -3, -0.5 or 2.
    assert (diff.pairs, diff.difference, diff.low, diff.high) == (2, -0.5, -3, 2)
    assert diff.includes_zero


@pytest.mark.parametrize(("shift", "words"), [(-1, "unlikely to be luck"), (1, "puzzles worse")])
def test_the_result_says_which_way_it_went(rows, shift, words):
    fixed = [r.model_copy(update={"band_distance": 3 + shift * (r.version == 5)}) for r in rows]
    assert words in build_report(fixed, before=0, after=5).result


def test_the_result_admits_an_interval_with_zero(rows):
    assert "includes zero" in build_report(rows, before=0, after=5).result


def test_markdown_holds_every_number_in_the_json(rows, tmp_path):
    middle = [r.model_copy(update={"version": 2, "brier": 0.111}) for r in rows if r.version == 0]
    report = build_report([*rows, *middle], before=0, after=5, curve_seed=1)
    write_report(report, tmp_path)
    assert read_report(tmp_path) == report
    assert [m.version for m in report.curve] == [0, 2, 5]
    assert report.before == summarise(rows, 0)
    text = (tmp_path / "eval.md").read_text()
    for number in numbers(json.loads((tmp_path / "eval.json").read_text())):
        assert str(number) in text, number


@pytest.mark.parametrize(("left", "versions"), [(9.0, {0, 5}), (11.0, {0, 1, 2, 3, 4, 5})])
def test_the_curve_runs_only_with_money_left(rows, tmp_path, monkeypatch, left, versions):
    def fake(wanted, dates, seeds, **_):
        return [rows[0].model_copy(update={"version": v, "news_date": d, "seed": s})
                for v in wanted for d in dates for s in seeds]

    monkeypatch.setattr(cli, "evaluate", fake)
    monkeypatch.setattr(cli, "OUT_DIR", tmp_path)
    monkeypatch.setattr(cli.budget, "remaining", lambda: left)
    from xword.cli import main

    assert main(["eval", "--curve", "--seeds", "2"]) == 0
    assert {row.version for row in read_report(tmp_path).rows} == versions
