"""Japanese options for the multilingual command line."""

from .realisation import CONTEXTS


def contexts():
    return ("number", *CONTEXTS)


def add_arguments(parser):
    group = parser.add_argument_group("Japanese (-l ja)")
    return (
        group.add_argument("--kanji", action="store_true"),
    )


def configure(args):
    return int, {"kanji": args.kanji, "context": args.context}
