"""Structured readings of decimal notation, independent of pronunciation."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TypeVar

from .expressions import Expr, evaluate, formula


@dataclass(frozen=True)
class CardinalReading:
    expression: Expr

    def __post_init__(self):
        if not isinstance(self.expression, Expr):
            raise TypeError("expected an arithmetic expression")


@dataclass(frozen=True)
class DigitReading:
    digit: str

    def __post_init__(self):
        if not isinstance(self.digit, str):
            raise TypeError("expected a digit string")
        if len(self.digit) != 1 or self.digit not in "0123456789":
            raise ValueError("expected a single decimal digit")


@dataclass(frozen=True)
class SequenceReading:
    parts: tuple[Reading, ...]

    def __post_init__(self):
        if not isinstance(self.parts, tuple) or not all(isinstance(p, Reading) for p in self.parts):
            raise TypeError("expected a tuple of readings")
        if not self.parts:
            raise ValueError("a sequence requires at least one reading")
        for part in self.parts:
            if isinstance(part, CardinalReading) and evaluate(part.expression) < 0:
                raise ValueError("a sign cannot occur inside a digit string")


Reading = CardinalReading | DigitReading | SequenceReading
ReadingPreference = Callable[[Reading], int]


def digits(reading: Reading) -> str:
    """Recover the original decimal notation, including every leading zero."""
    match reading:
        case CardinalReading(expression):
            return str(evaluate(expression))
        case DigitReading(digit):
            return digit
        case SequenceReading(parts):
            return "".join(map(digits, parts))
        case _:
            raise TypeError("expected a reading")


def describe(reading: Reading) -> str:
    """Display grouping, quoting individual digits to distinguish them from numbers."""
    match reading:
        case CardinalReading(expression):
            return formula(expression)
        case DigitReading(digit):
            return repr(digit)
        case SequenceReading(parts):
            return "(" + " ⧺ ".join(map(describe, parts)) + ")"
        case _:
            raise TypeError("expected a reading")


def decimal_string(text: str) -> None:
    if not isinstance(text, str):
        raise TypeError("expected a digit string")
    if not text.isascii() or not text.isdecimal():
        raise ValueError("expected a nonempty string of decimal digits")


S = TypeVar("S", str, list[str])


def bunches(xs: S, *, step: int, start: int = 0) -> Iterator[S]:
    """Take an optional first group, then successive groups from the left."""
    if step <= 0 or start < 0:
        raise ValueError("step must be positive and start must be nonnegative")
    if start:
        yield xs[:start]
    for i in range(start, len(xs), step):
        yield xs[i:i + step]


def digit_reading(text: str) -> SequenceReading:
    decimal_string(text)
    return SequenceReading(tuple(map(DigitReading, text)))


def grouped_reading(text: str, cardinal: Callable[[int], Expr], *,
                    step: int, start: int = 0) -> SequenceReading:
    """Read each group's leading zeros as digits and its remaining suffix as a cardinal."""
    decimal_string(text)

    def group(chunk: str) -> Reading:
        suffix = chunk.lstrip("0")
        if not suffix:
            return digit_reading(chunk) if len(chunk) > 1 else DigitReading("0")
        number = CardinalReading(cardinal(int(suffix)))
        zeros = len(chunk) - len(suffix)
        if not zeros:
            return number
        return SequenceReading((DigitReading("0"),) * zeros + (number,))

    return SequenceReading(tuple(group(chunk) for chunk in bunches(text, step=step, start=start)))
