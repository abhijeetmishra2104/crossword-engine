"""A day's finished pool, saved so that a rerun costs nothing."""

import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from xword.config import get_settings
from xword.content.clues import clue_all
from xword.content.mine import FAILED, mine
from xword.llm import LLM
from xword.news.fetch import write_text
from xword.types import Candidate, NewsDay

# Whatever can change the pool. Editing one of these files makes the saved pools stale.
SOURCES = ("clues.py", "mine.py", "prompts.py", "stoplist.txt", "text.py")


class Pool(BaseModel):
    candidates: list[Candidate]
    tally: dict[str, int]            # what was dropped on the way, and why


def pool_path(day: NewsDay, playbook: Sequence[str], model: str) -> Path:
    here = Path(__file__).parent
    made_from = [model, day.model_dump(), list(playbook), *((here / s).read_text() for s in SOURCES)]
    key = hashlib.sha256(json.dumps(made_from, sort_keys=True).encode()).hexdigest()[:16]
    return get_settings().cache_dir / "content" / f"{day.date}-{key}.json"


def load_pool(day: NewsDay, playbook: Sequence[str], llm: LLM) -> Pool:
    """Mine the day and write its clues, or read the pool saved by an earlier identical run."""
    path = pool_path(day, playbook, llm.model)
    use_cache = not get_settings().no_cache
    if use_cache and path.is_file():
        return Pool.model_validate_json(path.read_text(encoding="utf-8"))
    tally: Counter[str] = Counter()
    candidates = clue_all(mine(day, llm, tally), day, playbook, llm, tally)
    pool = Pool(candidates=candidates, tally=dict(tally))
    if use_cache and not tally[FAILED]:  # a pool with holes in it is not worth keeping
        write_text(path, pool.model_dump_json(indent=2))
    return pool


def candidates_for(day: NewsDay, playbook: Sequence[str], llm: LLM) -> list[Candidate]:
    """The day's answers with their clues, ready for the planner. Cached per day and playbook."""
    return load_pool(day, playbook, llm).candidates
