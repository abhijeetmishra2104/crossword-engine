from itertools import product

import numpy as np
import pytest

from xword.brain.model import band_probability, expected_solved, fit, predict_proba


def test_fit_recovers_known_weights():
    rng = np.random.default_rng(0)
    truth = np.array([0.5, -1.5, 1.0, 0.0, 2.0])
    X = np.column_stack([np.ones(2000), rng.normal(size=(2000, 4))])
    y = rng.random(2000) < predict_proba(truth, X)
    assert np.abs(np.array(fit(X, y)) - truth).max() < 0.3


def test_no_rows_means_no_knowledge():
    assert fit([], []) == [0.0] * 12
    assert fit(np.empty((0, 4)), []) == [0.0] * 4


@pytest.mark.filterwarnings("error")
def test_separable_data_stays_finite():
    x = np.linspace(-50, 50, 40)
    weights = fit(np.column_stack([np.ones(40), x]), x > 0)
    assert np.isfinite(weights).all()
    assert weights[1] > 0


@pytest.mark.filterwarnings("error")
def test_predictions_do_not_overflow():
    assert predict_proba([1.0], [0.0]) == 0.5
    assert predict_proba([1000.0], [1.0]) == 1.0
    assert predict_proba([-1000.0], [1.0]) == 0.0


def test_the_fit_is_the_bottom_of_the_loss():
    rng = np.random.default_rng(1)
    X, y = rng.normal(size=(30, 3)), rng.random(30) < 0.5
    weights = np.array(fit(X, y, prior_sd=2.0))
    gradient = X.T @ (predict_proba(weights, X) - y) + weights / 4
    assert np.abs(gradient).max() < 1e-4


@pytest.mark.parametrize("seed", range(5))
def test_band_probability_matches_every_outcome_counted(seed):
    ps = np.random.default_rng(seed).random(8)
    by_hand = sum(
        np.prod([p if solved else 1 - p for p, solved in zip(ps, outcome, strict=True)])
        for outcome in product([0, 1], repeat=8)
        if sum(outcome) in (5, 6)
    )
    assert band_probability(ps) == pytest.approx(by_hand)


def test_band_probability_known_values():
    assert band_probability([0.7] * 8) == pytest.approx(0.55, abs=0.005)
    assert band_probability([1.0] * 5 + [0.0] * 3) == 1
    assert band_probability([1.0] * 8) == 0
    assert expected_solved([0.5] * 8) == 4


def test_band_probability_takes_many_puzzles_at_once():
    ps = np.random.default_rng(9).random((4, 3, 8))
    together = band_probability(ps)
    assert together.shape == (4, 3)
    assert together[2, 1] == pytest.approx(band_probability(ps[2, 1]))
