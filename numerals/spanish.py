"""Spanish long scale, with agreement and apocope local to each constituent."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from int2es import (
    PL,
    SG,
    Scale,
    _0_to_9,
    _10_to_19,
    _20_to_29,
    cientos_compounds,
    maybe_apocopate,
    tens,
)

from .analysis import Analysis, prepare
from .expressions import Add, Atom, Expr, Mul, Neg, compose

MINUS = "menos"
GENDERS = ("standalone", "masculine", "feminine")
SCALE = Scale.vocabulary()
# Default to mil millones. The alternative makes millardo a lexical unit.
ES = (10, *sorted(u for u in SCALE if u != 10**9))
ES_MILLARDO = (10, *sorted(SCALE))

LEXICON = {
    compose(n, ES): word
    for n, word in {
        **_0_to_9,
        **{10 + i: word for i, word in _10_to_19.items()},
        **{20 + i: word for i, word in _20_to_29.items()},
        **{i * 10: word for i, word in tens.items()},
        100: "ciento",
        **{i * 100: word for i, word in cientos_compounds.items()},
    }.items()
}


@dataclass(frozen=True)
class Word:
    lemma: str
    gender: str = "standalone"
    continuing: bool = False
    plural: str | None = None


def lexicalise(tree: Expr, *, gender: str = "standalone",
               continuing: bool = False) -> Iterator[Word]:
    if tree in LEXICON:
        yield Word(LEXICON[tree], gender, continuing)
        return
    match tree:
        case Neg(x):
            yield Word(MINUS)
            yield from lexicalise(x, gender=gender)
        case Add(product, rest):
            yield from lexicalise(product, gender=gender, continuing=True)
            if isinstance(product, Mul) and product.right == Atom(10):
                yield Word("y")
            yield from lexicalise(rest, gender=gender)
        case Mul(q, Atom(1000)):
            if q != Atom(1):
                # Allow veintiuna mil (personas), veintiún mil (libros).
                agreement = "feminine" if gender == "feminine" else "masculine"
                yield from lexicalise(q, gender=agreement)
            yield Word("mil")
        case Mul(q, Atom(unit)):
            # Millón and its relatives are masculine nouns in their own right.
            yield from lexicalise(q, gender="masculine")
            forms = SCALE[unit]
            yield Word(forms[SG], plural=forms[PL] if q != Atom(1) else None)
        case _:
            raise ValueError("unrecognised Spanish constituent")


def inflect(word: Word) -> tuple[str, str]:
    """Return the chosen form and the rule that licensed it."""
    lemma = word.lemma
    if word.plural:
        return word.plural, "plural scale noun"
    if lemma == "ciento" and not word.continuing:
        return "cien", "exact hundred"
    if word.gender == "masculine" and lemma.endswith("uno"):
        return maybe_apocopate(lemma), "apocope before a masculine noun or mil"
    if word.gender == "feminine":
        if lemma.endswith("uno"):
            return lemma[:-1] + "a", "feminine agreement"
        if lemma.endswith("ientos"):
            return lemma[:-2] + "as", "feminine agreement"
    return lemma, ""


def analyse(source: int | Expr, *, gender: str = "standalone",
            millardo: bool = False) -> Analysis:
    if gender not in GENDERS:
        raise ValueError("gender must be standalone, masculine or feminine")
    if not isinstance(millardo, bool):
        raise TypeError("millardo must be a boolean")
    units = ES_MILLARDO if millardo else ES
    tree = prepare(source, units, max(ES) * 10**6)
    words = tuple(lexicalise(tree, gender=gender))
    forms, changes = [], []
    for word in words:
        form, reason = inflect(word)
        forms.append(form)
        if reason:
            changes.append(f"{word.lemma} → {form} ({reason})")
    return Analysis(tree, tuple(w.lemma for w in words), " ".join(forms), tuple(changes))
