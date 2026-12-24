"""Generate written numerals from values, arithmetic trees and decimal readings."""

from collections.abc import Iterator
from typing import Optional

from . import english, japanese, spanish
from ._languages import get_language
from .analysis import Analysis
from .english import ReadingAnalysis
from .expressions import Expr
from .preferences import Preference
from .reading import Reading

__all__ = [
    "analyse", "decompositions", "lexeme_count", "prefer_fewest_lexemes", "prefer_fewest_syllables",
    "readings", "spell", "syllable_count",
]

Countable = int | Expr | Reading | english.LexicalTree | spanish.LexicalTree | japanese.LexicalTree


def decompositions(n: int, language: str, **options) -> Iterator[Expr]:
    """Yield the grammar's distinct arithmetic trees in default-first order."""
    return get_language(language).decompositions(n, **options)


def readings(source: int | str, language: str, *, context: Optional[str] = None) -> Iterator[Reading]:
    """Yield the readings licensed for a given representation and context."""
    generate = getattr(get_language(language), "readings", None)
    if generate is None:
        raise ValueError(f"structured readings are unavailable for {language}")
    return generate(source, context=context)


def _phrase(source: Countable, lang):
    if isinstance(source, int):
        source = next(lang.decompositions(source))
    if isinstance(source, Reading) and lang is not english:
        raise ValueError("structured readings require English")
    if isinstance(source, (Expr, Reading)):
        return lang.lexicalise(source)
    return source


def lexeme_count(source: Countable, language: str) -> int:
    """Count ordered lexemes in a phrase, expression or default cardinal."""
    lang = get_language(language)
    return lang.lexeme_count(_phrase(source, lang))


def syllable_count(source: Countable, language: str) -> int:
    """Count syllables in a phrase, expression or default cardinal."""
    lang = get_language(language)
    return lang.syllable_count(_phrase(source, lang))


def prefer_fewest_lexemes(language: str) -> Preference:
    """Rank shorter lexical sequences higher."""
    return get_language(language).grammar.fewest_lexemes


def prefer_fewest_syllables(language: str) -> Preference:
    """Rank readings with fewer syllables higher."""
    return get_language(language).grammar.fewest_syllables


def analyse(source: int | Expr | str | Reading, language: str, *,
            preference: Optional[Preference] = None, **options) -> Analysis | ReadingAnalysis:
    """Choose a decomposition for an integer or realise an explicit tree."""
    return get_language(language).analyse(source, preference=preference, **options)


def spell(source: int | Expr | str | Reading, language: str, *,
          preference: Optional[Preference] = None, **options) -> str:
    """Return the reading selected by the grammar and optional speaker preference."""
    return get_language(language).spell(source, preference=preference, **options)
