"""Spanish scale and sign preferences with per-utterance agreement."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Optional

from ..analysis import SpanishAnalysis
from ..expressions import Expr, evaluate
from ..interpretation.spanish import interpret
from ..preferences import Preference, select
from ..spanish.generation import generate
from ..spanish.lexicon import GENDERS, MINUS, NEGATIVO, Lexeme
from ..spanish.realisation import lexeme_count, realise, render, syllable_count
from ..spanish.scales import SCALE, Scale, inventory
from ..spanish.syntax import LexicalTree


def decompositions(n: int, *, millardo: Optional[bool] = None,
                   scale: Mapping[int, Lexeme] = SCALE) -> Iterator[Expr]:
    for phrase in generate(n, millardo=millardo, scale=scale):
        yield interpret(phrase, scale=scale)


def lexicalise(tree: Expr, *, negative: Lexeme = MINUS, millardo: Optional[bool] = None,
               scale: Mapping[int, Lexeme] = SCALE) -> LexicalTree:
    """An explicit expression selects a phrase only if its structure matches."""
    for phrase in generate(evaluate(tree), millardo=millardo, scale=scale, negative=negative):
        if interpret(phrase, scale=scale) == tree:
            return phrase
    raise ValueError("incompatible tree for this grammar, use regroup(tree, units) first")


def fewest_lexemes(tree: Expr | LexicalTree, *, scale: Mapping[int, Lexeme] = SCALE) -> int:
    phrase = lexicalise(tree, scale=scale) if isinstance(tree, Expr) else tree
    return -lexeme_count(phrase)


def fewest_syllables(tree: Expr | LexicalTree, *, gender: str = "standalone",
                     negative: Lexeme = MINUS, scale: Mapping[int, Lexeme] = SCALE) -> int:
    phrase = lexicalise(tree, negative=negative, scale=scale) if isinstance(tree, Expr) else tree
    return -syllable_count(phrase, gender=gender)


@dataclass(frozen=True, kw_only=True)
class Writer:
    """Keep scale and sign choices while the noun determines agreement."""

    scale: type[Scale] = Scale
    millardo: Optional[bool] = None
    preference: Optional[Preference] = None
    menos_or_negativo: str = "menos"

    def __post_init__(self):
        if not isinstance(self.scale, type) or not issubclass(self.scale, Scale):
            raise TypeError("scale must be a Spanish scale class")
        if self.millardo is not None and not isinstance(self.millardo, bool):
            raise TypeError("millardo must be a boolean")
        if self.preference is not None and not callable(self.preference):
            raise TypeError("preference must be callable")
        if self.menos_or_negativo not in ("menos", "negativo"):
            raise ValueError("menos_or_negativo must be menos or negativo")

    def _choose(self, source: int | Expr, gender: str, heads: Mapping[int, Lexeme]) -> LexicalTree:
        if gender not in GENDERS:
            raise ValueError("gender must be standalone, masculine or feminine")
        marker = MINUS if self.menos_or_negativo == "menos" else NEGATIVO
        if isinstance(source, Expr):
            return lexicalise(source, scale=heads, millardo=self.millardo, negative=marker)

        phrases = generate(source, scale=heads, millardo=self.millardo, negative=marker)
        preference = self.preference
        if preference is None:
            return next(phrases)
        if preference is fewest_lexemes:
            return select(phrases, fewest_lexemes)
        if preference is fewest_syllables:
            return select(phrases, lambda phrase: fewest_syllables(phrase, gender=gender))
        return select(phrases, lambda phrase: preference(interpret(phrase, scale=heads)))

    def analyse(self, source: int | Expr, *, gender: str = "standalone") -> SpanishAnalysis:
        heads = inventory(self.scale)
        phrase = self._choose(source, gender, heads)
        tree = source if isinstance(source, Expr) else interpret(phrase, scale=heads)
        return SpanishAnalysis(tree, *render(phrase, gender=gender), lexical_tree=phrase)

    def spell(self, source: int | Expr, *, gender: str = "standalone") -> str:
        return realise(self._choose(source, gender, inventory(self.scale)), gender=gender)


def analyse(source: int | Expr, *, gender: str = "standalone", millardo: Optional[bool] = None,
            preference: Optional[Preference] = None, menos_or_negativo: str = "menos") -> SpanishAnalysis:
    """Analyse one cardinal with the requested agreement, scale and sign."""
    writer = Writer(millardo=millardo, preference=preference, menos_or_negativo=menos_or_negativo)
    return writer.analyse(source, gender=gender)


def spell(source: int | Expr, *, gender: str = "standalone", millardo: Optional[bool] = None,
          preference: Optional[Preference] = None, menos_or_negativo: str = "menos") -> str:
    """Write a Spanish cardinal with the requested agreement, scale and sign."""
    writer = Writer(millardo=millardo, preference=preference, menos_or_negativo=menos_or_negativo)
    return writer.spell(source, gender=gender)
