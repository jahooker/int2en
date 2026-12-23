"""Compose, parse, inspect and realise English, Spanish and Japanese numerals."""

from . import english, japanese, spanish
from .analysis import Analysis
from .english import EN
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
from .parsing import AmbiguousNumeralError, ParseError, parse, parse_all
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
    "Expr",
    "Mul",
    "Neg",
    "ParseError",
    "analyse",
    "as_hundreds",
    "compose",
    "evaluate",
    "formula",
    "parse",
    "parse_all",
    "regroup",
    "spell",
]

_LANGUAGES = {"en": english, "es": spanish, "ja": japanese}


def analyse(source: int | Expr, language: str, **options) -> Analysis:
    """Compose an integer or realise an explicit, compatible syntax tree."""
    if language not in _LANGUAGES:
        raise ValueError("language must be en, es or ja")
    return _LANGUAGES[language].analyse(source, **options)


def spell(source: int | Expr, language: str, **options) -> str:
    return analyse(source, language, **options).text
