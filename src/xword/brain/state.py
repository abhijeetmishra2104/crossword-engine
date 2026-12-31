"""Everything the creator has learned, kept in one JSON file per version. Written by code only."""

import os
from pathlib import Path

from pydantic import BaseModel

from xword.brain.features import FEATURE_NAMES, features
from xword.brain.model import predict_proba
from xword.types import PersonaId, WordMeta


class Rule(BaseModel):
    id: str
    text: str
    evidence: list[str]
    added_round: int


class Observation(BaseModel):
    round: int
    persona: PersonaId
    meta: WordMeta
    solved: bool


class CreatorState(BaseModel):
    version: int
    weights: list[float]             # one per name in FEATURE_NAMES
    observations: list[Observation]
    playbook: list[Rule]


def initial_state() -> CreatorState:
    """A creator that knows nothing: every prediction is 50%."""
    return CreatorState(
        version=0, weights=[0.0] * len(FEATURE_NAMES), observations=[], playbook=[]
    )


def predict(state: CreatorState, persona: PersonaId, meta: WordMeta) -> float:
    """The chance, as the creator sees it, that this persona solves this word."""
    return predict_proba(state.weights, features(persona, meta))


def load_state(path: str | Path) -> CreatorState:
    return CreatorState.model_validate_json(Path(path).read_text(encoding="utf-8"))


def save_state(state: CreatorState, path: str | Path) -> None:
    """Write beside the target first, so a crash never leaves half a state file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    unfinished = path.with_name(path.name + ".tmp")
    unfinished.write_text(state.model_dump_json(indent=2) + "\n", encoding="utf-8")
    os.replace(unfinished, path)
