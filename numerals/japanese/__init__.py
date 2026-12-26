"""Japanese numeral structure, counters and pronunciation."""

from importlib import import_module
from typing import TYPE_CHECKING

from .realisation import (
    CONTEXTS,
    LIMIT,
    UNITS,
    Change,
    Context,
    CounterPhrase,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    Selection,
    Surface,
    generate,
    lexeme_count,
    linearise,
    orthography,
    realise,
    syllable_count,
)

if TYPE_CHECKING:
    from ..analysis import JapaneseAnalysis
    from ..interpretation.japanese import JA, denote, interpret
    from ..interpretation.japanese_composition import Composition, Place
    from ..writers.japanese import (
        Writer,
        analyse,
        decompositions,
        fewest_lexemes,
        fewest_syllables,
        lexicalise,
        spell,
    )

_EXPORTS = {
    "..analysis": ("JapaneseAnalysis",),
    "..interpretation.japanese_composition": ("Composition", "Place"),
    "..interpretation.japanese": ("JA", "denote", "interpret"),
    "..writers.japanese": (
        "decompositions", "fewest_lexemes", "fewest_syllables", "lexicalise", "Writer", "analyse", "spell",
    ),
}
_MODULES = {name: module for module, names in _EXPORTS.items() for name in names}
__all__ = [
    "CONTEXTS", "LIMIT", "UNITS", "Change", "Context",
    "CounterPhrase", "Lexeme", "LexicalTree", "NegativePhrase", "NumeralPhrase",
    "lexeme_count", "syllable_count", "Selection", "Surface", "generate", "linearise", "orthography", "realise", *_MODULES,
]


def __getattr__(name: str):
    if name not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(_MODULES[name], __name__)
    value = globals()[name] = getattr(module, name)
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
