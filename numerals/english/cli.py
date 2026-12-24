"""English options for the multilingual command line."""

from ..expressions import compose
from .grammar import DIGIT_CONTEXTS, as_hundreds, prefer_dozens, prefer_gross, prefer_halves
from .semantics import EN


def contexts():
    return ("number", "things", *DIGIT_CONTEXTS)


def add_arguments(parser):
    group = parser.add_argument_group("English (-l en)")
    preferences = group.add_mutually_exclusive_group()
    return (
        group.add_argument("--ordinal", action="store_true"),
        group.add_argument("--inverted", action="store_true", help="one and twenty"),
        group.add_argument("--hundreds", action="store_true", help="fifteen hundred"),
        preferences.add_argument("--prefer-dozens", action="store_const", dest="preference", const=prefer_dozens,
                                 help="prefer readings in dozens with --context things"),
        preferences.add_argument("--prefer-gross", action="store_const", dest="preference", const=prefer_gross,
                                 help="prefer groups of 144 with --context things"),
        preferences.add_argument("--prefer-halves", action="store_const", dest="preference", const=prefer_halves,
                                 help="prefer readings such as two and a half thousand"),
    )


def _hundreds(raw: str):
    return as_hundreds(compose(int(raw), EN))


def configure(args):
    options = {"ordinal": args.ordinal, "inverted": args.inverted}
    if args.preference:
        if args.parse or args.hundreds or args.context in DIGIT_CONTEXTS or args.ordinal:
            raise ValueError("these preferences require cardinal generation without --hundreds")
        if args.preference in (prefer_dozens, prefer_gross) and args.context != "things":
            flag = "--prefer-dozens" if args.preference is prefer_dozens else "--prefer-gross"
            raise ValueError(f"{flag} requires --context things")
        options["preference"] = args.preference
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
