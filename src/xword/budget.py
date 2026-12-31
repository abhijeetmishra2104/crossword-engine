"""The hard cap on Modal spending (section 10 of the contracts). Treat this file as safety code.

Spent = what Modal reports for every month of the project, plus an estimate, from our own ledger of
live requests, of the GPU time Modal has not been asked about yet.
"""

import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from xword.config import get_settings

FIRST_MONTH = (2026, 12)  # the project started on a workspace with nothing spent
READING_LIFE_S = 600
FAILURE_LIFE_S = 60  # do not wait for a broken modal command before every request
MERGE_GAP_S = 180
IDLE_TAIL_S = 180
COLD_START_S = 120
WARN_BELOW_USD = 1.0

_lock = threading.Lock()
_failed_at = float("-inf")
_warned = False


class BudgetExceeded(RuntimeError):
    """The project has reached its stop line. Do not retry: the owner decides what happens next."""


def _now() -> float:
    return time.time()


def _reading_file() -> Path:
    return get_settings().cache_dir / "modal_spend.json"


def _ledger_file() -> Path:
    return get_settings().cache_dir / "gpu_ledger.jsonl"


def _months() -> list[str]:
    """Every month from the start of the project to now, in UTC, as YYYY-MM."""
    today = datetime.fromtimestamp(_now(), UTC)
    year, month = FIRST_MONTH
    months = []
    while (year, month) <= (today.year, today.month):
        months.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def _metered(month: str) -> float | None:
    try:
        result = subprocess.run(
            ["modal", "billing", "summary", "--for", month],
            env={**os.environ, "MODAL_PROFILE": get_settings().modal_profile},
            capture_output=True, text=True, timeout=20, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"Metered Cost:\s*\$?\s*([\d,]*\.?\d+)", result.stdout)
    if result.returncode != 0 or not found:
        return None
    return float(found.group(1).replace(",", ""))


def _saved_reading() -> tuple[float, float] | None:
    try:
        saved = json.loads(_reading_file().read_text())
        usd, read_at = float(saved["usd"]), float(saved["read_at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (usd, read_at) if 0 <= _now() - read_at < READING_LIFE_S else None


def _reading() -> tuple[float, float] | None:
    """Modal's project total in dollars and when it was read, or None if it cannot be read."""
    global _failed_at
    with _lock:
        if saved := _saved_reading():
            return saved
        if 0 <= _now() - _failed_at < FAILURE_LIFE_S:
            return None
        read_at = _now()  # taken before asking, so GPU time during the call is not missed
        total = 0.0
        for month in _months():
            usd = _metered(month)
            if usd is None:
                _failed_at = _now()
                return None
            total += usd
        path = _reading_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(f".{os.getpid()}.tmp")
        partial.write_text(json.dumps({"usd": total, "read_at": read_at}))
        partial.replace(path)
        return total, read_at


def modal_spend() -> float | None:
    """Dollars Modal has metered since the project began, at most 10 minutes old."""
    reading = _reading()
    return reading[0] if reading else None


def record(start: float, end: float) -> None:
    """Note one live request. A single append, so parallel worktrees do not interleave."""
    path = _ledger_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"start": start, "end": end}) + "\n"
    with open(path, "ab", buffering=0) as ledger:
        ledger.write(line.encode())


def _intervals(since: float) -> list[tuple[float, float]]:
    try:
        lines = _ledger_file().read_text().splitlines()
    except FileNotFoundError:
        return []
    intervals = []
    for line in lines:
        try:
            entry = json.loads(line)
            start, end = float(entry["start"]), float(entry["end"])
        except (ValueError, KeyError, TypeError):
            continue
        if end > since:
            intervals.append((start, end))
    return sorted(intervals)


def local_estimate(since: float) -> float:
    """Dollars of GPU time in our own ledger after `since`, idle tails and cold starts included."""
    stretches: list[list[float]] = []
    for start, end in _intervals(since):
        if stretches and start - stretches[-1][1] < MERGE_GAP_S:
            stretches[-1][1] = max(stretches[-1][1], end)
        else:
            stretches.append([start, end])
    seconds = sum(end - start + IDLE_TAIL_S + COLD_START_S for start, end in stretches)
    return seconds / 3600 * get_settings().gpu_usd_per_hour


def _parts() -> tuple[float | None, float]:
    """Modal's figure (None if unreadable) and the local estimate that goes on top of it."""
    reading = _reading()
    if reading is None:
        return None, local_estimate(0)
    return reading[0], local_estimate(reading[1])


def spent() -> float:
    modal, local = _parts()
    return (modal or 0.0) + local


def remaining() -> float:
    return get_settings().stop_usd - spent()


def on_modal() -> bool:
    """True if the model runs on Modal, the only place where a request costs anything."""
    host = urlsplit(get_settings().llm_base_url or "").hostname or ""
    return host == "modal.run" or host.endswith(".modal.run")


def check() -> None:
    """Raise BudgetExceeded at or past the stop line. Does nothing for a model not on Modal."""
    global _warned
    if not on_modal():
        return
    total, stop = spent(), get_settings().stop_usd
    if total >= stop:
        raise BudgetExceeded(
            f"${total:.2f} of Modal credit is used and the stop line is ${stop:.2f}: no more live "
            "model calls. Finish what can be done offline and tell the owner."
        )
    if stop - total < WARN_BELOW_USD and not _warned:
        _warned = True
        print(f"Warning: ${stop - total:.2f} left before the ${stop:.2f} stop line", file=sys.stderr)


def report() -> str:
    """What `xword budget` prints."""
    modal, local = _parts()
    stop = get_settings().stop_usd
    total = (modal or 0.0) + local
    figure = f"${modal:.2f}" if modal is not None else "could not be read"
    return "\n".join([
        f"Modal's figure:       {figure}",
        f"Local estimate since: ${local:.2f}",
        f"Total:                ${total:.2f}",
        f"Stop line:            ${stop:.2f}",
        f"Remaining:            ${stop - total:.2f}",
    ])
