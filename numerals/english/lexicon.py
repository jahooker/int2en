"""English lexical identities, independent of their numerical interpretation."""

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


NEGATIVE = Lexeme("negative")
MINUS = Lexeme("minus")
AND = Lexeme("and")
OH = Lexeme("oh")
A = Lexeme("a")
HALF = Lexeme("half")
DOZEN = Lexeme("dozen")
SCORE = Lexeme("score")
GROSS = Lexeme("gross")
MYRIAD = Lexeme("myriad")
COUNTING_HEADS = (DOZEN, SCORE, GROSS, MYRIAD)
PLURALS = {MYRIAD: "myriads"}
HUNDRED = Lexeme("hundred")
THOUSAND = Lexeme("thousand")

ZERO = Lexeme("zero")
ONE = Lexeme("one")
TWO = Lexeme("two")
THREE = Lexeme("three")
FOUR = Lexeme("four")
FIVE = Lexeme("five")
SIX = Lexeme("six")
SEVEN = Lexeme("seven")
EIGHT = Lexeme("eight")
NINE = Lexeme("nine")

TEN = Lexeme("ten")
ELEVEN = Lexeme("eleven")
TWELVE = Lexeme("twelve")
THIRTEEN = Lexeme("thirteen")
FOURTEEN = Lexeme("fourteen")
FIFTEEN = Lexeme("fifteen")
SIXTEEN = Lexeme("sixteen")
SEVENTEEN = Lexeme("seventeen")
EIGHTEEN = Lexeme("eighteen")
NINETEEN = Lexeme("nineteen")

TWENTY = Lexeme("twenty")
THIRTY = Lexeme("thirty")
FORTY = Lexeme("forty")
FIFTY = Lexeme("fifty")
SIXTY = Lexeme("sixty")
SEVENTY = Lexeme("seventy")
EIGHTY = Lexeme("eighty")
NINETY = Lexeme("ninety")

DIGIT_WORDS = (ZERO, ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE)
TEEN_WORDS = (TEN, ELEVEN, TWELVE, THIRTEEN, FOURTEEN, FIFTEEN, SIXTEEN, SEVENTEEN, EIGHTEEN, NINETEEN)
TENS_WORDS = (TWENTY, THIRTY, FORTY, FIFTY, SIXTY, SEVENTY, EIGHTY, NINETY)
CARDINAL_WORDS = (*DIGIT_WORDS, *TEEN_WORDS, *TENS_WORDS)


# Citation forms, with full syllables in seven, eleven, etc.
_SYLLABLES = {
    1: "a and half score gross oh one two three four five six eight nine ten twelve",
    2: ("zero seven minus dozen hundred thousand thirteen fourteen fifteen sixteen eighteen nineteen "
        "twenty thirty forty fifty sixty eighty ninety"),
    3: "negative eleven seventeen seventy myriad",
}
_COUNTS = {word: n for n, words in _SYLLABLES.items() for word in words.split()}
_SCALE_PREFIXES = {
    2: "m b tr",
    3: "quadr quint sext sept oct non dec",
    4: "undec",
    5: "duodec",
}
_COUNTS.update({prefix + ending: n for n, prefixes in _SCALE_PREFIXES.items()
                for prefix in prefixes.split() for ending in ("illion", "illiard")})


def syllables(word: Lexeme, overrides: Optional[Mapping[str, int]] = None) -> int:
    """Look up a pronunciation, allowing a speaker to supply their own counts."""
    if overrides is not None and word.lemma in overrides:
        count = overrides[word.lemma]
        if type(count) is not int or count < 1:
            raise ValueError("a syllable count must be a positive integer")
        return count
    try:
        return _COUNTS[word.lemma]
    except KeyError:
        raise ValueError(f"unknown syllable count for {word.lemma!r}") from None
