#!python3
import sys
from collections.abc import Generator, Iterable
from typing import ClassVar, Optional

from clitics import Ordinal as Ord
from clitics import th
from suffixes import teen, ty

NumType = int

Cardinal, Ordinal = 0, 1


class Scale:
    # https://en.wikipedia.org/wiki/Long_and_short_scales

    base = 10
    grouping = 3

    @classmethod
    def vocabulary(cls):
        return {100: 'hundred', 1000: 'thousand'}

    # million, billion, etc.
    prefixes: ClassVar = {
        1: 'm',
        2: 'b',
        3: 'tr',
        4: 'quadr',
        5: 'quint',
        6: 'sext',
        7: 'sept',
        8: 'oct',
        9: 'non',
        10: 'dec',
        11: 'undec',
        12: 'duodec',
    }

    @classmethod
    def relevant_vocabulary(cls, x: int) -> dict:
        ''' Which vocabulary items are no greater than the integer `x`?
        '''
        return {
            power_of_ten: name for power_of_ten, name in cls.vocabulary().items()
            if power_of_ten <= x
        }


class ShortScale(Scale):

    @classmethod
    def illion(cls, n: int) -> int:
        ''' An `n`-illion is `10 ** (3 * n + 3)`.
        '''
        return cls.grouping * n + cls.grouping

    @classmethod
    def vocabulary(cls):
        return super().vocabulary() | {
            10 ** cls.illion(n): f'{prefix}illion'
            for n, prefix in cls.prefixes.items()
        }


class LongScale(Scale):

    @classmethod
    def illion(cls, n: int) -> int:
        ''' An `n`-illion is `10 ** (6 * n)`.
        '''
        return 2 * cls.grouping * n

    @classmethod
    def illiard(cls, n: int) -> int:
        ''' An `n`-illiard is `10 ** (6 * n + 3)`,
            i.e. a thousand `n`-illion.
        '''
        return 2 * cls.grouping * n + cls.grouping

    @classmethod
    def vocabulary(cls):
        return super().vocabulary() | {
            10 ** cls.illion(n): f'{prefix}illion'
            for n, prefix in cls.prefixes.items()
        } | {
            10 ** cls.illiard(n): f'{prefix}illiard'
            for n, prefix in cls.prefixes.items()
        }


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
    yield from parts


def polysyndeton(parts: Iterable[str]) -> Generator[str, None, None]:
    head, *tail = parts
    yield head,
    for part in tail:
        yield 'and',
        yield part,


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
                 negative_strategy=negative):
        '''
        `two_part_strategy`: How does this `Writer` express integers
            in terms of a 'tens' component and a 'ones' component?
            e.g. "twenty one" vs "one and twenty"
            Shall return an iterable of strings.

        `join_strategy`: How does this `Writer` join the parts of an expression?
            e.g. "one hundred and eighteen" vs "one hundred eighteen"
            Shall return an iterable of strings.

        `negative_strategy`: How to handle negative numbers.
        '''
        self.scale = scale
        self.two_part_strategy = two_part_strategy
        self.join_strategy = join_strategy
        self.negative_strategy = negative_strategy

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
        return ' '.join(self.join_strategy(pts + Ord()))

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

    def parts(self, i: int, *,
              omit_initial_one: bool = False,
              vocabulary_item_choice_function = default_choice_function,
              ) -> Generator[str, None, None]:
        '''
        `omit_initial_one`:

        `vocabulary_item_choice_function`:

        '''

        if i < 0:
            yield self.negative_strategy(self.cardinal(abs(i)))
            return

        q, r = self.divmod(i, self.scale.base)

        # 0-9
        if q == 0:
            yield self._0_to_9[r][Cardinal]
            return

        # 10-19
        if q == 1:
            yield self._10_to_19[r][Cardinal]
            return

        if q in self.tens:
            tens_part = self.tens[q]
            ones_part = self._0_to_9[r][Cardinal] if r else None
            yield from self.two_part_strategy(tens_part, ones_part)
            return

        # 100+

        # Pick a vocabulary item
        power_of_ten, name = vocabulary_item_choice_function(self.scale, i)
        q, r = self.divmod(i, power_of_ten)
        cardq = None if q == 1 and omit_initial_one else self.cardinal(q)
        yield name if cardq is None else f'{cardq} {name}'
        if not r: return
        yield from self.parts(r)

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

    def divmod(self, dividend: int, divisor: int) -> int:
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

    _0_to_9: ClassVar = {
        0: {Cardinal: 'zero',   Ordinal: 'zero'   + th()},
        # 0: {Cardinal: 'nought', Ordinal: 'nought' + th()},
        1: {Cardinal: 'one',    Ordinal: 'first'       },  # Not 'oneth'
        2: {Cardinal: 'two',    Ordinal: 'second'      },  # Not 'twoth'
        3: {Cardinal: 'three',  Ordinal: 'third'       },  # Not 'threeth'
        4: {Cardinal: 'four',   Ordinal: 'four'   + th()},
        5: {Cardinal: 'five',   Ordinal: 'five'   + th()},
        6: {Cardinal: 'six',    Ordinal: 'six'    + th()},
        7: {Cardinal: 'seven',  Ordinal: 'seven'  + th()},
        8: {Cardinal: 'eight',  Ordinal: 'eight'  + th()},
        9: {Cardinal: 'nine',   Ordinal: 'nine'   + th()},
    }

    _10_to_19: ClassVar = {
        i: {
            Cardinal: card,
            Ordinal:  card + th(),
        } for i, card in ({
            # The 'teens'
            i: root + teen() for i, root in ({
                i: item[Cardinal] for i, item in _0_to_9.items()
            } | {
                3: 'thir',  # Not 'threeteen'
            }).items()
        } | {
            0: 'ten',     # Not 'zeroteen'
            1: 'eleven',  # Not 'oneteen'
            2: 'twelve',  # Not 'twoteen'
        }).items()
    }

    # NOTE Digits are not the same as integers.
    # Digits are a typographical concept, integers a mathematical one.
    digit_names = {str(i): item[Cardinal] for i, item in _0_to_9.items()} \
        | {'0': 'oh'}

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

    tens = {
        i: root + ty() for i, root in ({
            i: item[Cardinal] for i, item in _0_to_9.items() if i > 0
        } | {
            2: 'twen',  # Not 'twoty'
            3: 'thir',  # Not 'threety'
            4: 'for',   # Not 'fourty'
        }
    ).items()} | {
        1: _10_to_19[0][Cardinal],  # Not 'onety'
        # 11: _10_to_19[1][Cardinal] + ty(),
    }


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
