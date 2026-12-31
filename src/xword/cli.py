"""The `xword` command. Each subpackage adds its own subcommands from its cli.py."""

import argparse
import importlib
import json
import sys

from xword import budget
from xword.validate import check_raw

SUBPACKAGES = ("news", "grid", "player", "brain", "content", "loop", "evals", "web")


def _check(args: argparse.Namespace) -> int:
    failed = False
    for path in args.files:
        # The raw JSON goes to the official checker, so nothing is quietly repaired on the way.
        try:
            with open(path, encoding="utf-8") as file:
                errors = check_raw(json.load(file))
        except (OSError, ValueError) as error:
            errors = [f"cannot read: {error}"]
        failed |= bool(errors)
        print(f"{'FAIL' if errors else 'PASS'} {path}")
        for error in errors:
            print(f"  - {error}")
    return int(failed)


def _budget(args: argparse.Namespace) -> int:
    print(budget.report())
    return 0


def _register_subpackages(subparsers) -> None:
    for name in SUBPACKAGES:
        module = f"xword.{name}.cli"
        try:
            cli = importlib.import_module(module)
        except ModuleNotFoundError as error:
            if error.name in (f"xword.{name}", module):
                continue  # not built yet
            raise  # it exists but something it needs is missing: do not hide that
        cli.register(subparsers)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="xword", description="A crossword engine that learns")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="run the official checker on puzzle files")
    check.add_argument("files", nargs="+", metavar="FILE")
    check.set_defaults(func=_check)

    spending = subparsers.add_parser("budget", help="Modal dollars used and what is left")
    spending.set_defaults(func=_budget)

    _register_subpackages(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Subcommands set `func`; its return value is the exit code, None meaning success."""
    args = build_parser().parse_args(argv)
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
