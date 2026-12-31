import json
import sys
import types
from pathlib import Path

import pytest

from xword import budget, cli

VALID = Path(__file__).resolve().parents[2] / "fixtures/puzzle_valid.json"


def test_check_passes_a_valid_file(capsys):
    assert cli.main(["check", str(VALID)]) == 0
    assert capsys.readouterr().out == f"PASS {VALID}\n"


def break_clue(puzzle: dict) -> None:
    puzzle["words"][0]["clue"] = "The trailer"


def break_type(puzzle: dict) -> None:
    puzzle["words"][0]["row"] = "1"  # our own types would turn this back into 1


@pytest.mark.parametrize("break_it", [break_clue, break_type])
def test_check_fails_a_broken_copy(tmp_path, capsys, break_it):
    puzzle = json.loads(VALID.read_text())
    break_it(puzzle)
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(puzzle))
    assert cli.main(["check", str(VALID), str(broken)]) == 1
    assert f"FAIL {broken}\n  - 1D: " in capsys.readouterr().out


def test_check_fails_files_it_cannot_read(tmp_path):
    (tmp_path / "bad.json").write_text("{")
    assert cli.main(["check", str(tmp_path / "bad.json")]) == 1
    assert cli.main(["check", str(tmp_path / "absent.json")]) == 1


def test_budget_prints_every_figure(monkeypatch, capsys):
    monkeypatch.setattr(budget, "_reading", lambda: (3.25, 0.0))
    assert cli.main(["budget"]) == 0
    out = capsys.readouterr().out
    for figure in ("$3.25", "$0.00", "$28.50", "$25.25"):
        assert figure in out


def test_subpackages_register_their_own_commands(monkeypatch):
    def register(subparsers):
        subparsers.add_parser("hello").set_defaults(func=lambda args: 7)

    package, module = types.ModuleType("xword.web"), types.ModuleType("xword.web.cli")
    package.__path__, module.register = [], register
    monkeypatch.setitem(sys.modules, "xword.web", package)
    monkeypatch.setitem(sys.modules, "xword.web.cli", module)
    assert cli.main(["hello"]) == 7


def test_a_broken_import_inside_a_subpackage_is_not_hidden(monkeypatch):
    def import_module(name):
        raise ModuleNotFoundError("No module named 'pandas'", name="pandas")

    monkeypatch.setattr(cli.importlib, "import_module", import_module)
    with pytest.raises(ModuleNotFoundError):
        cli.build_parser()
