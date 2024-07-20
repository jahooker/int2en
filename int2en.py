#!python3
import numpy as np
from typing import Iterable
from suffixes import teen, ty, st, th

base = 10

NumType = int

Cardinal, Ordinal = 0, 1


class Scale:
    # https://en.wikipedia.org/wiki/Long_and_short_scales

    grouping = 3

    @classmethod
    def vocabulary(cls):
        return {100: 'hundred', 1000: 'thousand'}

    # million, billion, etc.
    prefixes = {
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


def syndeton(parts: Iterable[str], *, comma: bool = True, oxford: bool = False) -> tuple[str]:
    assert all(isinstance(part, str) for part in parts), parts
    if len(parts) > 2:
        sep = ',' if comma else ''
        *init, last = parts
        if oxford:
            return tuple((*(part + sep for part in init), 'and', last))
        *init, erelast = init
        return tuple((*(part + sep for part in init), erelast, 'and', last))
    elif len(parts) == 2:
        *init, last = parts
        return tuple((*init, 'and', last))
    return tuple(parts)


def asyndeton(parts: Iterable[str], *, comma: bool = False) -> tuple[str]:
    if comma:
        *init, last = parts
        return tuple((*(part + ',' for part in init), last))
    return tuple(parts)


def polysyndeton(parts: Iterable[str]) -> tuple[str]:
    head, *tail = parts
    result = head,
    for part in tail:
        result += 'and',
        result += part,
    return result


def negative(x: str) -> str:
    ''' -1 -> 'negative one'
    '''
    return f'negative {x}'


def minus(x: str) -> str:
    ''' -1 -> 'minus one'
    '''
    return f'minus {x}'


def list_to_str(xs: list[str], *, oxford: bool = True) -> str:
    if len(xs) > 2:
        *init, last = xs
        sep = ', '
        oxford_comma = ',' if oxford else ''
        return f'{sep.join(init)}{oxford_comma} and {last}'
    elif len(xs) == 2:
        a, b = xs
        return f'{a} and {b}'
    elif len(xs) == 1:
        a, = xs
        return f'{a}'
    elif len(xs) == 0:
        return ''


class Writer:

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

    def cardinal(self, i: int):
        return self.write(i, numtype=Cardinal)

    def ordinal(self, i: int):
        return self.write(i, numtype=Ordinal)
    
    def digitwise(self, i: int):
        return ' '.join(self._0_to_9[int(digit)] for digit in str(i))

    def write(self, i: int, *, numtype: NumType = Cardinal) -> str:
        ''' Return a written-English representation of the integer `i`.

            `numtype`: e.g. "one" vs "first"
        '''
        return ' '.join(self.join_strategy(self.parts(i, numtype=numtype)))

    def parts(self, i: int, *, numtype: NumType = Cardinal) -> tuple[str]:

        if i < 0:
            return self.negative_strategy(self.write(-i)),

        q, r = self.divmod(i, base)

        # 0-9
        if q == 0:
            return self._0_to_9[r][numtype],

        # 10-19
        if q == 1:
            return self._10_to_19[r][numtype],

        # 20-99
        if q in self.tens:
            return self.two_part_strategy(self, q, r, numtype=numtype)

        # 100+

        # Use the greatest relevant vocabulary item first
        power_of_ten, name = max(self.scale.relevant_vocabulary(i).items())
        q, r = self.divmod(i, power_of_ten)
        head = f'{self.write(q, numtype=Cardinal)} {name}'
        if not r:
            return (head + th() if numtype == Ordinal else head),
        tail = self.parts(r, numtype=numtype)
        return tuple((head, *tail))

    def divmod(self, dividend: int, divisor: int) -> int:
        quotient, remainder = divmod(dividend, divisor)
        if self.do_warn and quotient >= divisor >= 1000:
            # We shall then be saying things like "billion billion"
            print(f'Overflow: {dividend} = {quotient} × {divisor} + {remainder}')
        return divmod(dividend, divisor)

    _0_to_9 = {
        # TODO Offer choice of 'zero' vs 'nought'
        # TODO Offer choice of 'zeroth' vs 'zeroeth'
        0: {Cardinal: 'zero',  Ordinal: 'zero'  + th()},
        1: {Cardinal: 'one',   Ordinal: 'fir'   + st()},  # Not 'oneth'
        2: {Cardinal: 'two',   Ordinal: 'second'      },  # Not 'twoth'
        3: {Cardinal: 'three', Ordinal: 'third'       },  # Not 'threeth'
        4: {Cardinal: 'four',  Ordinal: 'four'  + th()},
        5: {Cardinal: 'five',  Ordinal: 'five'  + th()},
        6: {Cardinal: 'six',   Ordinal: 'six'   + th()},
        7: {Cardinal: 'seven', Ordinal: 'seven' + th()},
        8: {Cardinal: 'eight', Ordinal: 'eight' + th()},
        9: {Cardinal: 'nine',  Ordinal: 'nine'  + th()},
    }

    _10_to_19 = {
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


def tens_first(writer: Writer, q: int, r: int, *,
               numtype: NumType = Cardinal,
               linker: str = '-') -> tuple[str]:
    ''' 21 -> 'twenty one' / 'twenty-one'

    `linker`: We may choose to write either e.g. "twenty one" or "twenty-one".

    '''
    tens_part = writer.tens[q]
    if not r:
        return (tens_part + th() if numtype == Ordinal else tens_part),
    ones_part, = writer.parts(r, numtype=numtype)
    return linker.join(tens_part, ones_part),


def tens_last(writer: Writer, q: int, r: int, *,
              numtype: NumType = Cardinal) -> tuple[str]:
    ''' 21 -> 'one and twenty'
    '''
    tens_part = writer.tens[q]
    if not r:
        return (tens_part + th() if numtype == Ordinal else tens_part),
    ones_part, = writer.parts(r, numtype=Cardinal)
    return ones_part, tens_part + th() if numtype == Ordinal else tens_part


def demo(n: int = 10):

    xs = np.abs(np.random.randn(n) * 1E3).astype(int)

    join = lambda parts: ' '.join(syndeton(*parts))
    # join = lambda parts: parts

    w = Writer(
        scale=ShortScale,
        two_part_strategy=tens_last,
        join_strategy=lambda xs: syndeton(xs, comma=True),
        negative_strategy=negative,
    )

    # xs = [574129394420]
    for x in xs:
        print(f'{x:,}: {w.cardinal(x)}', end='\n\n')
    # print(tens_first(3, 1, numtype=Ordinal))
    # print(tens_last(3, 1, numtype=Ordinal))
    exit()

if __name__ == '__main__':

    demo()
