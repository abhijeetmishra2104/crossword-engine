"""`xword pack`: build `submission/` from the outputs, refusing anything the checker refuses."""

import json
from pathlib import Path

from xword.evals.report import read_report, results_table
from xword.loop.log import read_log, summary_table
from xword.news.fetch import write_text
from xword.validate import check_raw

REPO = "https://github.com/abhijeetmishra2104/crossword-engine"
FINAL_IDS = ("final-1", "final-2", "final-3")
MAX_WORDS = 550
START, END = "<!-- results:start -->", "<!-- results:end -->"

README = f"""# Submission: a crossword engine that learns

Repo, with steps to run: {REPO}

| File | What it is |
|---|---|
| `final-1.json`, `final-2.json`, `final-3.json` | the three final puzzles, one per unseen news day, with how each persona played |
| `improvement_log.md` | the log the code wrote: one entry per training round, with words solved and what the creator changed |
| `improvement_log.json` | the same log as data |
| `one_page.md` | key choices, what was rejected, what the creator learned, whether it improved |

Check the puzzles from the repo root:

    python assignment/check_puzzle.py submission/final-1.json submission/final-2.json submission/final-3.json
"""


def _read(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"{path} is missing")
    return path.read_text(encoding="utf-8")


def _puzzle(path: Path, wanted_id: str) -> str:
    text = _read(path)
    try:
        data = json.loads(text)
    except ValueError as error:
        raise ValueError(f"{path} is not JSON: {error}") from error
    if errors := check_raw(data):
        raise ValueError(f"{path} fails the official checker: {'; '.join(errors)}")
    if data["puzzle_id"] != wanted_id:
        raise ValueError(f"{path} has puzzle_id {data['puzzle_id']!r}, not {wanted_id!r}")
    return text


def pack(out_dir: Path, one_page: Path, submission: Path) -> list[Path]:
    """Everything is read and checked first, so a failure leaves `submission` as it was."""
    files = {f"{name}.json": _puzzle(out_dir / "final" / f"{name}.json", name)
             for name in FINAL_IDS}
    for name in ("improvement_log.md", "improvement_log.json"):
        files[name] = _read(out_dir / name)
    page = _read(one_page)
    if (count := len(page.split())) > MAX_WORDS:
        raise ValueError(f"{one_page} has {count} words; the limit is {MAX_WORDS}")
    files["one_page.md"] = page
    files["README.md"] = README
    for name, text in files.items():
        write_text(submission / name, text)
    return [submission / name for name in files]


def results_block(out_dir: Path) -> str:
    """The evaluation and the training rounds, as the README shows them."""
    report = read_report(out_dir)
    return "\n\n".join([
        "**Untrained against trained creator, on days never trained on**", results_table(report),
        report.result,
        "**The five training rounds** (words solved out of 8, the creator's prediction in "
        "brackets)",
        summary_table(read_log(out_dir / "improvement_log.json")),
    ])


def refresh_readme(readme: Path, out_dir: Path) -> None:
    """Replace what stands between the two markers with the current numbers."""
    text = _read(readme)
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError(f"{readme} needs one {START} followed by one {END}")
    head, rest = text.split(START)
    tail = rest.split(END)[1]
    write_text(readme, f"{head}{START}\n{results_block(out_dir)}\n{END}{tail}")
