"""Fixtures shared by every test folder."""

from pathlib import Path

import pytest

from xword import config
from xword.types import NewsDay, Puzzle

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolated_settings(request, monkeypatch, tmp_path):
    """Offline tests never see the owner's settings, model endpoint, cache or spending ledger."""
    config.get_settings.cache_clear()
    if request.node.get_closest_marker("live") is None:
        for name in config.ENV_NAMES.values():
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setattr(config, "env_files", lambda: [])
        monkeypatch.setenv("XWORD_CACHE_DIR", str(tmp_path / "cache"))
    yield
    config.get_settings.cache_clear()


@pytest.fixture
def sample_puzzle() -> Puzzle:
    """The official sample puzzle, plays included."""
    return Puzzle.model_validate_json((ROOT / "fixtures/puzzle_valid.json").read_text())


@pytest.fixture
def news_day() -> NewsDay:
    """A made-up day of news, 2099-01-01. A second one, 2099-01-02, sits beside it."""
    return NewsDay.model_validate_json((ROOT / "fixtures/news/2099-01-01.json").read_text())
