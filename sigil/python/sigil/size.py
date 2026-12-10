"""The size of a sketch's frame."""

from __future__ import annotations

from typing import NamedTuple

__all__ = ["Size"]


class Size(NamedTuple):
    """A frame's width and height in units, which unpack as ``width, height``."""

    width: float
    height: float
