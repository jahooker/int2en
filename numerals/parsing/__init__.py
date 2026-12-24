"""Normalise numeral strings and resolve readings from the selected grammar."""

from importlib import import_module
from unicodedata import normalize

from .._languages import get_language
from ..analysis import Analysis
from ..expressions import Expr


__all__ = ["AmbiguousNumeralError", "ParseError", "parse", "parse_all"]


class ParseError(ValueError):
    """The requested grammar did not yield a unique arithmetic tree."""


class AmbiguousNumeralError(ParseError):
    """The analyses disagree about the arithmetic structure."""

    def __init__(self, analyses: tuple[Analysis, ...]):
        self.analyses = analyses
        super().__init__("multiple numeral trees, use parse_all() or specify the context")


def parse_all(text: str, language: str, **options) -> tuple[Analysis, ...]:
    """Return all distinct complete analyses, or () for an invalid numeral.

    Omitted grammatical options are inferred. Explicit ones restrict the search.
    """
    if not isinstance(text, str):
        raise TypeError("expected a numeral string")
    # Resolve only a registered package and load only its inverse grammar.
    package = get_language(language)
    candidates = import_module(".parsing", package.__name__).candidates
    text = " ".join(normalize("NFC", text.lower()).split())
    return tuple(dict.fromkeys(candidates(text, **options)))


def parse(text: str, language: str, **options) -> Expr:
    """Require one distinct tree. Different readings can share a tree."""
    analyses = parse_all(text, language, **options)
    if not analyses:
        raise ParseError(f"invalid {language} numeral for the requested grammar: {text!r}")
    tree = analyses[0].tree
    if any(a.tree != tree for a in analyses):
        raise AmbiguousNumeralError(analyses)
    return tree
