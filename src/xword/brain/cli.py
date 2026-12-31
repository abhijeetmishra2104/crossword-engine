"""`xword brain-sim`: watch the creator learn from a simulated player, offline."""

import argparse

from xword.brain.sim import RoundStats, simulate
from xword.personas import PERSONAS


def render(learning: list[RoundStats], untrained: list[RoundStats]) -> str:
    """One line per round. The last column is a creator that never updates, on the same days."""
    lines = [
        f"{'round':>5}{'distance':>10}{'on target':>11}{'brier':>8}"
        + "".join(f"{persona:>21}" for persona in PERSONAS)
        + f"{'distance if untrained':>24}"
    ]
    for i, (now, control) in enumerate(zip(learning, untrained, strict=True), start=1):
        lines.append(
            f"{i:>5}{now.distance:>10.2f}{now.in_band:>11.0%}{now.brier:>8.3f}"
            + "".join(f"{now.solved[persona]:>21.2f}" for persona in PERSONAS)
            + f"{control.distance:>24.2f}"
        )
    return "\n".join(lines)


def _positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def _brain_sim(args: argparse.Namespace) -> None:
    print(f"Means over {args.seeds} runs. Distance: words away from 5 or 6, summed over personas.")
    print(render(
        simulate(args.rounds, args.seeds), simulate(args.rounds, args.seeds, learn=False)
    ))


def register(subparsers) -> None:
    parser = subparsers.add_parser("brain-sim", help="run the learning loop on a simulated player")
    parser.add_argument("--rounds", type=_positive, default=5)
    parser.add_argument("--seeds", type=_positive, default=30)
    parser.set_defaults(func=_brain_sim)
