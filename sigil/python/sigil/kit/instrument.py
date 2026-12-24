"""A picture beside what is read from it, and a picture laid out at one size and shown at another."""

from __future__ import annotations

from typing import Any, Unpack

from sigil.elements import Element, box
from sigil.elements.keywords import PieceKeywords
from .pieces import panel, piece, section

__all__ = ["instrument", "thumbnail"]


def instrument(picture: Any, *readings: Any, picture_label: str = "Picture", readings_label: str = "Readings",
               **declared: Unpack[PieceKeywords]) -> Element:
    """A picture beside a panel of what is read from it, each under a heading of its own.

    The picture keeps the width it states and the readings take the rest;
    :func:`thumbnail` shows a large picture small. The two stand in an
    ``.instrument``.
    """
    return piece("instrument", (
        section(picture_label, picture, minor=True, flex_shrink=0),
        section(readings_label, panel(*readings, classes="code"), minor=True, flex_grow=1, flex_basis=0, min_width=0),
    ), {"flex_direction": "row", **declared})


# The width is a box's keyword too, and is this function's own here.
def thumbnail(*content: Any, size: tuple[float, float], width: float, **declared: Unpack[PieceKeywords]) -> Element:  # pyright: ignore[reportGeneralTypeIssues]
    """Content laid out in a box of ``size`` and shown at another ``width``, whole and in proportion."""
    across, down = size
    scale = width / across
    return piece("thumbnail", (
        box(*content, width=across, height=down, flex_shrink=0, scale=scale, transform_origin="0 0"),
    ), {"width": width, "height": down * scale, **declared})
