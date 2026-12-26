"""Spanish numeral grammar and configurable cardinal converter."""

from .converter import cardinal
from .grammar import (
    AND,
    ES,
    ES_MILLARDO,
    GENDERS,
    LEXICON,
    MIL,
    MINUS,
    NEGATIVO,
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
    decompositions,
    fewest_lexemes,
    fewest_syllables,
    inflect,
    inflect_one,
    lexeme_count,
    lexicalise,
    linearise,
    orthography,
    syllable_count,
)
from .lexicon import PL, SG, cientos_compounds, maybe_apocopate, tens
from .scales import Scale
from .writer import Writer, analyse, spell

__all__ = [
    "AND", "ES", "ES_MILLARDO", "GENDERS", "LEXICON", "MIL", "MINUS", "NEGATIVO", "ONE",
    "PL", "PLURALS", "SCALE", "SG", "Lexeme", "LexicalTree", "NegativePhrase",
    "NumeralPhrase", "Occurrence", "Scale", "SpanishAnalysis", "TensCompound",
    "UnsignedNumeral", "WordForm", "Writer", "analyse", "cardinal", "cientos_compounds", "decompositions",
    "inflect", "inflect_one", "lexeme_count", "lexicalise", "linearise", "maybe_apocopate",
    "orthography", "spell", "syllable_count", "tens",
]
