"""The language packages available to all shared entry points."""

from . import english, japanese, spanish

LANGUAGES = {"en": english, "es": spanish, "ja": japanese}


def get_language(language: str):
    try:
        return LANGUAGES[language]
    except KeyError:
        choices = ", ".join(LANGUAGES)
        raise ValueError(f"expected one of the following languages: {choices}") from None
