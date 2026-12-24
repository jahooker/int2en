"""Display the analyses or distinct trees of complete numeral expressions."""

from ..expressions import evaluate, formula
from . import parse_all


def run(args, parser, options):
    for text in args.numbers:
        try:
            matches = parse_all(text, args.language, **options)
        except ValueError as error:
            parser.error(str(error))
        if not matches:
            parser.error(f"invalid {args.language} numeral: {text!r}")
        if args.explain:
            for result in matches:
                print(f"{args.language}  {result.explain()}\n")
        else:
            for tree in dict.fromkeys(a.tree for a in matches):
                print(f"{evaluate(tree)} = {formula(tree)}")
