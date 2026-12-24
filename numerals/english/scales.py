"""English names for short- and long-scale units."""

from typing import ClassVar

from .. import scales


class Scale(scales.Scale[str]):
    """The English units common to both scales."""

    # million, billion, etc.
    prefixes: ClassVar = {
        1: 'm',
        2: 'b',
        3: 'tr',
        4: 'quadr',
        5: 'quint',
        6: 'sext',
        7: 'sept',
        8: 'oct',
        9: 'non',
        10: 'dec',
        11: 'undec',
        12: 'duodec',
    }

    @classmethod
    def vocabulary(cls) -> dict[int, str]:
        return {100: "hundred", 1000: "thousand"}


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
