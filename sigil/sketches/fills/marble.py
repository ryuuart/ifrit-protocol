"""Marbled paper is a push and not a colour. Paint is thrown in bands on a bath, and what is done to it after is only where each place looks for its own.

A push is read from the colours of another fill, whose red says how far across and whose green how far down, and a half is no push at all. A rake is
stripes blurred until they rise and fall as one wave. Whatever is pushed is laid larger than it is shown, since past its edge there is nothing to look at.
"""

from __future__ import annotations

from sigil.elements import box
from sigil.fills import stripes, turbulence
from sigil.filters import blur, displacement_map

MADDER, PRUSSIAN, OCHRE, BUFF, LAMP = "#a3352b", "#1f3d5c", "#d09a3a", "#efe3c8", "#1a1c22"
BLEED = 60                                                      # how far each is laid past its window, every way


def bands():
    return stripes((BUFF, 7), (PRUSSIAN, 10), (OCHRE, 6), (BUFF, 4), (MADDER, 9), (LAMP, 4), (BUFF, 5), (PRUSSIAN, 5), (OCHRE, 9), (MADDER, 5))


def rake(apart: float, along: bool = False):
    """A wave across the bands: green goes from none to whole and back every ``apart``, and says how far up or down a place looks."""
    one, other = ("#ff8000", "#008000") if along else ("#80ff00", "#800000")
    return blur(stripes((one, apart / 2), (other, apart / 2), angle="180deg" if along else "90deg"), apart / 5.2)


def swirl(seed: int, frequency: float = 0.009):
    """Red and green that owe each other nothing, so that each place is pushed its own way."""
    return turbulence(type="fractalNoise", base_frequency=frequency, num_octaves=2, seed=seed)


# How far each step pushes. Several pushes that are short are finer than one that is long.
def stirred(paint=None):
    return displacement_map(displacement_map(paint or bands(), swirl(2), scale=64), swirl(7, 0.013), scale=52)


def raked(paint=None):
    return displacement_map(displacement_map(paint or stirred(), rake(88), scale=60), rake(44), scale=44)


def combed(paint=None):
    return displacement_map(paint or raked(), rake(11), scale=26)


STEPS = {"Thrown": bands, "Stirred": stirred, "Raked": raked, "Combed": combed}


def window(fill, width: float | str, height: float, bleed: float = BLEED, **declared):
    """A fill laid larger than it is shown, so that what it looks for past the edge is there."""
    return box(box(background=fill, position="absolute", left=-bleed, top=-bleed, right=-bleed, bottom=-bleed), width=width, height=height,
               position="relative", overflow="hidden", **declared)
