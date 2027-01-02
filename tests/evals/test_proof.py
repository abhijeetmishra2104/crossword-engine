import hashlib

import pytest

from tests.evals.test_ab import DAYS, out, states  # noqa: F401
from xword.evals import proof as module
from xword.evals.proof import PROOF_DAYS, build_proof, check_creators, interval, prove, render, sign_flip_p
from xword.loop.fakes import demo_tools
from xword.loop.train import state_path


def rows(make_row, gaps):
    """The untrained creator is always 3 words off; the trained one differs from it by the gap."""
    found = []
    for n, gap in enumerate(gaps):
        day = f"2099-01-{n + 1:02d}"
        found += [make_row(0, day, 1, (2, 5, 5), 0.25), make_row(5, day, 1, (2 - gap, 5, 5), 0.2)]
    return found


@pytest.fixture
def make_row():
    from tests.evals.conftest import make_row
    return make_row


def test_the_days_are_the_thirty_in_the_spec_and_none_was_trained_or_tuned_on():
    assert (len(PROOF_DAYS), PROOF_DAYS[0], PROOF_DAYS[-1]) == (30, "2026-11-21", "2026-12-20")


def test_a_steady_gain_is_proven(make_row):
    result = build_proof(rows(make_row, [-2, -3, -1, -2, -3, -2, -1, -2]), {})
    assert (result.difference, result.better, result.worse) == (-2.0, 8, 0)
    assert result.high < 0 and result.proven
    assert result.sign_flip_p == pytest.approx(2 / 2**8, abs=0.002)
    assert "is proven by the rule" in render(result)


def test_a_wash_is_not(make_row):
    result = build_proof(rows(make_row, [-2, 1, -1, 2, 0, 1, -1, 0]), {"2099-02-01": "no news"})
    assert result.low < 0 < result.high and not result.proven
    assert "does not prove" in render(result) and "- 2099-02-01: no news" in render(result)


def test_an_interval_that_only_touches_zero_is_not_proof(make_row, monkeypatch):
    monkeypatch.setattr(module, "interval", lambda gaps: (-2.0, 0.0))
    assert not build_proof(rows(make_row, [-1, -1]), {}).proven


def test_same_input_same_answer():
    gaps = [-2, 1, 0, -3, 1, -1]
    assert interval(gaps) == interval(gaps) and sign_flip_p(gaps) == sign_flip_p(gaps)


def test_a_changed_creator_is_refused(out):  # noqa: F811
    with pytest.raises(ValueError, match="not the submitted creator"):
        check_creators(out, {0: "0" * 64})


def test_a_thin_day_is_listed_and_left_out(out, monkeypatch):  # noqa: F811
    hashes = {v: hashlib.sha256(state_path(out, v).read_bytes()).hexdigest() for v in (0, 5)}
    monkeypatch.setattr(module, "thin_topics",
                        lambda day: ["sports"] if day.date == DAYS[1] else [])
    before = states(out)
    result = prove(out, days=DAYS, creators=hashes, tools=demo_tools())
    assert result.days == DAYS[:1]
    assert result.left_out == {DAYS[1]: "too few articles on sports"}
    assert states(out) == before
    assert (out / "proof.md").is_file() and not (out / "eval").exists()
