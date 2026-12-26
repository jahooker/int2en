"""Normalise numeral strings and resolve readings from the selected grammar."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Optional
from unicodedata import normalize

from .._languages import get_language

if TYPE_CHECKING:
    from .. import english, japanese, spanish
    from ..analysis import Analysis
    from ..expressions import Expr

__all__ = ["AmbiguousNumeralError", "ParseError", "parse", "parse_all", "recognise"]


class ParseError(ValueError):
    """The requested grammar did not yield a unique arithmetic tree."""


class AmbiguousNumeralError(ParseError):
    """The analyses disagree about the arithmetic structure."""

    def __init__(self, analyses: tuple[Analysis, ...]):
        self.analyses = analyses
        super().__init__("multiple numeral trees, use parse_all() or specify the context")


def _matches(text: str, language: str, **options: Optional[str | bool]):
    if not isinstance(text, str):
        raise TypeError("expected a numeral string")
    package = get_language(language)
    candidates = import_module(".parsing", package.__name__).candidates
    text = " ".join(normalize("NFC", text.lower()).split())
    return candidates(text, **options)


def recognise(text: str, language: str, **options: Optional[str | bool]) -> tuple[
        english.Cardinal | spanish.LexicalTree | japanese.LexicalTree, ...]:
    """Recover distinct phrases before applying any constraints on their values."""
    return tuple(dict.fromkeys(match.phrase for match in _matches(text, language, **options)))


def parse_all(text: str, language: str, **options: Optional[str | bool]) -> tuple[Analysis, ...]:
    """Interpret complete matches, keeping only readings within the supported range."""
    matches = _matches(text, language, **options)
    name = get_language(language).__name__.split(".")[-1]
    interpreter = import_module(f"..interpretation.{name}", __name__)
    results = (interpreter.analyse_match(match) for match in matches)
    return tuple(dict.fromkeys(result for result in results if result is not None))


def parse(text: str, language: str, **options: Optional[str | bool]) -> Expr:
    """Require one distinct tree. Different readings can share a tree."""
    analyses = parse_all(text, language, **options)
    if not analyses:
        raise ParseError(f"invalid {language} numeral for the requested grammar: {text!r}")
    tree = analyses[0].tree
    if any(a.tree != tree for a in analyses):
        raise AmbiguousNumeralError(analyses)
    return tree
