"""Compose, parse, inspect and realise English, Spanish and Japanese numerals."""

from typing import TYPE_CHECKING

from . import english, japanese, spanish
from .analysis import Analysis
from .english import EN, ReadingAnalysis, as_hundreds, prefer_hundreds, prefer_sequence, prefer_year
from .expressions import (
    Add,
    Atom,
    Expr,
    Mul,
    Neg,
    compose,
    evaluate,
    formula,
    regroup,
)
from .generation import analyse, decompositions, prefer_fewest_lexemes, readings, spell
from .japanese import JA
from .preferences import Preference, prefer_largest_unit, select
from .reading import CardinalReading, DigitReading, Reading, ReadingPreference, SequenceReading, digits
from .spanish import ES, ES_MILLARDO

if TYPE_CHECKING:
    from .parsing import AmbiguousNumeralError, ParseError, parse, parse_all

_PARSING_EXPORTS = ("AmbiguousNumeralError", "ParseError", "parse", "parse_all")

__all__ = [
    "EN",
    "ES",
    "ES_MILLARDO",
    "JA",
    "Add",
    "Analysis",
    "Atom",
    "CardinalReading",
    "DigitReading",
    "Expr",
    "Mul",
    "Neg",
    "Preference",
    "Reading",
    "ReadingAnalysis",
    "ReadingPreference",
    "SequenceReading",
    "analyse",
    "as_hundreds",
    "compose",
    "decompositions",
    "digits",
    "english",
    "evaluate",
    "formula",
    "japanese",
    "prefer_fewest_lexemes",
    "prefer_hundreds",
    "prefer_largest_unit",
    "prefer_sequence",
    "prefer_year",
    "readings",
    "regroup",
    "select",
    "spanish",
    "spell",
    *_PARSING_EXPORTS,
]


def __getattr__(name: str):
    """Load the inverse API only when one of its top-level names is requested."""
    if name in _PARSING_EXPORTS:
        from . import parsing
        return getattr(parsing, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
