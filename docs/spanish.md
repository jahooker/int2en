# Spanish numerals

[Quick start](../README.md) · [Shared generation API](generation.md) · [Parsing](parsing.md)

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

```sh
python3 -m numerals -l es --gender feminine 21 221 21000001
python3 -m numerals -l es --millardo 1000000000
```

## Gender and negative numbers

The [Spanish inflection rules](../numerals/spanish/realisation.py) and
[lexicon](../numerals/spanish/lexicon.py) give the standalone form by
default. When a noun follows, pass its gender and supply the noun yourself.
Feminine agreement passes through *mil*. The pre-head dependent of *millón* takes
masculine agreement.

```pycon
>>> from numerals import spell
>>> spell(21, "es", gender="masculine"), spell(21, "es", gender="feminine")
('veintiún', 'veintiuna')

```

In Spanish the writer can choose *millardo* while the noun determines
the gender of the final *veintiuno*.

```pycon
>>> from numerals import spanish
>>> es = spanish.Writer(millardo=True)
>>> es.spell(10**9 + 21, gender="masculine")
'un millardo veintiún'
>>> es.spell(10**9 + 21, gender="feminine")
'un millardo veintiuna'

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

## Inspect a Spanish numeral phrase

In *veintiún mil veintiuno*, the pre-head and post-head dependents of *mil* are
the same lexeme. Linearisation records the local agreement of each
occurrence. Inflection then shortens the first *veintiuno* to *veintiún*.

```pycon
>>> from numerals import spanish
>>> phrase = next(spanish.generate(21_021))
>>> phrase.pre_head, phrase.head, phrase.post_head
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
*quinientos* heads the phrase. Like bare *mil*, it has no pre-head dependent.

```pycon
>>> phrase = next(spanish.generate(531))
>>> phrase.pre_head, phrase.head
(None, Lexeme(lemma='quinientos'))
>>> phrase.post_head
TensCompound(tens=Lexeme(lemma='treinta'), units=Lexeme(lemma='uno'))
>>> tuple(item.lexeme.lemma for item in spanish.linearise(phrase.post_head))
('treinta', 'y', 'uno')

```

## Choose a scale

The default reading of 10⁹ is *mil millones*. Use `millardo=True` to
select *un millardo* or `millardo=False` to exclude it. Without a setting,
`decompositions` offers both when the choice changes the tree. Use
`ES_MILLARDO` to compose an explicit tree with that unit.

```pycon
>>> from numerals import spanish, spell
>>> spell(10**9, "es"), spell(10**9, "es", millardo=True)
('mil millones', 'un millardo')

```

Both `spanish.Writer` and [`spanish.cardinal()`](../numerals/spanish/converter.py)
accept a custom `scale` class. The writer defaults to *mil millones* and can
choose *millardo* when the scale includes it. The standalone converter always
uses the largest available unit, so its default reading uses *millardo*.

```pycon
>>> print(spanish.cardinal(10**9))
un millardo
>>> print(spanish.cardinal(-16, menos_or_negativo="negativo"))
dieciséis negativo

```

To customise the [Spanish scale](../numerals/spanish/scales.py), subclass
`spanish.Scale` and override `vocabulary()`.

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

## Further reading

The [guide to Spanish phrase structure](spanish-linguistic-structure.md)
uses *veintiún mil veintiuno* to illustrate how one phrase can support
independent numerical interpretation and written realisation.

The [note on collective nouns](cardinal-and-collective-noun-constructions.md#a-spanish-comparison)
discusses the distinction between *dos cientos* and *doscientos*.
