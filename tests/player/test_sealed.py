"""The player cannot see the creator, the answers or an earlier puzzle, and cannot change unseen."""

import ast
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import xword.player
from xword.player import fingerprint

PLAYER = Path(xword.player.__file__).parent
SRC = PLAYER.parents[1]
SEALED_OFF = ("xword.content", "xword.brain", "xword.loop", "xword.evals", "xword.news")


def imports(tree: ast.AST) -> Iterator[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "relative imports would hide from this test"
            yield from (f"{node.module}.{alias.name}" for alias in node.names)
            yield node.module


def module_file(name: str) -> Path | None:
    path = SRC.joinpath(*name.split("."))
    return next((p for p in (path.with_suffix(".py"), path / "__init__.py") if p.is_file()), None)


def reachable(start: list[Path]) -> dict[Path, set[str]]:
    """Every xword file that can be reached by imports, and what each one imports."""
    seen: dict[Path, set[str]] = {}
    todo = list(start)
    while todo:
        path = todo.pop()
        if path in seen:
            continue
        seen[path] = {name for name in imports(ast.parse(path.read_text())) if name[:5] == "xword"}
        todo += [file for name in seen[path] if (file := module_file(name))]
    return seen


def forbidden(names: set[str]) -> set[str]:
    return {n for n in names if any(n == off or n.startswith(off + ".") for off in SEALED_OFF)}


def test_nothing_the_player_imports_leads_to_the_creator():
    graph = reachable([path for path in PLAYER.glob("*.py") if path.name != "cli.py"])
    assert SRC / "xword/llm.py" in graph  # the walk really follows imports
    assert {path.name: bad for path, names in graph.items() if (bad := forbidden(names))} == {}


def test_only_the_command_may_load_news_and_only_inside_a_function():
    """`xword play` stands outside the game: it reads the day, then hands `play` the Doc list."""
    tree = ast.parse((PLAYER / "cli.py").read_text())
    assert {name.split(".")[1] for name in forbidden(set(imports(tree)))} <= {"news"}
    top_level = ast.Module([n for n in tree.body if not isinstance(n, ast.FunctionDef)], [])
    assert forbidden(set(imports(top_level))) == set()


def test_loading_the_player_loads_none_of_them():
    code = "import sys, xword.player; print(*(m for m in sys.modules if m.startswith('xword.')))"
    loaded = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert "xword.player.solver" in loaded.stdout
    assert forbidden(set(loaded.stdout.split())) == set()


def test_no_memory_between_puzzles(run_game, sample_puzzle, knows_all):
    other = sample_puzzle.model_copy(deep=True)
    for word in other.words:
        word.clue = word.clue[::-1]
    table = {**knows_all, other.words[2].clue: [("ALBUM", 80)], other.words[0].clue: [("X", 99)]}
    alone = run_game(other, "sports_fan", table)
    run_game(sample_puzzle, "sports_fan", table)
    after = run_game(other, "sports_fan", table)
    assert after.trace == alone.trace
    assert after.llm.asked == alone.llm.asked


def test_the_prompts_never_contain_an_answer(run_game, sample_puzzle):
    for word in sample_puzzle.words:  # nonsense, so that the news cannot contain it by chance
        word.answer = ("QXZJ" + word.id * 3)[: len(word.answer)]
    for play in sample_puzzle.plays:
        for asked in run_game(sample_puzzle, play.persona, {}).llm.asked:
            assert set(asked.pattern) == {"_"}
            assert "qxzj" not in asked.text.lower()


def test_the_fingerprint_changes_with_any_byte(tmp_path):
    assert fingerprint() == fingerprint(PLAYER)
    copy = tmp_path / "player"
    shutil.copytree(PLAYER, copy, ignore=shutil.ignore_patterns("__pycache__"))
    assert fingerprint(copy) == fingerprint()
    for path in sorted(copy.glob("*.py")):
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        assert fingerprint(copy) != fingerprint(), path.name
        path.write_bytes(original)
    assert fingerprint(copy) == fingerprint()
