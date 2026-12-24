"""Spanish numeral grammar and configurable cardinal converter."""

from .converter import Scale, cardinal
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
    Tree,
    Unsigned,
    UnsignedNumeral,
    WordForm,
    agree,
    decompositions,
    inflect,
    inflect_one,
    inflect_tree,
    lexicalise,
    linearise,
    linearise_forms,
    map_tree,
    orthography,
)
from .lexicon import PL, SG, cientos_compounds, maybe_apocopate, tens
from .writer import Writer, analyse, spell

__all__ = [
    "Tree", "Unsigned", "agree", "inflect_tree", "linearise_forms", "map_tree",
    "AND", "ES", "ES_MILLARDO", "GENDERS", "LEXICON", "MIL", "MINUS", "NEGATIVO", "ONE",
    "PL", "PLURALS", "SCALE", "SG", "Lexeme", "LexicalTree", "NegativePhrase",
    "NumeralPhrase", "Occurrence", "Scale", "SpanishAnalysis", "TensCompound",
    "UnsignedNumeral", "WordForm", "Writer", "analyse", "cardinal", "cientos_compounds", "decompositions",
    "inflect", "inflect_one", "lexicalise", "linearise", "maybe_apocopate",
    "orthography", "spell", "tens",
]
