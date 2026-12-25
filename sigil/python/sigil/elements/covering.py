"""The declarations that state several sides at once, and what one level of a cascade leaves of a weaker one's.

``padding`` states all four sides and ``padding_left`` one of them. Where
a stronger rule, the element itself or a restatement states every side,
nothing a weaker level says of one side is left, as CSS has it, and
``None`` for every side takes each side's back as well. What one element
or one rule states beside itself is not decided here: there one side's
stands over every side's.
"""

from __future__ import annotations

from typing import Any

__all__ = ["SIDES", "covered", "overlaid", "side", "without"]


def _around(name: str) -> tuple[str, ...]:
    """A name of all four sides as each side's, clockwise from the top: ``{}`` is where the side stands in it."""
    return tuple(name.format(side) for side in ("top", "right", "bottom", "left"))


#: The names that state several sides at once, each with one side's names in the order its value has them.
SIDES: dict[str, tuple[str, ...]] = {
    "border_color": _around("border_{}_color"),
    "border_style": _around("border_{}_style"),
    "border_width": _around("border_{}_width"),
    "padding": _around("padding_{}"),
    "margin": _around("margin_{}"),
    "inset": _around("{}"),
    "gap": ("row_gap", "column_gap"),
    "overflow": ("overflow_x", "overflow_y"),
    "grid_row": ("grid_row_start", "grid_row_end"),
    "grid_column": ("grid_column_start", "grid_column_end"),
}


def covered(name: str) -> tuple[str, ...]:
    """Every name whose place ``name`` takes in a weaker level: itself, and each side's where it states them all."""
    return (name, *SIDES.get(name, ()))


def side(every: Any, index: int, sides: int) -> Any:
    """What one side has of a value for all of them, which has one part for all, or as CSS shares them out."""
    if isinstance(every, str):
        every = every.split("/") if sides == 2 and "/" in every else every.split()
        every = tuple(part.strip() for part in every)
    if not isinstance(every, tuple) or not 1 <= len(every) <= sides:
        return every
    # The third side is as the first, and the fourth as the second, where they are not said.
    while index >= len(every):
        index = index - 2 if index >= 2 else 0
    return every[index]


def overlaid(under: dict, over: dict) -> dict:
    """The declarations ``over`` stated on top of ``under``: every side's over one side's as well as name over name."""
    merged = {**under, **over}
    if under and not SIDES.keys().isdisjoint(over):
        for name in SIDES.keys() & over.keys():
            for side in SIDES[name]:
                if side in under and side not in over:
                    del merged[side]
    return merged


def without(declared: dict, names) -> dict:
    """``declared`` with each of ``names`` taken back, and each side's where one states them all."""
    gone = {each for name in names for each in covered(name)}
    return declared if gone.isdisjoint(declared) else {name: value for name, value in declared.items()
                                                       if name not in gone}
