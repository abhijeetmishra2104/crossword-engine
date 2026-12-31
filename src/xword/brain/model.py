"""Bayesian logistic regression: the most likely weights under a Gaussian prior centred on zero."""

import numpy as np
from numpy.typing import ArrayLike

from xword.brain.features import FEATURE_NAMES

PRIOR_SD = 2.0
MAX_STEPS = 50
TOLERANCE = 1e-6


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return np.exp(-np.logaddexp(0.0, -z))


def _loss(X: np.ndarray, y: np.ndarray, weights: np.ndarray, ridge: float) -> float:
    z = X @ weights
    return float(np.sum(np.logaddexp(0.0, z) - y * z) + 0.5 * ridge * weights @ weights)


def fit(X: ArrayLike, y: ArrayLike, prior_sd: float = PRIOR_SD) -> list[float]:
    """Newton's method. The prior keeps the weights finite even when the data is separable."""
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    if len(X) == 0:
        return [0.0] * (X.shape[1] if X.ndim == 2 else len(FEATURE_NAMES))
    ridge = 1.0 / prior_sd**2
    weights = np.zeros(X.shape[1])
    loss = _loss(X, y, weights, ridge)
    for _ in range(MAX_STEPS):
        p = _sigmoid(X @ weights)
        gradient = X.T @ (p - y) + ridge * weights
        hessian = (X.T * (p * (1 - p))) @ X + ridge * np.eye(len(weights))
        step = np.linalg.solve(hessian, gradient)
        # A full step can overshoot; halve it until the fit gets no worse.
        while np.abs(step).max() >= TOLERANCE:
            new_loss = _loss(X, y, weights - step, ridge)
            if new_loss <= loss:
                break
            step = step / 2
        else:
            break
        weights, loss = weights - step, new_loss
    return weights.tolist()


def predict_proba(weights: ArrayLike, x: ArrayLike) -> float | np.ndarray:
    """Chance of a solve for one feature row, or an array of chances for many."""
    p = _sigmoid(np.asarray(x, dtype=float) @ np.asarray(weights, dtype=float))
    return float(p) if np.ndim(p) == 0 else p
