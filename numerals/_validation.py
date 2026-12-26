"""Validate integer inputs to the grammars and arithmetic helpers."""


def check_integer(n: object) -> int:
    """Return the input unchanged if it is an integer other than a boolean."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("expected an integer, excluding bool")
    return n


def check_magnitude(n: int, limit: int) -> None:
    check_integer(n)
    if abs(n) >= limit:
        raise ValueError(f"magnitude must be below {limit:,}")
