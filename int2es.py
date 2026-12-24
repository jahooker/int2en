"""Compatibility interface for the Spanish numeral converter."""

from numerals.scales import Scale as BaseScale
from numerals.spanish.converter import Scale, demo, int2es
from numerals.spanish.lexicon import (
    PL,
    SG,
    GrammaticalNumber,
    ciento,
    cientos_compounds,
    grammatical_number,
    maybe_apocopate,
    maybe_monophthongise,
    mil,
    tens,
)

__all__ = [
    "PL", "SG", "BaseScale", "GrammaticalNumber", "Scale", "ciento", "cientos_compounds",
    "demo", "grammatical_number", "int2es", "maybe_apocopate", "maybe_monophthongise",
    "mil", "tens",
]

if __name__ == "__main__":
    demo()
