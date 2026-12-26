"""Spanish options for the multilingual command line."""

import argparse

from .._cli import Arguments, Converter, Options
from .lexicon import GENDERS


def contexts():
    return ()


def add_arguments(parser: argparse.ArgumentParser) -> tuple[argparse.Action, ...]:
    group = parser.add_argument_group("Spanish (-l es)")
    return (
        group.add_argument("--gender", choices=GENDERS),
        group.add_argument("--millardo", action="store_true", help="use millardo for 10⁹"),
    )


def configure(args: Arguments) -> tuple[Converter, Options]:
    return int, {"gender": args.gender, "millardo": args.millardo}
