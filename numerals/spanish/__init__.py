"""Spanish numeral grammar and configurable cardinal converter."""

from .converter import Scale, int2es
from .grammar import (
    AND,
    ES,
    ES_MILLARDO,
    GENDERS,
    LEXICON,
    MIL,
    MINUS,
    ONE,
    PLURALS,
    SCALE,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    Occurrence,
    SpanishAnalysis,
    TensCompound,
    UnsignedNumeral,
    WordForm,
    analyse,
    decompositions,
    inflect,
    inflect_one,
    lexicalise,
    linearise,
    orthography,
)
from .lexicon import PL, SG, cientos_compounds, maybe_apocopate, tens

__all__ = [
    "AND", "ES", "ES_MILLARDO", "GENDERS", "LEXICON", "MIL", "MINUS", "ONE",
    "PL", "PLURALS", "SCALE", "SG", "Lexeme", "LexicalTree", "NegativePhrase",
    "NumeralPhrase", "Occurrence", "Scale", "SpanishAnalysis", "TensCompound",
    "UnsignedNumeral", "WordForm", "analyse", "cientos_compounds", "decompositions",
    "inflect", "inflect_one", "int2es", "lexicalise", "linearise", "maybe_apocopate",
    "orthography", "tens",
]
