# Numerals in English, Spanish and Japanese

Convert integers to words or inspect how each language builds a numeral.
Use the [shared interface](#experiment-with-the-trees) to compare readings,
or go straight to the [individual converters](#individual-converters) for
English years, Spanish cardinals and Japanese counters.

## Quick start

Use **Python 3.10 or newer** from the repository root. The converters and
tests use only the standard library. Only the random demos in `int2en.py`
and `int2es.py` require NumPy.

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

Different arithmetic trees can represent the same integer. The shared functions accept integers or explicit expressions. The following examples also run with `python3 -m doctest README.md`.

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

`evaluate` interprets arbitrary trees. Each grammar accepts its own canonical trees, plus the English four-digit hundreds alternative. An incompatible tree raises `ValueError`. Use `regroup(tree, JA)` to request a new Japanese factorisation explicitly. This keeps the choice of structure visible to the caller.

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

You can also use each converter directly. For example, English speakers
can read 1901 as “one thousand, nine hundred and one” or, as a year,
“nineteen oh one”.

```pycon
>>> from int2en import Writer
>>> from int2es import int2es
>>> from int2ja import int2ja
>>> english = Writer(two_part_strategy=Writer.tens_first)
>>> print(english.cardinal(306))
three hundred and six
>>> print(int2es(306))
trescientos seis
>>> print(int2ja(306))
さんびゃくろく
>>> print(int2ja(306, kanji=True))
三百六

```

### English

[Writer](int2en.py) lets you choose how to combine tens and units. Pass
`Writer.tens_first` for “twenty-one” or `Writer.tens_last` for “one and twenty”.
The default scale is `ShortScale`, where a billion is 10⁹. Pass
`scale=LongScale` for a billion of 10¹².

```pycon
>>> from int2en import Writer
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

Use a string with `bunched()` to preserve leading zeros. Set `step` to the
group size and `start` to the length of a shorter first group.
The [notes on English numerals](int2en.md) explore how to decompose an
integer into digits.

### Spanish

[int2es()](int2es.py) returns Spanish cardinal numbers. Compare how *uno*
changes before *mil* and *millones*, and how *cien* becomes *ciento* when
followed by more digits in the same hundred.

```pycon
>>> from int2es import int2es
>>> print(int2es(21))
veintiuno
>>> print(int2es(21_000))
veintiún mil
>>> print(int2es(31_000_000))
treinta y un millones
>>> print(int2es(100))
cien
>>> print(int2es(101))
ciento uno
>>> print(int2es(-16))
menos dieciséis
>>> print(int2es(-16, menos_or_negativo="negativo"))
dieciséis negativo

```

### Japanese

`int2ja()` returns hiragana by default. Use `kanji=True` for the written
form. The default `number` context accepts integers with an absolute value
below 10¹⁶. Other contexts select readings for things, people, ages, hours,
minutes, months and days of the month.

```pycon
>>> from int2ja import int2ja
>>> print(int2ja(4))
よん
>>> print(int2ja(4, context="people"))
よにん
>>> print(int2ja(4, context="month"))
しがつ
>>> print(int2ja(4, context="day"))
よっか
>>> print(int2ja(4, context="day", kanji=True))
四日

```

You can also run the Japanese converter from the command line. Use
`--both` to see spelling and reading together, or `--explain` to see how
the converter builds the number and applies sound changes.

```sh
python3 -m int2ja --both --context age 20 21
python3 -m int2ja --explain 3608
```

The [Japanese converter guide](int2ja/README.md) lists the ranges for each
context and explains how to inspect the derivation in Python.

## Implementation and scope

- [Expressions](numerals/expressions.py) defines immutable, hashable nodes. Composition, evaluation, regrouping and formula rendering use explicit stacks. Each call to `evaluate()` computes a shared subtree once. The formula still shows every occurrence. `Neg` scopes over the whole magnitude. Zero remainders are omitted. The coefficient one survives until lexicalisation.
- [Analysis](numerals/analysis.py) exposes the tree, its value, the selected lexical forms, changes and output. `explain()` prints these stages. Only Japanese provides both a spelling and a pronunciation.
- [English](numerals/english.py) reuses the vocabulary of [Writer](int2en.py) and its [ordinal clitic](clitics.py). The new grammar uses the short scale and inserts *and* before an additive remainder below 100. It uses *zeroth* for 0. Inverted order is a cardinal option.
- [Spanish](numerals/spanish.py) reuses the [Spanish lexicon](int2es.py). The default is a standalone cardinal. Gender selects ordinary prenominal forms, with feminine agreement through *mil* and masculine agreement before *millón*. The caller supplies any noun. Use `ES_MILLARDO` with `millardo=True` for explicit trees using that unit.
- [Japanese](numerals/japanese.py) translates arithmetic nodes directly to [Place](int2ja/int2ja.py) and reuses the existing [counter and sound rules](int2ja/README.md). The supported contexts are `number`, `things`, `people`, `age`, `hour`, `minute`, `month` and `day`.

The shared range for unrestricted cardinals is |n| < 10¹⁶, the limit of the Japanese vocabulary. English and Spanish also accept larger magnitudes up to their respective scale limits. This is a generator for signed integers. It does not parse natural-language text. Digit strings with leading zeros, telephone numbers and years still have their own methods on `Writer`. The existing converters and [decimal decomposition experiments](decompose10.py) can be used independently.

## Running the tests

From the repository root, run the unit tests, the examples in this README
and the examples in the Japanese module in separate commands.

```sh
python3 -m unittest discover -v
python3 -m doctest README.md
python3 -m doctest int2ja/int2ja.py
```

[The shared tests](test_numerals.py) check structural equality, meaning-preserving transformations, context-sensitive realisation and CLI behaviour. They also compare the new readings with the original converters across the first thousand integers.

To run just one suite, choose the corresponding command.

```sh
python3 -m unittest -v test_numerals
python3 -m unittest -v test_int2en
python3 -m unittest -v test_int2es
python3 -m unittest -v int2ja.test_int2ja
python3 -m unittest -v test_decompose10
```
