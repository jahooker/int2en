"""Arguments shared by the multilingual command and its language-specific parsers."""

import argparse
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Optional

from .expressions import Expr
from .preferences import Preference

Converter = Callable[[str], int | str | Expr]
Options = dict[str, Optional[str | bool]]


@dataclass
class Arguments(argparse.Namespace):
    numbers: list[str] = field(default_factory=list)
    parse: bool = False
    language: Optional[str] = None
    explain: bool = False
    context: Optional[str] = None

    ordinal: bool = False
    inverted: bool = False
    fuse_score: bool = False
    hundreds: bool = False
    preference: Optional[Preference] = None
    gender: Optional[str] = None
    millardo: bool = False
    kanji: bool = False
