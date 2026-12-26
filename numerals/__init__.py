"""Compose, parse, inspect and realise English, Spanish and Japanese numerals."""

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from . import english, japanese, spanish
    from .analysis import Analysis
    from .english import (
        EN,
        ReadingAnalysis,
        as_hundreds,
        prefer_dozens,
        prefer_gross,
        prefer_halves,
        prefer_hundreds,
        prefer_myriad,
        prefer_score,
        prefer_sequence,
        prefer_year,
    )
    from .expressions import (
        Add,
        Atom,
        Expr,
        Half,
        Mul,
        Neg,
        compose,
        evaluate,
        formula,
        regroup,
    )
    from .generation import (
        analyse,
        decompositions,
        lexeme_count,
        prefer_fewest_lexemes,
        prefer_fewest_syllables,
        readings,
        spell,
        syllable_count,
    )
    from .japanese import JA
    from .parsing import AmbiguousNumeralError, ParseError, parse, parse_all, recognise
    from .preferences import Preference, prefer_largest_unit, select
    from .reading import (
        CardinalReading,
        DigitReading,
        Reading,
        ReadingPreference,
        SequenceReading,
        digits,
    )
    from .spanish import ES, ES_MILLARDO

# Keep all three grammars usable without loading arithmetic.
_EXPORTS = {
    "analysis": ("Analysis",),
    "english": (
        "EN", "ReadingAnalysis", "as_hundreds", "prefer_dozens", "prefer_gross", "prefer_halves",
        "prefer_hundreds", "prefer_myriad", "prefer_score", "prefer_sequence", "prefer_year",
    ),
    "expressions": ("Add", "Atom", "Expr", "Half", "Mul", "Neg", "compose", "evaluate", "formula", "regroup",),
    "generation": (
        "analyse", "decompositions", "lexeme_count", "prefer_fewest_lexemes", "prefer_fewest_syllables",
        "readings", "spell", "syllable_count",
    ),
    "japanese": ("JA",),
    "parsing": ("AmbiguousNumeralError", "ParseError", "parse", "parse_all", "recognise",),
    "preferences": ("Preference", "prefer_largest_unit", "select",),
    "reading": (
        "CardinalReading", "DigitReading", "Reading", "ReadingPreference", "SequenceReading", "digits",
    ),
    "spanish": ("ES", "ES_MILLARDO",),
}
_MODULES = {name: module for module, names in _EXPORTS.items() for name in names}
_LANGUAGES = ("english", "japanese", "spanish")
__all__ = [*_LANGUAGES, *_MODULES]


def __getattr__(name: str):
    if name in _LANGUAGES:
        return import_module(f".{name}", __name__)
    if name not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(f".{_MODULES[name]}", __name__)
    value = globals()[name] = getattr(module, name)
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
