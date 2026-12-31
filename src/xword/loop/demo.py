"""The whole loop offline in a few seconds, through the same training code as the real thing."""

import tempfile
from pathlib import Path

from xword.loop.fakes import demo_dates, demo_tools
from xword.loop.log import LogEntry, read_log, summary_table
from xword.loop.train import run_training


def run_demo() -> list[LogEntry]:
    with tempfile.TemporaryDirectory(prefix="xword-demo-") as folder:
        run_training(demo_dates(), folder, demo_tools())
        return read_log(Path(folder) / "improvement_log.json")


def show_demo() -> None:
    print("Made-up news, a scripted model and a simulated player: this shows that the loop runs, "
          "not how good the real creator is.\n")
    print(summary_table(run_demo()))
