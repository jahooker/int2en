"""English readings and the interface with shared arithmetic expressions."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Optional

from ..english.generation import (
    ChooseUnit,
    Divide,
    _candidates,
    largest_unit,
)
from ..english.lexicon import (
    DIGIT_NAMES,
    NEGATIVE,
    Lexeme,
)
from ..english.realisation import lexeme_count, syllable_count
from ..english.scales import SCALE, Scale, ShortScale
from ..english.syntax import (
    Cardinal,
    LexicalTree,
    SequencePhrase,
)
from ..expressions import (
    Expr,
    check_integer,
    evaluate,
)
from ..interpretation.english import (
    DOZEN_SIZE,
    GROSS_SIZE,
    MYRIAD_SIZE,
    SCORE_SIZE,
    counting_unit,
    has_half,
    interpret,
    phrase_for_expression,
)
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


def as_hundreds(expr: Expr) -> Expr:
    """Rephrase a four-digit magnitude in hundreds, e.g. 1500 as 15 × 100."""
    return hundreds(evaluate(expr))


def hundreds(n: int) -> Expr:
    if not 1000 <= abs(n) < 10_000:
        raise ValueError("the hundreds alternative requires a four-digit magnitude")
    return next(tree for _, tree in analyses(n) if prefer_hundreds(tree))


def prefer_hundreds(tree: Expr) -> int:
    """Favour a leading unit of one hundred whenever the grammar offers it."""
    return int(prefer_largest_unit(tree) == 100)


def in_dozens(tree: int | Expr) -> bool:
    return counting_unit(tree) == DOZEN_SIZE


def prefer_dozens(tree: Expr) -> int:
    """Favour counting in whole and half dozens."""
    return int(in_dozens(tree))


def prefer_gross(tree: Expr) -> int:
    """Favour counting in whole groups of 144."""
    return int(counting_unit(tree) == GROSS_SIZE)


def prefer_score(tree: Expr) -> int:
    """Favour groups of twenty with an optional remainder, as in 'four score and seven'."""
    return int(counting_unit(tree) == SCORE_SIZE)


def prefer_myriad(tree: Expr) -> int:
    """Favour counting in whole groups of ten thousand."""
    return int(counting_unit(tree) == MYRIAD_SIZE)


def prefer_halves(tree: Expr) -> int:
    """Favour 'half a million' and 'two and a half thousand' over whole units."""
    return int(has_half(tree))


def alternatives(ordinary: Expr) -> Iterator[Expr]:
    """Keep the supplied tree first, then offer the other short-scale cardinals."""
    yield ordinary
    for tree in decompositions(evaluate(ordinary)):
        if tree != ordinary:
            yield tree


def analyses(n: int, *, scale: type[Scale] = ShortScale, marker: Lexeme = NEGATIVE,
             divide: Divide = divmod, choose: ChooseUnit = largest_unit,
             context: str = "number") -> Iterator[tuple[Cardinal, Expr]]:
    """Project each generated phrase for callers that inspect or rank arithmetic."""
    for phrase in _candidates(n, scale, marker, divide, choose, context=context):
        yield phrase, interpret(phrase, scale=scale)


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
        n = check_integer(source)
        trees = decompositions(n, context=context) if decompose is None else decompose(n)
        yield from map(CardinalReading, trees)
        return
    if context not in DIGIT_CONTEXTS:
        raise ValueError(f"unknown English context {context!r}")
    if not isinstance(source, str):
        check_integer(source)
        if source < 0:
            raise ValueError("expected unsigned decimal notation")
    text = str(source)
    if context == "digits":
        yield digit_reading(text)
        return
    if context == "pairs":
        yield grouped_reading(text, lambda n: next(decompositions(n)), step=2)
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
        yield from (CardinalReading(tree) for tree in decompose(int(text)) if not has_half(tree))
    if padded or len(text) > 2:
        yield grouped_reading(text, lambda n: next(decompositions(n)), step=2, start=len(text) % 2)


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
    return phrase_for_expression(tree, scale)


@dataclass(frozen=True)
class LengthPreference(ABC):
    """Rank expressions by the length of their English realisation."""

    read: Callable[[Expr], LexicalTree] = lexicalise
    inverted: bool = False

    @abstractmethod
    def __call__(self, tree: Expr | Reading | LexicalTree) -> int:
        ...

    def _phrase(self, source: Expr | Reading | LexicalTree) -> LexicalTree:
        if isinstance(source, Expr):
            return self.read(source)
        if isinstance(source, Reading):
            return lexicalise(source)
        return source


@dataclass(frozen=True)
class FewestLexemes(LengthPreference):
    """Count ordinary English lexemes using the vocabulary of the caller."""

    def __call__(self, tree: Expr | Reading | LexicalTree) -> int:
        return -lexeme_count(self._phrase(tree), inverted=self.inverted)


@dataclass(frozen=True)
class FewestSyllables(LengthPreference):
    """Rank pronunciations using the speaker's vocabulary and syllable counts."""

    overrides: Optional[Mapping[str, int]] = None

    def __call__(self, tree: Expr | Reading | LexicalTree) -> int:
        return -syllable_count(self._phrase(tree), inverted=self.inverted, overrides=self.overrides)


fewest_lexemes = FewestLexemes()
fewest_syllables = FewestSyllables()
