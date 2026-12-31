import pytest
from pydantic import ValidationError

from xword import config


def load():
    config.get_settings.cache_clear()
    return config.get_settings()


def test_defaults():
    settings = load()
    assert settings.llm_base_url is None
    assert settings.concurrency == 8
    assert settings.train_dates == [
        "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27", "2026-12-28",
    ]
    assert settings.valid_dates == ["2026-12-21", "2026-12-22", "2026-12-23"]
    assert settings.stop_usd == 28.50
    assert settings.modal_profile == "mishrabhijeet2104"


def test_read_order(monkeypatch, tmp_path):
    local, shared = tmp_path / "local.env", tmp_path / "shared.env"
    local.write_text("LLM_MODEL=local\nLLM_API_KEY='secret'\n")
    shared.write_text(
        "# shared\nLLM_MODEL=shared\nLLM_API_KEY=other\nexport LLM_BASE_URL=http://host/v1/\n"
    )
    monkeypatch.setattr(config, "env_files", lambda: [local, shared])
    settings = load()
    assert settings.llm_model == "local"
    assert settings.player_model == "local"
    assert settings.llm_api_key == "secret"
    assert settings.llm_base_url == "http://host/v1"
    monkeypatch.setenv("LLM_MODEL", "process")
    assert load().llm_model == "process"


def test_dates_are_parsed_and_checked(monkeypatch):
    monkeypatch.setenv("XWORD_TRAIN_DATES", "2099-01-01, 2099-01-02")
    assert load().train_dates == ["2099-01-01", "2099-01-02"]
    monkeypatch.setenv("XWORD_TRAIN_DATES", "tomorrow")
    with pytest.raises(ValidationError):
        load()


def test_the_stop_line_can_be_lowered_but_not_raised(monkeypatch):
    monkeypatch.setenv("XWORD_STOP_USD", "5")
    assert load().stop_usd == 5
    monkeypatch.setenv("XWORD_STOP_USD", "30")
    with pytest.raises(ValidationError):
        load()


def test_the_key_is_not_printed(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "secret-key")
    assert "secret-key" not in repr(load())
