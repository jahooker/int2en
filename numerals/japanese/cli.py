"""Japanese options for the multilingual command line."""

import argparse

from .._cli import Arguments, Converter, Options
from .realisation import CONTEXTS


def contexts():
    return ("number", *CONTEXTS)


def add_arguments(parser: argparse.ArgumentParser) -> tuple[argparse.Action, ...]:
    group = parser.add_argument_group("Japanese (-l ja)")
    return (
        group.add_argument("--kanji", action="store_true"),
    )


def configure(args: Arguments) -> tuple[Converter, Options]:
    return int, {"kanji": args.kanji, "context": args.context}
