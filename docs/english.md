# English cardinal numerals

Let's think about the language of English cardinal numbers (integers).

Strings in this language include:

- "six"
- "one hundred"
- "three thousand and forty six"
- "seven hundred million, nine thousand, and two"
- "negative fifteen"

What is the structure of this language?
That is, what does its grammar look like?
What is its syntax?
And what are its semantics?

Each string in the language of English cardinals corresponds to an integer (an element of $\mathbb Z$).
"Six" corresponds to 6, "one hundred" to 100, "three thousand and forty six" to 3,046, "seven hundred million, nine thousand, and two" to 700,009,002, and "negative fifteen" to -15.
There is therefore a function `f` which takes strings in the language of English cardinals to elements of $\mathbb Z$.

It might be thought that there should be a function `g` that is the inverse of `f`, taking integers to their English-language form.
However, that would be to assume that there is just one way of pronouncing each integer.
That is not so, as can be demonstrated with cases like 1,500, which one may pronounce either as "one thousand, five hundred", or as "fifteen hundred".
Still, it is probably worth writing a function that takes integers to a "standard" pronunciation, or to a choice of pronunciations.

## Decomposing an integer

Let us begin with a relatively simple problem: that of decomposing an integer into a sum of powers of 10.
In base 10, this means enumerating the digits of that integer.

With recursion:

```python
def decompose(x: int, base: int = 10) -> list[int]:
    ''' Return a list `l` such that `x == sum(n * base ** i for i, n in enumerate(l))`.
    '''
    if base < 2: raise ValueError("base must be at least 2")
    if x < 0: return [-a for a in decompose(-x, base)]
    if x == 0: return []
    q, r = divmod(x, base)
    return [r, *decompose(q, base)]
```

With iteration:

```python
def decompose(x: int, base: int = 10) -> list[int]:
    ''' Return a list `l` such that `x == sum(n * base ** i for i, n in enumerate(l))`.
    '''
    if base < 2: raise ValueError("base must be at least 2")
    if x < 0: return [-a for a in decompose(-x, base)]
    l = []
    while x > 0:
        x, r = divmod(x, base)
        l.append(r)
    return l
```
