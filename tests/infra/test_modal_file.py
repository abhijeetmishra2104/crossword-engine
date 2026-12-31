"""The cost guard: the model server must stay small, single and asleep when idle."""

import ast
import re
from pathlib import Path

import pytest

SOURCE = (Path(__file__).parents[2] / "infra" / "modal_llm.py").read_text()
TREE = ast.parse(SOURCE)
CONSTANTS = {
    node.targets[0].id: node.value.value
    for node in TREE.body
    if isinstance(node, ast.Assign)
    and isinstance(node.targets[0], ast.Name)
    and isinstance(node.value, ast.Constant)
}


def keyword_values(name: str) -> list[object]:
    """Every value passed as `name=` anywhere in the file, with top-level constants resolved."""
    values = []
    for node in ast.walk(TREE):
        if isinstance(node, ast.keyword) and node.arg == name:
            if isinstance(node.value, ast.Name):
                values.append(CONSTANTS[node.value.id])
            else:
                values.append(ast.literal_eval(node.value))
    return values


def test_never_kept_warm_and_never_more_than_one() -> None:
    assert "min_containers=0" in SOURCE
    assert "max_containers=1" in SOURCE
    assert keyword_values("min_containers") == [0]
    assert keyword_values("max_containers") == [1]
    assert keyword_values("buffer_containers") == []


def test_stops_soon_after_the_last_request() -> None:
    windows = keyword_values("scaledown_window")
    assert len(windows) == 1
    assert 0 < windows[0] <= 300


def test_only_a_cheap_gpu() -> None:
    gpus = keyword_values("gpu")
    assert len(gpus) == 1
    assert gpus[0] in ("L4", "A10G")


@pytest.mark.parametrize("name", ["L40S", "A100", "H100", "H200", "B200"])
def test_no_expensive_gpu_is_mentioned(name: str) -> None:
    assert name not in SOURCE


def test_revision_is_pinned_to_a_commit() -> None:
    assert re.fullmatch(r"[0-9a-f]{40}", CONSTANTS["REVISION"])
    assert '"--revision", REVISION' in SOURCE


def test_endpoint_needs_a_key() -> None:
    assert '"--api-key", os.environ["VLLM_API_KEY"]' in SOURCE
