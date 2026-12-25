"""English numeral structure, interpretation and realisation."""

from importlib import import_module
from typing import TYPE_CHECKING

from .lexicon import AND, DOZEN, GROSS, HALF, MINUS, MYRIAD, NEGATIVE, SCORE, A, Lexeme

if TYPE_CHECKING:
    from .generation import generate
    from .grammar import (
        DIGIT_NAMES,
        EnglishAnalysis,
        FewestLexemes,
        FewestSyllables,
        ReadingAnalysis,
        alternatives,
        as_hundreds,
        decompositions,
        lexicalise,
        prefer_dozens,
        prefer_gross,
        prefer_halves,
        prefer_hundreds,
        prefer_myriad,
        prefer_score,
        prefer_sequence,
        prefer_year,
        readings,
        year_readings,
    )
    from .realisation import (
        Lineariser,
        WordForm,
        inflect,
        lexeme_count,
        linearise,
        ordinal_form,
        orthography,
        realise,
        segments,
        syllable_count,
    )
    from .scales import LongScale, Scale, ShortScale
    from .semantics import DIGITS, EN, LEXICON, SCALE, TEENS, TENS, denote, interpret
    from .syntax import (
        Cardinal,
        HalfPhrase,
        LexicalTree,
        NegativePhrase,
        NumeralPhrase,
        PostposedHalfPhrase,
        SequencePhrase,
        TensCompound,
        UnsignedNumeral,
    )
    from .writer import (
        Writer,
        analyse,
        asyndeton,
        minus,
        negative,
        nwise_from_back,
        polysyndeton,
        spell,
        syndeton,
    )

# Keep a direct import of English syntax independent of arithmetic and parsing.
_EXPORTS = {
    "generation": ("generate",),
    "grammar": (
        "DIGIT_NAMES", "EnglishAnalysis", "FewestLexemes", "FewestSyllables", "ReadingAnalysis", "alternatives",
        "as_hundreds", "decompositions", "lexicalise", "prefer_dozens", "prefer_gross", "prefer_halves",
        "prefer_hundreds", "prefer_myriad", "prefer_score", "prefer_sequence", "prefer_year",
        "readings", "year_readings",
    ),
    "realisation": (
        "Lineariser", "WordForm", "inflect", "lexeme_count", "linearise", "ordinal_form", "orthography", "realise",
        "segments", "syllable_count",
    ),
    "scales": ("LongScale", "Scale", "ShortScale",),
    "semantics": ("DIGITS", "EN", "LEXICON", "SCALE", "TEENS", "TENS", "denote", "interpret",),
    "syntax": (
        "Cardinal", "HalfPhrase", "LexicalTree", "NegativePhrase", "NumeralPhrase", "PostposedHalfPhrase",
        "SequencePhrase", "TensCompound", "UnsignedNumeral",
    ),
    "writer": (
        "Writer", "analyse", "asyndeton", "minus", "negative", "nwise_from_back", "polysyndeton",
        "spell", "syndeton",
    ),
}
_MODULES = {name: module for module, names in _EXPORTS.items() for name in names}
__all__ = ["A", "AND", "DOZEN", "GROSS", "HALF", "Lexeme", "MINUS", "MYRIAD", "NEGATIVE", "SCORE", *_MODULES]


def __getattr__(name: str):
    if name not in _MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(f".{_MODULES[name]}", __name__)
    value = globals()[name] = getattr(module, name)
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
