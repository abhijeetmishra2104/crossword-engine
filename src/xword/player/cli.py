"""`xword play`: watch the player solve one puzzle. This is the only file here that sees answers,
and it hands the game nothing but the public view, the reading and the referee's verdicts."""

import argparse
from pathlib import Path

from xword.llm import get_llm
from xword.personas import PERSONAS, readable
from xword.player.solver import play
from xword.referee import Referee, public_view
from xword.types import NewsDay, Puzzle


def _news(args: argparse.Namespace, puzzle: Puzzle) -> NewsDay:
    if args.news_file:
        return NewsDay.model_validate_json(args.news_file.read_text(encoding="utf-8"))
    from xword.news import load_day  # not at the top: the player itself never touches the news

    return load_day(args.date or puzzle.news_date)


def _play(args: argparse.Namespace) -> None:
    puzzle = Puzzle.model_validate_json(args.puzzle.read_text(encoding="utf-8"))
    day = _news(args, puzzle)
    llm = get_llm("player")
    for persona in [PERSONAS[args.persona]] if args.persona else PERSONAS.values():
        referee = Referee(puzzle, persona)
        trace = play(public_view(puzzle), readable(day, persona), persona,
                     referee.submit, lambda referee=referee: referee.over, llm)
        print(f"{persona.id} (gives up after {persona.miss_limit} misses in a row)")
        for step in trace.steps:
            print(f"  {step.word:<4}{step.pattern:<11}{step.guess or '-':<11}"
                  f"{'right' if step.correct else 'wrong':<7}confidence {step.confidence:.0f}, "
                  f"try {step.attempt_no}")
        record = referee.play()
        print(f"  solved {record.words_solved} of {len(puzzle.words)}, "
              f"{'gave up' if record.gave_up else 'did not give up'}, "
              f"{trace.llm_calls} model questions")
        print(f"  {record.model_dump_json()}\n")
    print(f"player fingerprint {trace.player_fingerprint}")


def register(subparsers) -> None:
    parser = subparsers.add_parser("play", help="let the player solve a puzzle file")
    parser.add_argument("puzzle", type=Path, metavar="PUZZLE.json")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--date", help="the news day to read; by default the puzzle's own")
    source.add_argument("--news-file", type=Path, help="a NewsDay JSON file to read instead")
    parser.add_argument("--persona", choices=list(PERSONAS), help="by default all three")
    parser.set_defaults(func=_play)
