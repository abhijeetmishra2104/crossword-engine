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


def solved_distribution(ps: ArrayLike) -> np.ndarray:
    """Exact chance of solving 0, 1, 2... words, from each word's own chance.

    Words run along the last axis, so many puzzles can be worked out at once.
    """
    ps = np.asarray(ps, dtype=float)
    counts = np.zeros((*ps.shape[:-1], ps.shape[-1] + 1))
    counts[..., 0] = 1.0
    for word in range(ps.shape[-1]):
        p = ps[..., word, None]
        solved_one_more = counts[..., :-1] * p
        counts = counts * (1 - p)
        counts[..., 1:] += solved_one_more
    return counts


def band_probability(ps: ArrayLike) -> float | np.ndarray:
    """Chance of landing on the target: exactly 5 or 6 words solved."""
    chance = solved_distribution(ps)[..., 5:7].sum(axis=-1)
    return float(chance) if np.ndim(chance) == 0 else chance


def expected_solved(ps: ArrayLike) -> float:
    return float(np.sum(ps))
