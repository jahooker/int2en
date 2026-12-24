"""Structured readings of decimal notation, independent of pronunciation."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TypeVar

from .expressions import Add, Atom, Expr, Mul, Neg, evaluate, formula


def _check_unsigned(tree: Expr) -> None:
    """Even a sign hidden inside a positive-valued expression is invalid here."""
    if isinstance(tree, Neg):
        raise ValueError("a sign cannot occur inside a digit string")
    if isinstance(tree, (Add, Mul)):
        _check_unsigned(tree.left)
        _check_unsigned(tree.right)
    elif not isinstance(tree, Atom):
        raise TypeError("expected an arithmetic expression")


@dataclass(frozen=True)
class Concat:
    """Join two or more unsigned readings, preserving nested group boundaries."""

    parts: tuple[Reading, ...]

    def __post_init__(self):
        if not isinstance(self.parts, tuple) or not all(isinstance(p, Reading) for p in self.parts):
            raise TypeError("expected a tuple of readings")
        if len(self.parts) < 2:
            raise ValueError("concatenation requires at least two operands")
        for part in self.parts:
            if isinstance(part, Expr):
                _check_unsigned(part)


Reading = Expr | Concat
ReadingPreference = Callable[[Reading], int]


def concat(*parts: Reading) -> Reading:
    """A single group is already a reading. Never flatten a nested group."""
    if len(parts) == 1:
        if not isinstance(parts[0], Reading):
            raise TypeError("expected a reading")
        return parts[0]
    return Concat(parts)


def digits(reading: Reading) -> str:
    """Recover the original decimal notation, including every leading zero."""
    if isinstance(reading, Concat):
        return "".join(map(digits, reading.parts))
    return str(evaluate(reading))


def describe(reading: Reading) -> str:
    """Display arithmetic structure and decimal grouping."""
    if isinstance(reading, Concat):
        return "(" + " ⧺ ".join(map(describe, reading.parts)) + ")"
    return formula(reading)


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


def digit_reading(text: str) -> Reading:
    decimal_string(text)
    return concat(*(Atom(int(d)) for d in text))


def grouped_reading(text: str, cardinal: Callable[[int], Expr], *,
                    step: int, start: int = 0) -> Reading:
    """Keep each group's leading zeros and read any remaining suffix as a cardinal."""
    decimal_string(text)

    def group(chunk: str) -> Reading:
        suffix = chunk.lstrip("0")
        if not suffix:
            return digit_reading(chunk)
        zeros = (Atom(0),) * (len(chunk) - len(suffix))
        return concat(*zeros, cardinal(int(suffix)))

    return concat(*(group(chunk) for chunk in bunches(text, step=step, start=start)))
