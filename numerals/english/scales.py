"""English names for short- and long-scale units."""

from typing import ClassVar

import numerals.scales as scales

from .lexicon import GROUP_SIZES, SCALE_PREFIXES, SCALE_UNITS, Lexeme


class Scale(scales.Scale[str]):
    """The English units common to both scales."""

    prefixes: ClassVar = SCALE_PREFIXES

    @classmethod
    def vocabulary(cls) -> dict[int, str]:
        return {n: word.lemma for n, word in SCALE_UNITS.items()}


def check_scale(scale: type[Scale]) -> None:
    if not isinstance(scale, type) or not issubclass(scale, Scale):
        raise TypeError("scale must be an English scale class")


class ShortScale(Scale, scales.ShortScale):
    @classmethod
    def vocabulary(cls) -> dict[int, str]:
        return super().vocabulary() | {
            10 ** cls.illion(n): f"{prefix}illion"
            for n, prefix in cls.prefixes.items()
        }


class LongScale(Scale, scales.LongScale):
    @classmethod
    def vocabulary(cls) -> dict[int, str]:
        return super().vocabulary() | {
            10 ** cls.illion(n): f"{prefix}illion"
            for n, prefix in cls.prefixes.items()
        } | {
            10 ** cls.illiard(n): f"{prefix}illiard"
            for n, prefix in cls.prefixes.items()
        }


SCALE = {n: Lexeme(name) for n, name in ShortScale.vocabulary().items()}
EN = (10, *sorted(SCALE))


def scale_heads(scale: type[Scale]) -> dict[int, Lexeme]:
    """Give generation and interpretation the same unambiguous scale inventory."""
    check_scale(scale)
    if scale is ShortScale:
        return SCALE
    heads: dict[int, Lexeme] = {}
    seen: set[Lexeme] = set()
    for n, name in scale.vocabulary().items():
        if type(n) is not int or n <= 1:
            raise ValueError(f"invalid scale unit {n!r}")
        head = Lexeme(name)
        if head in GROUP_SIZES and n != GROUP_SIZES[head]:
            raise ValueError(f"a {name} must denote {GROUP_SIZES[head]}")
        if head in seen:
            raise ValueError(f"ambiguous scale head {name!r}")
        seen.add(head)
        heads[n] = head
    return heads
