"""`xword content`: print a day's answers and clues."""

import argparse
import sys
from collections import Counter

from xword.content.cache import load_pool
from xword.llm import LLMError, get_llm
from xword.news import load_day


def _content(args: argparse.Namespace) -> int:
    try:
        day = load_day(args.date)
        pool = load_pool(day, [], get_llm("creator"))
    except (LLMError, ValueError) as error:
        print(f"content: {error}", file=sys.stderr)
        return 1
    for cand in pool.candidates[:args.show]:
        place = "in a headline" if cand.in_headline else "body only"
        print(f"{cand.answer}  {cand.topic}, {cand.kind}, {place}, salience {cand.salience}")
        for level, clue in cand.clues.items():
            print(f"  {level}  {clue}")
    topics = Counter(cand.topic for cand in pool.candidates)
    headline = sum(cand.in_headline for cand in pool.candidates)
    print(f"\n{day.date}: {len(pool.candidates)} answers, {headline} in a headline; "
          + ", ".join(f"{topic} {n}" for topic, n in topics.most_common()))
    print("; ".join(f"{reason} {n}" for reason, n in sorted(pool.tally.items()) if n))
    return 0


def register(subparsers) -> None:
    parser = subparsers.add_parser("content", help="print a day's answers and clues")
    parser.add_argument("--date", required=True, metavar="D", help="YYYY-MM-DD")
    parser.add_argument("--show", type=int, metavar="N", help="only the first N; default: all")
    parser.set_defaults(func=_content)
