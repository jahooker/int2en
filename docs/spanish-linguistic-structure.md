# Spanish numeral structure, interpretation and realisation

**Status — proposed follow-up.** Give Spanish phrases the same independence
as [English phrases](../numerals/english/syntax.py). A caller should be able
to construct a phrase by hand, ask what integer it denotes and ask how to
write it. Neither the lexemes nor the syntax should depend on arithmetic
expressions or parsing.

## Start with 21,021

In *veintiún mil veintiuno*, the coefficient of *mil* and the tail are
both the lexeme *veintiuno*. Their positions explain why only the first
occurrence shortens. With a feminine noun, the same phrase gives
*veintiuna mil veintiuna*. Its denotation stays 21,021.

The proposed interface would let us test both interpretations directly.

```python
from numerals import spanish

twenty_one = spanish.Lexeme("veintiuno")
phrase = spanish.NumeralPhrase(twenty_one, spanish.MIL, twenty_one)

assert spanish.denote(phrase) == 21_021
assert spanish.realise(phrase) == "veintiún mil veintiuno"
assert spanish.realise(phrase, gender="feminine") == "veintiuna mil veintiuna"
```

The converse is equally useful. *Mil millones* and *un millardo* have
different structures and the same value. When the scale permits both,
`spanish.generate(10**9)` should offer both, in that order, and the
writer should be able to choose between them.

## Implementation plan

1. Extract the lexemes and constituent types from the [current grammar](../numerals/spanish/grammar.py)
   into `lexicon.py` and `syntax.py`. Preserve Spanish distinctions such as
   lexical *veintiuno*, compound *treinta y uno*, bare *mil* and lexical
   hundreds such as *quinientos*.
2. In `semantics.py`, define `denote(phrase)` and retain `interpret(phrase)`
   for the shared arithmetic expression. Bare *mil* denotes 1,000 without
   an overt *uno*. In *quinientos treinta y uno*, the head itself denotes
   500 and the tail contributes 31.
3. In `realisation.py`, reuse the existing sequence of occurrences for
   agreement, apocope, plural marking and the choice between *cien* and
   *ciento*. The [generic tree proposal](lexical-trees.md) can wait.
4. In `generation.py`, build phrases directly from integers. Use the same
   scale inventory for generation and interpretation. Keep scale, sign
   and ranking preferences on the [writer](../numerals/spanish/writer.py)
   and supply gender with each utterance.
5. Once generation works independently, adapt the [parser](../numerals/spanish/parsing.py)
   to recover phrases, check their written forms and interpret them.
   Preserve the public expression and analysis interfaces.

## Checks for completion

- A fresh Python process can construct and realise the example above
  without importing arithmetic or parsing. Denotation works without
  importing realisation.
- Every generated phrase denotes its input under the same scale. Check
  both readings of 10⁹ and a custom scale that omits *millardo*.
- Preserve the existing [Spanish tests](../tests/generation/test_spanish.py),
  including agreement through *mil* and masculine agreement before *millón*.
  Check both negative markers, lexeme and syllable counts, and parsing
  round trips for each supported gender.
