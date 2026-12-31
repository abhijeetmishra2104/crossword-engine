import numpy as np
import pytest

from xword.brain.model import fit, predict_proba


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
