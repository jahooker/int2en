"""Agreement, inflection and spelling of Spanish phrases."""

from dataclasses import dataclass

from .lexicon import (
    AND,
    GENDERS,
    MIL,
    NEGATIVO,
    ONE,
    Lexeme,
    maybe_apocopate,
    syllables,
)
from .scales import PLURALS
from .syntax import LexicalTree, NegativePhrase, NumeralPhrase, TensCompound


@dataclass(frozen=True)
class Occurrence:
    """A lexeme with the local context needed to inflect it."""

    lexeme: Lexeme
    gender: str = "standalone"
    continuing: bool = False
    plural: bool = False


def linearise(tree: LexicalTree, *, gender: str = "standalone") -> tuple[Occurrence, ...]:
    """Supply y and determine agreement locally for each pre-head dependent."""
    match tree:
        case Lexeme():
            return (Occurrence(tree, gender),)
        case NegativePhrase(marker, complement):
            words = linearise(complement, gender=gender)
            if marker == NEGATIVO:
                return (*words, Occurrence(marker, gender))
            return (Occurrence(marker), *words)
        case TensCompound(tens, units):
            return (Occurrence(tens), Occurrence(AND), Occurrence(units, gender))
        case NumeralPhrase(pre_head, head, post_head):
            if pre_head is None:
                phrase = (Occurrence(head, gender, continuing=post_head is not None),)
            else:
                # Feminine agreement passes through mil, but millón is masculine.
                agreement = "feminine" if head == MIL and gender == "feminine" else "masculine"
                prefix = linearise(pre_head, gender=agreement)
                plural = pre_head != ONE and (head.plural_form is not None or head in PLURALS)
                phrase = (*prefix, Occurrence(head, plural=plural))
            if post_head is None:
                return phrase
            return (*phrase, *linearise(post_head, gender=gender))
        case _:
            raise TypeError("expected a Spanish lexical tree")


def lexeme_count(phrase: LexicalTree) -> int:
    """Count ordered lexemes, including y and any sign marker."""
    return len(linearise(phrase))


@dataclass(frozen=True)
class WordForm:
    lexeme: Lexeme
    form: str
    reason: str = ""


def inflect_one(item: Occurrence) -> WordForm:
    """Select the form licensed by this occurrence, also used to index parses."""
    lexeme = item.lexeme
    lemma = lexeme.lemma
    if item.plural:
        return WordForm(lexeme, lexeme.plural_form or PLURALS[lexeme], "plural scale noun")
    if lemma == "ciento" and not item.continuing:
        return WordForm(lexeme, "cien", "exact hundred")
    if item.gender == "masculine" and lemma.endswith("uno"):
        return WordForm(lexeme, maybe_apocopate(lemma), "apocope before a masculine noun or mil")
    if item.gender == "feminine":
        if lexeme == NEGATIVO:
            return WordForm(lexeme, "negativa", "feminine agreement")
        if lemma.endswith("uno"):
            return WordForm(lexeme, lemma[:-1] + "a", "feminine agreement")
        if lemma.endswith("ientos"):
            return WordForm(lexeme, lemma[:-2] + "as", "feminine agreement")
    return WordForm(lexeme, lemma)


def inflect(occurrences: tuple[Occurrence, ...]) -> tuple[WordForm, ...]:
    return tuple(inflect_one(item) for item in occurrences)


def syllable_count(phrase: LexicalTree, *, gender: str = "standalone") -> int:
    """Count syllables after apocope, agreement and pluralisation."""
    return sum(syllables(word.form) for word in inflect(linearise(phrase, gender=gender)))


def orthography(words: tuple[WordForm, ...]) -> str:
    return " ".join(word.form for word in words)


def realise(phrase: LexicalTree, *, gender: str = "standalone") -> str:
    """Write a phrase without assigning it a numerical interpretation."""
    if gender not in GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")
    return orthography(inflect(linearise(phrase, gender=gender)))


def render(phrase: LexicalTree, *, gender: str) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
    words = inflect(linearise(phrase, gender=gender))
    changes = tuple(f"{w.lexeme.lemma} → {w.form} ({w.reason})" for w in words if w.reason)
    return tuple(w.lexeme.lemma for w in words), orthography(words), changes
