"""Marbled paper is a push and not a colour. Paint is thrown in bands on a bath, and what is done to it after is only where each place looks for its own.

A push is read from the colours of another fill, whose red says how far across and whose green how far down, and a half is no push at all. A rake is
stripes whose green falls to nothing at each tooth: a tooth drags the paint with it most where it goes and less the farther off, so between two of
them the bands stand back as rounded tongues, and at each they run to a point the way it was drawn. Whatever is pushed is laid larger than it is
shown, since past its edge there is nothing to look at.
"""

from __future__ import annotations

import numpy as np

from sigil.elements import box
from sigil.fills import stripes, turbulence
from sigil.filters import displacement_map

MADDER, PRUSSIAN, OCHRE, BUFF, LAMP = "#a3352b", "#1f3d5c", "#d09a3a", "#efe3c8", "#1a1c22"
BLEED = 60                                                      # how far each is laid past its window, every way


def bands():
    return stripes((BUFF, 7), (PRUSSIAN, 10), (OCHRE, 6), (BUFF, 4), (MADDER, 9), (LAMP, 4), (BUFF, 5), (PRUSSIAN, 5), (OCHRE, 9), (MADDER, 5))


def drag(turn, grip: float = 2.6):
    """How far paint is dragged at a part of the way from one tooth to the next, 1 at a tooth and 0 half way between two."""
    away = np.cosh(grip * (1 - 2 * np.abs(np.mod(turn + 0.5, 1) - 0.5)))
    return (away - 1) / (np.cosh(grip) - 1)


def rake(apart: float, parts: int = 18):
    """A comb drawn down the bath, with a tooth every ``apart``: green says that each place looks up by as much as the paint there was dragged."""
    level = 1 - drag(np.arange(parts) / parts)
    return stripes(*(((0.5, float(green), 0), apart / parts) for green in level), angle="90deg", softness=apart / parts)


def swirl(seed: int, frequency: float = 0.009):
    """Red and green that owe each other nothing, so that each place is pushed its own way."""
    return turbulence(type="fractalNoise", base_frequency=frequency, num_octaves=2, seed=seed)


# How far each step pushes. Several pushes that are short are finer than one that is long.
def stirred(paint):
    return displacement_map(displacement_map(paint, swirl(2), scale=64), swirl(7, 0.013), scale=40)


def raked(paint):
    return displacement_map(paint, rake(76), scale=44)


def combed(paint):
    return displacement_map(paint, rake(9), scale=22)


#: What is done to the bath, one after another: each is given the paint as the one before it left it.
STEPS = {"Thrown": bands, "Stirred": stirred, "Raked": raked, "Combed": combed}


def paper():
    return combed(raked(stirred(bands())))


def window(fill, width: float | str, height: float, bleed: float = BLEED, **declared):
    """A fill laid larger than it is shown, so that what it looks for past the edge is there."""
    return box(box(background=fill, position="absolute", left=-bleed, top=-bleed, right=-bleed, bottom=-bleed), width=width, height=height,
               position="relative", overflow="hidden", **declared)
