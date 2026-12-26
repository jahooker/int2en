"""Generate written numerals from values, arithmetic trees and decimal readings."""

from collections.abc import Iterator, Mapping
from types import ModuleType
from typing import Optional

import numerals.english as english
import numerals.japanese as japanese
import numerals.spanish as spanish

from ._languages import get_language
from .analysis import Analysis
from .english import ReadingAnalysis
from .expressions import Expr
from .preferences import Preference
from .reading import Reading, ReadingPreference

__all__ = [
    "analyse", "decompositions", "lexeme_count", "prefer_fewest_lexemes", "prefer_fewest_syllables",
    "readings", "spell", "syllable_count",
]

LexicalTree = english.LexicalTree | spanish.LexicalTree | japanese.LexicalTree
Countable = int | Expr | Reading | LexicalTree
GenerationOption = Optional[str | bool | Preference | ReadingPreference]
DecompositionOption = Optional[str | bool | Mapping[int, spanish.Lexeme]]


def decompositions(n: int, language: str, **options: DecompositionOption) -> Iterator[Expr]:
    """Yield the grammar's distinct arithmetic trees in default-first order."""
    return get_language(language).decompositions(n, **options)


def readings(source: int | str, language: str, *, context: Optional[str] = None) -> Iterator[Reading]:
    """Yield the readings licensed for a given representation and context."""
    generate = getattr(get_language(language), "readings", None)
    if generate is None:
        raise ValueError(f"structured readings are unavailable for {language}")
    return generate(source, context=context)


def _phrase(source: Countable, lang: ModuleType) -> LexicalTree:
    if isinstance(source, Reading):
        if lang is not english:
            raise ValueError("structured readings require English")
        return english.lexicalise(source)
    if not isinstance(source, int | Expr):
        return source

    if isinstance(source, int):
        source = next(lang.decompositions(source))
    return lang.lexicalise(source)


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
    return get_language(language).fewest_lexemes


def prefer_fewest_syllables(language: str) -> Preference:
    """Rank readings with fewer syllables higher."""
    return get_language(language).fewest_syllables


def analyse(source: int | Expr | str | Reading, language: str, *,
            preference: Optional[Preference] = None, **options: GenerationOption) -> Analysis | ReadingAnalysis:
    """Choose a decomposition for an integer or realise an explicit tree."""
    return get_language(language).analyse(source, preference=preference, **options)


def spell(source: int | Expr | str | Reading, language: str, *,
          preference: Optional[Preference] = None, **options: GenerationOption) -> str:
    """Return the reading selected by the grammar and optional speaker preference."""
    return get_language(language).spell(source, preference=preference, **options)
