"""Stocks: the paper a sheet is of, and the heights of its grain."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import cos, sin
from random import Random

from sigil import color as colors
from sigil import fills
from sigil._checked import number
from sigil.color import Color
from sigil.compositor import Drawing, _node
from sigil.draw import Graphics
from .amounts import grey

__all__ = ["COTTON", "LAID", "SMOOTH", "Stock", "grain", "height"]

# The tooth that is drawn from black to white. A finer one is drawn in less of that range, and a coarser one stands higher.
_FULL = 0.38


@dataclass(frozen=True)
class Stock:
    """The paper of a sheet: its colour, how rough it is, and how its grain stands."""

    color: Color = "#f1eadc"
    roughness: float = 0.95
    #: How far the peaks of the grain stand over its valleys, in units: where a film breaks, and what a low light shows.
    tooth: float = _FULL
    #: How many fibres lie in the felt, 1 being those of cotton.
    fibres: float = 1.0
    #: Whether the wires of the mould it was lifted on have left their lines.
    wires: bool = False
    #: A drawing of the heights of a grain of the author's own, white at its peaks, such as the scan of a sheet. It is
    #: laid over the whole sheet in place of the generated one.
    grain: Drawing | None = None

    def __post_init__(self) -> None:
        colors.rgba(self.color)
        number("roughness", self.roughness, "an amount from 0 to 1", least=0.0, most=1.0)
        number("tooth", self.tooth, "how many units its peaks stand over its valleys", least=0.0)
        number("fibres", self.fibres, "how many fibres there are, 1 being those of cotton", least=0.0)


#: A calendered sheet, which has hardly a grain.
SMOOTH = Stock(tooth=0.0456, fibres=0)
#: A soft sheet of cotton with the grain of the felt it dried on.
COTTON = Stock()
#: A sheet with the lines of the wires it was lifted on.
LAID = Stock(tooth=0.304, wires=True)


def height(stock: Stock) -> float:
    """How far white stands over black in the drawing of a grain, in units."""
    return stock.tooth if stock.grain is not None else max(stock.tooth, _FULL)


@lru_cache(maxsize=16)
def _generated(tooth: float, fibres: float, wires: bool, wide: float, high: float) -> Graphics:
    """A generated grain, kept for the last few that were asked for, since many sheets are of one paper."""
    pen, chance, share = Graphics(wide, high), Random(4), min(tooth / _FULL, 1.0)
    pen.no_stroke()
    pen.fill(fills.turbulence((grey(0.5 - share / 2), 0.2), (grey(0.5 + share / 2), 0.8), type="fractalNoise",
                              base_frequency=(0.62, 0.45), num_octaves=3, seed=2))
    pen.rect(0, 0, wide, high)
    if wires:
        pen.fill(fills.stripes(("#00000098", 1.4), ("#ffffff78", 2.2), angle="90deg", softness=1))
        pen.rect(0, 0, wide, high)
    pen.no_fill()
    # Most of them are short, and some long ones lie across.
    for _ in range(int(0.012 * fibres * wide * high)):
        x, y = chance.uniform(0, wide), chance.uniform(0, high)
        way, bend = chance.gauss(1.4, 0.9), chance.gauss(0, 0.6)
        long = chance.uniform(6, 13) if chance.random() < 0.2 else chance.uniform(1.5, 4)
        pen.stroke("#ffffffa0" if chance.random() < 0.65 else "#00000080")
        pen.stroke_width(chance.uniform(0.3, 0.6))
        pen.bezier(x, y, x + long * cos(way), y + long * sin(way), x + 2 * long * cos(way + bend),
                   y + 2 * long * sin(way + bend), x + 3 * long * cos(way + bend), y + 3 * long * sin(way + bend))
    # Nobody draws on it again, so what wears it has nothing to ask it in a later frame.
    pen._lasting = True
    return pen


def grain(stock: Stock, wide: float, high: float) -> Drawing:
    """The heights of a sheet of a stock, white at its peaks, to be laid over all of it."""
    return _generated(stock.tooth, stock.fibres, stock.wires, wide, high) if stock.grain is None else _node(stock.grain)
