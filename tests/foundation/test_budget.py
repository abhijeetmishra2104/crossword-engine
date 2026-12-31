import json
import subprocess
from datetime import UTC, datetime

import httpx
import pytest

from xword import budget
from xword.config import get_settings
from xword.llm import HttpLLM

DECEMBER = datetime(2026, 12, 31, 12, tzinfo=UTC).timestamp()
JANUARY = datetime(2027, 1, 2, 12, tzinfo=UTC).timestamp()
MODAL_URL = "https://owner--crossword-llm-serve.modal.run/v1"


class FakeModal:
    """Stands in for the modal command and the clock."""

    def __init__(self):
        self.costs: dict[str, str] = {"2026-12": "0.00", "2027-01": "0.00"}
        self.now = DECEMBER
        self.broken = False
        self.runs: list[tuple[list[str], dict]] = []

    def run(self, command, *, env, timeout, **_):
        self.runs.append((command, env))
        if self.broken:
            raise subprocess.TimeoutExpired(command, timeout)
        cost = self.costs[command[-1]]
        out = f"                \n  Metered Cost:    {cost}  \n  Billed Cost:    $0.00  \n"
        return subprocess.CompletedProcess(command, 0, stdout=out, stderr="")


@pytest.fixture
def modal(monkeypatch):
    fake = FakeModal()
    monkeypatch.setattr(budget.subprocess, "run", fake.run)
    monkeypatch.setattr(budget, "_now", lambda: fake.now)
    monkeypatch.setattr(budget, "_failed_at", float("-inf"))
    monkeypatch.setattr(budget, "_warned", False)
    monkeypatch.setenv("LLM_BASE_URL", MODAL_URL)
    get_settings.cache_clear()
    return fake


def cost(seconds: float) -> float:
    return pytest.approx(seconds / 3600 * 1.10)


def test_the_metered_cost_is_read_on_the_right_workspace(modal):
    modal.costs["2026-12"] = "26.46"
    assert budget.modal_spend() == 26.46
    command, env = modal.runs[0]
    assert command == ["modal", "billing", "summary", "--for", "2026-12"]
    assert env["MODAL_PROFILE"] == "mishrabhijeet2104"


def test_a_reading_lasts_ten_minutes(modal):
    budget.modal_spend()
    modal.now += 599
    budget.modal_spend()
    assert len(modal.runs) == 1
    modal.now += 1
    budget.modal_spend()
    assert len(modal.runs) == 2


def test_a_new_month_does_not_reset_the_total(modal):
    modal.now = JANUARY
    modal.costs = {"2026-12": "9.00", "2027-01": "4.00"}
    assert budget.modal_spend() == 13.00


def test_one_unreadable_month_makes_the_whole_figure_unreadable(modal):
    modal.now = JANUARY
    modal.costs = {"2026-12": "9.00", "2027-01": "soon"}
    assert budget.modal_spend() is None


def test_ten_minutes_cost_ten_minutes_plus_tail_and_cold_start(modal):
    budget.record(1000, 1600)
    assert budget.local_estimate(0) == cost(600 + 180 + 120)


def test_close_requests_share_a_stretch_and_distant_ones_do_not(modal):
    budget.record(1000, 1010)
    budget.record(1070, 1080)
    assert budget.local_estimate(0) == cost(80 + 300)
    budget.record(4680, 4690)
    assert budget.local_estimate(0) == cost(80 + 300 + 10 + 300)


def test_overlapping_requests_are_not_counted_twice(modal):
    budget.record(1000, 1100)
    budget.record(1010, 1020)
    assert budget.local_estimate(0) == cost(100 + 300)


def test_a_damaged_ledger_line_is_skipped(modal):
    budget.record(1000, 1010)
    with open(get_settings().cache_dir / "gpu_ledger.jsonl", "a") as ledger:
        ledger.write("{half a li\n")
    budget.record(1020, 1030)
    assert budget.local_estimate(0) == cost(30 + 300)


def test_spent_adds_only_gpu_time_since_the_reading(modal):
    modal.costs["2026-12"] = "5.00"
    budget.record(DECEMBER - 5000, DECEMBER - 4000)
    assert budget.spent() == 5.00
    budget.record(DECEMBER + 10, DECEMBER + 70)
    modal.now += 100
    assert budget.spent() == pytest.approx(5.00 + (60 + 300) / 3600 * 1.10)
    assert budget.remaining() == pytest.approx(28.50 - budget.spent())


def test_without_modal_the_whole_ledger_counts(modal):
    modal.broken = True
    budget.record(DECEMBER - 5000, DECEMBER - 4000)
    assert budget.modal_spend() is None
    assert budget.spent() == cost(1000 + 300)
    assert len(modal.runs) == 1  # a broken command is not run again at once
    assert "could not be read" in budget.report()


@pytest.mark.parametrize(("used", "stops"), [("28.49", False), ("28.50", True), ("31.00", True)])
def test_check_raises_at_the_stop_line(modal, used, stops):
    modal.costs["2026-12"] = used
    if stops:
        with pytest.raises(budget.BudgetExceeded, match="stop line"):
            budget.check()
    else:
        budget.check()


def test_check_warns_near_the_stop_line(modal, capsys):
    modal.costs["2026-12"] = "27.50"
    budget.check()
    assert capsys.readouterr().err == ""
    modal.costs["2026-12"] = "27.60"
    modal.now += 600
    budget.check()
    budget.check()
    assert capsys.readouterr().err == "Warning: $0.90 left before the $28.50 stop line\n"


@pytest.mark.parametrize("url", ["http://localhost:11434/v1", "https://modal.run.example.com/v1"])
def test_check_does_nothing_off_modal(modal, monkeypatch, url):
    monkeypatch.setenv("LLM_BASE_URL", url)
    get_settings.cache_clear()
    modal.costs["2026-12"] = "29.00"
    budget.check()
    assert modal.runs == []


# ---- the guard inside the model client ----

def client(posts: list) -> HttpLLM:
    def handle(request):
        posts.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"n": 1}'}}]})

    return HttpLLM(get_settings(), "m", transport=httpx.MockTransport(handle), sleep=lambda s: None)


def ask(text: str) -> list[dict]:
    return [{"role": "user", "content": text}]


def ledger_lines() -> int:
    path = get_settings().cache_dir / "gpu_ledger.jsonl"
    return len(path.read_text().splitlines()) if path.exists() else 0


def test_live_requests_are_recorded_and_cached_ones_are_not(modal):
    model = client([])
    model.chat(ask("a"))
    model.chat(ask("a"))
    assert ledger_lines() == 1


def test_past_the_stop_line_only_cached_answers_are_served(modal):
    posts = []
    model = client(posts)
    model.chat(ask("a"))
    modal.costs["2026-12"] = "28.50"
    modal.now += 600
    assert model.chat(ask("a")) == '{"n": 1}'
    with pytest.raises(budget.BudgetExceeded):
        model.chat(ask("b"))
    assert len(posts) == 1


def test_map_json_stops_the_batch(modal):
    posts = []
    model = client(posts)
    schema = {"type": "object"}
    model.map_json([ask("a"), ask("b")], json_schema=schema)
    modal.costs["2026-12"] = "28.50"
    modal.now += 600
    assert model.map_json([ask("a"), ask("b")], json_schema=schema) == [{"n": 1}, {"n": 1}]
    with pytest.raises(budget.BudgetExceeded):
        model.map_json([ask("a")] + [ask(str(i)) for i in range(50)], json_schema=schema)
    assert len(posts) == 2


def test_requests_off_modal_are_not_recorded(modal, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    get_settings.cache_clear()
    client([]).chat(ask("a"))
    assert ledger_lines() == 0
