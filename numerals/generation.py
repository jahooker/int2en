"""Generate written numerals from values, arithmetic trees and decimal readings."""

from collections.abc import Iterator
from typing import Optional

from ._languages import get_language
from .analysis import Analysis
from .english import ReadingAnalysis
from .expressions import Expr
from .preferences import Preference
from .reading import Reading

__all__ = ["analyse", "decompositions", "prefer_fewest_lexemes", "readings", "spell"]


def decompositions(n: int, language: str, **options) -> Iterator[Expr]:
    """Yield the grammar's distinct arithmetic trees in default-first order."""
    return get_language(language).decompositions(n, **options)


def readings(source: int | str, language: str, *, context: Optional[str] = None) -> Iterator[Reading]:
    """Yield the readings licensed for a given representation and context."""
    generate = getattr(get_language(language), "readings", None)
    if generate is None:
        raise ValueError(f"structured readings are unavailable for {language}")
    return generate(source, context=context)


def prefer_fewest_lexemes(language: str) -> Preference:
    """Count the ordered lexemes in the language's ordinary cardinal reading."""
    return get_language(language).grammar.fewest_lexemes


def analyse(source: int | Expr | str | Reading, language: str, *,
            preference: Optional[Preference] = None, **options) -> Analysis | ReadingAnalysis:
    """Choose a decomposition for an integer or realise an explicit tree."""
    return get_language(language).analyse(source, preference=preference, **options)


def spell(source: int | Expr | str | Reading, language: str, *,
          preference: Optional[Preference] = None, **options) -> str:
    """Return the reading selected by the grammar and optional speaker preference."""
    return get_language(language).spell(source, preference=preference, **options)
