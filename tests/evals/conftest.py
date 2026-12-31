"""Evaluation rows worked out by hand, and an offline run of the evaluation."""

import pytest

from xword.evals.ab import EvalRow


def make_row(version: int, date: str, seed: int, solved: tuple[int, int, int], brier: float):
    people = ("sports_fan", "entertainment_fan", "current_affairs_fan")
    return EvalRow(
        puzzle_id=f"eval-v{version}-{date}-s{seed}", version=version, news_date=date, seed=seed,
        plan_mode="default" if version == 0 else "model", solved=dict(zip(people, solved)),
        gave_up=dict.fromkeys(people, False), predicted_solved=dict.fromkeys(people, 5.4),
        band_distance=sum(max(5 - n, n - 6, 0) for n in solved), brier=brier,
        open_clue_problems=0, player_fingerprint="same",
    )


@pytest.fixture
def rows():
    return [
        make_row(0, "2099-01-01", 1, (5, 3, 8), 0.25),   # 0 + 2 + 2 = 4 off, 1 of 3 on target
        make_row(5, "2099-01-01", 1, (5, 6, 7), 0.15),   # 1 off, 2 of 3
        make_row(0, "2099-01-02", 1, (4, 6, 6), 0.25),   # 1 off, 2 of 3
        make_row(5, "2099-01-02", 1, (6, 5, 2), 0.20),   # 3 off, 2 of 3
    ]
