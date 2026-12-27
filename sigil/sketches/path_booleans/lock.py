"""A pin tumbler lock, cut open along its key, and the key that is cut for it.

The key lies with its back at 0 and its shoulder at 0, and its blade goes to the right. The plug is a round bar that the key turns,
and the shell is what it lies in. A pin in two parts stands over each cut. The lock and its figures are of this sheet's own making.
"""

from collections.abc import Sequence
from functools import lru_cache
from math import pi, radians, tan
from typing import NamedTuple

import numpy as np

from path_booleans.workshop import together
from sigil import Path, Transform, brush, paths, shapes

HIGH, REACH = 8.5, 26                           # of the blade: how high, and from the shoulder to where the point begins
FIRST, APART = 5.5, 3.9                         # from the shoulder to the first pin, and from each to the next
STEP, FLAT, FLANKS = 0.4, 1.0, radians(100)     # what one depth is, how wide the floor of a cut is and how far its sides open
SHEAR, FLOOR, TOP = -11.4, -4.6, -26            # where the plug ends and the shell begins, how low a pin can go, and the end of its bore
RADIUS, DRIVER = 1.35, 4.6                      # of a pin, and how long its upper part is
PLUG = 6.35                                     # its radius
TOLERANCE = 0.05                                # how far from the shear line a joint may stand for the plug to turn
HAIR = 0.02                                     # of area, in square millimetres: what two that only touch may seem to share

PLACES = [FIRST + APART * at for at in range(5)]


def blank() -> Path:
    """A bow with a hole for a ring, united with a blade that comes to a point."""
    bow = paths.union(shapes.rounded(shapes.regular_polygon(6, radius=13.4, x=-16.5, y=-HIGH / 2), 4), Path.rect(-6, -HIGH - 1.6, 6, HIGH + 3.2))
    blade = Path.polygon([(-6, 0), (-6, -HIGH), (REACH, -HIGH), (REACH + 4.4, -HIGH / 2 + 0.3), (REACH + 1.6, 0)])
    return paths.subtract(paths.union(bow, blade), shapes.xywh(-26, -HIGH / 2 - 4, 4.4, 8, corner_radius=2.2))


def cuts(depths: Sequence[int]) -> list[Path]:
    """What a wheel takes away for each depth: a V with a flat floor."""
    out = FLAT / 2 + tan(FLANKS / 2) * 8
    return [Path.polygon([(x - FLAT / 2, y), (x + FLAT / 2, y), (x + out, y - 8), (x - out, y - 8)])
            for x, y in zip(PLACES, (depth * STEP - HIGH for depth in depths))]


def key(depths: Sequence[int]) -> Path:
    return paths.subtract(blank(), *cuts(depths))


def pin(x: float, foot: float, joint: float) -> Path:
    """The lower part of a pin, blunt at the point, from its foot up to where it ends."""
    slope = RADIUS - 0.4
    return Path.polygon([(x - RADIUS, foot - slope), (x - 0.4, foot), (x + 0.4, foot), (x + RADIUS, foot - slope),
                         (x + RADIUS, joint), (x - RADIUS, joint)])


def domed(x: float, foot: float, joint: float) -> Path:
    """The lower part of a pin, its upper end as round as the plug, so that it stands nowhere out of the plug as that turns."""
    return paths.intersect(pin(x, foot, joint), Path.circle(x, joint + PLUG, PLUG))


def foot(cut: Path, x: float) -> float:
    """How low a pin comes down over a key: the lowest place where it takes nothing of it, or the end of its way."""
    high, low = -HIGH - 0.5, FLOOR
    if paths.intersect(cut, pin(x, low, -20)).area() < 1e-6:
        return low
    while low - high > 0.002:
        middle = (low + high) / 2
        if paths.intersect(cut, pin(x, middle, -20)).area() < 1e-6:
            high = middle
        else:
            low = middle
    return high


class Lock(NamedTuple):
    """A lock pinned for some depths with a key in it that was cut to some, and all that comes of the two."""

    depths: tuple[int, ...]
    cut: Path
    drawn_out: np.ndarray                       # how far the key is out, in rising order
    feet: np.ndarray                            # for each of those, where the five pins stand

    @property
    def lengths(self) -> list[float]:
        """Of the lower parts of the pins: each fills the room from its depth to the shear line, and so is what the lock knows of its key."""
        return [depth * STEP - HIGH - SHEAR for depth in self.depths]

    def joints(self, out: float = 0) -> list[float]:
        """How far over the shear line each joint stands, below 0 under it, with the key as far out as that."""
        return [SHEAR + length - at for at, length in zip(self.standing(out), self.lengths)]

    def standing(self, out: float) -> list[float]:
        return [float(np.interp(out, self.drawn_out, column)) for column in self.feet.T]

    def turns(self) -> bool:
        return all(abs(joint) <= TOLERANCE for joint in self.joints()) and self.swept() <= HAIR

    def swept(self) -> float:
        """The most of any lower part that meets the shell while the plug is turned by a quarter, in square millimetres."""
        pins = [domed(0, at, at - length) for at, length in zip(self.standing(0), self.lengths)]
        return max(paths.intersect(turned(each, angle), HOUSING).area() for each in pins for angle in np.linspace(0, pi / 2, 10))


@lru_cache
def locked(depths: tuple[int, ...], cut_to: tuple[int, ...], travel: float = 34) -> Lock:
    cut, out = key(cut_to), np.concatenate([[0], np.arange(0.3, travel, 0.4)])
    beneath = {}                                # by where along the key a pin stands, since the pins stand on one another's places

    def under(along: float) -> float:
        place = round(along, 2)
        if place not in beneath:
            beneath[place] = foot(cut, place)
        return beneath[place]
    return Lock(depths, cut, out, np.array([[under(x + far) for x in PLACES] for far in out]))


# What is drawn.

CHAMBERS = [Path.rect(x - RADIUS - 0.12, TOP, 2 * RADIUS + 0.24, -HIGH - TOP) for x in PLACES]
KEYWAY = Path.rect(-1, -HIGH - 0.2, 32, HIGH + 0.4)
SHELL = paths.subtract(Path.rect(0, TOP - 2.4, 28.4, -TOP + 7.4), Path.rect(-1, SHEAR, 40, 2 * PLUG), *CHAMBERS)
FRONT = paths.subtract(Path.rect(0, SHEAR, 28.4, 2 * PLUG), KEYWAY, *CHAMBERS)


def spring(x: float, low: float) -> Path:
    """Six turns between the pin and the end of the bore, seen from the side."""
    rows = np.linspace(low - 0.2, TOP + 0.2, 14)
    return Path.polygon([(x + (RADIUS - 0.25) * (1 if at % 2 else -1), y) for at, y in enumerate(rows)], closed=False)


def hatched(area: Path, angle: str, spacing: float = 1.1) -> Path:
    return brush.hatch(area, spacing, angle=angle)


def parted(lock: Lock, out: float) -> tuple[Path, Path, Path, Path]:
    """The pins with the key so far out: the lower parts, the upper parts, the springs, and all of either that lies across the shear line."""
    feet = lock.standing(out)
    ends = [at - length for at, length in zip(feet, lock.lengths)]
    lower = [domed(x, at, end) for x, at, end in zip(PLACES, feet, ends)]
    upper = [Path.rect(x - RADIUS, end - DRIVER, 2 * RADIUS, DRIVER) for x, end in zip(PLACES, ends)]
    above, below = Path.rect(-5, SHEAR - 40, 50, 40), Path.rect(-5, SHEAR, 50, 40)
    across = [paths.intersect(low, above) if end < SHEAR else paths.intersect(high, below)
              for low, high, end in zip(lower, upper, ends) if abs(end - SHEAR) > TOLERANCE]
    return together(lower), together(upper), together(spring(x, end - DRIVER) for x, end in zip(PLACES, ends)), together(across)


def in_the_way(lock: Lock) -> float:
    """How much of the pins lies across the shear line with the key home, in square millimetres."""
    return parted(lock, 0)[3].area()


def opened(depths: Sequence[int], cut: Path) -> bool:
    """Whether an outline goes into the plug of a lock pinned for some depths and brings its five joints to the shear line."""
    blade = paths.intersect(cut, Path.rect(0, -30, 60, 60))
    if paths.subtract(blade, KEYWAY).area() > HAIR:
        return False
    return all(abs(foot(cut, x) - depth * STEP + HIGH) <= TOLERANCE for x, depth in zip(PLACES, depths))


# The same lock from the front, cut across at one pin.

MIDDLE = SHEAR + PLUG                           # of the plug, up and down
BLADE = paths.subtract(Path.rect(-1.3, -HIGH, 2.6, HIGH), Path.rect(0.35, -6.6, 1.2, 2), Path.rect(-1.5, -3.6, 1.2, 1.7))
BORE = Path.rect(-RADIUS - 0.12, TOP, 2 * RADIUS + 0.24, -TOP - 7)
HOUSING = paths.subtract(paths.union(Path.circle(0, MIDDLE, PLUG + 2.3), Path.rect(-3.9, TOP - 2.4, 7.8, 18)), Path.circle(0, MIDDLE, PLUG), BORE)
WHEEL = paths.subtract(Path.circle(0, MIDDLE, PLUG), paths.offset(BLADE, 0.2), BORE)


def turned(outline: Path, angle: float) -> Path:
    """What the plug carries, turned with it about its middle."""
    return outline.transformed(Transform.translate(0, MIDDLE) @ Transform.rotate(angle) @ Transform.translate(0, -MIDDLE))


def across_at(lock: Lock, place: int, out: float, angle: float) -> tuple[Path, Path, Path]:
    """The key, the lower part of one pin, and its upper part, seen along the plug, which is turned by an angle.

    The key is as tall there as the slice of it that has come under the pin.
    """
    low = lock.standing(out)[place]
    end = low - lock.lengths[place]
    blade = paths.intersect(lock.cut, Path.rect(PLACES[place] + out - 0.05, -30, 0.1, 40))
    if blade.segments():
        _, top, _, height = blade.bounds()
        blade = paths.intersect(BLADE, Path.rect(-5, top, 10, height))
    return turned(blade, angle), turned(domed(0, low, end), angle), Path.rect(-RADIUS, end - DRIVER, 2 * RADIUS, DRIVER)
