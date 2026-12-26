"""Build English constituents for a requested magnitude, largest unit first."""

from collections.abc import Callable, Iterator
from typing import Optional

from .._validation import check_integer, check_magnitude
from ..expressions import Expr
from .lexicon import DOZEN, NEGATIVE, ONE, SCORE, Lexeme
from .scales import Scale, ShortScale
from .semantics import DIGITS, EN, GROUP_HEADS, TEENS, TENS, interpret, scale_heads
from .syntax import (
    Cardinal,
    HalfPhrase,
    NegativePhrase,
    NumeralPhrase,
    PostposedHalfPhrase,
    TensCompound,
    UnsignedNumeral,
)

Unit = tuple[int, str]
ChooseUnit = Callable[[type[Scale], int], Unit]


class MissingUnit(ValueError):
    """The selected scale cannot express this magnitude as a cardinal."""


def _choices(scale: type[Scale], heads: dict[int, Lexeme], value: int) -> set[int]:
    """A filter can narrow competing heads, without renaming or removing the last one."""
    eligible = {unit for unit in heads if unit <= value}
    if scale is ShortScale or len(eligible) < 2:
        return eligible
    return eligible.intersection(scale.relevant_vocabulary(value)) or eligible


def _largest(scale: type[Scale], heads: dict[int, Lexeme], value: int) -> int:
    choices = _choices(scale, heads, value)
    if not choices:
        raise MissingUnit(f"no scale unit available for {value}")
    return max(choices)


def largest_unit(scale: type[Scale], i: int) -> Unit:
    heads = scale_heads(scale)
    unit = _largest(scale, heads, i)
    return unit, heads[unit].lemma


def _small(n: int) -> UnsignedNumeral:
    tens, ones = divmod(n, 10)
    if not tens:
        return DIGITS[ones]
    if tens == 1:
        return TEENS[ones]
    return TensCompound(TENS[tens], DIGITS[ones]) if ones else TENS[tens]


def mixed_dozen_phrases(count: UnsignedNumeral) -> tuple[UnsignedNumeral, UnsignedNumeral]:
    """Prefer 'a dozen and a half' for one whole dozen and 'N and a half dozen' thereafter."""
    mixed = HalfPhrase(DOZEN, count)
    postposed = PostposedHalfPhrase(NumeralPhrase.dozens(count))
    return (postposed, mixed) if count == ONE else (mixed, postposed)


def _candidates(n: int, scale: type[Scale], marker: Lexeme, divide: Callable,
                choose: ChooseUnit, initial: Optional[Unit] = None, *,
                context: str = "number", variants: bool = False) -> Iterator[Cardinal]:
    """Build one phrase per arithmetic reading unless wording variants are requested."""
    heads = scale_heads(scale)
    if scale is ShortScale:
        check_magnitude(n, max(EN) * 1000)
    else:
        check_integer(n)
    if context == "things" and n < 0:
        raise ValueError("expected a nonnegative count")
    if context not in ("number", "things"):
        raise ValueError(f"unknown English cardinal context {context!r}")

    def build(value: int, first: Optional[Unit] = None) -> UnsignedNumeral:
        if value < 100:
            return _small(value)
        if first is not None:
            # An explicit, one-off choice on Writer.parts or Writer.lexicalise.
            unit, name = first
            head = Lexeme(name)
        else:
            if choose is largest_unit:
                unit = _largest(scale, heads, value)
            else:
                unit, _ = choose(scale, value)
                if unit not in heads:
                    raise ValueError(f"unknown scale unit {unit}")
            head = heads[unit]
        if not 1 < unit <= value:
            raise ValueError(f"invalid scale unit {unit} for {value}")
        q, r = divide(value, unit)
        return NumeralPhrase(build(q), head, build(r) if r else None)

    def unsigned(value: int) -> Iterator[UnsignedNumeral]:
        try:
            ordinary = build(value, initial)
        except MissingUnit:
            # Another construction may still be available, including a year in pairs.
            ordinary = None
        if ordinary is not None:
            yield ordinary
        if (initial is None and 1000 <= value < 10_000
                and 100 in _choices(scale, heads, value)):
            hundreds = build(value, (100, heads[100].lemma))
            if hundreds != ordinary:
                yield hundreds

    def groups(value: int, size: int, head: Lexeme) -> Iterator[UnsignedNumeral]:
        whole, remainder = divmod(value, size)
        if whole and (not remainder or head == SCORE):
            tail = _small(remainder) if remainder else None
            for count in unsigned(whole):
                yield NumeralPhrase.grouped(count, head, tail)
                if variants and count == ONE:
                    yield NumeralPhrase(ONE, head, tail)
        elif head == DOZEN and 2 * remainder == size:
            if not whole:
                yield HalfPhrase(DOZEN)
                return
            for count in unsigned(whole):
                preferred, alternative = mixed_dozen_phrases(count)
                yield preferred
                if variants:
                    yield alternative

    def magnitudes(value: int) -> Iterator[UnsignedNumeral]:
        yield from unsigned(value)
        if not value or initial is not None:
            return

        # Group only the whole count, never a coefficient or tail.
        if context == "things":
            for size, head in GROUP_HEADS.items():
                yield from groups(value, size, head)

        # Halves of thousands and larger units are ordinary cardinal alternatives.
        if 2 * value < 1000:
            return
        if 2 * value in heads:
            yield HalfPhrase(heads[2 * value])
        unit = max(_choices(scale, heads, value), default=0)
        if unit >= 1000 and 2 * (value % unit) == unit:
            for whole in unsigned(value // unit):
                yield HalfPhrase(heads[unit], whole)

    for phrase in magnitudes(abs(n)):
        yield NegativePhrase(marker, phrase) if n < 0 else phrase


def generate(n: int, *, scale: type[Scale] = ShortScale, context: str = "number") -> Iterator[Cardinal]:
    """Yield the licensed English phrases for n in default-first order."""
    yield from _candidates(n, scale, NEGATIVE, divmod, largest_unit, context=context, variants=True)


def analyses(n: int, *, scale: type[Scale] = ShortScale, marker: Lexeme = NEGATIVE,
             divide: Callable = divmod, choose: ChooseUnit = largest_unit,
             context: str = "number") -> Iterator[tuple[Cardinal, Expr]]:
    """Project each generated phrase for callers that inspect or rank arithmetic."""
    for phrase in _candidates(n, scale, marker, divide, choose, context=context):
        yield phrase, interpret(phrase, scale=scale)


def first_phrase(n: int, *, scale: type[Scale], marker: Lexeme, divide: Callable,
                 choose: ChooseUnit, initial: Optional[Unit] = None) -> Cardinal:
    """Use the default or a caller-supplied head without projecting arithmetic."""
    result = next(_candidates(n, scale, marker, divide, choose, initial), None)
    if result is None:
        raise MissingUnit(f"no scale unit available for {n}")
    return result
