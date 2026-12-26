# Numerals

English *twenty-one* combines two lexemes. Spanish *veintiuno* is one
lexeme. Both denote 21. The grammar of each language determines which
phrases it recognises and how to write them. A separate
[interpreter](numerals/interpretation/) assigns an arithmetic meaning
to a phrase.

```pycon
>>> from numerals import english, recognise, spanish
>>> en, = recognise("twenty-one", "en")
>>> es, = recognise("veintiuno", "es")
>>> en, es
(TensCompound(tens=Lexeme(lemma='twenty'), units=Lexeme(lemma='one')), Lexeme(lemma='veintiuno'))
>>> english.realise(en), spanish.realise(es)
('twenty-one', 'veintiuno')
>>> english.denote(en), spanish.denote(es)
(21, 21)

```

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

Use a language package directly when you already know the language.

```pycon
>>> from numerals import english, spanish, japanese
>>> english.spell("1901", context="year")
'nineteen oh one'
>>> spanish.spell(221, gender="feminine")
'doscientas veintiuna'
>>> japanese.spell(20, context="age", kanji=True)
'二十歳'
>>> japanese.analyse(20, context="age").hiragana
'はたち'

```

On the command line, compare all three languages or select one with `-l`.
Add `--explain` to see the arithmetic, lexemes and spelling rules.

```sh
python3 -m numerals 11 1000 10000 -1_000_000
python3 -m numerals --explain 21_021
python3 -m numerals -l en --context year 1901 2012
python3 -m numerals -l es --gender feminine 21 221 21000001
python3 -m numerals -l ja --context age --explain 20 21
```

## Guides

| Guide | Topics |
| --- | --- |
| [Generation](docs/generation.md) | Compare languages, inspect trees, rank readings and count lexemes or syllables |
| [English](docs/english.md) | Ordinals, [years and digit strings](docs/english.md#read-english-digit-strings-and-years), [counting groups](docs/english.md#count-things), halves and formatting |
| [Spanish](docs/spanish.md) | Gender agreement, shortened forms, negative numbers and scale choices |
| [Japanese](docs/japanese.md) | Kanji, hiragana, [counters and their ranges](docs/japanese.md#supported-contexts) and sound changes |
| [Parsing](docs/parsing.md) | Recognise phrases, interpret them and resolve ambiguous readings |

All three languages support ordinary cardinals with absolute value below
10¹⁶. English and Spanish also support larger values within their scales.

## Python version support

We support all stable Python versions that still receive
[security updates from CPython](https://devguide.python.org/versions/).
We review support each October and announce increases to the minimum
version here in advance.

**Python 3.11 will be the next minimum.** We still test Python 3.10 to
give users time to upgrade, although CPython has ended support for it.

## Running the tests

Run the unit tests and documentation examples from the repository root.

```sh
python3 -m unittest discover -v
python3 -m doctest README.md docs/*.md numerals/japanese/realisation.py
```

To focus on one language, run its test module and guide. For example, to
check Spanish, run

```sh
python3 -m unittest -v tests.generation.test_spanish
python3 -m doctest docs/spanish.md
```

See the [generation tests](tests/generation/) and [parsing tests](tests/test_parsing.py)
for more specific checks.

## Project notes

- [Repository layout and implementation](docs/generation.md#repository-layout)
- [Cardinal and collective-noun constructions](docs/cardinal-and-collective-noun-constructions.md)
- [Spanish phrase structure and interpretation](docs/spanish-linguistic-structure.md)
- [Should `LexicalTree` be `Tree[Lexeme]`?](docs/lexical-trees.md)
- [Style guide](docs/style.md)
