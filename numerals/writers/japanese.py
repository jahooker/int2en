"""Japanese script preferences and per-utterance counter contexts."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Optional

from ..analysis import JapaneseAnalysis, analyse_japanese
from ..expressions import Expr, evaluate
from ..interpretation.japanese import interpret
from ..japanese.realisation import (
    LexicalTree,
    generate,
    lexeme_count,
    realise,
    syllable_count,
)
from ..preferences import Preference


def decompositions(n: int) -> Iterator[Expr]:
    for phrase in generate(n):
        yield interpret(phrase)


def lexicalise(tree: Expr, *, context: str = "number") -> LexicalTree:
    """Keep an explicit grouping only if Japanese licenses it."""
    phrase = next(generate(evaluate(tree), context=context))
    if interpret(phrase) != tree:
        raise ValueError("incompatible tree for this grammar, use regroup(tree, units) first")
    return phrase


def fewest_lexemes(tree: Expr | LexicalTree) -> int:
    return -lexeme_count(lexicalise(tree) if isinstance(tree, Expr) else tree)


def fewest_syllables(tree: Expr | LexicalTree) -> int:
    return -syllable_count(lexicalise(tree) if isinstance(tree, Expr) else tree)


@dataclass(frozen=True, kw_only=True)
class Writer:
    """Choose a script once and supply the counter context for each numeral."""

    kanji: bool = False
    preference: Optional[Preference] = None

    def __post_init__(self):
        if not isinstance(self.kanji, bool):
            raise TypeError("kanji must be a boolean")
        if self.preference is not None and not callable(self.preference):
            raise TypeError("preference must be callable")

    def analyse(self, source: int | Expr, *, context: str = "number") -> JapaneseAnalysis:
        if isinstance(source, Expr):
            phrase = lexicalise(source, context=context)
            return analyse_japanese(phrase, source, kanji=self.kanji)
        phrase = next(generate(source, context=context))
        return analyse_japanese(phrase, interpret(phrase), kanji=self.kanji)

    def spell(self, source: int | Expr, *, context: str = "number") -> str:
        if isinstance(source, Expr):
            phrase = lexicalise(source, context=context)
        else:
            phrase = next(generate(source, context=context))
        return phrase.kanji if self.kanji else realise(phrase).hiragana


def analyse(source: int | Expr, *, context: str = "number", kanji: bool = False,
            preference: Optional[Preference] = None) -> JapaneseAnalysis:
    """Analyse one numeral with the requested script and counter context."""
    return Writer(kanji=kanji, preference=preference).analyse(source, context=context)


def spell(source: int | Expr, *, context: str = "number", kanji: bool = False,
          preference: Optional[Preference] = None) -> str:
    """Return the Japanese reading in hiragana, or its spelling with kanji=True."""
    return Writer(kanji=kanji, preference=preference).spell(source, context=context)
