"""Colours, shares and chance, each for one number or for an array of them."""

import numpy as np

from sigil.color import rgba


def colour(text):
    """The first three numbers of a colour, to be reckoned with."""
    return np.array(rgba(text)[:3])


def light_of(shown):
    """The light a colour stands for; ``shown_as`` is the way back."""
    return np.clip(shown, 0, 1) ** 2.2


def shown_as(light):
    return np.clip(light, 0, 1) ** (1 / 2.2)


def eased(share):
    """``sigil.motion.smoothstep`` from 0 to 1, which is for one number, for an array too."""
    share = np.clip(share, 0, 1)
    return share * share * (3 - 2 * share)


@np.errstate(over="ignore")
def chance(*cells):
    """A number from 0 to 1 for a cell, the same every time it is asked for."""
    mixed = sum(np.asarray(cell).astype(np.uint32) * np.uint32(factor) for cell, factor in zip(cells, (374761393, 668265263, 2147483647)))
    mixed = (mixed ^ (mixed >> np.uint32(13))) * np.uint32(1274126177)
    return ((mixed ^ (mixed >> np.uint32(16))) & np.uint32(0xFFFFFF)) / 2**24


def waves(x, y, size, seed):
    """Smooth chance from 0 to 1 over a plane, its hills about ``size`` apart.

    ``sigil.motion.noise`` takes arrays too, but it is in the middle of its range at every corner of its grid and seldom near its ends,
    and here points lie on such corners, and what grows where is told by how near an end it is.
    """
    x, y = np.asarray(x) / size, np.asarray(y) / size
    column, row = np.floor(x).astype(int), np.floor(y).astype(int)
    across, down = eased(x - column), eased(y - row)

    def corner(right, below):
        return chance(column + right, row + below, seed)

    return ((corner(0, 0) * (1 - across) + corner(1, 0) * across) * (1 - down)
            + (corner(0, 1) * (1 - across) + corner(1, 1) * across) * down)


ROUND = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
