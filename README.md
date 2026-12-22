# int2en

Convert integers to words in English, Spanish and Japanese. The same number
can have several readings. For example, English speakers can read 1901 as
“one thousand, nine hundred and one” or, as a year, “nineteen oh one”.

## Quick start

Use **Python 3.10 or newer** from the repository root. The converters and
tests use only the standard library. NumPy is optional and needed only for
the random demos in `int2en.py` and `int2es.py`.

```python
from int2en import Writer
from int2es import int2es
from int2ja import int2ja

english = Writer(two_part_strategy=Writer.tens_first)
print(english.cardinal(306))     # three hundred and six
print(int2es(306))               # trescientos seis
print(int2ja(306))               # さんびゃくろく
print(int2ja(306, kanji=True))   # 三百六
```

## English

[Writer](int2en.py) lets you choose how to combine tens and units. Pass
`Writer.tens_first` for “twenty-one” or `Writer.tens_last` for “one and twenty”.
The default scale is `ShortScale`, where a billion is 10⁹. Pass
`scale=LongScale` for a billion of 10¹².

```python
from int2en import Writer

writer = Writer(two_part_strategy=Writer.tens_first)
print(writer.cardinal(121))               # one hundred and twenty-one
print(writer.ordinal(121))                # one hundred and twenty-first
print(writer.ordinal_indicator(112))      # th
print(writer.yearlike(1901))              # nineteen oh one
print(writer.digitwise(101))              # one zero one
print(writer.bunched("004405", step=2))   # oh oh forty-four oh five
```

Use a string with `bunched()` to preserve leading zeros. Set `step` to the
group size and `start` to the length of a shorter first group.
The [notes on English numerals](int2en.md) explore how to decompose an
integer into digits.

## Spanish

[int2es()](int2es.py) returns Spanish cardinal numbers. Compare how *uno*
changes before *mil* and *millones*, and how *cien* becomes *ciento* when
followed by more digits in the same hundred.

```python
from int2es import int2es

print(int2es(21))                                  # veintiuno
print(int2es(21_000))                              # veintiún mil
print(int2es(31_000_000))                          # treinta y un millones
print(int2es(100))                                 # cien
print(int2es(101))                                 # ciento uno
print(int2es(-16))                                 # menos dieciséis
print(int2es(-16, menos_or_negativo="negativo"))   # dieciséis negativo
```

## Japanese

`int2ja()` returns hiragana by default. Use `kanji=True` for the written
form. The default `number` context accepts integers with an absolute value
below 10¹⁶. Other contexts select readings for things, people, ages, hours,
minutes, months and days of the month.

```python
from int2ja import int2ja

print(int2ja(4))                                # よん
print(int2ja(4, context="people"))              # よにん
print(int2ja(4, context="month"))               # しがつ
print(int2ja(4, context="day"))                 # よっか
print(int2ja(4, context="day", kanji=True))     # 四日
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

## Running the tests

From the repository root, run both commands. The first discovers all unit
tests, including the decomposition tests. The second checks the examples
in the Japanese module.

```sh
python3 -m unittest -v
python3 -m doctest -v int2ja/int2ja.py
```

To run just one suite, choose the corresponding command.

```sh
python3 -m unittest -v test_int2en
python3 -m unittest -v test_int2es
python3 -m unittest -v int2ja.test_int2ja
python3 -m unittest -v test_decompose10
```
