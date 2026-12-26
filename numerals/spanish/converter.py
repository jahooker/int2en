"""Standalone Spanish cardinal conversion with a configurable scale."""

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

    return scale.unsigned_cardinal(i)
