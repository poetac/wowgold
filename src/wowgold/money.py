"""Money helpers. All prices are integers in copper (1g = 100s = 10,000c)."""

from __future__ import annotations

import math

COPPER_PER_SILVER = 100
COPPER_PER_GOLD = 10_000


def gold(g: float) -> int:
    """Gold (float) -> copper (int)."""
    return int(round(g * COPPER_PER_GOLD))


def to_gold(c: float | int | None) -> float | None:
    if c is None or (isinstance(c, float) and math.isnan(c)):
        return None
    return c / COPPER_PER_GOLD


def fmt(c: float | int | None, short: bool = True) -> str:
    """Format copper like the game: 12g 34s 56c. short=True drops zero parts and coppers above 1g."""
    if c is None or (isinstance(c, float) and math.isnan(c)):
        return "-"
    c = int(round(c))
    sign = "-" if c < 0 else ""
    c = abs(c)
    g, rem = divmod(c, COPPER_PER_GOLD)
    s, cc = divmod(rem, COPPER_PER_SILVER)
    parts = []
    if g:
        parts.append(f"{g:,}g")
    if s or (g and not short):
        parts.append(f"{s}s")
    if cc and not (short and g >= 1) or not parts:
        parts.append(f"{cc}c")
    return sign + " ".join(parts)


def exact(c: float | int | None) -> str:
    """Copper with every part that isn't zero (1g 48s 46c, 2g 30s, 2g 5c): for an amount the owner checks against the
    game to the copper, like the Amount Paid on an auction mail. `fmt` drops the coppers above 1g."""
    if c is None or (isinstance(c, float) and math.isnan(c)):
        return "-"
    c = int(round(c))
    sign = "-" if c < 0 else ""
    g, rem = divmod(abs(c), COPPER_PER_GOLD)
    s, cc = divmod(rem, COPPER_PER_SILVER)
    parts = [f"{n:,}{u}" for n, u in ((g, "g"), (s, "s"), (cc, "c")) if n]
    return sign + (" ".join(parts) or "0c")


def net_after_cut(price: float, cut: float = 0.05) -> float:
    return price * (1.0 - cut)
