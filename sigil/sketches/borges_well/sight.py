"""The eye over the well, and the three rows that its one rule makes.

The sheet lies level, as every floor does, so no floor is foreshortened: a thing of breadth B that lies D under the eye is
FOCAL x B / D wide on the sheet. The floors lie a storey apart, so their rings are to one another as 1/a, 1/(a + 1), 1/(a + 2).
The light of a lamp comes up as the square of how far it is, less what the dust keeps back of it in every metre. What is let
fall is held back by the air as the square of its speed, and so has a speed that it comes to and never passes.
"""

from math import pi, sqrt, tanh

import numpy as np

from sigil import Path

UP = np.array([-(3**0.5) / 2, 0, -0.5])                      # on the sheet upward: toward the books across the well
RIGHT = np.array([0.5, 0, -(3**0.5) / 2])                    # toward one of its corners
SIXTHS = np.radians(np.arange(0, 360, 60))
CORNERS = np.column_stack([np.cos(SIXTHS), np.sin(SIXTHS)])
GRAVITY, AIR = 9.81, 1.2                                     # metres a second a second, and kilograms to a cubic metre


def level(across, along, up=0.0):
    """Places by how far they are across the sheet and up it from the axis of the well, in metres, at a height in the building."""
    across, along, up = np.broadcast_arrays(across, along, up)
    return across[..., None] * RIGHT + along[..., None] * UP + up[..., None] * np.array([0, 1, 0])


class Sight:
    """An eye so high over a floor and so far out from the axis of the well, over a point of the sheet."""

    def __init__(self, of, up, lean, focal, nadir, dust):
        if lean > of.well - 0.05:
            raise ValueError(f"with a LEAN of {lean} the eye is not over the well, which is {of.well:.2f} m from its axis to a side")
        self.of, self.up, self.lean, self.focal, self.nadir, self.dust = of, up, lean, focal, nadir, dust
        self.eye = -UP * lean + (0, up, 0)
        self.candela = of.lumens / (4 * pi)
        # The lamps hang over the well and not over the boards, or every floor would hide the lamps of the next.
        self.lamps = level(np.array([-1, 1]) * (of.rim - 0.23), 0, 1.60)

    def below(self, floor):
        """How far under the eye a floor lies, its own being 0."""
        return self.up + np.asarray(floor, float) * self.of.storey

    def seen(self, places):
        """Where places are seen on the sheet, and how far below the eye."""
        away = np.asarray(places, float) - self.eye
        deep = -away[..., 1]
        return self.nadir[0] + self.focal * (away @ RIGHT) / deep, self.nadir[1] - self.focal * (away @ UP) / deep, deep

    def ring(self, radius, deep):
        """A hexagon about the axis of the well, at so far below the eye, as it is seen."""
        x, y, _ = self.seen(np.column_stack([CORNERS[:, 0] * radius, np.full(6, self.up - deep), CORNERS[:, 1] * radius]))
        return Path.polygon(np.column_stack([x, y]))

    def clear(self, deep):
        """How much of a light comes through the dust of so many metres."""
        return np.exp(-self.dust * np.asarray(deep, float))

    def sent_up(self, floor):
        """The light that the two lamps of a floor bring to a sheet held at the eye, in lux."""
        floor, total = np.asarray(floor, float), 0
        for lamp in self.lamps:
            away = lamp - self.eye
            deep = floor * self.of.storey - away[1]
            far = np.sqrt(deep**2 + away[0]**2 + away[2]**2)
            total = total + self.candela * deep / far**3 * self.clear(far)
        return total

    def on_books(self):
        """The least and the most lux that a back on the shelves has of the lamps of its own floor."""
        of = self.of
        wide, high = np.meshgrid(np.linspace(-0.48, 0.48, 33) * of.run, of.shelf_tops + 0.5 * of.page[1])
        had = []
        for turn in np.radians([60, 120, 240, 300]):
            put, facing = of.case(turn)
            toward = self.lamps[:, None, None] - put(np.stack([wide, high], -1))
            far = np.linalg.norm(toward, axis=-1)
            had.append((self.candela * np.clip(toward @ facing, 0, None) / far**3).sum(0))
        return float(np.min(had)), float(np.max(had))


class Fall:
    """How a thing falls through air that holds it back as the square of its speed: its weight, the breadth it has before it and
    how badly its shape goes through the air."""

    def __init__(self, weight, breadth, drag=1.1):
        self.fastest = sqrt(2 * weight * GRAVITY / (AIR * drag * breadth))

    def after(self, time):
        """How deep it is after a time."""
        return self.fastest**2 / GRAVITY * float(np.log(np.cosh(min(GRAVITY * max(time, 0.0) / self.fastest, 300))))

    def speed(self, time):
        return self.fastest * tanh(GRAVITY * max(time, 0.0) / self.fastest)

    def takes(self, depth):
        """After what time it is so deep."""
        return self.fastest / GRAVITY * float(np.arccosh(np.exp(min(depth * GRAVITY / self.fastest**2, 700))))
