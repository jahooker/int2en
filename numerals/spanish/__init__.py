"""Spanish numeral structure, interpretation and realisation."""

from importlib import import_module
from typing import TYPE_CHECKING

from .converter import cardinal
from .lexicon import (
    AND,
    GENDERS,
    MIL,
    MINUS,
    NEGATIVO,
    ONE,
    PL,
    SG,
    Lexeme,
    cientos_compounds,
    maybe_apocopate,
    tens,
)
from .scales import ES, ES_MILLARDO, PLURALS, SCALE, Scale
from .syntax import (
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    TensCompound,
    UnsignedNumeral,
)

if TYPE_CHECKING:
    from ..analysis import SpanishAnalysis
    from ..interpretation.spanish import LEXICON, denote, interpret
    from ..writers.spanish import (
        Writer,
        analyse,
        decompositions,
        fewest_lexemes,
        fewest_syllables,
        lexicalise,
        spell,
    )
    from .generation import generate
    from .realisation import (
        Occurrence,
        WordForm,
        inflect,
        inflect_one,
        lexeme_count,
        linearise,
        orthography,
        realise,
        syllable_count,
    )

_EXPORTS = {
    "..analysis": ("SpanishAnalysis",),
    ".generation": ("generate",),
    ".realisation": ("Occurrence", "WordForm", "inflect", "inflect_one", "lexeme_count", "linearise",
                    "orthography", "realise", "syllable_count"),
    "..interpretation.spanish": ("LEXICON", "denote", "interpret"),
    "..writers.spanish": (
        "decompositions", "fewest_lexemes", "fewest_syllables", "lexicalise", "Writer", "analyse", "spell",
    ),
}
_MODULES = {name: module for module, names in _EXPORTS.items() for name in names}
__all__ = [
    "AND", "ES", "ES_MILLARDO", "GENDERS", "MIL", "MINUS", "NEGATIVO", "ONE", "PL", "PLURALS",
    "SCALE", "SG", "Lexeme", "LexicalTree", "NegativePhrase", "NumeralPhrase", "Scale", "TensCompound",
    "UnsignedNumeral", "cardinal", "cientos_compounds", "maybe_apocopate", "tens", *_MODULES,
]


def __getattr__(name: str):
    if name not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(_MODULES[name], __name__)
    value = globals()[name] = getattr(module, name)
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
