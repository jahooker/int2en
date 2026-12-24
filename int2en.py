#!python3
"""Compatibility interface for the English numeral writer."""

from numerals.english.writer import (
    Cardinal,
    NumType,
    Ordinal,
    Vocabularies,
    Writer,
    asyndeton,
    demo,
    minus,
    negative,
    nwise_from_back,
    polysyndeton,
    syndeton,
)
from numerals.scales import LongScale, Scale, ShortScale

__all__ = [
    "Cardinal", "LongScale", "NumType", "Ordinal", "Scale", "ShortScale", "Vocabularies",
    "Writer", "asyndeton", "demo", "minus", "negative", "nwise_from_back", "polysyndeton",
    "syndeton",
]

if __name__ == "__main__":
    demo()
