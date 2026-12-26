"""English lexical identities and the vocabulary shared by the grammar and semantics."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Lexeme:
    """A dictionary entry identified by its citation form."""

    lemma: str

    def __post_init__(self):
        if not isinstance(self.lemma, str) or not self.lemma:
            raise TypeError("expected a nonempty lemma")


_COUNTS: dict[Lexeme, int] = {}
_CARDINALS: dict[int, Lexeme] = {}
VALUES: dict[Lexeme, int] = {}
GROUP_HEADS: dict[int, Lexeme] = {}
PLURALS: dict[Lexeme, str] = {}
_DIGIT_NAMES: dict[str, Lexeme] = {}
SCALE_UNITS: dict[int, Lexeme] = {}
NON_HEADS: set[Lexeme] = set()


def _count(n: int) -> int:
    if type(n) is not int or n < 1:
        raise ValueError("a syllable count must be a positive integer")
    return n


def _word(lemma: str, *, syllables: int, value: Optional[int] = None, digit: Optional[str] = None,
          group: Optional[int] = None, plural: Optional[str] = None,
          scale: Optional[int] = None) -> Lexeme:
    """Declare a built-in word. Constructing a Lexeme elsewhere never changes the vocabulary."""
    word = Lexeme(lemma)
    if word in _COUNTS:
        raise ValueError(f"duplicate lemma {lemma!r}")
    if sum(role is not None for role in (value, digit, group, scale)) > 1:
        raise ValueError(f"conflicting roles for {lemma!r}")
    if plural is not None and group is None:
        raise ValueError("only a counting unit can have a plural form")
    _COUNTS[word] = _count(syllables)
    if group is None and scale is None:
        NON_HEADS.add(word)
    if value is not None:
        VALUES[word] = value
    elif digit is not None:
        _DIGIT_NAMES[digit] = word
    elif group is not None:
        GROUP_HEADS[group] = word
        if plural is not None:
            PLURALS[word] = plural
    elif scale is not None:
        SCALE_UNITS[scale] = word
    return word


def _cardinal(lemma: str, *, syllables: int, value: int) -> Lexeme:
    """Include this word in the ordinary cardinal grammar as well as assigning its value."""
    if value not in (*range(20), *range(20, 100, 10)):
        raise ValueError(f"expected a digit, teen or multiple of ten, got {value}")
    if value in _CARDINALS:
        raise ValueError(f"duplicate ordinary cardinal for {value}")
    word = _word(lemma, syllables=syllables, value=value)
    _CARDINALS[value] = word
    return word


# Citation forms, with full syllables in seven, eleven, etc.
NEGATIVE = _word("negative", syllables=3)
MINUS = _word("minus", syllables=2)
AND = _word("and", syllables=1)
A = _word("a", syllables=1)
HALF = _word("half", syllables=1)

DOZEN = _word("dozen", syllables=2, group=12)
SCORE = _word("score", syllables=1, group=20)
GROSS = _word("gross", syllables=1, group=144)
MYRIAD = _word("myriad", syllables=3, group=10_000, plural="myriads")
HUNDRED = _word("hundred", syllables=2, scale=100)
THOUSAND = _word("thousand", syllables=2, scale=1000)

ZERO = _cardinal("zero", syllables=2, value=0)
NIL = _word("nil", syllables=1, value=0)
OH = _word("oh", syllables=1, digit="0")
ONE = _cardinal("one", syllables=1, value=1)
TWO = _cardinal("two", syllables=1, value=2)
THREE = _cardinal("three", syllables=1, value=3)
FOUR = _cardinal("four", syllables=1, value=4)
FIVE = _cardinal("five", syllables=1, value=5)
SIX = _cardinal("six", syllables=1, value=6)
SEVEN = _cardinal("seven", syllables=2, value=7)
EIGHT = _cardinal("eight", syllables=1, value=8)
NINE = _cardinal("nine", syllables=1, value=9)

TEN = _cardinal("ten", syllables=1, value=10)
ELEVEN = _cardinal("eleven", syllables=3, value=11)
TWELVE = _cardinal("twelve", syllables=1, value=12)
THIRTEEN = _cardinal("thirteen", syllables=2, value=13)
FOURTEEN = _cardinal("fourteen", syllables=2, value=14)
FIFTEEN = _cardinal("fifteen", syllables=2, value=15)
SIXTEEN = _cardinal("sixteen", syllables=2, value=16)
SEVENTEEN = _cardinal("seventeen", syllables=3, value=17)
EIGHTEEN = _cardinal("eighteen", syllables=2, value=18)
NINETEEN = _cardinal("nineteen", syllables=2, value=19)

TWENTY = _cardinal("twenty", syllables=2, value=20)
THIRTY = _cardinal("thirty", syllables=2, value=30)
FORTY = _cardinal("forty", syllables=2, value=40)
FIFTY = _cardinal("fifty", syllables=2, value=50)
SIXTY = _cardinal("sixty", syllables=2, value=60)
SEVENTY = _cardinal("seventy", syllables=3, value=70)
EIGHTY = _cardinal("eighty", syllables=2, value=80)
NINETY = _cardinal("ninety", syllables=2, value=90)

DIGIT_WORDS = tuple(_CARDINALS[n] for n in range(10))
TEEN_WORDS = tuple(_CARDINALS[n] for n in range(10, 20))
TENS_WORDS = tuple(_CARDINALS[n] for n in range(20, 100, 10))
DIGITS = dict(enumerate(DIGIT_WORDS))
TEENS = dict(enumerate(TEEN_WORDS))
TENS = dict(enumerate(TENS_WORDS, start=2))
CARDINAL_WORDS = (*DIGIT_WORDS, *TEEN_WORDS, *TENS_WORDS)
STANDALONE_WORDS = VALUES.keys() - set(CARDINAL_WORDS)
DIGIT_NAMES = {str(n): word for n, word in enumerate(DIGIT_WORDS)} | _DIGIT_NAMES
COUNTING_HEADS = tuple(GROUP_HEADS.values())
GROUP_SIZES = {word: n for n, word in GROUP_HEADS.items()}
SCORE_REMAINDERS = (*DIGIT_WORDS[1:], *TEEN_WORDS)

# Both scale endings have the same syllable count for a given prefix.
_SCALE_PREFIXES = (
    ("m", 2), ("b", 2), ("tr", 2), ("quadr", 3), ("quint", 3), ("sext", 3),
    ("sept", 3), ("oct", 3), ("non", 3), ("dec", 3), ("undec", 4), ("duodec", 5),
)
SCALE_PREFIXES = {i: prefix for i, (prefix, _) in enumerate(_SCALE_PREFIXES, 1)}
_COUNTS.update({Lexeme(prefix + ending): n for prefix, n in _SCALE_PREFIXES for ending in ("illion", "illiard")})


def syllables(word: Lexeme, overrides: Optional[Mapping[str, int]] = None) -> int:
    """Look up a pronunciation, allowing a speaker to supply their own counts."""
    if overrides is not None and word.lemma in overrides:
        return _count(overrides[word.lemma])
    try:
        return _COUNTS[word]
    except KeyError:
        raise ValueError(f"unknown syllable count for {word.lemma!r}") from None
