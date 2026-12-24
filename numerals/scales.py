"""Scale arithmetic and vocabulary selection shared across languages."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

Entry = TypeVar("Entry")


class Scale(ABC, Generic[Entry]):
    """A language supplies the entries for its decimal units."""

    base = 10

    @classmethod
    @abstractmethod
    def vocabulary(cls) -> dict[int, Entry]:
        """Map each available unit to its lexical entry."""
        raise NotImplementedError

    @classmethod
    def relevant_vocabulary(cls, x: int) -> dict[int, Entry]:
        """Keep units no greater than the magnitude being decomposed."""
        return {unit: entry for unit, entry in cls.vocabulary().items() if unit <= x}


class ShortScale:
    """Decimal exponents of successive short-scale units."""

    grouping = 3

    @classmethod
    def illion(cls, n: int) -> int:
        return cls.grouping * (n + 1)


class LongScale:
    """Decimal exponents of long-scale units and their intermediate thousands."""

    grouping = 3

    @classmethod
    def illion(cls, n: int) -> int:
        return 2 * cls.grouping * n

    @classmethod
    def illiard(cls, n: int) -> int:
        return cls.illion(n) + cls.grouping
