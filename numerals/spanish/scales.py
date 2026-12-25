"""Spanish long-scale nouns and their singular and plural forms."""

from typing import ClassVar

from .. import scales
from .lexicon import (
    PL,
    SG,
    GrammaticalNumber,
    ciento,
    cientos_compounds,
    grammatical_number,
    maybe_apocopate,
    mil,
)

Forms = dict[GrammaticalNumber, str]
MILLARDO = 10 ** scales.LongScale.illiard(1)


class Scale(scales.Scale[Forms], scales.LongScale):
    """Spanish uses millardo as an optional intermediate scale noun."""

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
    def vocabulary(cls) -> dict[int, Forms]:
        return {100: ciento, 1000: mil} | {
            10 ** cls.illion(n): {SG: f'{prefix}illón', PL: f'{prefix}illones'}
            for n, prefix in cls.prefixes.items()
        } | {MILLARDO: {SG: 'millardo', PL: 'millardos'}}

    @classmethod
    def express(cls, i: int, power_of_ten: int, noun: Forms) -> str:
        """Realise a scale phrase in the standalone cardinal converter."""
        from .converter import cardinal

        q, r = divmod(i, power_of_ten)
        if power_of_ten == 100 and q in cientos_compounds:
            part1 = cientos_compounds[q]
        elif power_of_ten in (100, 1000) and q == 1:
            part1 = noun[SG]
        else:
            number = SG if power_of_ten == 1000 else grammatical_number(q)
            coefficient = maybe_apocopate(cardinal(q, scale=cls))
            part1 = f'{coefficient} {noun[number]}'
        if not r:
            return maybe_apocopate(part1)
        return f'{part1} {cardinal(r, scale=cls)}'
