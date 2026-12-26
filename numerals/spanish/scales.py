"""Spanish long-scale nouns and their singular and plural forms."""

from collections.abc import Mapping
from typing import ClassVar

import numerals.scales as scales

from .lexicon import (
    CARDINALS,
    PL,
    SG,
    GrammaticalNumber,
    Lexeme,
    ciento,
    cientos_compounds,
    digits,
    grammatical_number,
    maybe_apocopate,
    mil,
    teens,
    tens,
    twenties,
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
    def unsigned_cardinal(cls, i: int) -> str:
        """Spell a nonnegative cardinal using this scale throughout the phrase."""
        q, r = divmod(i, cls.base)
        if q == 0:
            return digits[r]
        if q == 1:
            return teens[r]
        if q == 2:
            return twenties[r]
        if i < 100:
            return f'{tens[q]} y {cls.unsigned_cardinal(r)}' if r else tens[q]

        power_of_ten, noun = max(cls.relevant_vocabulary(i).items())
        return cls.express(i, power_of_ten, noun)

    @classmethod
    def express(cls, i: int, power_of_ten: int, noun: Forms) -> str:
        """Realise a scale phrase in the standalone cardinal converter."""
        q, r = divmod(i, power_of_ten)
        if power_of_ten == 100 and q in cientos_compounds:
            part1 = cientos_compounds[q]
        elif power_of_ten in (100, 1000) and q == 1:
            part1 = noun[SG]
        else:
            number = SG if power_of_ten == 1000 else grammatical_number(q)
            pre_head = maybe_apocopate(cls.unsigned_cardinal(q))
            part1 = f'{pre_head} {noun[number]}'
        if not r:
            return maybe_apocopate(part1)
        return f'{part1} {cls.unsigned_cardinal(r)}'


def scale_lexemes(scale: type[Scale]) -> dict[int, Lexeme]:
    """Only nouns above mil take a plural in a cardinal."""
    if not isinstance(scale, type) or not issubclass(scale, Scale):
        raise TypeError("scale must be a Spanish scale class")
    vocabulary = scale.vocabulary()
    # Lexical hundreds and bare mil have fixed roles in the grammar below.
    if vocabulary.get(100) != ciento or vocabulary.get(1000) != mil:
        raise ValueError("a Spanish writer's scale must retain ciento and mil")
    for n in vocabulary:
        if type(n) is not int or n < 100 or str(n).rstrip("0") != "1":
            raise ValueError(f"invalid Spanish scale unit {n!r}")
    heads = {n: Lexeme(forms[SG], forms[PL] if n > 1000 else None)
             for n, forms in vocabulary.items()}
    if len(set(heads.values())) != len(heads) or any(
            word in CARDINALS.values() for n, word in heads.items() if n != 100):
        raise ValueError("ambiguous Spanish scale head")
    return heads


SCALE = scale_lexemes(Scale)
PLURALS = {head: head.plural_form for head in SCALE.values() if head.plural_form is not None}
ES_MILLARDO = (10, *sorted(SCALE))
ES = tuple(u for u in ES_MILLARDO if u != MILLARDO)


def inventory(scale: type[Scale] | Mapping[int, Lexeme]) -> Mapping[int, Lexeme]:
    """Accept a scale class or the vocabulary already selected by a writer."""
    if scale is Scale:
        return SCALE
    return scale if isinstance(scale, Mapping) else scale_lexemes(scale)
