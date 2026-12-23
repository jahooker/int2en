"""British English. Match whole subtrees before visiting their children."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace

from clitics import Ordinal
from int2en import Cardinal, ShortScale, Writer

from .analysis import Analysis, prepare
from .expressions import Add, Atom, Expr, Mul, Neg, compose, evaluate

MINUS = "negative"
SCALE = ShortScale.vocabulary()
EN = (10, *sorted(SCALE))

# Keep the existing stem and suffix rules in one place. A single word can
# cover several nodes, e.g. Add(Mul(1, 10), 1) is 'eleven'.
LEXICON = {
    **{Atom(n): forms[Cardinal] for n, forms in Writer._0_to_9.items()},
    **{compose(10 + n, EN): forms[Cardinal] for n, forms in Writer._10_to_19.items()},
    **{compose(n * 10, EN): word for n, word in Writer.tens.items()},
}


@dataclass(frozen=True)
class Word:
    lemma: str
    separator: str = " "


def lexicalise(tree: Expr, *, inverted: bool = False) -> Iterator[Word]:
    """Yield words in reading order, optionally with 'one and twenty'."""
    if tree in LEXICON:
        yield Word(LEXICON[tree])
        return
    match tree:
        case Neg(x):
            yield Word(MINUS)
            yield from lexicalise(x, inverted=inverted)
        case Add(Mul(_, Atom(10)) as tens, ones):
            if inverted:
                yield from lexicalise(ones)
                yield Word("and")
                yield from lexicalise(tens)
            else:
                yield from lexicalise(tens)
                yield Word(LEXICON[ones], "-")
        case Add(product, rest):
            yield from lexicalise(product, inverted=inverted)
            if evaluate(rest) < 100:
                yield Word("and")
            yield from lexicalise(rest, inverted=inverted)
        case Mul(q, Atom(unit)):
            yield from lexicalise(q, inverted=inverted)
            yield Word(SCALE[unit])
        case _:
            raise ValueError("unrecognised English constituent")


def ordinal_form(lemma: str) -> str:
    return "zeroth" if lemma == "zero" else ((lemma,) + Ordinal())[0]


def analyse(source: int | Expr, *, ordinal: bool = False,
            inverted: bool = False) -> Analysis:
    if not isinstance(ordinal, bool) or not isinstance(inverted, bool):
        raise TypeError("ordinal and inverted must be booleans")
    if inverted and ordinal:
        raise ValueError("inverted order is supported for cardinals only")
    tree = prepare(source, EN, max(EN) * 1000, allow_hundreds=True)
    words = tuple(lexicalise(tree, inverted=inverted))
    lemmas = tuple(word.lemma for word in words)
    changes = ()
    if ordinal:
        # Attach the existing ordinal clitic to the last lexical head only.
        last = words[-1]
        form = ordinal_form(last.lemma)
        changes = (f"{last.lemma} → {form} (ordinal)",)
        words = (*words[:-1], replace(last, lemma=form))
    text = "".join(word.separator + word.lemma for word in words).lstrip()
    return Analysis(tree, lemmas, text, changes)
