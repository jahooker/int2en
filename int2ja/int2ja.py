"""Compatibility module and direct script for the Japanese converter."""

if not __package__:
    # Direct execution inside int2ja/ puts only that directory on the import path.
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from numerals.japanese.realisation import (
    CONTEXTS,
    GEMINATING,
    GROUP,
    LARGE_UNITS,
    LEXICON,
    LIMIT,
    MINUS,
    UNITS,
    VOICED,
    Analysis,
    Change,
    Composition,
    Context,
    CounterPhrase,
    Lexeme,
    LexicalTree,
    NegativePhrase,
    NumeralPhrase,
    Place,
    Selection,
    Surface,
    analyse,
    compose,
    int2ja,
    lexicalise,
    linearise,
    main,
    orthography,
    realise,
)

__all__ = [
    "CONTEXTS", "GEMINATING", "GROUP", "LARGE_UNITS", "LEXICON", "LIMIT", "MINUS",
    "UNITS", "VOICED", "Analysis", "Change", "Composition", "Context", "CounterPhrase",
    "Lexeme", "LexicalTree", "NegativePhrase", "NumeralPhrase", "Place", "Selection",
    "Surface", "analyse", "compose", "int2ja", "lexicalise", "linearise", "main",
    "orthography", "realise",
]

if __name__ == "__main__":
    main()
