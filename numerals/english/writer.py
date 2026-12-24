"""Configurable English number writing using the shared numeral grammar."""

import sys
from collections.abc import Generator, Iterable
from operator import index
from typing import ClassVar, Optional

from ..analysis import prepare
from ..expressions import Expr, compose_by
from ..preferences import Preference, select
from ..reading import (
    CardinalReading,
    DigitReading,
    Reading,
    ReadingPreference,
    SequenceReading,
    bunches as _bunches,
    digit_reading,
    grouped_reading,
)
from ..scales import Scale, ShortScale
from . import grammar

Source = int | Expr | str | Reading
Result = grammar.EnglishAnalysis | grammar.ReadingAnalysis
Vocabularies = dict[Expr, dict[int, grammar.Lexeme]]

Cardinal, Ordinal = 0, 1


def syndeton(parts: Iterable[str], *,
             comma: bool = True, oxford: bool = False) -> Generator[str, None, None]:
    parts = list(parts)
    assert all(isinstance(part, str) for part in parts), parts

    if len(parts) > 2:
        sep = ',' if comma else ''
        *init, last = parts
        if oxford:
            yield from (*(part + sep for part in init), 'and', last)
            return
        *init, erelast = init
        yield from (*(part + sep for part in init), erelast, 'and', last)
        return

    if len(parts) == 2:
        *init, last = parts
        yield from (*init, 'and', last)
        return

    yield from parts


def asyndeton(parts: Iterable[str], *, comma: bool = False) -> Generator[str, None, None]:
    if comma:
        *init, last = parts
        yield from (*(part + ',' for part in init), last)
        return
    yield from parts


def polysyndeton(parts: Iterable[str]) -> Generator[str, None, None]:
    head, *tail = parts
    yield head
    for part in tail:
        yield 'and'
        yield part


def negative(x: str) -> str:
    ''' -1 -> 'negative one'
    '''
    return f'negative {x}'


def minus(x: str) -> str:
    ''' -1 -> 'minus one'
    '''
    return f'minus {x}'


def nwise_from_back(xs: str | list[str], *, step: int):
    if step <= 0:
        raise ValueError('step must be positive')
    yield from _bunches(xs, step=step, start=len(xs) % step)


class _MissingUnit(ValueError):
    """The writer's scale cannot express this magnitude as a cardinal."""


class Writer:
    """Keep English preferences across calls with different numeral contexts."""

    # Whether to issue a warning when trying to say things like "thousand thousand"
    do_warn: bool = True

    def __init__(self, *,
                 scale: type = ShortScale,
                 inverted: bool = False,
                 two_part_strategy=None,
                 join_strategy=None,
                 negative_strategy=negative,
                 preference: Optional[Preference] = None,
                 reading_preference: Optional[ReadingPreference] = None):
        '''
        `inverted`: Use "one and twenty" for ordinary cardinals.
        With no explicit formatting strategies, use the British grammar.

        `two_part_strategy`: How does this `Writer` express integers
            in terms of a 'tens' component and a 'ones' component?
            e.g. "twenty one" vs "one and twenty"
            Shall return an iterable of strings.

        `join_strategy`: How does this `Writer` join the parts of an expression?
            e.g. "one hundred and eighteen" vs "one hundred eighteen"
            Shall return an iterable of strings.

        `negative_strategy`: How to handle negative numbers.

        `preference`: Rank alternative arithmetic trees before choosing words.

        `reading_preference`: Rank cardinal and sequential year readings.
        '''
        if not isinstance(inverted, bool):
            raise TypeError("inverted must be a boolean")
        if inverted and two_part_strategy is not None:
            raise ValueError("choose either inverted order or a two_part_strategy")
        if preference is not None and not callable(preference):
            raise TypeError("preference must be callable")
        if reading_preference is not None and not callable(reading_preference):
            raise TypeError("reading_preference must be callable")
        self.reading_preference = reading_preference
        self.scale = scale
        self.inverted = inverted
        self.digit_names = self.digit_names.copy()
        self._grouped = two_part_strategy is not None or join_strategy is not None
        if two_part_strategy is None:
            two_part_strategy = Writer.tens_last if inverted else Writer.tens_first
        self.two_part_strategy = two_part_strategy
        self.join_strategy = syndeton if join_strategy is None else join_strategy
        self.negative_strategy = negative_strategy
        self.preference = preference

    def spell(self, source: Source, *, ordinal: bool = False, context: Optional[str] = None) -> str:
        """Write one numeral, choosing its grammatical use at the point of utterance."""
        return self.analyse(source, ordinal=ordinal, context=context).text

    def analyse(self, source: Source, *, ordinal: bool = False, context: Optional[str] = None) -> Result:
        """Choose once, retaining the selected tree and its written realisation."""
        if not isinstance(ordinal, bool):
            raise TypeError("ordinal must be a boolean")
        if ordinal and self.inverted:
            raise ValueError("inverted order is supported for cardinals only")
        if isinstance(source, (str, Reading)) or context not in (None, "number"):
            if ordinal:
                raise ValueError("ordinal requires an ordinary English numeral")
            return self._analyse_reading(source, context)

        vocabularies = {}
        tree = self._choose(source, vocabularies)
        phrase = self._phrase(tree, vocabularies)
        lexemes, text, changes = self._realise(phrase, ordinal=ordinal)
        return grammar.EnglishAnalysis(tree, lexemes, text, changes, lexical_tree=phrase)

    def _realise(self, phrase: grammar.LexicalTree, *, ordinal: bool = False,
                 omit_initial_one: bool = False) -> tuple[tuple[str, ...], str, tuple[str, ...]]:
        """Linearise a single phrase, keeping punctuation local to that phrase."""
        inverted = self.two_part_strategy is Writer.tens_last
        lexemes = grammar.linearise(phrase, inverted=inverted, omit_initial_one=omit_initial_one)
        words = grammar.inflect(lexemes, ordinal=ordinal)
        text = grammar.orthography(words)
        changes = ()
        if ordinal:
            last = words[-1]
            changes = (f"{last.lexeme.lemma} → {last.form} (ordinal)",)
        if self._grouped:
            parts = tuple(self._parts(phrase, omit_initial_one=omit_initial_one))
            if ordinal:
                parts = (*parts[:-1], grammar.ordinal_form(parts[-1], zero="zeroeth"))
            formatted = ' '.join(self.join_strategy(parts))
        elif isinstance(phrase, grammar.NegativePhrase) and self.negative_strategy not in (negative, minus):
            formatted = self.negative_strategy(grammar.orthography(words[1:]))
        else:
            formatted = text
        if formatted != text:
            changes += (f"{text} → {formatted} (writer formatting)",)
        return tuple(word.lemma for word in lexemes), formatted, changes

    def cardinal(self, i: int, *, omit_initial_one: bool = False) -> str:
        """Write an integer, optionally omitting the initial one in 'one hundred'."""
        if not omit_initial_one:
            return self.spell(index(i))
        return self._realise(self.lexicalise(i), omit_initial_one=True)[1]

    def ordinal(self, i: int, *, omit_initial_one: bool = False) -> str:
        """Write an ordinal, optionally omitting the initial one in 'one hundredth'."""
        if not omit_initial_one:
            return self.spell(index(i), ordinal=True)
        return self._realise(self.lexicalise(i), ordinal=True, omit_initial_one=True)[1]

    def bunched(self, i: int | str, *, start: int = 0, step: int = 1) -> str:
        ''' Read an integer or digit string in groups, preserving leading zeros.

            A positive `start` sets the size of the first group. Subsequent
            groups have up to `step` digits. To align from the right, use
            `start = len(digits) % step`, excluding the sign.
        '''
        text = str(i)
        digits = text.removeprefix('-')
        if not digits.isascii() or not digits.isdecimal():
            raise ValueError('expected decimal digits with an optional minus sign')
        vocabularies = {}
        reading = grouped_reading(digits, lambda n: self._choose(n, vocabularies), step=step, start=start)
        words = self._write_reading(reading, vocabularies)
        return self.negative_strategy(words) if text.startswith('-') else words

    def digitwise(self, i: int, step: int = 1) -> str:
        ''' Retain the original positional step and cardinal readings of groups. '''
        groups = _bunches(str(abs(i)), step=step)
        vocabularies = {}
        reading = SequenceReading(tuple(CardinalReading(self._choose(int(g), vocabularies)) for g in groups))
        words = self._write_reading(reading, vocabularies)
        return self.negative_strategy(words) if i < 0 else words

    @staticmethod
    def default_choice_function(scale: Scale, i: int):
        ''' Use the greatest relevant vocabulary item first.
        '''
        vocabulary = scale.relevant_vocabulary(i)
        if not vocabulary:
            raise _MissingUnit(f"no scale unit available for {i}")
        return max(vocabulary.items())

    @staticmethod
    def prefer_hundreds(scale: Scale, i: int):
        '''
        On occasion, one may choose to write
        e.g. 'fifteen hundred' rather than 'one thousand five hundred'.
        '''
        k = 100
        return k, scale.vocabulary()[k]

    def _compose(self, value: int, scale: dict[int, grammar.Lexeme]) -> Expr:
        def split(n: int) -> tuple[int, int, int]:
            if n < 100:
                unit = 10
            else:
                unit, name = self.default_choice_function(self.scale, n)
                scale[unit] = grammar.Lexeme(name)
            q, r = self.divmod(n, unit)
            return q, unit, r

        return compose_by(value, split)

    def _choices(self, value: int, vocabularies: Vocabularies) -> Iterable[Expr]:
        """Keep each expression's scale local to its group and magnitude."""
        if self.scale is ShortScale:
            yield from grammar.decompositions(value)
            return
        scale = {}
        try:
            ordinary = self._compose(value, scale)
        except _MissingUnit:
            # A year can still be read in pairs without a whole cardinal.
            return
        vocabularies[ordinary] = scale
        yield ordinary
        if 1000 <= abs(value) < 10_000:
            hundred = self.scale.relevant_vocabulary(abs(value)).get(100)
            if hundred is not None:
                for tree in grammar.alternatives(ordinary):
                    if tree != ordinary:
                        vocabularies[tree] = scale | {100: grammar.Lexeme(hundred)}
                        yield tree

    def _signed(self, complement: grammar.UnsignedNumeral) -> grammar.NegativePhrase:
        marker = grammar.Lexeme("minus") if self.negative_strategy is minus else grammar.MINUS
        return grammar.NegativePhrase(marker, complement)

    def _phrase(self, tree: Expr, vocabularies: Vocabularies) -> grammar.LexicalTree:
        phrase = grammar.lexicalise(tree, scale=vocabularies.get(tree, grammar.SCALE))
        if isinstance(phrase, grammar.NegativePhrase):
            return self._signed(phrase.complement)
        return phrase

    def _choose(self, value: int | Expr, vocabularies: Vocabularies) -> Expr:
        preference = self.preference
        if self.scale is not ShortScale and isinstance(preference, grammar.FewestLexemes):
            preference = grammar.FewestLexemes(
                lambda tree: self._phrase(tree, vocabularies))
        return prepare(value, lambda n: self._choices(n, vocabularies), preference)

    def lexicalise(self, i: int, *, vocabulary_item_choice_function=None) -> grammar.LexicalTree:
        """Select a lexical tree using this writer's scale and optional initial unit."""
        i = index(i)  # Also accept integer scalars, as used in demo().
        magnitude = abs(i)
        if magnitude >= 100 and vocabulary_item_choice_function is not None:
            # An explicit initial unit takes precedence over speaker preferences.
            scale = {}
            unit, name = vocabulary_item_choice_function(self.scale, magnitude)
            q, r = self.divmod(magnitude, unit)
            coefficient = grammar.lexicalise(self._compose(q, scale), scale=scale)
            tail = grammar.lexicalise(self._compose(r, scale), scale=scale) if r else None
            phrase = grammar.NumeralPhrase(coefficient, grammar.Lexeme(name), tail)
            return self._signed(phrase) if i < 0 else phrase

        vocabularies = {}
        tree = self._choose(i, vocabularies)
        return self._phrase(tree, vocabularies)

    def parts(self, i: int, *,
              omit_initial_one: bool = False,
              vocabulary_item_choice_function=None,
              ) -> Generator[str, None, None]:
        """Yield the groups passed to the joining strategy, e.g. 'one hundred', 'two'."""
        tree = self.lexicalise(i, vocabulary_item_choice_function=vocabulary_item_choice_function)

        yield from self._parts(tree, omit_initial_one=omit_initial_one)

    def _parts(self, tree: grammar.LexicalTree, *, omit_initial_one: bool = False):
        def compound(tens, units):
            return tuple(self.two_part_strategy(tens.lemma, units.lemma if units else None))

        def headed(coefficient, head, _tail):
            if not coefficient:
                return (head.lemma,)
            prefix = ' '.join(self.join_strategy(coefficient))
            return (f'{prefix} {head.lemma}',)

        def signed(_marker, complement):
            return (self.negative_strategy(' '.join(self.join_strategy(complement))),)

        order = grammar.Lineariser[str](
            word=lambda word: (word.lemma,),
            compound=compound,
            negative=signed,
            headed=headed,
        )
        yield from order(tree, omit_initial_one=omit_initial_one)

    def write_digit(self, digit: str) -> str:
        return self.digit_names[digit]

    def _reading_tree(self, reading: Reading, vocabularies: Vocabularies, *,
                      explicit: bool = False) -> grammar.LexicalTree:
        match reading:
            case DigitReading(digit):
                return grammar.Lexeme(self.write_digit(digit))
            case CardinalReading(expression):
                if explicit:
                    self._choose(expression, vocabularies)  # Validate without ranking.
                return self._phrase(expression, vocabularies)
            case SequenceReading(parts):
                return grammar.SequencePhrase(tuple(
                    self._reading_tree(part, vocabularies, explicit=explicit) for part in parts))

    def _analyse_reading(self, source: int | str | Reading, context: Optional[str]) -> grammar.ReadingAnalysis:
        vocabularies = {}

        def trees(n: int):
            # Whole thousands traditionally follow the writer's cardinal preference.
            if (context == "year" and n % 1000 == 0 and self.preference is not None
                    and self.reading_preference is None):
                yield self._choose(n, vocabularies)
            else:
                yield from self._choices(n, vocabularies)

        if isinstance(source, Reading):
            reading = source
            phrase = self._reading_tree(source, vocabularies, explicit=True)
        else:
            ranking = self.reading_preference
            if ranking is None and context == "year":
                ranking = grammar.prefer_year
            reading = select(grammar.readings(source, context=context, decompose=trees), ranking)
            phrase = self._reading_tree(reading, vocabularies)
        groups = [self._realise(part) for part in grammar.segments(phrase)]
        lexemes = tuple(word for words, _, _ in groups for word in words)
        text = " ".join(text for _, text, _ in groups)
        return grammar.ReadingAnalysis(reading, phrase, lexemes, text)

    def _write_reading(self, reading: Reading, vocabularies: Vocabularies) -> str:
        phrase = self._reading_tree(reading, vocabularies)
        return " ".join(self._realise(part)[1] for part in grammar.segments(phrase))

    def phonenumberlike(self, digits: str) -> str:
        return self._write_reading(digit_reading(digits), {}) if digits else ''

    def writeslice(self, digits: str) -> str:
        """Read leading zeros individually, then the remaining cardinal."""
        return self.bunched(digits, step=len(digits)) if digits else ''

    def yearlike(self, i: int) -> str:
        """Rank cardinal and paired readings of a year, e.g. 1901 → nineteen oh one."""
        return self.spell(index(i), context="year")

    def divmod(self, dividend: int, divisor: int) -> tuple[int, int]:
        quotient, remainder = divmod(dividend, divisor)
        if self.do_warn and quotient >= divisor >= 100:
            # We shall then be saying things like "thousand thousand"
            print(f'Overflow: {dividend} = {quotient} × {divisor} + {remainder}')
        return quotient, remainder

    def ordinal_indicator(self, i: int) -> str:
        ''' Given an ordinal numeral `i`, return its ordinal indicator —
            a suffix that indicates that the numeral is to be read as ordinal.
            Numbers ending in 11, 12 or 13 always take `th` (e.g. 112th).
            Otherwise the last digit determines the indicator.

            - `'st'` for numerals whose last digit is `1` (e.g. `'1st'`)
            - `'nd'` for numerals whose last digit is `2` (e.g. `'2nd'`)
            - `'rd'` for numerals whose last digit is `3` (e.g. `'3rd'`)
            - `'th'` for everything else (e.g. `'4th'`)

            https://en.wikipedia.org/wiki/Ordinal_indicator
        '''
        ending = abs(i) % 100
        if 11 <= ending <= 13:
            return 'th'
        match ending % 10:
            case 1: return 'st'
            case 2: return 'nd'
            case 3: return 'rd'
        return 'th'

    # Retain the vocabulary tables for clients that inspect the Writer API.
    _0_to_9: ClassVar = {
        n: {Cardinal: word.lemma, Ordinal: grammar.ordinal_form(word.lemma, zero="zeroeth")}
        for n, word in grammar.DIGITS.items()
    }
    _10_to_19: ClassVar = {
        n: {Cardinal: word.lemma, Ordinal: grammar.ordinal_form(word.lemma)}
        for n, word in grammar.TEENS.items()
    }
    tens = {1: grammar.TEENS[0].lemma, **{n: word.lemma for n, word in grammar.TENS.items()}}
    digit_names = {digit: word.lemma for digit, word in grammar.DIGIT_NAMES.items()}

    def tens_first(tens_part: str, ones_part: Optional[str], *,
                linker: str = '-') -> Generator[str, None, None]:
        ''' Given an integer `i = 10 * q + r`,
            and with `tens_part` and `ones_part` the written forms of `q` and `r` respectively,
            represent `i` with `tens_part` first.
            e.g. 21 -> 'twenty one' / 'twenty-one'
            Returns an iterable of strings.

            `linker`: We may choose to write either e.g. "twenty one" or "twenty-one".

        https://proofed.co.uk/writing-tips/when-to-hyphenate-numbers/

        '''
        if ones_part is None:
            yield tens_part
            return
        yield linker.join((tens_part, ones_part))

    def tens_last(tens_part: str, ones_part: Optional[str]) -> Generator[str, None, None]:
        ''' Given an integer `i = 10 * q + r`,
            and with `tens_part` and `ones_part` the written forms of `q` and `r`, respectively,
            represent `i` with `tens_part` last.
            e.g. 21 -> 'one and twenty'
            Returns an iterable of strings.
        '''
        if ones_part is not None:
            yield ones_part
        yield tens_part


def analyse(source: Source, *, ordinal: bool = False, inverted: bool = False,
            preference: Optional[Preference] = None, context: Optional[str] = None,
            reading_preference: Optional[ReadingPreference] = None) -> Result:
    """Configure a writer for one English utterance."""
    writer = Writer(inverted=inverted, preference=preference, reading_preference=reading_preference)
    if not isinstance(ordinal, bool):
        raise TypeError("ordinal must be a boolean")
    reading = isinstance(source, (str, Reading)) or context not in (None, "number")
    if reading or reading_preference is not None:
        if ordinal or inverted:
            raise ValueError("ordinal and inverted require an ordinary English numeral")
        if preference is not None and not isinstance(source, Reading):
            raise ValueError("use reading_preference to rank readings across constructions")
        if not reading:
            # A one-off reading preference explicitly requests a reading analysis.
            return writer._analyse_reading(source, context)
    return writer.analyse(source, ordinal=ordinal, context=context)


def spell(source: Source, *, ordinal: bool = False, inverted: bool = False,
          preference: Optional[Preference] = None, context: Optional[str] = None,
          reading_preference: Optional[ReadingPreference] = None) -> str:
    """Write an English numeral, digit string or explicit reading."""
    return analyse(source, ordinal=ordinal, inverted=inverted, preference=preference,
                   context=context, reading_preference=reading_preference).text


def demo(n: int = 10):
    import numpy as np

    xs = np.abs(np.random.randn(n) * 1E3).astype(int)

    w = Writer(
        scale=ShortScale,
        two_part_strategy=Writer.tens_first,
        join_strategy=lambda xs: syndeton(xs, comma=True),
        negative_strategy=negative,
    )

    for x in list(xs) + [100, 0, 1904]:
        print(f'{x:,}:   {w.cardinal(x)}\n'
              f'{x:,}:   {" ".join(w.parts(x, vocabulary_item_choice_function=Writer.prefer_hundreds))}\n'
              f'{x  }:   {w.bunched(x, start=1, step=2)}\n'
              f'{x:,}{w.ordinal_indicator(x)}: {w.ordinal(x)}\n', end='')
        try:
            print('As a year:', w.yearlike(x))
        except (ValueError, AssertionError) as err:
            print(err, err.args)
        print()

    print(w.phonenumberlike('07478448148'))
    print(w.bunched('004405'))

    sys.exit()
