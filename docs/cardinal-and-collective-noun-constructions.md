# Cardinal and collective-noun constructions

**Status — open question.** How should the grammar represent the difference
between *ten hundred* and *ten hundreds*?

## What is being counted?

Consider these two exchanges in English.

| Question | Answer | What the answer counts |
| --- | --- | --- |
| How many men? | Ten hundred men. | 1,000 men |
| How many hundreds are there in a thousand? | Ten hundreds. | 10 groups of 100 |

In *ten hundred men*, the whole cardinal *ten hundred* quantifies *men*.
A writer might prefer *one thousand men*. Either way, the question asks
for a count of men.

In *ten hundreds*, *ten* quantifies the noun *hundreds*. The answer to
“How many hundreds?” can be shortened to *ten*. The plural matters here.
Only the cardinal can directly quantify *men*. The result of substituting
the collective phrase, *ten hundreds men*, is ungrammatical.

## What the arithmetic leaves open

The [English grammar](../numerals/english/grammar.py) already offers two
decompositions of 1,000. The default gives *one thousand*. Choosing
`prefer_hundreds` gives *ten hundred* from `(1 × 10) × 100`.

Multiplication also tells us that ten groups of a hundred contain 1,000
items. Evaluating that product loses the distinction between the number
of groups and their combined size. A preference over arithmetic trees
cannot recover which quantity the question asked for.

One possible analysis keeps the cardinal *ten* as the quantifier in a
noun phrase headed by *hundred*. The head supplies the group size and
takes plural marking. On this account the utterance context determines
what is being counted. The writer can still rank alternative cardinal
readings within that context.

## When to revisit

- Start with *one hundred* and *two hundreds* as answers to the question
  “How many hundreds?” Can the analysis preserve the group count and the group
  size separately, even when the singular has the same form as a cardinal?
- For parsing, should *ten hundreds* yield a count of 10 with a unit of
  100, with 1,000 available by evaluation? What information would be
  needed to write the same phrase back?
- Investigate Spanish independently. In which contexts, if any, does
  *diez cientos* answer a question about groups of a hundred? What evidence
  would establish a corresponding cardinal construction before a noun?

This note leaves the current cardinal grammars and parser unchanged.
