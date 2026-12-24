"""Spanish options for the multilingual command line."""

from .grammar import GENDERS


def contexts():
    return ()


def add_arguments(parser):
    group = parser.add_argument_group("Spanish (-l es)")
    return (
        group.add_argument("--gender", choices=GENDERS),
        group.add_argument("--millardo", action="store_true", help="use millardo for 10⁹"),
    )


def configure(args):
    return int, {"gender": args.gender, "millardo": args.millardo}
