"""Spanish cardinal vocabulary, agreement and apocope."""

from dataclasses import dataclass, field
from typing import Optional

# https://en.wiktionary.org/wiki/Appendix:Spanish_numerals

# Count each word in isolation, treating e.g. vein-tiu-no as three syllables.
_SYLLABLES = {
    1: "un dos tres seis diez cien mil y",
    2: ("cero uno una cuatro cinco siete ocho nueve once doce trece quince veinte veintiún "
        "treinta ciento menos millón billón trillón"),
    3: ("catorce dieciséis dieciocho veintiuno veintiuna veintidós veintitrés veintiséis veintiocho "
        "cuarenta cincuenta sesenta setenta ochenta noventa doscientos trescientos quinientos "
        "seiscientos millardo millardos cuatrillón quintillón sextillón septillón octillón "
        "nonillón decillón"),
    4: ("diecisiete diecinueve veinticuatro veinticinco veintisiete veintinueve cuatrocientos "
        "setecientos ochocientos novecientos negativo negativa undecillón duodecillón"),
}
_COUNTS = {word: n for n, words in _SYLLABLES.items() for word in words.split()}


def syllables(form: str) -> int:
    """Count the inflected form, including the extra syllable of -illones."""
    if form.endswith("ientas"):
        form = form[:-2] + "os"
    if form.endswith("illones"):
        return 1 + syllables(form[:-4] + "ón")
    try:
        return _COUNTS[form]
    except KeyError:
        raise ValueError(f"unknown syllable count for {form!r}") from None


GrammaticalNumber = int
SG, PL = 0, 1

def grammatical_number(i: int) -> GrammaticalNumber:
    ''' Return the appropriate grammatical number for the cardinal `i`.
    '''
    return SG if i == 1 else PL

def maybe_apocopate(s: str) -> str:
    ''' Use veintiún in compounds and un as a separate word. '''
    if s.endswith('veintiuno'):
        return s.removesuffix('veintiuno') + 'veintiún'
    if s.endswith('uno'):
        return s.removesuffix('o')
    if s == 'ciento':
        return 'cien'
    return s

# Even though 'mil' has a plural ('miles'),
# the singular is used when part of a cardinal.
# e.g. 2,000 is "dos mil" (not "dos miles").
# This is similar to English:
# 2,000 is "two thousand" (not "two thousands").
mil = {SG: 'mil', PL: 'miles'}

ciento = {SG: 'ciento', PL: 'cientos'}

digits = {
    0: 'cero',
    1: 'uno',
    2: 'dos',
    3: 'tres',
    4: 'cuatro',
    5: 'cinco',
    6: 'seis',
    7: 'siete',
    8: 'ocho',
    9: 'nueve'
}

teens = {i: f'dieci{s}' for i, s in digits.items()} | {
    0: 'diez',
    1: 'once',
    2: 'doce',
    3: 'trece',
    4: 'catorce',
    5: 'quince',
    6: 'dieciséis',
}

twenties = {i: f'veinti{s}' for i, s in digits.items()} | {
    0: 'veinte',
    2: 'veintidós',
    3: 'veintitrés',
    6: 'veintiséis',
}

tens = {
    1: teens[0],
    2: twenties[0],
} | {i: f'{prefix}nta' for i, prefix in {
    3: 'trei',
    4: 'cuare',
    5: 'cincue',
    6: 'sese',
    7: 'sete',
    8: 'oche',
    9: 'nove',
}.items()}

def maybe_monophthongise(s: str) -> str:
    return {
        'siete': 'sete',
        'nueve': 'nove',
    }.get(s, s)

cientos_compounds = {
    i: f'{maybe_monophthongise(s)}{ciento[grammatical_number(i)]}'
    for i, s in digits.items() if i > 1
} | {
    5: 'quinientos',  # not "cincocientos"
}


@dataclass(frozen=True)
class Lexeme:
    lemma: str
    # A writer can supply a different plural for the same lemma.
    plural_form: Optional[str] = field(default=None, repr=False, compare=False)


MINUS = Lexeme("menos")
NEGATIVO = Lexeme("negativo")
AND = Lexeme("y")
GENDERS = ("standalone", "masculine", "feminine")


# A single lexical entry can cover a whole hundred or a number in the twenties.
CARDINALS = {
    n: Lexeme(word)
    for n, word in {
        **digits,
        **{10 + i: word for i, word in teens.items()},
        **{20 + i: word for i, word in twenties.items()},
        **{i * 10: word for i, word in tens.items()},
        100: ciento[SG],
        **{i * 100: word for i, word in cientos_compounds.items()},
    }.items()
}
ZERO = CARDINALS[0]
ONE = CARDINALS[1]
MIL = Lexeme(mil[SG])
HUNDREDS = {CARDINALS[i * 100] for i in range(1, 10)}
