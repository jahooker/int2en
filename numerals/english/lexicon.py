"""English lexical identities, independent of their numerical interpretation."""

from dataclasses import dataclass

from .suffixes import teen, ty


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
HUNDRED = Lexeme("hundred")
THOUSAND = Lexeme("thousand")

ZERO, ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE = DIGIT_WORDS = tuple(
    map(Lexeme, "zero one two three four five six seven eight nine".split())
)
TEN, ELEVEN, TWELVE = Lexeme("ten"), Lexeme("eleven"), Lexeme("twelve")
TEEN_WORDS = (TEN, ELEVEN, TWELVE, *(
    Lexeme(root + teen()) for root in ("thir", "four", "five", "six", "seven", "eight", "nine")
))
TENS_WORDS = tuple(
    Lexeme(root + ty()) for root in ("twen", "thir", "for", "five", "six", "seven", "eight", "nine")
)
CARDINAL_WORDS = (*DIGIT_WORDS, *TEEN_WORDS, *TENS_WORDS)
