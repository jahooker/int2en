"""A surface match keeps the grammatical structure and wording together."""

from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

Phrase = TypeVar("Phrase")


@dataclass(frozen=True)
class Match(Generic[Phrase]):
    phrase: Phrase
    lexemes: tuple[str, ...]
    text: str
    changes: tuple[str, ...]


def flags(value: Optional[bool], name: str) -> tuple[bool, ...]:
    if value is None:
        return False, True
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a boolean")
    return (value,)
