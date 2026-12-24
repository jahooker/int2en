"""English options for the multilingual command line."""

from ..expressions import compose
from .grammar import DIGIT_CONTEXTS, as_hundreds
from .semantics import EN


def contexts():
    return ("number", *DIGIT_CONTEXTS)


def add_arguments(parser):
    group = parser.add_argument_group("English (-l en)")
    return (
        group.add_argument("--ordinal", action="store_true"),
        group.add_argument("--inverted", action="store_true", help="one and twenty"),
        group.add_argument("--hundreds", action="store_true", help="fifteen hundred"),
    )


def _hundreds(raw: str):
    return as_hundreds(compose(int(raw), EN))


def configure(args):
    options = {"ordinal": args.ordinal, "inverted": args.inverted}
    if args.context in DIGIT_CONTEXTS:
        if args.parse or args.hundreds:
            raise ValueError("digits, pairs and year require -l en without --parse or --hundreds")
        options["context"] = args.context
        return str, options
    if args.parse and args.hundreds:
        raise ValueError("--hundreds is for generation only")
    return _hundreds if args.hundreds else int, options
