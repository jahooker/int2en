# Numerals

Convert integers to words, [read English digit strings and years](#read-english-digit-strings-and-years)
and inspect how languages construct numerals.
Use the [shared interface](#experiment-with-the-trees) to compare readings
or the [individual converters](#individual-converters) for English years,
Spanish cardinals and Japanese counters. Create a
[writer](#writers-and-utterances) to reuse your preferences across calls.

For the inverse problem, see [Parse words back into trees](docs/parsing.md).

## Supported languages

- English
- Spanish
- Japanese

## Quick start

Use [**Python 3.10 or newer**](#python-version-support) from the repository root.
The converters and tests use only the Python standard library.

```pycon
>>> from numerals.generation import spell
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

The three languages share the same arithmetic representation for eleven. A dictionary entry can cover a whole constituent. English and Spanish select a single word, while Japanese expresses the ten and the final one separately.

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
(1 × 1000) + (1000 ÷ 2) → one and a half thousand
>>> [spell(t, "es") for t in decompositions(10**9, "es")]
['mil millones', 'un millardo']
>>> [spell(t, "ja", kanji=True) for t in decompositions(1500, "ja")]
['千五百']

```

English offers the hundreds alternative for a whole four-digit magnitude,
including negative numbers. A speaker who readily says *nineteen hundred*
and *twenty-one hundred* may still prefer *two thousand* to *twenty
hundred*. The grammar allows all three hundreds readings. For 2,000,
*two thousand* is the default. Choosing the shorter pronunciation would
reproduce this pattern, but the pattern alone cannot tell us why a
speaker prefers those forms.

The design note on [cardinal and collective-noun constructions](docs/cardinal-and-collective-noun-constructions.md)
explores why *ten hundred men* and *ten hundreds* answer different questions.

Spanish offers both scale inventories when
using *millardo* changes the tree. An explicit `millardo=True` or
`millardo=False` restricts generation to that inventory.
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
>>> brief = prefer_fewest_lexemes("en")
>>> [spell(n, "en", preference=brief) for n in (1900, 2000, 2100)]
['nineteen hundred', 'two thousand', 'twenty-one hundred']

```

`prefer_largest_unit` scores the leading unit. `prefer_fewest_lexemes`
counts the ordered lexemes in the ordinary cardinal reading, including
conjunctions. In the last example, *twenty-one hundred* has three lexemes
and *two thousand one hundred* has four. At 2,000 both readings have two
lexemes, so *two thousand* wins the tie by coming first.

### Count lexemes and syllables

`lexeme_count` and `syllable_count` return positive counts. Pass an
integer for its default cardinal, or pass an expression, a phrase or an
English reading to measure a particular choice.

```pycon
>>> from numerals import lexeme_count, syllable_count, prefer_fewest_syllables
>>> for n in (2000, 2100):
...     for tree in decompositions(n, "en"):
...         print(spell(tree, "en"), lexeme_count(tree, "en"), syllable_count(tree, "en"))
two thousand 2 3
twenty hundred 2 4
two thousand one hundred 4 6
twenty-one hundred 3 5

```

Consider three separate questions about 500,000.

- **Grammaticality.** Which phrases does the grammar allow? Both *half a
  million* and *five hundred thousand* express the same number.
- **Description.** How long is each phrase? Both contain three lexemes.
  *Half a million* has four syllables and *five hundred thousand* has five.
- **Speaker preference.** What does the speaker want to convey? Someone
  reporting progress towards a target of a million signatures might say
  *half a million* to emphasise the halfway point. Someone comparing
  successive totals might say *four hundred thousand*, *five hundred
  thousand* and *six hundred thousand* to keep the unit constant.

The two built-in length preferences illustrate ways to rank phrases.
Whether either count influences a speaker's choice in fluent speech is
an empirical question. Each function negates its count because higher
scores win. Here the lexeme counts tie, so the first phrase in grammar
order wins. The syllable counts favour *half a million*.

```pycon
>>> spell(500_000, "en", preference=prefer_fewest_lexemes("en"))
'five hundred thousand'
>>> spell(500_000, "en", preference=prefer_fewest_syllables("en"))
'half a million'

```

You can also rank phrases directly. For example, to fit a line of verse,
choose the phrase closest to four syllables, breaking ties in favour of
fewer lexemes. The language-specific functions take a lexical tree.

```pycon
>>> from numerals import english
>>> def fit_line(phrase):
...     return (abs(english.syllable_count(phrase) - 4), english.lexeme_count(phrase))
>>> english.realise(min(english.generate(2000), key=fit_line))
'twenty hundred'

```

Counts follow the grammar's pronunciation conventions. English counts
full cardinal forms, including *and* and both parts of *twenty-one*.
Spanish counts inflected words separately, so *cien* has one syllable
and *ciento* has two. Japanese counts syllables after sound changes,
so ろっぴゃく has three syllables. A long vowel stays within one syllable.

You can pass a custom score to `spell` too. For example, this speaker
counts in hundreds for years before 2000.

```pycon
>>> def year_preference(tree):
...     return prefer_hundreds(tree) if evaluate(tree) < 2000 else prefer_largest_unit(tree)
>>> [spell(n, "en", preference=year_preference) for n in (1900, 2000)]
['nineteen hundred', 'two thousand']
>>> spell(chosen, "en", preference=prefer_largest_unit)
'fifteen hundred'

```

An explicit tree bypasses scoring. The grammar checks that it is one of
the admissible decompositions and preserves it. An incompatible tree raises `ValueError`. Use
`regroup(tree, JA)` to request a new Japanese factorisation explicitly.

### Count things

“How many eggs did you buy?” admits both *twelve* and *a dozen*.
“What comes after eleven?” calls for *twelve*. The integer alone cannot
tell the writer which question you are answering.

Use `context="things"` to count items. The grammar offers the ordinary
cardinal first. For any positive multiple of six, `prefer_dozens` selects
a count in whole or half dozens.

```pycon
>>> from numerals import decompositions, english, prefer_dozens, spell
>>> [spell(t, "en") for t in decompositions(12, "en", context="things")]
['twelve', 'a dozen']
>>> spell(12, "en", context="things")
'twelve'
>>> spell(12, "en", context="things", preference=prefer_dozens)
'a dozen'
>>> grocer = english.Writer(preference=prefer_dozens)
>>> [grocer.spell(n, context="things") for n in (6, 12, 18, 24, 30)]
['half a dozen', 'a dozen', 'a dozen and a half', 'two dozen', 'two and a half dozen']
>>> grocer.spell(12)
'twelve'

```

For 18, the writer favours *a dozen and a half*. From 30 onwards, it
puts *and a half* before *dozen*. Both word orders share an arithmetic
tree. Use `english.generate` to see the distinct phrases.

```pycon
>>> ordinary, postposed, mixed = english.generate(18, context="things")
>>> [english.realise(p) for p in (ordinary, postposed, mixed)]
['eighteen', 'a dozen and a half', 'one and a half dozen']
>>> english.interpret(postposed) == english.interpret(mixed)
True
>>> [english.realise(p) for p in english.generate(30, context="things")]
['thirty', 'two and a half dozen', 'two dozen and a half', 'a score and ten', 'one score and ten']

```

For positive multiples of 144, `prefer_gross` selects whole groups of
144. The writer uses *a gross* for a single group. The parser also
accepts *one gross*. The grouping in *twelve dozen* remains distinct.

```pycon
>>> from numerals import prefer_gross
>>> [spell(t, "en") for t in decompositions(144, "en", context="things")]
['one hundred and forty-four', 'twelve dozen', 'seven score and four', 'a gross']
>>> grocer.spell(144, context="things")
'twelve dozen'
>>> [spell(n, "en", context="things", preference=prefer_gross) for n in (72, 144, 288)]
['seventy-two', 'a gross', 'two gross']

```

For counts of twenty or more, `prefer_score` groups items in twenties.
If one to nineteen items remain, the writer adds *and* followed by the
remainder. The parser accepts both *a score* and *one score*, with or
without a remainder.

```pycon
>>> from numerals import formula, parse, prefer_score
>>> [spell(60, "en", context="things", preference=p) for p in (None, prefer_dozens, prefer_score)]
['sixty', 'five dozen', 'three score']
>>> [spell(n, "en", context="things", preference=prefer_score) for n in (20, 21, 80, 87)]
['a score', 'a score and one', 'four score', 'four score and seven']
>>> formula(parse("four score and seven", "en"))
'(4 × 20) + 7'

```

The parser accepts *four score* and *fourscore* as spellings of the
same phrase. The writer leaves a space by default. Set `fuse_score=True`
to join *score* to the last word of any numerical coefficient. This keeps
the hyphen in *twenty-onescore* and the space in *a score*.

```pycon
>>> parse("fourscore and seven", "en") == parse("four score and seven", "en")
True
>>> writer = english.Writer(preference=prefer_score, fuse_score=True)
>>> [writer.spell(n, context="things") for n in (87, 240, 420)]
['fourscore and seven', 'twelvescore', 'twenty-onescore']

```

Use `prefer_myriad` for whole groups of ten thousand. Here *myriad* has
its exact numerical sense. The parser also accepts *one myriad*.

```pycon
>>> from numerals import prefer_myriad
>>> [spell(n, "en", context="things", preference=prefer_myriad) for n in (10_000, 20_000)]
['a myriad', 'two myriads']

```

The [note on counting groups](docs/cardinal-and-collective-noun-constructions.md#when-would-you-say-a-dozen)
discusses exact counts and estimates.

### Express halves of scale units

An ordinary cardinal can express halves of thousands and larger units.
For example, *two and a half thousand* can answer “What’s half of five
thousand?” The whole part and the half share the same unit. Use
`prefer_halves` to favour this reading.

```pycon
>>> from numerals import Atom, Half, analyse, evaluate, formula, prefer_halves
>>> spell(2500, "en")
'two thousand five hundred'
>>> result = analyse(2500, "en", preference=prefer_halves)
>>> result.text, formula(result.tree)
('two and a half thousand', '(2 × 1000) + (1000 ÷ 2)')
>>> spell(500_000, "en", preference=prefer_halves)
'half a million'
>>> [spell(6, "en", context=c, preference=prefer_halves) for c in ("number", "things")]
['six', 'half a dozen']
>>> evaluate(Half(Atom(12)))
6

```

The counting context also allows *half a dozen*. Years, digit groups
and ordinals keep their whole-unit readings.

`Half` operates on the unit, so all intermediate values remain integers.
Evaluating a half with an odd operand raises `ValueError`.

The syntax of `HalfPhrase` accepts any scale head. A scale supplies its
value and the generator decides when to offer it. For example, you can
build and interpret *half a hundred* even though the generator gives
only *fifty* for 50.

```pycon
>>> from numerals.english import HalfPhrase, Lexeme
>>> phrase = HalfPhrase(Lexeme("hundred"))
>>> english.realise(phrase), english.denote(phrase)
('half a hundred', 50)
>>> english.realise(HalfPhrase(Lexeme("thousand"), whole=Lexeme("two")))
'two and a half thousand'

```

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

The [reading tree](numerals/reading.py) records how the digits are
grouped. A `CardinalReading` contains an arithmetic tree. A `DigitReading`
names a single digit, so the digit `"0"` can be *oh* while the cardinal
zero is *zero*. A `SequenceReading` concatenates its parts. In *nineteen
oh one* the first group is the cardinal 19 and the second group is
itself a sequence.

```pycon
>>> from numerals import Atom, CardinalReading, DigitReading, SequenceReading
>>> result.reading.parts[1] == SequenceReading((DigitReading("0"), CardinalReading(Atom(1))))
True
>>> result.lexemes
('nineteen', 'oh', 'one')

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
...     return int(isinstance(reading, CardinalReading))
>>> chosen_year = select(readings(2012, "en", context="year"), prefer_cardinals)
>>> spell(chosen_year, "en")
'two thousand and twelve'

```

The three contexts accept unsigned integers or nonempty strings of ASCII
digits. Years take at most four digits. A padded year such as `"0012"`
has only a grouped reading because a single cardinal would lose the zeros.
`analyse` exposes `.reading`, `.digits` and `.lexical_tree` for these contexts.
`digits()` recovers the input from a reading tree. The original grouping is part of the reading, even when the written words leave it ambiguous.

```sh
python3 -m numerals -l en --context pairs 004405
python3 -m numerals -l en --context year --explain 1901 2012
```

### Inspect an English numeral phrase

An English phrase can stand on its own. Build one from lexemes, then ask
what integer it denotes or how to write it. A scale word such as *hundred*
heads a `NumeralPhrase`. Its coefficient is another numeral, here the single
lexeme *fifteen*.

```pycon
>>> from numerals import english
>>> from numerals.english import Lexeme, NumeralPhrase
>>> hundreds = NumeralPhrase(Lexeme("fifteen"), Lexeme("hundred"))
>>> english.denote(hundreds)
1500
>>> english.realise(hundreds)
'fifteen hundred'
>>> english.realise(hundreds, ordinal=True)
'fifteen hundredth'

```

Starting with an integer, `english.generate` yields the phrases licensed
by the grammar in default-first order. Each phrase has its own constituent
structure. Use `english.interpret` to inspect its arithmetic interpretation.

```pycon
>>> ordinary, alternative, mixed = english.generate(1500)
>>> alternative == hundreds
True
>>> [english.realise(p) for p in (ordinary, alternative, mixed)]
['one thousand five hundred', 'fifteen hundred', 'one and a half thousand']
>>> english.denote(ordinary) == english.denote(alternative) == english.denote(mixed)
True
>>> english.interpret(ordinary) == english.interpret(alternative)
False

```

Conversely, *one billion* has a single structure whose value depends on
the scale. For a sequence such as *nineteen oh one*, `realise` preserves
the groups and `denote` rejects a request for a single cardinal value.

```pycon
>>> billion = NumeralPhrase(Lexeme("one"), Lexeme("billion"))
>>> english.denote(billion)
1000000000
>>> english.denote(billion, scale=english.LongScale)
1000000000000
>>> english.realise(english.analyse("1901", context="year").lexical_tree)
'nineteen oh one'

```

An ordinary analysis records the selected phrase in `.lexical_tree` and
its arithmetic interpretation in `.tree`. The expression interface also
works in the other direction. For example, `lexicalise` maps the whole
expression for eleven to one lexeme.

```pycon
>>> from numerals import EN, analyse, compose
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
python3 -m numerals -l en --context things --prefer-dozens 6 12 18 24 30
python3 -m numerals -l en --context things --prefer-gross 144 288
python3 -m numerals -l en --context things --prefer-score 20 60 80 87
python3 -m numerals -l en --context things --prefer-score --fuse-score 87
python3 -m numerals -l en --context things --prefer-myriad 10000 20000
python3 -m numerals -l en --prefer-halves --explain 2500 500000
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
>>> ordinary, hundreds, mixed = english.decompositions(1500)
>>> english.spell(ordinary), english.spell(hundreds), english.spell(mixed)
('one thousand five hundred', 'fifteen hundred', 'one and a half thousand')

```

### Writers and utterances

Each language has a `Writer`. Give it the preferences you want to keep.
Pass the grammatical context of each utterance to `writer.spell()` or
`writer.analyse()`. Both methods accept the same inputs. The first returns
the text and the second shows how the writer chose it.

| Language | Preferences on the writer | Context on each call |
| --- | --- | --- |
| [English](numerals/english/writer.py) | Arithmetic and reading preferences, scale, word order and punctuation | `ordinal` and `context` (number, things, digits, pairs or year) |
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

### Choosing a scale

Choose a scale from the language package when you create a writer.
English and Spanish share the arithmetic of the long scale. They give
the unit at 10¹² different names.

```pycon
>>> from numerals import english, spanish
>>> short = english.Writer(scale=english.ShortScale)
>>> long = english.Writer(scale=english.LongScale)
>>> es = spanish.Writer(scale=spanish.Scale)
>>> short.spell(10**12), long.spell(10**12), es.spell(10**12)
('one trillion', 'one billion', 'un billón')

```

To customise a scale, subclass `english.Scale`, `english.ShortScale`,
`english.LongScale` or `spanish.Scale` and override `vocabulary()`.
English generation and interpretation share one vocabulary throughout a
phrase. Each scale word must have a unique value. For example, a scale
that calls 1,000 *grand* uses *grand* wherever that unit occurs.

```pycon
>>> class Grand(english.Scale):
...     @classmethod
...     def vocabulary(cls):
...         return {100: "hundred", 1000: "grand"}
>>> phrases = list(english.generate(1500, scale=Grand))
>>> [(english.realise(p), english.denote(p, scale=Grand)) for p in phrases]
[('one grand five hundred', 1500), ('fifteen hundred', 1500), ('one and a half grand', 1500)]

```

Keep *ciento* and *mil* in the Spanish inventory because the grammar
uses them to form hundreds and thousands. Removing *millardo* leaves
only *mil millones* for 10⁹, even when the writer prefers the largest unit.

```pycon
>>> from numerals import prefer_largest_unit
>>> class Millions(spanish.Scale):
...     @classmethod
...     def vocabulary(cls):
...         units = super().vocabulary()
...         del units[10**9]
...         return units
>>> spanish.Writer(scale=Millions, preference=prefer_largest_unit).spell(10**9)
'mil millones'

```

### English

[Writer](numerals/english/writer.py) and `numerals` use the same [English phrase generator](numerals/english/generation.py).
Use `Writer` to customise the scale, word order, punctuation and negative
marker, or to read years and digit strings. Use `english.analyse()` to
inspect a complete analysis.

By default, `Writer()` follows the British grammar used by `english.spell()`.
Supplying a `two_part_strategy` or `join_strategy` selects grouped formatting.
Both styles can select the same lexical tree and punctuate it differently.
`Writer.parts()` groups each coefficient with its scale word before the
joining strategy supplies punctuation and conjunctions.

```pycon
>>> from numerals.english import LongScale, Writer, asyndeton, minus
>>> from numerals import analyse
>>> writer = Writer(two_part_strategy=Writer.tens_first)
>>> result = analyse(1521, "en")
>>> writer.lexicalise(1521) == result.lexical_tree
True
>>> tuple(writer.parts(1521))
('one thousand', 'five hundred', 'twenty-one')
>>> writer.realise(result.lexical_tree)
'one thousand, five hundred and twenty-one'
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
negative number. A one-off name supplied this way needs a matching
entry in the scale for `denote()` to interpret it. A writer subclass can
override `default_choice_function(scale, i)` to select the default unit
at each step.

When you pass a phrase directly to `Writer.realise()`, the built-in
formatting strategies preserve its chosen sign word. The lexemes
`english.NEGATIVE` and `english.MINUS` give *negative* and *minus*
respectively.

When several units fit, `relevant_vocabulary()` can narrow the choice of
leading unit. Only its keys participate in selection. The names come from
`vocabulary()`. If the filter leaves no eligible unit, the writer uses the
full set that fits. This keeps *hundred* available for 500 both by itself
and in *one thousand five hundred*. A scale can omit a unit entirely by
leaving it out of `vocabulary()`.

Both length preferences use the writer's own vocabulary and word order
before any custom punctuation or formatting. Pass a custom reading function
to `english.FewestLexemes(read=...)` or `english.FewestSyllables(read=...)`.
For a new scale word or a different pronunciation, supply counts by lemma,
as in `english.FewestSyllables(overrides={"grand": 1})`. The same
`overrides` argument works with `english.syllable_count(phrase)`.
An unknown word raises `ValueError` when its syllables are counted.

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
agrees with the gender supplied on each call. The default is the prefix *menos*.

```pycon
>>> signed = spanish.Writer(menos_or_negativo="negativo")
>>> signed.spell(-16)
'dieciséis negativo'
>>> signed.spell(-221, gender="feminine")
'doscientas veintiuna negativa'

```

Both `spanish.Writer` and [`spanish.cardinal()`](numerals/spanish/converter.py)
accept a custom `scale` class. The writer defaults to *mil millones* and can
choose *millardo* when the scale includes it. The standalone converter always
uses the largest available unit, so its default reading uses *millardo*.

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

[Generation](numerals/generation.py) exposes `spell`, `analyse`, `decompositions`,
`readings`, `lexeme_count`, `syllable_count`, `prefer_fewest_lexemes` and
`prefer_fewest_syllables`. These functions are also available
directly from `numerals`. The [language registry](numerals/_languages.py)
connects them to the [English](numerals/english/), [Spanish](numerals/spanish/)
and [Japanese](numerals/japanese/) grammars and writers.

[Parsing](numerals/parsing/) checks candidate trees with the forward
grammar. Generation works independently. Each language’s `parsing.py`
loads only when you request a parse in that language.

Run `python3 -m numerals` with integers to compare languages or
`python3 -m numerals.japanese` for the Japanese CLI.

The [tests](tests/) cover the Python interfaces and both command-line tools.
The [guides and design notes](docs/) include the [style guide](docs/style.md).
The [experiments](experiments/) explore alternative representations of integers.

## Implementation and scope

- [Expressions](numerals/expressions.py) defines immutable, hashable nodes, the interpreter, recursive composition and regrouping. `Neg` scopes over the whole magnitude. Zero remainders are omitted. The coefficient one survives until lexicalisation.
- [Analysis](numerals/analysis.py) exposes the tree, its value, the selected lexical forms, changes and output. `explain()` prints these stages. The [Japanese analysis](numerals/japanese/grammar.py) also exposes `.kanji` and `.hiragana`.
- [Scales](numerals/scales.py) computes short- and long-scale exponents and selects units by magnitude. [English](numerals/english/scales.py) supplies scale names and [Spanish](numerals/spanish/scales.py) supplies singular and plural forms.
- [English syntax](numerals/english/syntax.py) combines [lexemes](numerals/english/lexicon.py) into phrases. [Semantics](numerals/english/semantics.py) assigns cardinal values. [Realisation](numerals/english/realisation.py) orders, inflects and spells the constituents. Each can operate independently of the other.
- The [English generator](numerals/english/generation.py) builds phrases for an integer. [Writer](numerals/english/writer.py) supplies preferences and formatting. The [reading and expression interface](numerals/english/grammar.py) connects phrases to the shared arithmetic trees and digit-string readings.
- [Spanish](numerals/spanish/grammar.py) reuses the [Spanish lexicon](numerals/spanish/lexicon.py). The default is a standalone cardinal. Gender selects ordinary prenominal forms, with feminine agreement through *mil* and masculine agreement before *millón*. The caller supplies any noun. Use `ES_MILLARDO` to compose a tree with that unit, or pass `millardo=True` when spelling an integer.
- [Japanese](numerals/japanese/grammar.py) translates arithmetic nodes directly to [Place](numerals/japanese/realisation.py) and shares its lexical trees, linearisation and [sound rules](docs/japanese.md) with the standalone converter. The supported contexts are `number`, `things`, `people`, `age`, `hour`, `minute`, `month` and `day`.

The shared range for unrestricted cardinals is |n| < 10¹⁶, the limit of the Japanese vocabulary. English and Spanish also accept larger magnitudes up to their respective scale limits. The existing converters and [decimal decomposition experiments](experiments/decompose10.py) can be used independently.

The [proposed Spanish refactor](docs/spanish-linguistic-structure.md)
uses *veintiún mil veintiuno* to illustrate how one phrase can support
independent numerical interpretation and written realisation.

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

From the repository root, run just the [generation tests](tests/generation/)
and the examples in this README and the Japanese module.

```sh
python3 -m unittest discover -s tests/generation -v
python3 -m doctest README.md numerals/japanese/realisation.py
```

To focus on one part of generation, select a module.

```sh
python3 -m unittest -v tests.generation.test_english
python3 -m unittest -v tests.generation.test_spanish
python3 -m unittest -v tests.generation.test_japanese
python3 -m unittest -v tests.generation.test_numerals
python3 -m unittest -v tests.generation.test_decompositions
python3 -m unittest -v tests.generation.test_readings
python3 -m unittest -v tests.generation.test_writers
python3 -m unittest -v tests.generation.test_scales
```

To include [parsing](docs/parsing.md#scope-and-tests) and the decimal
experiments, run the full suite.

```sh
python3 -m unittest discover -v
python3 -m doctest README.md numerals/japanese/realisation.py docs/parsing.md
```
