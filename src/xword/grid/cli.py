"""`xword grid`: print the best layout for some words, for debugging."""

import argparse
import sys

from xword.grid.layout import generate_layouts


def _grid(args: argparse.Namespace) -> int:
    layouts = generate_layouts(args.words, seed=args.seed)
    if not layouts:
        print("no layout: need 8 words of 3 to 9 letters that can cross", file=sys.stderr)
        return 1
    best = layouts[0]
    print("\n".join(best.grid))
    print()
    for slot in best.placements:
        print(
            f"{slot.id:<4}{slot.answer:<10}row {slot.row} col {slot.col}  "
            f"{best.crossed[slot.answer]} crossed"
        )
    print(f"\nscore {best.score:.3f}, best of {len(layouts)}")
    return 0


def register(subparsers) -> None:
    parser = subparsers.add_parser("grid", help="print the best layout for some words")
    parser.add_argument("words", nargs="+", metavar="WORD")
    parser.add_argument("--seed", type=int, default=0)
    parser.set_defaults(func=_grid)
