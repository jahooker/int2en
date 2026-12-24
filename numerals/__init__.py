"""Compose, parse, inspect and realise English, Spanish and Japanese numerals."""

from collections.abc import Iterator
from typing import Optional

from . import english, japanese, spanish
from .analysis import Analysis
from .english import EN, ReadingAnalysis, prefer_sequence, prefer_year
from .expressions import (
    Add,
    Atom,
    Expr,
    Mul,
    Neg,
    as_hundreds,
    compose,
    evaluate,
    formula,
    regroup,
)
from .japanese import JA
from .parsing import (
    AmbiguousNumeralError,
    ParseError,
    parse,
    parse_all,
    parse_all_readings,
    parse_reading,
)
from .preferences import Preference, prefer_hundreds, prefer_largest_unit, select
from .reading import CardinalReading, DigitReading, Reading, ReadingPreference, SequenceReading, digits
from .spanish import ES, ES_MILLARDO

__all__ = [
    "EN",
    "ES",
    "ES_MILLARDO",
    "JA",
    "Add",
    "AmbiguousNumeralError",
    "Analysis",
    "Atom",
    "CardinalReading",
    "DigitReading",
    "Expr",
    "Mul",
    "Neg",
    "ParseError",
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
    "parse",
    "parse_all",
    "parse_all_readings",
    "parse_reading",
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
]

_LANGUAGES = {"en": english, "es": spanish, "ja": japanese}


def _grammar(language: str):
    if language not in _LANGUAGES:
        raise ValueError("language must be en, es or ja")
    return _LANGUAGES[language]


def decompositions(n: int, language: str) -> Iterator[Expr]:
    """Yield the grammar's distinct arithmetic trees in default-first order."""
    return _grammar(language).decompositions(n)


def readings(source: int | str, language: str, *, context: Optional[str] = None) -> Iterator[Reading]:
    """Yield the readings licensed for a given representation and context."""
    if _grammar(language) is not english:
        raise ValueError("structured readings are currently available only for English")
    return english.readings(source, context=context)


def prefer_fewest_lexemes(language: str) -> Preference:
    """Count the ordered lexemes in the language's ordinary cardinal reading."""
    grammar = _grammar(language)
    if grammar is english:
        return english.FewestLexemes()

    def score(tree: Expr) -> int:
        return -len(grammar.linearise(grammar.lexicalise(tree)))

    return score


def analyse(source: int | Expr | str | Reading, language: str, *,
            preference: Optional[Preference] = None, **options) -> Analysis | ReadingAnalysis:
    """Choose a decomposition for an integer or realise an explicit tree."""
    return _grammar(language).analyse(source, preference=preference, **options)


def spell(source: int | Expr | str | Reading, language: str, *,
          preference: Optional[Preference] = None, **options) -> str:
    """Return the reading selected by the grammar and optional speaker preference."""
    return _grammar(language).spell(source, preference=preference, **options)
