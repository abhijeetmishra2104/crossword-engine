import json
from pathlib import Path

import pytest

from xword import cli
from xword.web.build import find_puzzles

SAMPLE = Path(__file__).resolve().parents[2] / "assignment/sample_puzzle.json"


def packed(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    return json.loads(text.split("window.PUZZLES = ", 1)[1].rstrip().removesuffix(";"))


@pytest.fixture
def out(tmp_path) -> Path:
    return tmp_path / "web/puzzles.js"


@pytest.fixture
def broken(tmp_path) -> Path:
    puzzle = json.loads(SAMPLE.read_text())
    puzzle["words"][0]["clue"] = "The trailer"
    path = tmp_path / "broken.json"
    path.write_text(json.dumps(puzzle))
    return path


def test_the_sample_is_packed_unchanged(out):
    assert cli.main(["web", str(SAMPLE), "--out", str(out)]) == 0
    puzzles = packed(out)
    assert len(puzzles) == 1
    assert len(puzzles[0]["words"]) == 8
    assert puzzles[0] == json.loads(SAMPLE.read_text())


def test_a_broken_file_is_skipped_with_a_warning(out, broken, capsys):
    assert cli.main(["web", str(broken), str(SAMPLE), "--out", str(out)]) == 0
    assert [p["puzzle_id"] for p in packed(out)] == ["final-1"]
    assert f"skipped {broken}: 1D: clue contains the answer" in capsys.readouterr().err


def test_nothing_valid_leaves_the_old_file_alone(out, broken, tmp_path):
    out.parent.mkdir()
    out.write_text("old")
    assert cli.main(["web", str(broken), str(tmp_path / "absent.json"), "--out", str(out)]) == 1
    assert out.read_text() == "old"


def test_find_puzzles_takes_finals_in_order_without_private_notes(tmp_path):
    assert find_puzzles(tmp_path, SAMPLE) == [SAMPLE]
    for name in ("final-10", "final-2", "final-2.meta", "final-2.trace"):
        (tmp_path / f"{name}.json").write_text("{}")
    assert [p.name for p in find_puzzles(tmp_path, SAMPLE)] == ["final-2.json", "final-10.json"]
