"""Write web/puzzles.js, the data file the play page loads from disk."""

import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from xword.types import Puzzle
from xword.validate import check_raw

ROOT = Path(__file__).resolve().parents[3]
FINAL_DIR = ROOT / "outputs/final"
SAMPLE = ROOT / "assignment/sample_puzzle.json"
OUT = ROOT / "web/puzzles.js"


def _natural(path: Path) -> list[tuple[int, int | str]]:
    """Sort key that puts final-2 before final-10."""
    parts = re.findall(r"\d+|\D+", path.name)
    return [(0, int(part)) if part.isdigit() else (1, part) for part in parts]


def find_puzzles(final_dir: Path = FINAL_DIR, sample: Path = SAMPLE) -> list[Path]:
    """The final puzzles, or the official sample when there are none yet."""
    # x.meta.json and x.trace.json sit beside the puzzles and are private notes, not puzzles.
    found = [path for path in final_dir.glob("*.json") if "." not in path.stem]
    return sorted(found, key=_natural) or [sample]


def load_puzzle(path: Path) -> Puzzle:
    """One puzzle file, or ValueError with the reasons it cannot be used."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read: {error}") from error
    # The raw JSON is checked, as check_full would see it after our own types had repaired it.
    if errors := check_raw(data):
        raise ValueError("; ".join(errors))
    return Puzzle.model_validate(data)


def build(paths: Sequence[Path], out: Path = OUT) -> list[Puzzle]:
    """Pack every valid file into `out`. Bad files are skipped with a warning on stderr.

    If no file is valid, nothing is written and the list is empty.
    """
    puzzles: list[Puzzle] = []
    for path in paths:
        try:
            puzzles.append(load_puzzle(path))
        except ValueError as error:
            print(f"warning: skipped {path}: {error}", file=sys.stderr)
    if puzzles:
        packed = json.dumps([puzzle.model_dump() for puzzle in puzzles], indent=1)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            f"// Written by `xword web`. Do not edit.\nwindow.PUZZLES = {packed};\n",
            encoding="utf-8",
        )
    return puzzles
