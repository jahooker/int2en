#!python3
"""Configurable English number writing using the shared numeral grammar."""

import sys
from collections.abc import Generator, Iterable
from operator import index
from typing import ClassVar, Optional

from numerals import Expr, Preference, english, select
from numerals.expressions import compose_by
from scales import LongScale, Scale, ShortScale

NumType = int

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


def _bunches(xs: str | list[str], *, step: int, start: int = 0):
    if step <= 0 or start < 0:
        raise ValueError('step must be positive and start must be nonnegative')
    if start:
        yield xs[:start]
    for i in range(start, len(xs), step):
        yield xs[i:i+step]


def nwise_from_back(xs: str | list[str], *, step: int):
    if step <= 0:
        raise ValueError('step must be positive')
    yield from _bunches(xs, step=step, start=len(xs) % step)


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
                 preference: Optional[Preference] = None):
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
        '''
        if preference is not None and not callable(preference):
            raise TypeError("preference must be callable")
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
        groups = _bunches(digits, start=start, step=step)
        reading = ' '.join(map(self.writeslice, groups))
        return self.negative_strategy(reading) if text.startswith('-') else reading

    def digitwise(self, i: int, step: int = 1) -> str:
        ''' Retain the original positional step and cardinal readings of groups. '''
        groups = _bunches(str(abs(i)), step=step)
        reading = ' '.join(self.cardinal(int(group)) for group in groups)
        return self.negative_strategy(reading) if i < 0 else reading

    @staticmethod
    def default_choice_function(scale: Scale, i: int):
        ''' Use the greatest relevant vocabulary item first.
        '''
        return max(scale.relevant_vocabulary(i).items())

    @staticmethod
    def prefer_hundreds(scale: Scale, i: int):
        '''
        On occasion, one may choose to write
        e.g. 'fifteen hundred' rather than 'one thousand five hundred'.
        '''
        k = 100
        return k, scale.vocabulary()[k]

    def lexicalise(self, i: int, *, vocabulary_item_choice_function=None) -> english.LexicalTree:
        """Select a lexical tree using this writer's scale and optional initial unit."""
        i = index(i)  # Also accept integer scalars, as used in demo().
        scale = {}

        def split(value: int) -> tuple[int, int, int]:
            if value < 100:
                unit = 10
            else:
                unit, name = self.default_choice_function(self.scale, value)
                scale[unit] = english.Lexeme(name)
            q, r = self.divmod(value, unit)
            return q, unit, r

        magnitude = abs(i)
        if magnitude >= 100 and vocabulary_item_choice_function is not None:
            # An explicit initial unit takes precedence over speaker preferences.
            unit, name = vocabulary_item_choice_function(self.scale, magnitude)
            q, r = self.divmod(magnitude, unit)
            coefficient = english.lexicalise(compose_by(q, split), scale=scale)
            tail = english.lexicalise(compose_by(r, split), scale=scale) if r else None
            phrase = english.NumeralPhrase(coefficient, english.Lexeme(name), tail)
            return english.NegativePhrase(english.MINUS, phrase) if i < 0 else phrase

        ordinary = compose_by(i, split)
        preference = self.preference
        if preference is None:
            return english.lexicalise(ordinary, scale=scale)

        # A hundred may be available inside the remainder but excluded as head.
        hundred = self.scale.relevant_vocabulary(magnitude).get(100)
        if hundred is None:
            return english.lexicalise(ordinary, scale=scale)

        def read(candidate: Expr) -> english.LexicalTree:
            vocabulary = scale if candidate == ordinary else scale | {100: english.Lexeme(hundred)}
            return english.lexicalise(candidate, scale=vocabulary)

        if isinstance(preference, english.FewestLexemes):
            preference = english.FewestLexemes(read)
        return read(select(english.alternatives(ordinary), preference))

    def parts(self, i: int, *,
              omit_initial_one: bool = False,
              vocabulary_item_choice_function=None,
              ) -> Generator[str, None, None]:
        """Yield the groups passed to the joining strategy, e.g. 'one hundred', 'two'."""
        tree = self.lexicalise(i, vocabulary_item_choice_function=vocabulary_item_choice_function)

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

    def phonenumberlike(self, digits: str) -> str:
        return ' '.join(map(self.write_digit, digits))

    def writeslice(self, digits: str) -> str:
        ''' Read leading zeros individually, then the remaining cardinal. '''
        rest = digits.lstrip('0')
        words = [self.write_digit('0')] * (len(digits) - len(rest))
        if rest:
            words.append(self.cardinal(int(rest)))
        return ' '.join(words)

    def yearlike(self, i: int) -> str:
        ''' e.g. 1028 -> 'ten twenty-eight'
                 1901 -> 'nineteen oh one'
        '''
        digits = str(i)
        assert i >= 0 and len(digits) <= 4

        if i < 100:
            return self.cardinal(i)
        if i % 1_000 == 0:
            return self.cardinal(i)
        if i % 100 == 0:
            return ' '.join(self.parts(i,
                                       vocabulary_item_choice_function=self.prefer_hundreds))
        return ' '.join(map(self.writeslice, nwise_from_back(digits, step=2)))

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
    digit_names = {str(n): word.lemma for n, word in english.DIGITS.items()} | {"0": "oh"}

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
