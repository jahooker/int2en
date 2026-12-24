"""English names for short- and long-scale units."""

from typing import ClassVar

from .. import scales
from .lexicon import SCALE_PREFIXES, SCALE_UNITS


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
