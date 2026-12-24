# Numerals

Convert integers to words, [read English digit strings and years](#read-english-digit-strings-and-years)
and inspect how languages construct numerals.
Use the [shared interface](#experiment-with-the-trees) to compare readings,
[parse words back into trees](#parse-words-back-into-trees) to recover their
structure, or use the [individual converters](#individual-converters) for
English years, Spanish cardinals and Japanese counters. Create a
[writer](#writers-and-utterances) to reuse your preferences across calls.

## Supported languages

- English
- Spanish
- Japanese

## Quick start

Use [**Python 3.10 or newer**](#python-version-support) from the repository root.
The converters and tests use only the Python standard library.

```pycon
>>> from numerals import spell
>>> [spell(306, language) for language in ("en", "es", "ja")]
['three hundred and six', 'trescientos seis', 'さんびゃくろく']
>>> spell(306, "ja", kanji=True)
'三百六'

```

To see how each language groups the same digits, run

```sh
python3 -m numerals --explain 21_021
```

```text
en  21,021 = (((2 × 10) + 1) × 1000) + ((2 × 10) + 1)
Lexemes  twenty + one + thousand + and + twenty + one
Result   twenty-one thousand and twenty-one

es  21,021 = (((2 × 10) + 1) × 1000) + ((2 × 10) + 1)
Lexemes  veintiuno + mil + veintiuno
Rule     veintiuno → veintiún (apocope before a masculine noun or mil)
Result   veintiún mil veintiuno

ja  21,021 = (2 × 10000) + ((1 × 1000) + ((2 × 10) + 1))
Lexemes  に + まん + せん + に + じゅう + いち
Kanji    二万千二十一
Reading  にまんせんにじゅういち
```

English and Spanish both use 21 twice. In Spanish only the first occurrence precedes *mil*, so only that one loses its final vowel. Japanese splits off two ten-thousands, leaving 1,021. The thousand is still present in 千.

## Experiment with the trees

Different arithmetic trees can represent the same integer. The generation functions accept integers or explicit expressions. The following examples also run with `python3 -m doctest README.md`.

```pycon
>>> from numerals import EN, ES, JA, Atom, Add, Mul, Neg
>>> from numerals import compose, evaluate, regroup, as_hundreds, analyse, spell
>>> x = compose(21_021, EN)
>>> x == compose(21_021, ES)
True
>>> y = regroup(x, JA)
>>> x == y
False
>>> evaluate(x) == evaluate(y) == 21_021
True
>>> spell(x, "es")
'veintiún mil veintiuno'
>>> spell(y, "ja", kanji=True)
'二万千二十一'
>>> spell(Neg(y), "ja")
'まいなすにまんせんにじゅういち'

```

The three languages share the same tree for eleven. A dictionary entry can cover a whole constituent. English and Spanish select a single word, while Japanese expresses the ten and the final one separately.

```pycon
>>> eleven = Add(Mul(Atom(1), Atom(10)), Atom(1))
>>> [analyse(eleven, lang).lexemes for lang in ("en", "es", "ja")]
[('eleven',), ('once',), ('じゅう', 'いち')]

```

Even within one language, a change of factorisation can produce a paraphrase.

```pycon
>>> a = compose(1500, EN)
>>> b = as_hundreds(a)
>>> evaluate(a) == evaluate(b) and a != b
True
>>> spell(a, "en"), spell(b, "en")
('one thousand five hundred', 'fifteen hundred')

```

### Choose a decomposition

The grammar defines the possibilities. A speaker can rank them.
`compose(n, units)` builds one arithmetic tree using the largest available
unit at each step. `decompositions(n, language)` yields the distinct trees
the grammar accepts, starting with its usual reading.

```pycon
>>> from numerals import decompositions, formula, select, spell
>>> for tree in decompositions(1500, "en"):
...     print(formula(tree), "→", spell(tree, "en"))
(1 × 1000) + (5 × 100) → one thousand five hundred
((1 × 10) + 5) × 100 → fifteen hundred
>>> [spell(t, "es") for t in decompositions(10**9, "es")]
['mil millones', 'un millardo']
>>> [spell(t, "ja", kanji=True) for t in decompositions(1500, "ja")]
['千五百']

```

English offers the hundreds alternative for a whole four-digit magnitude,
including negative numbers. For 2,000 the grammar licenses both *two
thousand* and *twenty hundred*. The first is the default. A speaker can
avoid the second without excluding it from the grammar.

Spanish offers both scale inventories when
using *millardo* changes the tree. An explicit `millardo=True` or
`millardo=False` restricts generation and parsing to that inventory.
Japanese has one decomposition per integer. Counter readings are chosen
later, during lexicalisation.

`select` takes the first tree by default. If there are alternatives and
you supply a scoring function, the highest score wins. Ties go to the
first tree with that score. You can pass the same function to `analyse`
or `spell` when starting from an integer.

```pycon
>>> from numerals import prefer_hundreds, prefer_largest_unit, prefer_fewest_lexemes
>>> chosen = select(decompositions(1500, "en"), prefer_hundreds)
>>> spell(chosen, "en")
'fifteen hundred'
>>> spell(-1501, "en", preference=prefer_hundreds, ordinal=True)
'negative fifteen hundred and first'
>>> spell(10**9, "es", preference=prefer_largest_unit)
'un millardo'
>>> spell(1521, "en", preference=prefer_fewest_lexemes("en"))
'fifteen hundred and twenty-one'

```

`prefer_largest_unit` scores the leading unit. `prefer_fewest_lexemes`
counts the ordered lexemes in the ordinary cardinal reading, including
conjunctions. A speaker can also supply a function of their own. For
example, this speaker counts in hundreds for years before 2000.

```pycon
>>> def year_preference(tree):
...     return prefer_hundreds(tree) if evaluate(tree) < 2000 else prefer_largest_unit(tree)
>>> [spell(n, "en", preference=year_preference) for n in (1900, 2000)]
['nineteen hundred', 'two thousand']
>>> spell(chosen, "en", preference=prefer_largest_unit)
'fifteen hundred'

```

An explicit tree bypasses scoring. The grammar checks that it is one of
the admissible decompositions and preserves it, including when it came
from `parse`. An incompatible tree raises `ValueError`. Use
`regroup(tree, JA)` to request a new Japanese factorisation explicitly.

### Read English digit strings and years

An integer supplies a value. A digit string also preserves the positions
of zeros. In English, an integer defaults to a cardinal and a string to
individual digits. Use `context="pairs"` to take groups of two from the
left. Each group keeps its leading zeros and reads any remaining digits
as a cardinal.

```pycon
>>> from numerals import analyse, digits, readings, spell
>>> spell(2012, "en")
'two thousand and twelve'
>>> spell("2012", "en", context="digits")
'two oh one two'
>>> spell("2012", "en", context="pairs")
'twenty twelve'
>>> spell("004405", "en", context="pairs")
'oh oh forty-four oh five'
>>> result = analyse("1901", "en", context="pairs")
>>> result.text, digits(result.reading)
('nineteen oh one', '1901')

```

The [reading tree](numerals/reading.py) records how the digits are grouped.
`Reading = Expr | Concat`. An arithmetic expression is already a reading.
`Concat` joins at least two unsigned readings without flattening nested
groups. In *nineteen oh one* the first group is the cardinal 19 and the
second joins 0 and 1. The helper `concat(*parts)` returns a single part
unchanged, which lets the same grouping rule handle short inputs.

```pycon
>>> from numerals import Atom, Concat, Expr, concat
>>> result.reading == Concat((compose(19, EN), Concat((Atom(0), Atom(1)))))
True
>>> result.lexemes
('nineteen', 'oh', 'one')
>>> concat(Atom(1))
Atom(value=1)
>>> next(readings("21", "en", context="pairs")) == compose(21, EN)
True

```

The grammar chooses a pronunciation during lexicalisation. A lone
`Atom(0)` is *zero* in ordinary numbers and years, and *oh* in digit
strings and pairs. A zero group within a concatenation is also *oh*,
including in years such as 1901. This rule leaves the internal structure
of arithmetic expressions alone.

```pycon
>>> [spell(Atom(0), "en", context=c) for c in ("number", "year", "digits", "pairs")]
['zero', 'zero', 'oh', 'oh']
>>> spell(concat(Atom(0), Atom(1)), "en")
'oh one'

```

A year can be read in several ways. `readings` offers the arithmetic
decompositions first, followed by the grouping into pairs from the right.
In *twenty twelve*, 20 and 12 are adjacent cardinals. Their decimal
representations concatenate to give `"2012"`.

```pycon
>>> for reading in readings(2012, "en", context="year"):
...     print(spell(reading, "en"))
two thousand and twelve
twenty hundred and twelve
twenty twelve
>>> [spell(n, "en", context="year") for n in (101, 1900, 1901, 2000, 2012)]
['one oh one', 'nineteen hundred', 'nineteen oh one', 'two thousand', 'twenty twelve']

```

The default `prefer_year` follows `Writer.yearlike()`. Supply
`reading_preference` to rank whole readings, or select one explicitly.
Higher scores win and ties preserve the order above. The original
`preference` option still ranks arithmetic trees.

```pycon
>>> from numerals import prefer_sequence, select
>>> spell(2000, "en", context="year", reading_preference=prefer_sequence)
'twenty oh oh'
>>> def prefer_cardinals(reading):
...     return int(isinstance(reading, Expr))
>>> chosen_year = select(readings(2012, "en", context="year"), prefer_cardinals)
>>> spell(chosen_year, "en")
'two thousand and twelve'

```

The three contexts accept unsigned integers or nonempty strings of ASCII
digits. Years take at most four digits. A padded year such as `"0012"`
has only a grouped reading because a single cardinal would lose the zeros.
`analyse` exposes `.reading`, `.digits` and `.lexical_tree` for these contexts.
An explicit `Expr` on its own gives an ordinary analysis with `.tree`.
Use `english.Writer().analyse_reading(expr)` for a uniform `ReadingAnalysis`
even when the reading is an ordinary cardinal.
`digits()` recovers the input from a reading tree. To go from words back
to a reading tree, use [`parse_reading`](#parse-english-readings).

```sh
python3 -m numerals -l en --context pairs 004405
python3 -m numerals -l en --context year --explain 1901 2012
```

### Inspect an English numeral phrase

Ordinary English numeral analyses expose two trees. `.tree` records the arithmetic.
`.lexical_tree` records the English constituents, with a `Lexeme` at each
leaf. A single lexeme can cover an entire arithmetic expression, as in
*eleven*. A scale word such as *hundred* heads a `NumeralPhrase`.

```pycon
>>> from numerals import EN, analyse, compose, english
>>> english.lexicalise(compose(11, EN))
Lexeme(lemma='eleven')
>>> phrase = analyse(121, "en").lexical_tree
>>> phrase.coefficient, phrase.head
(Lexeme(lemma='one'), Lexeme(lemma='hundred'))
>>> phrase.tail
TensCompound(tens=Lexeme(lemma='twenty'), units=Lexeme(lemma='one'))

```

The same tens compound can give *twenty-one*, *one and twenty* or
*twenty-first*. Linearisation chooses the order and supplies *and*.
Inflection selects the final word form. Orthography supplies spaces and
hyphens.

```pycon
>>> compound = phrase.tail
>>> lexemes = english.linearise(compound)
>>> lexemes
(Lexeme(lemma='twenty'), Lexeme(lemma='one'))
>>> english.linearise(compound, inverted=True)
(Lexeme(lemma='one'), Lexeme(lemma='and'), Lexeme(lemma='twenty'))
>>> forms = english.inflect(lexemes, ordinal=True)
>>> forms[-1]
WordForm(lexeme=Lexeme(lemma='one'), form='first')
>>> english.orthography(forms)
'twenty-first'

```

For the complete reading, use `spell(121, "en", ordinal=True)`. The
`.lexemes` attribute of an analysis still gives the ordered lemmas as
strings. Use `.lexical_tree` to inspect their roles before ordering.

### Inspect a Spanish numeral phrase

In *veintiún mil veintiuno*, the coefficient of *mil* and the tail are
the same lexeme. Linearisation records the local agreement of each
occurrence. Inflection then shortens the first *veintiuno* to *veintiún*.

```pycon
>>> from numerals import spanish
>>> phrase = analyse(21_021, "es").lexical_tree
>>> phrase.coefficient, phrase.head, phrase.tail
(Lexeme(lemma='veintiuno'), Lexeme(lemma='mil'), Lexeme(lemma='veintiuno'))
>>> items = spanish.linearise(phrase)
>>> items[0].gender, items[2].gender
('masculine', 'standalone')
>>> spanish.orthography(spanish.inflect(items))
'veintiún mil veintiuno'
>>> feminine = spanish.linearise(phrase, gender="feminine")
>>> spanish.orthography(spanish.inflect(feminine))
'veintiuna mil veintiuna'

```

In *treinta y uno*, linearisation supplies *y* between the two parts of a
`TensCompound`. In *quinientos treinta y uno*, the single lexeme
*quinientos* heads the phrase. Like bare *mil*, it has no separate
coefficient.

```pycon
>>> phrase = analyse(531, "es").lexical_tree
>>> phrase.coefficient, phrase.head
(None, Lexeme(lemma='quinientos'))
>>> phrase.tail
TensCompound(tens=Lexeme(lemma='treinta'), units=Lexeme(lemma='uno'))
>>> tuple(item.lexeme.lemma for item in spanish.linearise(phrase.tail))
('treinta', 'y', 'uno')

```

### Inspect a Japanese counter phrase

The age readings for 20 and 21 have different lexical structures.
二十歳 (*はたち*) is a single lexeme. 二十一歳 combines a numeral with
the counter 歳 in a `CounterPhrase`.

```pycon
>>> from numerals import JA, analyse, compose, japanese
>>> japanese.lexicalise(compose(20, JA), context="age")
Lexeme(kanji='二十歳', kana='はたち')
>>> phrase = analyse(21, "ja", context="age").lexical_tree
>>> phrase.numeral == japanese.lexicalise(compose(21, JA))
True
>>> phrase.numeral.tail, phrase.counter
(Lexeme(kanji='一', kana='いち'), Lexeme(kanji='歳', kana='さい'))

```

Linearisation places 一 next to 歳. The sound rule changes いち to
いっ before さい. The spelling and the reading both come from the same
ordered lexemes.

```pycon
>>> words = japanese.linearise(phrase)
>>> tuple(word.kana for word in words)
('に', 'じゅう', 'いち', 'さい')
>>> japanese.orthography(words)
'二十一歳'
>>> japanese.realise(words).hiragana
'にじゅういっさい'

```

## Parse words back into trees

Use `--parse` with a language and one or more complete expressions. Quote each expression containing spaces.

```sh
python3 -m numerals --parse -l en "fifteen hundred" "one thousand five hundred"
```

```text
1500 = ((1 × 10) + 5) × 100
1500 = (1 × 1000) + (5 × 100)
```

The first speaker counts hundreds. The second adds five hundreds to one thousand. Both expressions denote 1,500, so converting to an integer and calling `compose` would lose the speaker's choice. `parse` returns an immutable expression. Call `evaluate` when you want its value.

```pycon
>>> from numerals import parse, parse_all, ParseError, formula
>>> hundreds = parse("fifteen hundred", "en")
>>> thousands = parse("one thousand five hundred", "en")
>>> hundreds == as_hundreds(thousands)
True
>>> evaluate(hundreds) == evaluate(thousands) == 1500
True
>>> spell(hundreds, "en")
'fifteen hundred'
>>> formula(parse("mil millones", "es"))
'(1 × 1000) × 1000000'
>>> formula(parse("un millardo", "es"))
'1 × 1000000000'

```

The distinction between structure and pronunciation matters in the other direction too. A single spelling can have two readings. Japanese 十 can express ordinary ten or ten things. Both readings have the same arithmetic tree.

```pycon
>>> [a.hiragana for a in parse_all("十", "ja")]
['じゅう', 'とお']
>>> parse("十", "ja")
Mul(left=Atom(value=1), right=Atom(value=10))
>>> [a.hiragana for a in parse_all("十", "ja", context="things")]
['とお']
>>> a, = parse_all("さんぜんろっぴゃくはち", "ja")
>>> a.value, a.kanji, a.lexemes
(3608, '三千六百八', ('さん', 'せん', 'ろく', 'ひゃく', 'はち'))

```

- `parse_all` returns a tuple of distinct [analyses](numerals/analysis.py). Identical analyses collapse to one, as when Spanish *dos* gives no clue to gender. Use `--explain` to see every analysis on the command line.
- `parse` requires exactly one distinct tree. If the analyses disagree on structure, it raises `AmbiguousNumeralError` with the alternatives in `.analyses`. Equal values alone cannot resolve that disagreement.
- If no reading fits, `parse_all` returns `()` and `parse` raises `ParseError`, a subclass of `ValueError`. Invalid options raise errors even when using `parse_all`.

Omitted options are inferred. Supply the same options as for `spell` to narrow the search. A tree records arithmetic, so pass the grammatical options again to reproduce a particular form, or use the analysis's `.text`.

```pycon
>>> tree = parse("negative twenty-first", "en")
>>> spell(tree, "en", ordinal=True)
'negative twenty-first'
>>> parse("one and twenty", "en") == parse("twenty-one", "en")
True
>>> parse("veintiún mil veintiuno", "es") == compose(21_021, ES)
True
>>> parse_all("veintiuna", "es", gender="masculine")
()
>>> parse_all("one hundred five", "en")
()
>>> parse_all("さんせん", "ja")
()
>>> parse("uno millón", "es")
Traceback (most recent call last):
    ...
numerals.parsing.ParseError: invalid es numeral for the requested grammar: 'uno millón'

```

```sh
python3 -m numerals --parse -l es --explain "veintiún mil veintiuno"
python3 -m numerals --parse -l ja --explain 十
python3 -m numerals --parse -l ja --context age はたち 二十一歳
```

### Parse English readings

`parse` always returns an arithmetic expression. Use `parse_reading` when
you need the grouping of a digit string or year. It returns a `Reading`
that you can pass straight to `digits`, `analyse` or `spell`.

```pycon
>>> from numerals import parse_reading, parse_all_readings
>>> year = parse_reading("nineteen oh one", "en", context="year")
>>> digits(year), spell(year, "en")
('1901', 'nineteen oh one')
>>> year.parts[1] == concat(Atom(0), Atom(1))
True
>>> digits(parse_reading("twenty twelve", "en"))
'2012'
>>> digits(parse_reading("oh oh forty-four oh five", "en", context="pairs"))
'004405'
>>> [digits(parse_reading(s, "en", context="pairs")) for s in ("twenty one", "twenty-one")]
['201', '21']

```

A hyphen joins the tens and units of one cardinal. A space in *twenty one*
separates the groups 20 and 1. The parser looks up digit names and uses
the English cardinal parser for larger groups. It then tries the forward
grammar's groupings of the recovered digits and checks the full spelling.
Whole cardinals keep their original arithmetic trees, including the
distinction between *fifteen hundred* and *one thousand five hundred*.

Without a context, `parse_all_readings` tries `number` (ordinary cardinals),
`digits`, `pairs` and `year`. It returns one `ReadingAnalysis` per distinct
tree. For *twenty-one*, the single pair and the ordinary cardinal give
the same tree. For *oh oh one*, three different trees yield the same digits.

```pycon
>>> from numerals.reading import describe
>>> parse_reading("twenty-one", "en") == compose(21, EN)
True
>>> for a in parse_all_readings("oh oh one", "en"):
...     print(a.digits, describe(a.reading))
001 (0 ⧺ 0 ⧺ 1)
001 ((0 ⧺ 0) ⧺ 1)
001 (0 ⧺ (0 ⧺ 1))
>>> describe(parse_reading("oh oh one", "en", context="year"))
'(0 ⧺ (0 ⧺ 1))'
>>> parse_all_readings("twenty one", "en", context="year")
()

```

`parse_reading` raises `AmbiguousNumeralError` with the alternatives in
`.analyses` if several trees fit, or `ParseError` if none does. Supply a
context to disambiguate the grouping. Use the arithmetic parser for
ordinals and inverted word order.

To reproduce a particular pronunciation, keep the analysis or pass the
context back to `spell`. The tree alone cannot distinguish *oh* from *zero*.

```pycon
>>> oh, = parse_all_readings("oh", "en")
>>> oh.reading == parse_reading("zero", "en") == Atom(0)
True
>>> oh.text, spell(oh.reading, "en"), spell(oh.reading, "en", context="digits")
('oh', 'zero', 'oh')
>>> parse_all_readings("oh", "en", context="year")
()

```

On the command line, `--parse` uses the arithmetic grammar by default.
Select an English reading context to display the digits and grouping.

```sh
python3 -m numerals --parse -l en --context digits "oh oh one"
python3 -m numerals --parse -l en --context pairs "twenty one" "twenty-one"
python3 -m numerals --parse -l en --context year --explain "nineteen oh one" "twenty twelve"
```

### How the inverse grammar works

[The parser](numerals/parsing.py) recognises lexical constituents and open scale words. A lexical entry such as *eleven* already supplies a subtree. An open scale such as *hundred* needs a coefficient. The largest overt scale splits the expression into a coefficient and an optional remainder. Recursion on each side builds the `Mul` and `Add` nodes directly. A negative marker applies to the entire tree, including when it follows a Spanish numeral.

- **English** recovers the cardinal lemma of a final ordinal using the same clitic as the generator. In *one and twenty* the units come first in speech but occupy the right branch of the addition. The parser tries both orders where appropriate.
- **Spanish** indexes the outputs of the existing inflection rules. *Cien* and *ciento* supply the same subtree. Bare *mil* supplies an implicit coefficient of one. In *mil millones* that whole thousand is the coefficient of *millones*.
- **Japanese** uses [a segmenter](numerals/japanese/forms.py) built from the kanji and the surface parts produced by the existing sound rules. In ろっぴゃく, ろっ contributes six and ぴゃく contributes the scale hundred. The segmenter tries all matching prefixes and bounds the search by the four available four-digit groups.

The Japanese parser reads the current counter definitions on each call. You can
[add a counter](docs/japanese.md#inspect-or-extend-the-model) after importing
`numerals`. If a whole word such as はたち shares a reading with another entry
or with a regular counter construction, `parse_all()` returns every matching
analysis. Use `parse()` when you expect a single tree.

Each candidate must pass the forward grammar's structural and range checks **and** reproduce the complete input. This final check enforces *and*, hyphens, agreement, counter limits and phonological environments without duplicating those rules. Input is lowercased, normalised to Unicode NFC and stripped of excess whitespace. Accents, punctuation and word boundaries still matter. For example, the British grammar accepts *one hundred and five* and rejects *one hundred five*.

## Vary the grammatical context

```pycon
>>> spell(201, "en", ordinal=True)
'two hundred and first'
>>> spell(21, "en", inverted=True)
'one and twenty'
>>> spell(21, "es", gender="masculine"), spell(21, "es", gender="feminine")
('veintiún', 'veintiuna')
>>> spell(10**9, "es"), spell(10**9, "es", millardo=True)
('mil millones', 'un millardo')
>>> four = compose(4, JA)
>>> [spell(four, "ja", context=c) for c in ("number", "hour", "month", "day")]
['よん', 'よじ', 'しがつ', 'よっか']
>>> reading = analyse(3608, "ja")
>>> reading.kanji, reading.hiragana
('三千六百八', 'さんぜんろっぴゃくはち')
>>> reading.lexemes
('さん', 'せん', 'ろく', 'ひゃく', 'はち')

```

The CLI compares all three by default. Select one language for its extra options.

```sh
python3 -m numerals 11 1000 10000 -1_000_000
python3 -m numerals -l en --hundreds 1500 1905
python3 -m numerals -l en --ordinal 5 12 21 201
python3 -m numerals -l es --gender feminine 21 221 21000001
python3 -m numerals -l es --millardo 1000000000
python3 -m numerals -l ja --context age --explain 20 21
python3 -m numerals -l ja --kanji 3608
```

## Individual converters

Use `spell()` on a language package when the language is fixed. Use
`numerals.spell(source, language)` when the language is an input. Both
accept the same options and return the text of the corresponding
`analyse()` result.

```pycon
>>> from numerals import english, spanish, japanese
>>> [language.spell(306) for language in (english, spanish, japanese)]
['three hundred and six', 'trescientos seis', 'さんびゃくろく']
>>> english.spell("1901", context="year")
'nineteen oh one'
>>> spanish.spell(221, gender="feminine")
'doscientas veintiuna'
>>> japanese.spell(20, context="age", kanji=True)
'二十歳'
>>> japanese.analyse(20, context="age").hiragana
'はたち'

```

Each package also exposes `decompositions()` for inspecting the arithmetic
trees available to its grammar. Pass a chosen tree directly to `spell()`
or `analyse()` to preserve it.

```pycon
>>> ordinary, hundreds = english.decompositions(1500)
>>> english.spell(ordinary), english.spell(hundreds)
('one thousand five hundred', 'fifteen hundred')

```

### Writers and utterances

Each language has a `Writer`. Give it the preferences you want to keep.
Pass the grammatical context of each utterance to `writer.spell()` or
`writer.analyse()`. Both methods accept the same inputs. The first returns
the text and the second shows how the writer chose it.

| Language | Preferences on the writer | Context on each call |
| --- | --- | --- |
| [English](numerals/english/writer.py) | Arithmetic and reading preferences, scale, word order and punctuation | `ordinal` and `context` (number, digits, pairs or year) |
| [Spanish](numerals/spanish/writer.py) | Scale inventory, arithmetic preference and negative marking | `gender` (standalone, masculine or feminine) |
| [Japanese](numerals/japanese/writer.py) | Script (`kanji`) | `context` (number, people, month, day and other counters) |

For example, a writer may favour hundreds for ordinary English numerals
and pairs for years. The same number can occur in both contexts.

```pycon
>>> from numerals import english, spanish, japanese, prefer_hundreds, prefer_sequence
>>> en = english.Writer(preference=prefer_hundreds, reading_preference=prefer_sequence)
>>> en.spell(2000)
'twenty hundred'
>>> en.spell(2000, ordinal=True)
'twenty hundredth'
>>> en.spell(2000, context="year")
'twenty oh oh'
>>> en.spell(2000)
'twenty hundred'

```

In Spanish the writer can choose *millardo* while the noun determines
the gender of the final *veintiuno*.

```pycon
>>> es = spanish.Writer(millardo=True)
>>> es.spell(10**9 + 21, gender="masculine")
'un millardo veintiún'
>>> es.spell(10**9 + 21, gender="feminine")
'un millardo veintiuna'

```

In Japanese a writer can keep the same script when switching counters.
The analysis retains both the spelling and the reading.

```pycon
>>> ja = japanese.Writer(kanji=True)
>>> [ja.spell(4, context=c) for c in ("number", "people", "month", "day")]
['四', '四人', '四月', '四日']
>>> day = ja.analyse(4, context="day")
>>> day.text, day.hiragana
('四日', 'よっか')

```

The module functions configure a writer for one call. For instance,
`japanese.spell(4, kanji=True, context="day")` gives the same result as
`ja.spell(4, context="day")`. A new `japanese.Writer()` still uses hiragana.
An explicit tree bypasses ranking and must fit the writer's scale.

### English

[Writer](numerals/english/writer.py) and `numerals` use the same [English grammar](numerals/english/grammar.py).
Use `Writer` to customise the scale, word order, punctuation and negative
marker, or to read years and digit strings. Use `english.analyse()` to
inspect a complete analysis or `numerals.parse(text, "en")` to recover a tree.

By default, `Writer()` follows the British grammar used by `english.spell()`.
Supplying a `two_part_strategy` or `join_strategy` selects grouped formatting.
Both styles can select the same lexical tree and punctuate it differently.
`Writer.parts()` groups each coefficient with its scale word before the
joining strategy supplies punctuation and conjunctions.

```pycon
>>> from numerals.english import Writer, asyndeton, minus
>>> from numerals.scales import LongScale
>>> from numerals import analyse
>>> writer = Writer(two_part_strategy=Writer.tens_first)
>>> result = analyse(1521, "en")
>>> writer.lexicalise(1521) == result.lexical_tree
True
>>> tuple(writer.parts(1521))
('one thousand', 'five hundred', 'twenty-one')
>>> writer.cardinal(1521)
'one thousand, five hundred and twenty-one'
>>> result.text
'one thousand five hundred and twenty-one'
>>> custom = Writer(scale=LongScale, two_part_strategy=Writer.tens_first,
...                 join_strategy=asyndeton, negative_strategy=minus)
>>> custom.cardinal(-(10**12 + 21))
'minus one billion twenty-one'

```

Pass `Writer.tens_first` for “twenty-one” or `Writer.tens_last` for “one and
twenty”. The default scale is `ShortScale`, where a billion is 10⁹. On
`LongScale` a billion is 10¹². The default spelling of the ordinal of zero
is “zeroth”. Grouped formatting retains “zeroeth”.

```pycon
>>> from numerals.english import Writer
>>> writer = Writer(two_part_strategy=Writer.tens_first)
>>> print(writer.cardinal(121))
one hundred and twenty-one
>>> print(writer.ordinal(121))
one hundred and twenty-first
>>> print(writer.ordinal_indicator(112))
th
>>> print(writer.yearlike(1901))
nineteen oh one
>>> print(writer.digitwise(101))
one zero one
>>> print(writer.bunched("004405", step=2))
oh oh forty-four oh five

```

Pass a preference to `Writer` to reuse it across calls. An explicit
`vocabulary_item_choice_function` on `parts()` or `lexicalise()` takes
precedence over that preference. It receives the magnitude even for a
negative number. The writer applies the sign to the resulting phrase.

A custom scale can restrict the available units for a particular magnitude
through `relevant_vocabulary()`. For example, a scale could allow *hundred*
for 500 but exclude it as the leading unit for 1,500. The writer ranks
only the available alternatives and uses its own scale when counting
lexemes with `prefer_fewest_lexemes("en")`.

```pycon
>>> from numerals import prefer_hundreds
>>> writer = Writer(two_part_strategy=Writer.tens_first, preference=prefer_hundreds)
>>> writer.cardinal(1500), writer.ordinal(1500)
('fifteen hundred', 'fifteen hundredth')
>>> writer.cardinal(2000)
'twenty hundred'
>>> tuple(writer.parts(-2000, vocabulary_item_choice_function=Writer.default_choice_function))
('negative two thousand',)

```

Use a string with `bunched()` to preserve leading zeros. Set `step` to the
group size and `start` to the length of a shorter first group. For
compatibility, `digitwise(101)` reads each group as a cardinal, giving
*one zero one*. `phonenumberlike("101")` uses the digit names and gives
*one oh one*. Pass `reading_preference` to `Writer` to rank year readings.

The [notes on English numerals](docs/english.md) explore how to decompose an
integer into digits.

### Spanish

`spanish.spell()` returns Spanish cardinal numbers. Compare how *uno*
changes before *mil* and *millones*, and how *cien* becomes *ciento* when
followed by more digits in the same hundred.

```pycon
>>> from numerals import spanish
>>> print(spanish.spell(21))
veintiuno
>>> print(spanish.spell(21_000))
veintiún mil
>>> print(spanish.spell(31_000_000))
treinta y un millones
>>> print(spanish.spell(100))
cien
>>> print(spanish.spell(101))
ciento uno
>>> print(spanish.spell(-16))
menos dieciséis
>>> print(spanish.spell(10**9))
mil millones
>>> print(spanish.spell(10**9, millardo=True))
un millardo

```

Choose `menos_or_negativo="negativo"` for a trailing adjective. Its form
agrees with the gender supplied on each call. The parser accepts both
the initial *menos* and the trailing *negativo* or *negativa*.

```pycon
>>> signed = spanish.Writer(menos_or_negativo="negativo")
>>> signed.spell(-16)
'dieciséis negativo'
>>> signed.spell(-221, gender="feminine")
'doscientas veintiuna negativa'

```

For a custom scale class, use [`spanish.cardinal()`](numerals/spanish/converter.py).
This integer converter defaults to `spanish.Scale`, which includes *millardo*.

```pycon
>>> print(spanish.cardinal(10**9))
un millardo
>>> print(spanish.cardinal(-16, menos_or_negativo="negativo"))
dieciséis negativo

```

### Japanese

`japanese.spell()` returns hiragana by default. Use `kanji=True` for the written
form. The default `number` context accepts integers with an absolute value
below 10¹⁶. Other contexts select readings for things, people, ages, hours,
minutes, months and days of the month.

```pycon
>>> from numerals import japanese
>>> print(japanese.spell(4))
よん
>>> print(japanese.spell(4, context="people"))
よにん
>>> print(japanese.spell(4, context="month"))
しがつ
>>> print(japanese.spell(4, context="day"))
よっか
>>> print(japanese.spell(4, context="day", kanji=True))
四日

```

You can also run the Japanese converter from the command line. Use
`--both` to see spelling and reading together, or `--explain` to see how
the converter builds the number and applies sound changes.

```sh
python3 -m numerals.japanese --both --context age 20 21
python3 -m numerals.japanese --explain 3608
```

The [Japanese converter guide](docs/japanese.md) lists the ranges for each
context and explains how to inspect the derivation in Python.

## Repository layout

The [numerals package](numerals/) contains the shared machinery and the
[English](numerals/english/), [Spanish](numerals/spanish/) and
[Japanese](numerals/japanese/) grammars. Each language has a `grammar.py`
that works with the shared arithmetic trees. Run `python3 -m numerals`
to compare languages or `python3 -m numerals.japanese` for the Japanese CLI.

The [tests](tests/) cover the Python interfaces and both command-line tools.
The [guides and design notes](docs/) include the [style guide](docs/style.md).
The [experiments](experiments/) explore alternative representations of integers.

## Implementation and scope

- [Expressions](numerals/expressions.py) defines immutable, hashable nodes, the interpreter, recursive composition and regrouping. `Neg` scopes over the whole magnitude. Zero remainders are omitted. The coefficient one survives until lexicalisation.
- [Analysis](numerals/analysis.py) exposes the tree, its value, the selected lexical forms, changes and output. `explain()` prints these stages. Only Japanese provides both a spelling and a pronunciation.
- [English](numerals/english/grammar.py) supplies the vocabulary, lexical trees, linearisation and [ordinal rules](numerals/english/clitics.py) for both interfaces. [Writer](numerals/english/writer.py) configures the [scale](numerals/scales.py) and how the parts are joined. The British grammar in `numerals` uses the short scale and inserts *and* before an additive remainder below 100. It supports inverted order for cardinals.
- [Spanish](numerals/spanish/grammar.py) reuses the [Spanish lexicon](numerals/spanish/lexicon.py). The default is a standalone cardinal. Gender selects ordinary prenominal forms, with feminine agreement through *mil* and masculine agreement before *millón*. The caller supplies any noun. Use `ES_MILLARDO` to compose a tree with that unit, or pass `millardo=True` when spelling an integer.
- [Japanese](numerals/japanese/grammar.py) translates arithmetic nodes directly to [Place](numerals/japanese/realisation.py) and shares its lexical trees, linearisation and [sound rules](docs/japanese.md) with the standalone converter. The supported contexts are `number`, `things`, `people`, `age`, `hour`, `minute`, `month` and `day`.

The shared range for unrestricted cardinals is |n| < 10¹⁶, the limit of the Japanese vocabulary. English and Spanish also accept larger magnitudes up to their respective scale limits. Generation and parsing cover complete signed integer expressions in these grammars. The parser does not extract numbers from running prose or accept arbitrary dialectal variants. The existing converters and [decimal decomposition experiments](experiments/decompose10.py) can be used independently.

The design note [Should `LexicalTree` be `Tree[Lexeme]`?](docs/lexical-trees.md)
explores a possible way to preserve grammatical roles through inflection.

## Python version support

We support all stable Python versions that still receive
[security updates from CPython](https://devguide.python.org/versions/).
We review support each October and announce increases to the minimum
version here in advance.

**Python 3.11 will be the next minimum.** We still test Python 3.10 to
give users time to upgrade, although CPython has ended support for it.

## Running the tests

From the repository root, run the unit tests, the examples in this README
and the examples in the Japanese module in separate commands.

```sh
python3 -m unittest discover -v
python3 -m doctest README.md
python3 -m doctest numerals/japanese/realisation.py
```

[The shared tests](tests/test_numerals.py) check structural equality, meaning-preserving transformations, context-sensitive realisation and CLI behaviour. They also compare the first thousand integers with the English writer, the configurable Spanish converter and the Japanese place-value analysis.

[The reading tests](tests/test_readings.py) check grouping, ambiguous spellings,
speaker preferences and round trips from English reading trees through words
back to the original structure and digits.

[The writer tests](tests/test_writers.py) check how preferences interact with
the context of each utterance and with explicitly supplied trees.

[The parsing tests](tests/test_parsing.py) check hand-built structures, invalid forms,
counter extensions and ambiguity. For a generated arithmetic analysis `a`, the results of
`parse_all(a.text, language)` must include `a`. When the reading determines a
unique tree, `parse(a.text, language)` must recover `a.tree`.

To run just one suite, choose the corresponding command.

```sh
python3 -m unittest -v tests.test_numerals
python3 -m unittest -v tests.test_decompositions
python3 -m unittest -v tests.test_readings
python3 -m unittest -v tests.test_writers
python3 -m unittest -v tests.test_parsing
python3 -m unittest -v tests.test_english
python3 -m unittest -v tests.test_spanish
python3 -m unittest -v tests.test_japanese
python3 -m unittest -v tests.test_decompose10
```
