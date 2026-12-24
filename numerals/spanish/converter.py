"""Standalone Spanish cardinal conversion with a configurable scale."""

from typing import ClassVar

from ..scales import Scale as BaseScale

from .lexicon import (
    PL,
    SG,
    GrammaticalNumber,
    _0_to_9,
    _10_to_19,
    _20_to_29,
    ciento,
    cientos_compounds,
    grammatical_number,
    maybe_apocopate,
    mil,
    tens,
)


class Scale(BaseScale):

    prefixes: ClassVar = {
        1: 'm',
        2: 'b',
        3: 'tr',
        4: 'cuatr',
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
    def vocabulary(cls):
        # Like the English long scale
        return {100: ciento, 1000: mil} | {
            10 ** (6 * n): {SG: f'{prefix}illón', PL: f'{prefix}illones'}
            for n, prefix in cls.prefixes.items()
        } | {10 ** 9: {SG: 'millardo', PL: 'millardos'}}  # i.e. "mil millones"

    @classmethod
    def express(cls, i: int, power_of_ten: int, noun: dict[GrammaticalNumber, str]):
        q, r = divmod(i, power_of_ten)
        num = grammatical_number(q)
        if noun is ciento and q in cientos_compounds:
            part1 = cientos_compounds[q]  # e.g. "doscientos"
        elif noun is ciento and q == 1:
            part1 = noun[num]  # "cien" (not "un ciento")
        elif noun is mil:
            num = SG
            part1 = noun[num] if q == 1 else f'{maybe_apocopate(cardinal(q, scale=cls))} {noun[num]}'
            # "mil" (not "un mil")
            # "dos mil" (not "dos miles")
        else:
            part1 = f'{maybe_apocopate(cardinal(q, scale=cls))} {noun[num]}'
            # e.g. "veintiún millones"
        if not r: return maybe_apocopate(part1)  # e.g. "cien" (not "ciento")
        part2 = cardinal(r, scale=cls)
        return f'{part1} {part2}'


def cardinal(i: int, *, scale: type = Scale, menos_or_negativo: str = 'menos') -> str:
    ''' Return a written-Spanish representation of the integer `i`.

        `menos_or_negativo`: Whether we say e.g. "menos uno" or "uno negativo".
    '''

    if i < 0:
        match menos_or_negativo:
            case 'menos':
                return f'{menos_or_negativo} {cardinal(-i, scale=scale)}'
            case 'negativo':
                return f'{cardinal(-i, scale=scale)} {menos_or_negativo}'
            case _:
                raise ValueError(menos_or_negativo)

    q, r = divmod(i, scale.base)

    # 1-9
    if q == 0:
        return _0_to_9[r]

    # 10-19
    if q == 1:
        return _10_to_19[r]

    # 20-29
    if q == 2:
        return _20_to_29[r]

    # 30-100
    if i < 10 ** 2:
        part1 = tens[q]
        if not r: return part1
        part2 = cardinal(r, scale=scale)
        return f'{part1} y {part2}'

    # Use the greatest relevant vocabulary item first
    power_of_ten, noun = max(scale.relevant_vocabulary(i).items())
    return scale.express(i, power_of_ten, noun)


def demo(n: int = 10):
    import numpy as np

    xs = np.abs(np.random.randn(n) * 1E5).astype(int)
    for x in list(xs) + [21, 100, 101, 10_000, 100_000, 1_000_000, 1_000_000_000, 2_100, 21_000, 31_000, 21_000_000, 1999, 9049]:
        print(f'{x:,}: {cardinal(x)}', end='\n\n')
