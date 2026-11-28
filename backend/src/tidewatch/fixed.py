"""Fixed-point arithmetic for game quantities.

All goods, gold and rates in game state are integers in thousandths ("milli-units"),
so that results never depend on floating-point behaviour. ``fp(2.5) == 2500``.
Population, crew and hull are plain whole integers.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal

Q = 1000
"""Scale factor: 1 unit == Q milli-units."""


def fp(value: int | float | str | Decimal) -> int:
    """Convert a human-readable number (e.g. from a balance file) to fixed-point."""
    if isinstance(value, bool):
        raise TypeError("bool is not a quantity")
    if isinstance(value, int):
        return value * Q
    scaled = Decimal(str(value)) * Q
    return int(scaled.to_integral_value(rounding=ROUND_HALF_EVEN))


def mul(a: int, b: int) -> int:
    """Multiply a fixed-point value by a fixed-point factor (floors toward -inf)."""
    return (a * b) // Q


def ratio(numerator: int, denominator: int) -> int:
    """Return numerator/denominator as a fixed-point factor (0 if denominator is 0)."""
    if denominator == 0:
        return 0
    return (numerator * Q) // denominator


def scale_int(n: int, factor: int) -> int:
    """Multiply a whole integer (e.g. pop) by a fixed-point factor, flooring."""
    return (n * factor) // Q


def fmt(a: int, decimals: int = 1) -> str:
    """Format a fixed-point value for display, e.g. ``fmt(2500) == '2.5'``."""
    sign = "-" if a < 0 else ""
    whole, rem = divmod(abs(a), Q)
    if decimals <= 0:
        return f"{sign}{whole}"
    frac = rem // (Q // (10**decimals))
    text = f"{sign}{whole}.{frac:0{decimals}d}"
    if text.endswith("." + "0" * decimals):
        text = text[: -(decimals + 1)]
    return text
