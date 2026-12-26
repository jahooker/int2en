# Spanish numeral structure, interpretation and realisation

In *veintiún mil veintiuno*, the pre-head and post-head dependents of *mil* are
both the lexeme *veintiuno*. Their positions explain why only the first
occurrence shortens. With a feminine noun, the same phrase gives
*veintiuna mil veintiuna*. Its denotation stays 21,021.

```pycon
>>> from numerals import spanish
>>> twenty_one = spanish.Lexeme("veintiuno")
>>> phrase = spanish.NumeralPhrase(twenty_one, spanish.MIL, twenty_one)
>>> spanish.realise(phrase)
'veintiún mil veintiuno'
>>> spanish.realise(phrase, gender="feminine")
'veintiuna mil veintiuna'
>>> spanish.denote(phrase)
21021

```

## Follow the phrase through the code

[Generation](../numerals/spanish/generation.py) and
[parsing](../numerals/spanish/parsing.py) arrive at the same
[constituents](../numerals/spanish/syntax.py) from different starting points.

```pycon
>>> from numerals import parse_all
>>> result, = parse_all("veintiún mil veintiuno", "es")
>>> result.lexical_tree == phrase == next(spanish.generate(21_021))
True
>>> result.tree == spanish.interpret(phrase)
True

```

[Realisation](../numerals/spanish/realisation.py) assigns agreement to each
occurrence. It can write the phrase without constructing an arithmetic tree.
[Semantics](../numerals/interpretation/spanish.py) interprets the phrase as 21 × 1,000 + 21. It needs no gender or spelling rules.

The lexicon treats *quinientos* as a single word. In *quinientos treinta
y uno*, that word contributes 500 and its post-head dependent contributes 31. The decimal
notation for 500 says nothing about how many words the speaker used.

## Compare two ways to say a billion

```pycon
>>> from numerals import formula
>>> for p in spanish.generate(10**9):
...     print(spanish.realise(p), "→", formula(spanish.interpret(p)))
mil millones → (1 × 1000) × 1000000
un millardo → 1 × 1000000000

```

The [writer](../numerals/writers/spanish.py) can rank these alternatives.
When using a [custom scale](spanish.md#choose-a-scale), pass the same
scale to `generate` and `interpret` so the two agree on the meaning of
each head.
