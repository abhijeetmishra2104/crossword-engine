import json
import re
from pathlib import Path

import pytest

from xword.evals.pack import END, START, pack, refresh_readme
from xword.evals.report import build_report, write_report
from xword.loop.fakes import demo_dates, demo_tools
from xword.loop.train import run_training

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def ready(tmp_path, sample_puzzle):
    out, page = tmp_path / "outputs", tmp_path / "one_page.md"
    (out / "final").mkdir(parents=True)
    for n in (1, 2, 3):
        puzzle = sample_puzzle.model_copy(update={"puzzle_id": f"final-{n}"})
        (out / f"final/final-{n}.json").write_text(puzzle.model_dump_json())
    (out / "improvement_log.md").write_text("log")
    (out / "improvement_log.json").write_text("[]")
    page.write_text("one page")
    return out, page, tmp_path / "submission"


def change(path, edit):
    data = json.loads(path.read_text())
    edit(data)
    path.write_text(json.dumps(data))


def test_pack_writes_the_submission(ready):
    out, page, submission = ready
    pack(out, page, submission)
    assert {p.name for p in submission.iterdir()} == {
        "final-1.json", "final-2.json", "final-3.json", "improvement_log.md",
        "improvement_log.json", "one_page.md", "README.md",
    }
    assert (submission / "final-2.json").read_bytes() == (out / "final/final-2.json").read_bytes()


@pytest.mark.parametrize(("edit", "message"), [
    (lambda p: p["words"][0].update(answer="WRONG"), "official checker"),
    (lambda p: p.update(puzzle_id="round-1"), "round-1"),
])
def test_pack_refuses_a_bad_puzzle_and_writes_nothing(ready, edit, message):
    out, page, submission = ready
    change(out / "final/final-3.json", edit)
    with pytest.raises(ValueError, match=message):
        pack(out, page, submission)
    assert not submission.exists()


def test_pack_refuses_a_long_page(ready):
    out, page, submission = ready
    page.write_text("word " * 551)
    with pytest.raises(ValueError, match="551 words"):
        pack(out, page, submission)


def test_readme_results_are_replaced_and_the_rest_kept(rows, tmp_path):
    run_training(demo_dates(), tmp_path, demo_tools())
    write_report(build_report(rows, before=0, after=5), tmp_path)
    readme = tmp_path / "README.md"
    readme.write_text(f"top\n{START}\nold\n{END}\nbottom\n")
    refresh_readme(readme, tmp_path)
    once = readme.read_text()
    assert once.startswith("top\n") and once.endswith("\nbottom\n") and "old" not in once
    assert "| Words off target per puzzle | 2.5 | 2.0 | lower |" in once
    refresh_readme(readme, tmp_path)
    assert readme.read_text() == once


def test_the_one_page_fits_on_a_page():
    page = ROOT / "docs/one_page.md"
    if not page.is_file():
        pytest.skip("not written yet")
    assert len(page.read_text().split()) <= 550


def test_readme_commands_are_makefile_targets():
    targets = set(re.findall(r"^([a-z][a-z-]*):", (ROOT / "Makefile").read_text(), re.M))
    blocks = re.findall(r"```[a-z]*\n(.*?)```|((?:^    .*\n)+)", (ROOT / "README.md").read_text(),
                        re.M | re.S)
    used = set(re.findall(r"\bmake ([a-z-]+)", "\n".join(a or b for a, b in blocks)))
    assert used and used <= targets
