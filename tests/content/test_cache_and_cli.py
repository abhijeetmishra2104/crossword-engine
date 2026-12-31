"""A second run reads the saved pool, and the command prints it."""

from xword import cli
from xword.content import candidates_for
from xword.content import cli as content_cli
from xword.llm import FakeLLM


def test_the_same_day_and_playbook_cost_nothing_twice(news_day, full_llm):
    first = candidates_for(news_day, ["Rule one"], full_llm)
    calls = full_llm.calls
    assert first and candidates_for(news_day, ["Rule one"], full_llm) == first
    assert full_llm.calls == calls
    candidates_for(news_day, ["Rule two"], full_llm)
    assert full_llm.calls > calls


def test_a_pool_with_failed_requests_is_not_saved(news_day, full_llm):
    broken = news_day.articles[0].title

    def handler(messages, schema):
        return "nonsense" if broken in messages[1]["content"] else full_llm._answer(messages, schema)

    llm = FakeLLM(handler)
    candidates_for(news_day, [], llm)
    calls = llm.calls
    candidates_for(news_day, [], llm)
    assert llm.calls == 2 * calls


def test_the_command_prints_the_pool(news_day, full_llm, monkeypatch, capsys):
    monkeypatch.setattr(content_cli, "load_day", lambda date: news_day)
    monkeypatch.setattr(content_cli, "get_llm", lambda role: full_llm)
    assert cli.main(["content", "--date", news_day.date, "--show", "2"]) == 0
    out = capsys.readouterr().out
    assert out.count("salience") == 2
    assert "  1  Plain" in out and "  3  Rare" in out
