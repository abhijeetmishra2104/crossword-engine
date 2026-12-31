"""What a round needs from outside: news, models and a player. Tests and the demo swap these."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from xword import news, player
from xword.content import candidates_for
from xword.llm import LLM, get_llm
from xword.types import Candidate, Doc, NewsDay, Persona, PlayTrace, PublicPuzzle, WordMeta

PlayFn = Callable[
    [PublicPuzzle, list[Doc], Persona, Callable[[str, str], bool], Callable[[], bool]], PlayTrace
]


@dataclass(frozen=True)
class Tools:
    load_day: Callable[[str], NewsDay]
    creator: LLM
    find_candidates: Callable[[NewsDay, Sequence[str], LLM], list[Candidate]]
    # Called once per puzzle. Only the demo's simulated player looks at the notes and the seed.
    seat_player: Callable[[list[WordMeta], int], PlayFn]
    fingerprint: Callable[[], str]
    max_layouts: int = 200           # per priority map


def live_tools() -> Tools:
    llm = get_llm("player")

    def play(public, docs, persona, submit, is_over) -> PlayTrace:
        return player.play(public, docs, persona, submit, is_over, llm)

    return Tools(
        load_day=news.load_day,
        creator=get_llm("creator"),
        find_candidates=candidates_for,
        seat_player=lambda _metas, _seed: play,  # the real player is told nothing about the words
        fingerprint=player.fingerprint,
    )
