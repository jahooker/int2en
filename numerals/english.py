"""British English numeral phrases, word order, inflection and spelling."""

from __future__ import annotations

from dataclasses import dataclass

from clitics import Ordinal
from int2en import Cardinal, ShortScale, Writer

from .analysis import Analysis, prepare
from .expressions import Add, Atom, Expr, Mul, Neg, compose


@dataclass(frozen=True)
class Lexeme:
    lemma: str


@dataclass(frozen=True)
class TensCompound:
    """The two lexemes in both 'twenty-one' and 'one and twenty'."""

    tens: Lexeme
    units: Lexeme


@dataclass(frozen=True)
class NumeralPhrase:
    """In 'five hundred and six', the head is hundred and the tail is six."""

    coefficient: UnsignedNumeral
    head: Lexeme
    tail: UnsignedNumeral | None = None


UnsignedNumeral = Lexeme | TensCompound | NumeralPhrase


@dataclass(frozen=True)
class NegativePhrase:
    marker: Lexeme
    complement: UnsignedNumeral


LexicalTree = UnsignedNumeral | NegativePhrase


@dataclass(frozen=True, kw_only=True)
class EnglishAnalysis(Analysis):
    lexical_tree: LexicalTree


MINUS = Lexeme("negative")
AND = Lexeme("and")
SCALE = {n: Lexeme(name) for n, name in ShortScale.vocabulary().items()}
EN = (10, *sorted(SCALE))

# A single lexeme can cover several nodes, e.g. (1 × 10) + 1 is ELEVEN.
DIGITS = {n: Lexeme(forms[Cardinal]) for n, forms in Writer._0_to_9.items()}
TENS = {n: Lexeme(word) for n, word in Writer.tens.items() if n >= 2}
LEXICON = {
    **{Atom(n): digit for n, digit in DIGITS.items()},
    **{compose(10 + n, EN): Lexeme(forms[Cardinal]) for n, forms in Writer._10_to_19.items()},
    **{compose(n * 10, EN): tens for n, tens in TENS.items()},
}


def lexicalise(tree: Expr) -> LexicalTree:
    """Select a lexical tree before choosing word order or inflection."""
    if isinstance(tree, Neg):
        return NegativePhrase(MINUS, _magnitude(tree.operand))
    return _magnitude(tree)


def _magnitude(tree: Expr) -> UnsignedNumeral:
    """Match a whole constituent before descending into its children."""
    if tree in LEXICON:
        return LEXICON[tree]
    match tree:
        case Add(Mul(_, Atom(10)) as tens, ones):
            return TensCompound(LEXICON[tens], LEXICON[ones])
        case Add(Mul(q, Atom(unit)), rest):
            return NumeralPhrase(_magnitude(q), SCALE[unit], _magnitude(rest))
        case Mul(q, Atom(unit)):
            return NumeralPhrase(_magnitude(q), SCALE[unit])
        case _:
            raise ValueError("unrecognised English constituent")


def linearise(tree: LexicalTree, *, inverted: bool = False) -> tuple[Lexeme, ...]:
    """Order the lexemes and supply conjunctions from the phrase structure."""
    match tree:
        case Lexeme():
            return (tree,)
        case NegativePhrase(marker, complement):
            return (marker, *linearise(complement, inverted=inverted))
        case TensCompound(tens, units):
            return (units, AND, tens) if inverted else (tens, units)
        case NumeralPhrase(coefficient, head, tail):
            phrase = (*linearise(coefficient, inverted=inverted), head)
            if tail is None:
                return phrase
            # 'one thousand and five', but 'one thousand five hundred'.
            if isinstance(tail, (Lexeme, TensCompound)):
                phrase += (AND,)
            return (*phrase, *linearise(tail, inverted=inverted))
        case _:
            raise TypeError("expected an English lexical tree")


def ordinal_form(lemma: str) -> str:
    return "zeroth" if lemma == "zero" else ((lemma,) + Ordinal())[0]


@dataclass(frozen=True)
class WordForm:
    lexeme: Lexeme
    form: str


def inflect(lexemes: tuple[Lexeme, ...], *, ordinal: bool = False) -> tuple[WordForm, ...]:
    """Only the last lexeme of an ordinal takes ordinal morphology."""
    forms = [WordForm(item, item.lemma) for item in lexemes]
    if ordinal:
        last = lexemes[-1]
        forms[-1] = WordForm(last, ordinal_form(last.lemma))
    return tuple(forms)


def orthography(words: tuple[WordForm, ...]) -> str:
    """Hyphenate adjacent tens and units, including inflected units."""
    pieces = []
    for i, word in enumerate(words):
        if i:
            compound = words[i - 1].lexeme in TENS.values() and word.lexeme in DIGITS.values()
            pieces.append("-" if compound else " ")
        pieces.append(word.form)
    return "".join(pieces)


def analyse(source: int | Expr, *, ordinal: bool = False,
            inverted: bool = False) -> EnglishAnalysis:
    if not isinstance(ordinal, bool) or not isinstance(inverted, bool):
        raise TypeError("ordinal and inverted must be booleans")
    if inverted and ordinal:
        raise ValueError("inverted order is supported for cardinals only")
    tree = prepare(source, EN, max(EN) * 1000, allow_hundreds=True)
    lexical_tree = lexicalise(tree)
    lexemes = linearise(lexical_tree, inverted=inverted)
    words = inflect(lexemes, ordinal=ordinal)
    changes = ()
    if ordinal:
        last = words[-1]
        changes = (f"{last.lexeme.lemma} → {last.form} (ordinal)",)
    return EnglishAnalysis(tree, tuple(item.lemma for item in lexemes),
                           orthography(words), changes, lexical_tree=lexical_tree)
