#!python3
import numpy as np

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



def tens_first(q: int, r: int, *,
               cardinal_or_ordinal: NumType = Cardinal,
               linker: str = '-') -> tuple[str]:
    ''' 21 -> 'twenty one' / 'twenty-one'

    `linker`: We may choose to write either e.g. "twenty one" or "twenty-one".

    '''
    tens_part = tens[q]
    if not r:
        return (tens_part + th() if cardinal_or_ordinal == Ordinal else tens_part),
    ones_part, = int2en(r, cardinal_or_ordinal=cardinal_or_ordinal)
    return f'{tens_part}{linker}{ones_part}',


def tens_last(q: int, r: int, *,
              cardinal_or_ordinal: NumType = Cardinal) -> tuple[str]:
    ''' 21 -> 'one and twenty'
    '''
    tens_part = tens[q]
    if not r:
        return (tens_part + th() if cardinal_or_ordinal == Ordinal else tens_part),
    ones_part = ' '.join(int2en(r))
    return ones_part, tens_part + th() if cardinal_or_ordinal == Ordinal else tens_part


def syndeton(*parts: list[str]) -> tuple[str]:
    assert all(isinstance(part, str) for part in parts), parts
    comma = True
    oxford = False
    sep = ',' if comma else ''
    if len(parts) > 2:
        *init, last = parts
        if oxford:
            return tuple((*(part + sep for part in init), 'and', last))
        *init, erelast = init
        return tuple((*(part + sep for part in init), erelast, 'and', last))
    elif len(parts) == 2:
        *init, last = parts
        return tuple((*init, 'and', last))
    return tuple(parts)


def asyndeton(*parts: list[str]) -> tuple[str]:
    comma = False
    if comma:
        *init, last = parts
        return tuple((*(part + ',' for part in init), last))
    return tuple(parts)


def polysyndeton(*parts) -> tuple[str]:
    head, *tail = parts
    result = [head]
    for part in tail:
        result.append('and')
        result.append(part)
    return tuple(result)


def digitwise(i: int):
    return ' '.join(_0_to_9[int(digit)] for digit in str(i))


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


do_warn: bool = False

def int2en(i: int, *,
           scale: type = ShortScale,
           two_part_strategy=tens_first,
           join_strategy=syndeton,
           negative_strategy=negative,
           cardinal_or_ordinal: NumType = Cardinal) -> str:
    ''' Return a written-English representation of the integer `i`.

    `two_part_strategy`: A handler for expressing integers
        in terms of a 'tens' component and a 'ones' component.
        e.g. "twenty one" vs "one and twenty"
        Shall return an iterable of strings.

    `join_strategy`: A handler for joining the parts of an expression.
        e.g. "one hundred and eighteen" vs "one hundred eighteen"
        Shall return an iterable of strings.

    `negative_strategy`: How to handle negative numbers.

    `cardinal_or_ordinal`: e.g. "one" vs "first"
    '''

    recurse = lambda i, co=cardinal_or_ordinal: int2en(
        i,
        scale=scale,
        two_part_strategy=two_part_strategy,
        join_strategy=join_strategy,
        negative_strategy=negative_strategy,
        cardinal_or_ordinal=co)

    if i < 0:
        return negative_strategy(recurse(-i)),

    q, r = divmod(i, base)

    # 0-9
    if q == 0:
        return _0_to_9[r][cardinal_or_ordinal],

    # 10-19
    if q == 1:
        return _10_to_19[r][cardinal_or_ordinal],

    # 20-99
    if q in tens:
        return two_part_strategy(q, r, cardinal_or_ordinal=cardinal_or_ordinal)

    # 100+

    # Use the greatest relevant vocabulary item first
    power_of_ten, name = max(scale.relevant_vocabulary(i).items())
    q, r = divmod(i, power_of_ten)
    if do_warn and q >= power_of_ten:
        # We shall then be saying things like "billion billion"
        print(f'Overflow: {i} = {q} × {power_of_ten} + {r}')
    # TODO 
    join = lambda parts: ' '.join(join_strategy(*parts))
    head = f'{join(recurse(q, co=Cardinal))} {name}'
    if not r:
        return (head + th() if cardinal_or_ordinal == Ordinal else head),
    tail = recurse(r, co=cardinal_or_ordinal)
    return tuple((head, *tail))


class Suffix:

    def __str__(self) -> str:
        raise NotImplementedError()

    def __radd__(self, root) -> str:
        return f'{root}{self}'


class st(Suffix):
    ''' The ordinal suffix 'st', which occurs only in 'first'.
    '''

    def __str__(self) -> str:
        return 'st'

class th(Suffix):
    ''' The ordinal suffix 'th'.
    '''

    def __str__(self) -> str:
        return 'th'

    def __radd__(th, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifth'
            # 'twelve' -> 'twelfth'
            return f'{root.removesuffix('ve')}f{th}'

        if root.endswith('ne'):
            # 'nine' -> 'ninth'
            return f'{root.removesuffix('e')}{th}'

        if root.endswith('ght'):
            # 'eight' -> 'eighth'
            return f'{root.removesuffix('t')}{th}'

        if root.endswith('y'):
            # 'sixty' -> 'sixtieth'
            return f'{root.removesuffix('y')}ie{th}'

        return super().__radd__(root)


class teen(Suffix):

    def __str__(self) -> str:
        return 'teen'

    def __radd__(teen, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifteen'
            return f'{root.removesuffix('ve')}f{teen}'

        if root.endswith('ght'):
            # 'eight' -> 'eighteen'
            return f'{root.removesuffix('t')}{teen}'

        return super().__radd__(root)


class ty(Suffix):

    def __str__(self) -> str:
        return 'ty'

    def __radd__(ty, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifty'
            return f'{root.removesuffix('ve')}f{ty}'

        if root.endswith('ght'):
            # 'eight' -> 'eighty'
            return f'{root.removesuffix('t')}{ty}'

        return super().__radd__(root)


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


def demo(n: int = 10):

    xs = np.abs(np.random.randn(n) * 1E3).astype(int)

    join = lambda parts: ' '.join(syndeton(*parts))
    # join = lambda parts: parts

    xs = [574129394420]
    for x in xs:
        print(f'{x:,}: {join(int2en(x, cardinal_or_ordinal=Cardinal, two_part_strategy=tens_first))}', end='\n\n')
    # print(tens_first(3, 1, cardinal_or_ordinal=Ordinal))
    # print(tens_last(3, 1, cardinal_or_ordinal=Ordinal))
    exit()

if __name__ == '__main__':

    demo()
