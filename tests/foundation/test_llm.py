import json

import httpx
import pytest

from xword.config import get_settings
from xword.llm import FakeLLM, HttpLLM, LLMError, LLMSetupError, get_llm

SCHEMA = {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}


def ask(text: str) -> list[dict]:
    return [{"role": "user", "content": text}]


class Server:
    """A mock model server. `reply` gets the request body and returns text or a Response."""

    def __init__(self, reply):
        self.reply, self.bodies, self.waits = reply, [], []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.bodies.append(json.loads(request.content))
        answer = self.reply(self.bodies[-1])
        if isinstance(answer, httpx.Response):
            return answer
        return httpx.Response(200, json={"choices": [{"message": {"content": answer}}]})

    def client(self, **settings) -> HttpLLM:
        config = get_settings().model_copy(
            update={"llm_base_url": "http://model.test/v1", "llm_api_key": "k", **settings})
        return HttpLLM(config, "m", transport=httpx.MockTransport(self.handle),
                       sleep=self.waits.append)


def test_the_second_identical_call_comes_from_the_cache():
    server = Server(lambda body: "hello")
    client = server.client()
    assert client.chat(ask("hi")) == client.chat(ask("hi")) == "hello"
    assert server.client().chat(ask("hi")) == "hello"  # a new client shares the file
    assert len(server.bodies) == 1
    client.chat(ask("hi"), seed=1)
    assert len(server.bodies) == 2


def test_the_cache_can_be_bypassed():
    server = Server(lambda body: "hello")
    client = server.client(no_cache=True)
    client.chat(ask("hi"))
    client.chat(ask("hi"))
    assert len(server.bodies) == 2


def test_the_schema_is_sent_in_the_request():
    server = Server(lambda body: '{"n": 1}')
    assert server.client().chat_json(ask("hi"), json_schema=SCHEMA) == {"n": 1}
    assert server.bodies[0]["response_format"] == {
        "type": "json_schema", "json_schema": {"name": "out", "schema": SCHEMA, "strict": True},
    }


def test_a_500_is_retried():
    answers = iter([httpx.Response(500), "fine"])
    server = Server(lambda body: next(answers))
    assert server.client().chat(ask("hi")) == "fine"
    assert server.waits == [2]


def test_retries_run_out():
    server = Server(lambda body: httpx.Response(503))
    with pytest.raises(LLMError, match="503"):
        server.client().chat(ask("hi"))
    assert server.waits == [2, 8, 30]


def test_a_timeout_is_retried():
    def reply(body):
        if len(server.bodies) == 1:
            raise httpx.ReadTimeout("slow")
        return "fine"

    server = Server(reply)
    assert server.client().chat(ask("hi")) == "fine"


def test_a_bad_request_is_not_retried():
    server = Server(lambda body: httpx.Response(400, text="too long"))
    with pytest.raises(LLMError, match="too long"):
        server.client().chat(ask("hi"))
    assert len(server.bodies) == 1


@pytest.mark.parametrize("bad", ["not json", "[1]", "{}"])
def test_invalid_json_is_retried_once_then_raises(bad):
    server = Server(lambda body: bad)
    with pytest.raises(LLMError, match="after a retry"):
        server.client().chat_json(ask("hi"), json_schema=SCHEMA)
    assert len(server.bodies) == 2
    assert "not valid" in server.bodies[1]["messages"][-1]["content"]


def test_invalid_json_can_recover():
    answers = iter(["oops", '{"n": 2}'])
    server = Server(lambda body: next(answers))
    assert server.client().chat_json(ask("hi"), json_schema=SCHEMA) == {"n": 2}


def test_map_json_keeps_order_and_marks_failures():
    def reply(body):
        text = body["messages"][0]["content"]
        return "broken" if text == "3" else json.dumps({"n": int(text)})

    result = Server(reply).client().map_json([ask(str(i)) for i in range(20)], json_schema=SCHEMA)
    assert result == [None if i == 3 else {"n": i} for i in range(20)]


def test_map_json_raises_when_the_server_refuses_the_key():
    server = Server(lambda body: httpx.Response(401))
    with pytest.raises(LLMSetupError):
        server.client(concurrency=1).map_json([ask(str(i)) for i in range(20)], json_schema=SCHEMA)
    assert len(server.bodies) == 1


def test_the_fake_round_trips_a_dict():
    fake = FakeLLM(lambda messages, schema: {"n": len(messages)})
    assert fake.chat_json(ask("hi"), json_schema=SCHEMA) == {"n": 1}
    assert fake.map_json([ask("a"), ask("b")], json_schema=SCHEMA) == [{"n": 1}, {"n": 1}]
    assert fake.calls == 3


def test_get_llm_names_what_is_missing():
    with pytest.raises(LLMError, match="LLM_BASE_URL, LLM_API_KEY and LLM_MODEL"):
        get_llm("creator")


def test_get_llm_picks_the_model_for_the_role(monkeypatch):
    for name, value in {"LLM_BASE_URL": "http://x/v1", "LLM_API_KEY": "k", "LLM_MODEL": "big",
                        "PLAYER_MODEL": "small"}.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    assert (get_llm("creator").model, get_llm("player").model) == ("big", "small")
