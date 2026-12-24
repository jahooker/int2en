"""English readings and the interface with shared arithmetic expressions."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Optional, TypeGuard

from ..analysis import Analysis
from ..expressions import Add, Atom, Expr, Mul, Neg, _integer, compose, evaluate, regroup
from ..preferences import prefer_largest_unit
from ..reading import (
    CardinalReading,
    DigitReading,
    Reading,
    SequenceReading,
    decimal_string,
    describe,
    digit_reading,
    digits,
    grouped_reading,
)
from .generation import analyses
from .lexicon import NEGATIVE, OH, Lexeme
from .realisation import linearise
from .semantics import DIGITS, DOZEN_SIZE, EN, LEXICON, SCALE
from .syntax import (
    LexicalTree, NegativePhrase, NumeralPhrase, SequencePhrase, TensCompound, UnsignedNumeral,
)


@dataclass(frozen=True, kw_only=True)
class EnglishAnalysis(Analysis):
    lexical_tree: LexicalTree


@dataclass(frozen=True)
class ReadingAnalysis:
    """A sequence has decimal notation and grouping, without a single arithmetic tree."""

    reading: Reading
    lexical_tree: LexicalTree
    lexemes: tuple[str, ...]
    text: str

    @property
    def digits(self) -> str:
        return digits(self.reading)

    def explain(self) -> str:
        return (f"{self.digits} = {describe(self.reading)}\n"
                f"Lexemes  {' + '.join(self.lexemes)}\nResult   {self.text}")


DIGIT_CONTEXTS = ("digits", "pairs", "year")
DIGIT_NAMES = {str(n): word for n, word in DIGITS.items()} | {"0": OH}


def as_hundreds(expr: Expr) -> Expr:
    """Rephrase a four-digit magnitude in hundreds, e.g. 1500 as 15 × 100."""
    if not 1000 <= abs(evaluate(expr)) < 10_000:
        raise ValueError("the hundreds alternative requires a four-digit magnitude")
    return regroup(expr, (10, 100))


def prefer_hundreds(tree: Expr) -> int:
    """Favour a leading unit of one hundred whenever the grammar offers it."""
    return int(prefer_largest_unit(tree) == 100)


def prefer_dozens(tree: Expr) -> int:
    """Favour counting in whole dozens when the context allows it."""
    return int(in_dozens(tree))


def alternatives(ordinary: Expr) -> Iterator[Expr]:
    """Offer hundreds for a whole four-digit numeral, including a negative one."""
    yield ordinary
    if 1000 <= abs(evaluate(ordinary)) < 10_000:
        hundreds = as_hundreds(ordinary)
        if hundreds != ordinary:
            yield hundreds


def decompositions(n: int, *, context: str = "number") -> Iterator[Expr]:
    """Yield distinct short-scale trees for the requested cardinal context."""
    for _, expression in analyses(n, context=context):
        yield expression


def readings(source: int | str, *, context: Optional[str] = None,
             decompose: Optional[Callable[[int], Iterable[Expr]]] = None) -> Iterator[Reading]:
    """Enumerate interpretations of a number, digit string or year."""
    if context is None:
        context = "digits" if isinstance(source, str) else "number"
    if not isinstance(context, str):
        raise TypeError("context must be a string")
    if context in ("number", "things"):
        trees = decompositions(source, context=context) if decompose is None else decompose(source)
        yield from map(CardinalReading, trees)
        return
    if context not in DIGIT_CONTEXTS:
        raise ValueError(f"unknown English context {context!r}")
    if not isinstance(source, str):
        _integer(source)
        if source < 0:
            raise ValueError("expected unsigned decimal notation")
    text = str(source)
    if context == "digits":
        yield digit_reading(text)
        return
    if context == "pairs":
        yield grouped_reading(text, lambda n: compose(n, EN), step=2)
        return
    yield from year_readings(text, decompositions if decompose is None else decompose)


def year_readings(text: str, decompose: Callable[[int], Iterable[Expr]]) -> Iterator[Reading]:
    """Offer the speaker's scale choices and a final two-digit group."""
    decimal_string(text)
    if len(text) > 4:
        raise ValueError("year requires one to four digits")
    # An arithmetic reading would discard a year string's initial zeros.
    padded = len(text) > 1 and text.startswith("0")
    if not padded:
        yield from map(CardinalReading, decompose(int(text)))
    if padded or len(text) > 2:
        yield grouped_reading(text, lambda n: compose(n, EN), step=2, start=len(text) % 2)


def prefer_sequence(reading: Reading) -> int:
    """Favour a sequential reading over an arithmetic one."""
    return int(isinstance(reading, SequenceReading))


def prefer_year(reading: Reading) -> int:
    """Prefer pairs for 1901, hundreds for 1900 and thousands for 2000."""
    if isinstance(reading, SequenceReading):
        return 0 if digits(reading).endswith("00") else 2
    if isinstance(reading, CardinalReading):
        year = evaluate(reading.expression)
        if year % 1000 == 0:
            return 1 - prefer_hundreds(reading.expression)
        return prefer_hundreds(reading.expression)
    return 0


def in_dozens(tree: int | Expr) -> TypeGuard[Mul]:
    return isinstance(tree, Mul) and tree.right == Atom(DOZEN_SIZE)


def lexicalise(tree: Expr | Reading, *, scale: Mapping[int, Lexeme] = SCALE,
               digit_names: Mapping[str, Lexeme] = DIGIT_NAMES) -> LexicalTree:
    """Select a lexical tree before choosing word order or inflection."""
    if isinstance(tree, SequenceReading):
        return SequencePhrase(tuple(lexicalise(part, scale=scale, digit_names=digit_names)
                                    for part in tree.parts))
    if isinstance(tree, DigitReading):
        return digit_names[tree.digit]
    if isinstance(tree, CardinalReading):
        tree = tree.expression
    if in_dozens(tree) and DOZEN_SIZE not in scale:
        return NumeralPhrase.dozens(_magnitude(tree.left, scale))
    if isinstance(tree, Neg):
        return NegativePhrase(NEGATIVE, _magnitude(tree.operand, scale))
    return _magnitude(tree, scale)


def _magnitude(tree: Expr, scale: Mapping[int, Lexeme]) -> UnsignedNumeral:
    """Match a whole constituent before descending into its children."""
    if tree in LEXICON:
        return LEXICON[tree]
    match tree:
        case Add(Mul(_, Atom(10)) as tens, ones):
            return TensCompound(LEXICON[tens], LEXICON[ones])
        case Add(Mul(q, Atom(unit)), rest):
            return NumeralPhrase(_magnitude(q, scale), scale[unit], _magnitude(rest, scale))
        case Mul(q, Atom(unit)):
            return NumeralPhrase(_magnitude(q, scale), scale[unit])
        case _:
            raise ValueError("unrecognised English constituent")


@dataclass(frozen=True)
class FewestLexemes:
    """Count ordinary English lexemes using the vocabulary of the caller."""

    read: Callable[[Expr], LexicalTree] = lexicalise

    def __call__(self, tree: Expr) -> int:
        return -len(linearise(self.read(tree)))


fewest_lexemes = FewestLexemes()
