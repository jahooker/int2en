"""English options for the multilingual command line."""

import argparse

from .._cli import Arguments, Converter, Options
from ..expressions import compose
from ..preferences import Preference
from .grammar import (
    DIGIT_CONTEXTS,
    as_hundreds,
    prefer_dozens,
    prefer_gross,
    prefer_halves,
    prefer_myriad,
    prefer_score,
)
from .semantics import EN

_COUNTING_OPTIONS: dict[Preference, tuple[str, str]] = {
    prefer_dozens: ("--prefer-dozens", "readings in dozens"),
    prefer_score: ("--prefer-score", "groups of 20 with an optional remainder"),
    prefer_gross: ("--prefer-gross", "groups of 144"),
    prefer_myriad: ("--prefer-myriad", "groups of 10,000"),
}


def contexts():
    return ("number", "things", *DIGIT_CONTEXTS)


def add_arguments(parser: argparse.ArgumentParser) -> tuple[argparse.Action, ...]:
    group = parser.add_argument_group("English (-l en)")
    preferences = group.add_mutually_exclusive_group()
    return (
        group.add_argument("--ordinal", action="store_true"),
        group.add_argument("--inverted", action="store_true", help="one and twenty"),
        group.add_argument("--fuse-score", action="store_true", help="write fourscore for four score"),
        group.add_argument("--hundreds", action="store_true", help="fifteen hundred"),
        *(preferences.add_argument(flag, action="store_const", dest="preference", const=preference,
                                   help=f"prefer {description} with --context things")
          for preference, (flag, description) in _COUNTING_OPTIONS.items()),
        preferences.add_argument("--prefer-halves", action="store_const", dest="preference", const=prefer_halves,
                                 help="prefer readings such as two and a half thousand"),
    )


def _hundreds(raw: str):
    return as_hundreds(compose(int(raw), EN))


def configure(args: Arguments) -> tuple[Converter, Options]:
    options: Options = {"ordinal": args.ordinal, "inverted": args.inverted, "fuse_score": args.fuse_score}
    if args.preference:
        if args.parse or args.hundreds or args.context in DIGIT_CONTEXTS or args.ordinal:
            raise ValueError("these preferences require cardinal generation without --hundreds")
        if args.preference in _COUNTING_OPTIONS and args.context != "things":
            flag, _ = _COUNTING_OPTIONS[args.preference]
            raise ValueError(f"{flag} requires --context things")
    if args.context in DIGIT_CONTEXTS:
        if args.parse or args.hundreds:
            raise ValueError("digits, pairs and year require -l en without --parse or --hundreds")
        options["context"] = args.context
        return str, options
    if args.parse and args.hundreds:
        raise ValueError("--hundreds is for generation only")
    if args.context:
        options["context"] = args.context
    return _hundreds if args.hundreds else int, options
