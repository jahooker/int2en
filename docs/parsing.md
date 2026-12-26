# Parse words back into trees

[Quick start](../README.md) · [Generation](generation.md) · [English](english.md) · [Spanish](spanish.md) · [Japanese](japanese.md)

[Generation](generation.md) starts with a value and chooses a way to express it.
Parsing starts with a complete expression and asks which analyses could
have produced it. Different trees can have the same value, and different
readings can share a spelling. The inverse API preserves those distinctions.

## Recover the structure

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
>>> from numerals import ES, as_hundreds, compose, evaluate, formula, spell
>>> from numerals.parsing import parse, parse_all, ParseError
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

## Resolve ambiguity

A single spelling can have two readings. Japanese 十 can express ordinary ten or ten things. Both readings have the same arithmetic tree.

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

- `parse_all` returns a tuple of distinct [analyses](../numerals/analysis.py). Identical analyses collapse to one, as when Spanish *dos* gives no clue to gender. Use `--explain` to see every analysis on the command line.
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

## How the inverse grammar works

[The shared parser](../numerals/parsing/__init__.py) normalises the input and asks the selected language to recognise a complete numeral. A negative marker applies to the entire tree, including when it follows a Spanish numeral.

[English](../numerals/english/parsing.py) recovers the cardinal lemma of a final ordinal and tries the permissible word orders. Both *twenty-one* and *one and twenty* give the same `TensCompound`. The parser splits larger phrases at their highest scale head. It [interprets](../numerals/interpretation/english.py) the resulting phrase, checks that the English generator licenses that structure for the value and verifies that writing it reproduces the input.

```pycon
>>> from numerals import english, parse_all
>>> result, = parse_all("fifteen hundred", "en")
>>> result.lexical_tree
NumeralPhrase(pre_head=Lexeme(lemma='fifteen'), head=Lexeme(lemma='hundred'), post_head=None)
>>> english.interpret(result.lexical_tree) == result.tree
True

```

In *a dozen* and *one dozen*, the coefficient has two possible forms.
The arithmetic tree preserves the grouping. The lexical tree preserves
the speaker's choice of words.
The counting context accepts both *twelve* and *a dozen* regardless of
which one the writer would choose.

```pycon
>>> parse("a dozen", "en") == parse("one dozen", "en")
True
>>> [formula(parse(s, "en", context="things")) for s in ("twelve", "a dozen")]
['(1 × 10) + 2', '1 × 12']
>>> order, = parse_all("one dozen", "en")
>>> spell(order.tree, "en"), english.realise(order.lexical_tree)
('a dozen', 'one dozen')

```

In *a dozen and a half*, the final half takes its unit from *a dozen*.
In *one and a half dozen*, the whole and the half both precede *dozen*.
Use the lexical tree to recover the original wording.

```pycon
>>> order, = parse_all("one and a half dozen", "en")
>>> order.tree == parse("a dozen and a half", "en")
True
>>> formula(order.tree)
'(1 × 12) + (12 ÷ 2)'
>>> spell(order.tree, "en"), english.realise(order.lexical_tree)
('a dozen and a half', 'one and a half dozen')

```

For *half a dozen* the parser recovers a single halving operation.
In *two and a half thousand*, *thousand* occurs once in the phrase
and supplies the unit for both parts of the arithmetic expression.

```pycon
>>> formula(parse("half a dozen", "en"))
'12 ÷ 2'
>>> tree = parse("two and a half thousand", "en", context="number")
>>> formula(tree), evaluate(tree), spell(tree, "en")
('(2 × 1000) + (1000 ÷ 2)', 2500, 'two and a half thousand')

```

Spanish and Japanese use the [shared reconstruction algorithm](../numerals/parsing/recognition.py). It splits at the largest overt scale and recursively builds the arithmetic product and optional remainder.

- [**Spanish**](../numerals/spanish/parsing.py) indexes the outputs of the existing inflection rules. *Cien* and *ciento* supply the same subtree. Bare *mil* supplies an implicit coefficient of one. In *mil millones* that whole thousand is the coefficient of *millones*.
- [**Japanese**](../numerals/japanese/parsing.py) uses a segmenter built from the kanji and the surface parts produced by the existing sound rules. In ろっぴゃく, ろっ contributes six and ぴゃく contributes the scale hundred. The segmenter tries all matching prefixes and bounds the search by the four available four-digit groups.

The Japanese parser reads the current counter definitions on each call. You can
[add a counter](japanese.md#inspect-or-extend-the-model) after importing
`numerals`. If a whole word such as はたち shares a reading with another entry
or with a regular counter construction, `parse_all()` returns every matching
analysis. Use `parse()` when you expect a single tree.

Each candidate must pass the forward grammar's structural and range checks **and** reproduce the complete input. This final check enforces *and*, hyphens, agreement, counter limits and phonological environments without duplicating those rules. Input is lowercased, normalised to Unicode NFC and stripped of excess whitespace. Accents, punctuation and word boundaries still matter. For example, the British grammar accepts *one hundred and five* and rejects *one hundred five*.

## Scope and tests

The parser recognises complete arithmetic numerals. It does not extract
numbers from running prose. Sequential readings such as *nineteen oh one*
belong to [generation from digit strings](english.md#read-english-digit-strings-and-years).
The Spanish parser accepts both initial *menos* and a final *negativo* or
*negativa*.

The [parsing tests](../tests/test_parsing.py) cover alternative decompositions,
invalid expressions, ambiguity and round trips. For a supported analysis
`a`, `parse_all(a.text, language)` should include `a`. When the input
determines a unique tree, `parse(a.text, language)` should recover `a.tree`.

Run these commands from the repository root.

```sh
python3 -m unittest -v tests.test_parsing
python3 -m doctest docs/parsing.md
```
