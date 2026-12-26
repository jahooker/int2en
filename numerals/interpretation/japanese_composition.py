"""The standalone Japanese CLI's place notation, derived from a phrase."""

from __future__ import annotations

from dataclasses import dataclass

from ..expressions import Add, Atom, Expr, Mul, Neg
from ..japanese.realisation import (
    LexicalTree,
    Selection,
    Surface,
    generate,
    linearise,
    realise,
)
from .japanese import interpret


@dataclass(frozen=True)
class Place:
    """A product plus an optional lower-order part. Leaves are single digits."""

    coefficient: int | Place
    unit: int
    remainder: int | Place

    def __str__(self) -> str:
        left = self.coefficient
        factor = f"({left})" if isinstance(left, Place) else str(left)
        product = f"{factor} × {self.unit:,}"
        return f"{product} + {self.remainder}" if self.remainder else product


@dataclass(frozen=True)
class Composition:
    value: int
    magnitude: int | Place

    def __str__(self) -> str:
        return f"−({self.magnitude})" if self.value < 0 else str(self.magnitude)


def _place(tree: Expr) -> int | Place:
    match tree:
        case Atom(n):
            return n
        case Mul(count, Atom(unit)):
            return Place(_place(count), unit, 0)
        case Add(Mul(count, Atom(unit)), tail):
            return Place(_place(count), unit, _place(tail))
        case _:
            raise ValueError("expected a Japanese numeral interpretation")


def _composition(n: int, phrase: LexicalTree) -> Composition:
    tree = interpret(phrase)
    return Composition(n, _place(tree.operand if isinstance(tree, Neg) else tree))


def compose(n: int) -> Composition:
    return _composition(n, next(generate(n)))


def lexicalise(tree: Composition, *, context: str = "number") -> LexicalTree:
    phrase = next(generate(tree.value, context=context))
    if _composition(tree.value, phrase) != tree:
        raise ValueError("incompatible Japanese composition")
    return phrase


@dataclass(frozen=True)
class Analysis:
    tree: Composition
    lexical_tree: LexicalTree
    selection: Selection
    surface: Surface

    @property
    def hiragana(self) -> str:
        return self.surface.hiragana

    @property
    def kanji(self) -> str:
        return self.selection.kanji

    def explain(self) -> str:
        words = " + ".join(w.kana for w in self.selection.words)
        lines = [f"Composition  {self.tree}", f"Spelling     {self.kanji}"]
        if self.selection.note:
            lines.append(f"Selection    {self.selection.note}")
        lines.append(f"Lexemes      {words}")
        lines.extend(f"Sound rule   {c}" for c in self.surface.changes)
        lines.append(f"Reading      {self.hiragana}")
        return "\n".join(lines)


def analyse(n: int, *, context: str = "number") -> Analysis:
    """Explain the chosen Japanese phrase using the standalone place notation."""
    phrase = next(generate(n, context=context))
    words = linearise(phrase)
    return Analysis(_composition(n, phrase), phrase, Selection(words, phrase.note), realise(words))
