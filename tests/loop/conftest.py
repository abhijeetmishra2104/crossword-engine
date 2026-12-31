"""The demo's offline stand-ins, and one finished round to look at."""

from dataclasses import replace

import pytest

from xword.brain import initial_state
from xword.llm import FakeLLM
from xword.loop.fakes import demo_tools, scripted_answer
from xword.loop.round import play_round
from xword.loop.tools import Tools

DAY = "2099-01-01"


@pytest.fixture
def tools() -> Tools:
    return demo_tools()


def with_model(tools: Tools, schema: dict, reply) -> Tools:
    """The same tools, but requests with this schema are answered by `reply(messages)`."""
    def answer(messages, json_schema):
        return reply(messages) if json_schema == schema else scripted_answer(messages, json_schema)

    return replace(tools, creator=FakeLLM(answer))


@pytest.fixture
def play_one(tools):
    def play(learn: bool = True, tools: Tools = tools, state=None):
        return play_round(state or initial_state(), DAY, "round-1", learn=learn, round_no=1,
                          seed=1, tools=tools)

    return play
