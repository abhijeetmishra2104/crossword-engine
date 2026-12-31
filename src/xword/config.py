"""Settings, read from the environment, then ./.env, then a file shared by every worktree."""

import os
from datetime import date
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator

TIMEZONE = ZoneInfo("Asia/Kolkata")
MAX_STOP_USD = 28.50  # the owner's stop line: settings may lower it, never raise it

ENV_NAMES = {
    "llm_base_url": "LLM_BASE_URL",
    "llm_api_key": "LLM_API_KEY",
    "llm_model": "LLM_MODEL",
    "player_model": "PLAYER_MODEL",
    "cache_dir": "XWORD_CACHE_DIR",
    "concurrency": "XWORD_CONCURRENCY",
    "no_cache": "XWORD_NO_CACHE",
    "train_dates": "XWORD_TRAIN_DATES",
    "valid_dates": "XWORD_VALID_DATES",
    "stop_usd": "XWORD_STOP_USD",
    "modal_profile": "MODAL_PROFILE",
    "gpu_usd_per_hour": "XWORD_GPU_USD_PER_HOUR",
}


class Settings(BaseModel):
    llm_base_url: str | None = None
    llm_api_key: str | None = Field(default=None, repr=False)
    llm_model: str | None = None
    player_model: str | None = None  # get_settings() fills it from llm_model
    cache_dir: Path = Path("~/.cache/crossword-engine").expanduser()
    concurrency: int = Field(default=8, ge=1)
    no_cache: bool = False
    train_dates: list[str] = [f"2026-12-{d}" for d in range(24, 29)]
    valid_dates: list[str] = [f"2026-12-{d}" for d in range(21, 24)]
    stop_usd: float = Field(default=MAX_STOP_USD, ge=0, le=MAX_STOP_USD)
    modal_profile: str = "mishrabhijeet2104"
    gpu_usd_per_hour: float = Field(default=1.10, gt=0)

    @field_validator("llm_base_url")
    @classmethod
    def _no_trailing_slash(cls, value: str | None) -> str | None:
        return value.rstrip("/") if value else value

    @field_validator("cache_dir")
    @classmethod
    def _expand_home(cls, value: Path) -> Path:
        return value.expanduser()

    @field_validator("train_dates", "valid_dates", mode="before")
    @classmethod
    def _split_dates(cls, value: object) -> object:
        if isinstance(value, str):
            value = [part.strip() for part in value.split(",") if part.strip()]
        if isinstance(value, list):
            return [date.fromisoformat(day).isoformat() for day in value]
        return value


def env_files() -> list[Path]:
    """The settings files, strongest first."""
    return [Path(".env"), Path("~/.config/crossword-engine/env").expanduser()]


def read_env_file(path: Path) -> dict[str, str]:
    """Parse KEY=value lines. Quotes and a leading `export` are allowed; a missing file is empty."""
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().removeprefix("export ")
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    sources = [dict(os.environ), *(read_env_file(path) for path in env_files())]
    found: dict[str, str] = {}
    for field, name in ENV_NAMES.items():
        value = next((source[name] for source in sources if source.get(name)), None)
        if value is not None:
            found[field] = value
    settings = Settings.model_validate(found)
    if settings.player_model is None:
        settings.player_model = settings.llm_model
    return settings
