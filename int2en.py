#!python3
"""Configurable English number writing using the shared numeral grammar."""

import sys
from collections.abc import Generator, Iterable
from operator import index
from typing import ClassVar, Optional

from numerals import (
    CardinalReading, DigitReading, Expr, Preference, Reading, ReadingPreference,
    SequenceReading, english, select,
)
from numerals.expressions import compose_by
from numerals.reading import bunches as _bunches, digit_reading, grouped_reading
from numerals.scales import LongScale, Scale, ShortScale

NumType = int
Vocabularies = dict[Expr, dict[int, english.Lexeme]]

Cardinal, Ordinal = 0, 1


def test_scales():

    assert ShortScale.illion(1) == 6
    assert ShortScale.illion(2) == 9
    assert LongScale .illion(1) == 6
    assert LongScale .illion(2) == 12

    assert ShortScale.vocabulary()[10 **  6] ==  'million'
    assert ShortScale.vocabulary()[10 **  9] ==  'billion'
    assert ShortScale.vocabulary()[10 ** 12] == 'trillion'

    assert {v: k for k, v in LongScale.vocabulary().items()}['milliard'] \
        == {v: k for k, v in ShortScale.vocabulary().items()}['billion']


def syndeton(parts: Iterable[str], *,
             comma: bool = True, oxford: bool = False) -> Generator[str, None, None]:
    parts = list(parts)
    assert all(isinstance(part, str) for part in parts), parts

    if len(parts) > 2:
        sep = ',' if comma else ''
        *init, last = parts
        if oxford:
            yield from (*(part + sep for part in init), 'and', last)
            return
        *init, erelast = init
        yield from (*(part + sep for part in init), erelast, 'and', last)
        return

    if len(parts) == 2:
        *init, last = parts
        yield from (*init, 'and', last)
        return

    yield from parts


def asyndeton(parts: Iterable[str], *, comma: bool = False) -> Generator[str, None, None]:
    if comma:
        *init, last = parts
        yield from (*(part + ',' for part in init), last)
        return
    yield from parts


def polysyndeton(parts: Iterable[str]) -> Generator[str, None, None]:
    head, *tail = parts
    yield head
    for part in tail:
        yield 'and'
        yield part


def negative(x: str) -> str:
    ''' -1 -> 'negative one'
    '''
    return f'negative {x}'


def minus(x: str) -> str:
    ''' -1 -> 'minus one'
    '''
    return f'minus {x}'


def nwise_from_back(xs: str | list[str], *, step: int):
    if step <= 0:
        raise ValueError('step must be positive')
    yield from _bunches(xs, step=step, start=len(xs) % step)


class _MissingUnit(ValueError):
    """The writer's scale cannot express this magnitude as a cardinal."""


class Writer:
    ''' A `Writer` is a user of a written language.
        Different `Writer`s may have different ways of writing a number.
    '''

    # Whether to issue a warning when trying to say things like "thousand thousand"
    do_warn: bool = True

    def __init__(self, *,
                 scale: type = ShortScale,
                 two_part_strategy,
                 join_strategy=syndeton,
                 negative_strategy=negative,
                 preference: Optional[Preference] = None,
                 reading_preference: Optional[ReadingPreference] = None):
        '''
        `two_part_strategy`: How does this `Writer` express integers
            in terms of a 'tens' component and a 'ones' component?
            e.g. "twenty one" vs "one and twenty"
            Shall return an iterable of strings.

        `join_strategy`: How does this `Writer` join the parts of an expression?
            e.g. "one hundred and eighteen" vs "one hundred eighteen"
            Shall return an iterable of strings.

        `negative_strategy`: How to handle negative numbers.

        `preference`: Rank alternative arithmetic trees before choosing words.

        `reading_preference`: Rank cardinal and sequential year readings.
        '''
        if preference is not None and not callable(preference):
            raise TypeError("preference must be callable")
        if reading_preference is not None and not callable(reading_preference):
            raise TypeError("reading_preference must be callable")
        self.reading_preference = reading_preference
        self.scale = scale
        self.two_part_strategy = two_part_strategy
        self.join_strategy = join_strategy
        self.negative_strategy = negative_strategy
        self.preference = preference

    def cardinal(self, i: int, *, omit_initial_one: bool = False):
        ''' Return a written-English representation of the cardinal numeral
            corresponding to the integer `i`.

            `omit_initial_one`: Whether to omit 'one' in e.g. '[one] hundred'.
        '''
        pts = tuple(self.parts(i, omit_initial_one=omit_initial_one))
        return ' '.join(self.join_strategy(pts))

    def ordinal(self, i: int, *, omit_initial_one: bool = False):
        ''' Return a written-English representation of the ordinal numeral
            corresponding to the integer `i`.

            `omit_initial_one`: Whether to omit 'one' in e.g. '[one] hundredth'.
        '''
        pts = tuple(self.parts(i, omit_initial_one=omit_initial_one))
        last = english.ordinal_form(pts[-1], zero="zeroeth")
        return ' '.join(self.join_strategy((*pts[:-1], last)))

    def bunched(self, i: int | str, *, start: int = 0, step: int = 1) -> str:
        ''' Read an integer or digit string in groups, preserving leading zeros.

            A positive `start` sets the size of the first group. Subsequent
            groups have up to `step` digits. To align from the right, use
            `start = len(digits) % step`, excluding the sign.
        '''
        text = str(i)
        digits = text.removeprefix('-')
        if not digits.isascii() or not digits.isdecimal():
            raise ValueError('expected decimal digits with an optional minus sign')
        vocabularies = {}
        reading = grouped_reading(digits, lambda n: self._choose(n, vocabularies), step=step, start=start)
        words = self._write_reading(reading, vocabularies)
        return self.negative_strategy(words) if text.startswith('-') else words

    def digitwise(self, i: int, step: int = 1) -> str:
        ''' Retain the original positional step and cardinal readings of groups. '''
        groups = _bunches(str(abs(i)), step=step)
        vocabularies = {}
        reading = SequenceReading(tuple(CardinalReading(self._choose(int(g), vocabularies)) for g in groups))
        words = self._write_reading(reading, vocabularies)
        return self.negative_strategy(words) if i < 0 else words

    @staticmethod
    def default_choice_function(scale: Scale, i: int):
        ''' Use the greatest relevant vocabulary item first.
        '''
        vocabulary = scale.relevant_vocabulary(i)
        if not vocabulary:
            raise _MissingUnit(f"no scale unit available for {i}")
        return max(vocabulary.items())

    @staticmethod
    def prefer_hundreds(scale: Scale, i: int):
        '''
        On occasion, one may choose to write
        e.g. 'fifteen hundred' rather than 'one thousand five hundred'.
        '''
        k = 100
        return k, scale.vocabulary()[k]

    def _compose(self, value: int, scale: dict[int, english.Lexeme]) -> Expr:
        def split(n: int) -> tuple[int, int, int]:
            if n < 100:
                unit = 10
            else:
                unit, name = self.default_choice_function(self.scale, n)
                scale[unit] = english.Lexeme(name)
            q, r = self.divmod(n, unit)
            return q, unit, r

        return compose_by(value, split)

    def _choices(self, value: int, vocabularies: Vocabularies) -> Iterable[Expr]:
        """Keep each expression's scale local to its group and magnitude."""
        scale = {}
        try:
            ordinary = self._compose(value, scale)
        except _MissingUnit:
            # A year can still be read in pairs without a whole cardinal.
            return
        vocabularies[ordinary] = scale
        yield ordinary
        if 1000 <= abs(value) < 10_000:
            hundred = self.scale.relevant_vocabulary(abs(value)).get(100)
            if hundred is not None:
                for tree in english.alternatives(ordinary):
                    if tree != ordinary:
                        vocabularies[tree] = scale | {100: english.Lexeme(hundred)}
                        yield tree

    def _choose(self, value: int, vocabularies: Vocabularies) -> Expr:
        preference = self.preference
        if isinstance(preference, english.FewestLexemes):
            preference = english.FewestLexemes(
                lambda tree: english.lexicalise(tree, scale=vocabularies[tree]))
        return select(self._choices(value, vocabularies), preference)

    def lexicalise(self, i: int, *, vocabulary_item_choice_function=None) -> english.LexicalTree:
        """Select a lexical tree using this writer's scale and optional initial unit."""
        i = index(i)  # Also accept integer scalars, as used in demo().
        magnitude = abs(i)
        if magnitude >= 100 and vocabulary_item_choice_function is not None:
            # An explicit initial unit takes precedence over speaker preferences.
            scale = {}
            unit, name = vocabulary_item_choice_function(self.scale, magnitude)
            q, r = self.divmod(magnitude, unit)
            coefficient = english.lexicalise(self._compose(q, scale), scale=scale)
            tail = english.lexicalise(self._compose(r, scale), scale=scale) if r else None
            phrase = english.NumeralPhrase(coefficient, english.Lexeme(name), tail)
            return english.NegativePhrase(english.MINUS, phrase) if i < 0 else phrase

        vocabularies = {}
        tree = self._choose(i, vocabularies)
        return english.lexicalise(tree, scale=vocabularies[tree])

    def parts(self, i: int, *,
              omit_initial_one: bool = False,
              vocabulary_item_choice_function=None,
              ) -> Generator[str, None, None]:
        """Yield the groups passed to the joining strategy, e.g. 'one hundred', 'two'."""
        tree = self.lexicalise(i, vocabulary_item_choice_function=vocabulary_item_choice_function)

        yield from self._parts(tree, omit_initial_one=omit_initial_one)

    def _parts(self, tree: english.LexicalTree, *, omit_initial_one: bool = False):
        def compound(tens, units):
            return tuple(self.two_part_strategy(tens.lemma, units.lemma if units else None))

        def headed(coefficient, head, _tail):
            if not coefficient:
                return (head.lemma,)
            prefix = ' '.join(self.join_strategy(coefficient))
            return (f'{prefix} {head.lemma}',)

        def signed(_marker, complement):
            return (self.negative_strategy(' '.join(self.join_strategy(complement))),)

        order = english.Lineariser[str](
            word=lambda word: (word.lemma,),
            compound=compound,
            negative=signed,
            headed=headed,
        )
        yield from order(tree, omit_initial_one=omit_initial_one)

    def write_digit(self, digit: str) -> str:
        return self.digit_names[digit]

    def _write_reading(self, reading: Reading, vocabularies: Vocabularies) -> str:
        """Apply Writer strategies inside cardinals and keep adjacent groups separate."""
        match reading:
            case DigitReading(digit):
                return self.write_digit(digit)
            case CardinalReading(expression):
                tree = english.lexicalise(expression, scale=vocabularies.get(expression, {}))
                return ' '.join(self.join_strategy(tuple(self._parts(tree))))
            case SequenceReading(parts):
                return ' '.join(self._write_reading(part, vocabularies) for part in parts)

    def phonenumberlike(self, digits: str) -> str:
        return self._write_reading(digit_reading(digits), {}) if digits else ''

    def writeslice(self, digits: str) -> str:
        """Read leading zeros individually, then the remaining cardinal."""
        return self.bunched(digits, step=len(digits)) if digits else ''

    def yearlike(self, i: int) -> str:
        """Rank cardinal and paired readings of a year, e.g. 1901 → nineteen oh one."""
        i = index(i)
        if i < 0:
            raise ValueError("expected an unsigned year")
        # Preserve an existing arithmetic preference for whole thousands.
        if (self.reading_preference is None and self.preference is not None
                and i % 1000 == 0 and i < 10_000):
            return self.cardinal(i)
        vocabularies = {}
        choices = english.year_readings(str(i), lambda n: self._choices(n, vocabularies))
        ranking = self.reading_preference if self.reading_preference is not None else english.prefer_year
        return self._write_reading(select(choices, ranking), vocabularies)

    def divmod(self, dividend: int, divisor: int) -> tuple[int, int]:
        quotient, remainder = divmod(dividend, divisor)
        if self.do_warn and quotient >= divisor >= 100:
            # We shall then be saying things like "thousand thousand"
            print(f'Overflow: {dividend} = {quotient} × {divisor} + {remainder}')
        return quotient, remainder

    def ordinal_indicator(self, i: int) -> str:
        ''' Given an ordinal numeral `i`, return its ordinal indicator —
            a suffix that indicates that the numeral is to be read as ordinal.
            Numbers ending in 11, 12 or 13 always take `th` (e.g. 112th).
            Otherwise the last digit determines the indicator.

            - `'st'` for numerals whose last digit is `1` (e.g. `'1st'`)
            - `'nd'` for numerals whose last digit is `2` (e.g. `'2nd'`)
            - `'rd'` for numerals whose last digit is `3` (e.g. `'3rd'`)
            - `'th'` for everything else (e.g. `'4th'`)

            https://en.wikipedia.org/wiki/Ordinal_indicator
        '''
        ending = abs(i) % 100
        if 11 <= ending <= 13:
            return 'th'
        match ending % 10:
            case 1: return 'st'
            case 2: return 'nd'
            case 3: return 'rd'
        return 'th'

    # Retain the vocabulary tables for clients that inspect the Writer API.
    _0_to_9: ClassVar = {
        n: {Cardinal: word.lemma, Ordinal: english.ordinal_form(word.lemma, zero="zeroeth")}
        for n, word in english.DIGITS.items()
    }
    _10_to_19: ClassVar = {
        n: {Cardinal: word.lemma, Ordinal: english.ordinal_form(word.lemma)}
        for n, word in english.TEENS.items()
    }
    tens = {1: english.TEENS[0].lemma, **{n: word.lemma for n, word in english.TENS.items()}}
    digit_names = {digit: word.lemma for digit, word in english.DIGIT_NAMES.items()}

    def tens_first(tens_part: str, ones_part: Optional[str], *,
                linker: str = '-') -> Generator[str, None, None]:
        ''' Given an integer `i = 10 * q + r`,
            and with `tens_part` and `ones_part` the written forms of `q` and `r` respectively,
            represent `i` with `tens_part` first.
            e.g. 21 -> 'twenty one' / 'twenty-one'
            Returns an iterable of strings.

            `linker`: We may choose to write either e.g. "twenty one" or "twenty-one".

        https://proofed.co.uk/writing-tips/when-to-hyphenate-numbers/

        '''
        if ones_part is None:
            yield tens_part
            return
        yield linker.join((tens_part, ones_part))

    def tens_last(tens_part: str, ones_part: Optional[str]) -> Generator[str, None, None]:
        ''' Given an integer `i = 10 * q + r`,
            and with `tens_part` and `ones_part` the written forms of `q` and `r`, respectively,
            represent `i` with `tens_part` last.
            e.g. 21 -> 'one and twenty'
            Returns an iterable of strings.
        '''
        if ones_part is not None:
            yield ones_part
        yield tens_part


def demo(n: int = 10):
    import numpy as np

    xs = np.abs(np.random.randn(n) * 1E3).astype(int)

    w = Writer(
        scale=ShortScale,
        two_part_strategy=Writer.tens_first,
        join_strategy=lambda xs: syndeton(xs, comma=True),
        negative_strategy=negative,
    )

    for x in list(xs) + [100, 0, 1904]:
        print(f'{x:,}:   {w.cardinal(x)}\n'
              f'{x:,}:   {" ".join(w.parts(x, vocabulary_item_choice_function=Writer.prefer_hundreds))}\n'
              f'{x  }:   {w.bunched(x, start=1, step=2)}\n'
              f'{x:,}{w.ordinal_indicator(x)}: {w.ordinal(x)}\n', end='')
        try:
            print('As a year:', w.yearlike(x))
        except (ValueError, AssertionError) as err:
            print(err, err.args)
        print()

    print(w.phonenumberlike('07478448148'))
    print(w.bunched('004405'))

    sys.exit()

if __name__ == '__main__':

    demo()
