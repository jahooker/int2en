"""Standalone Spanish cardinal conversion with a configurable scale."""

from .lexicon import _0_to_9, _10_to_19, _20_to_29, tens
from .scales import Scale


def cardinal(i: int, *, scale: type[Scale] = Scale, menos_or_negativo: str = 'menos') -> str:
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
