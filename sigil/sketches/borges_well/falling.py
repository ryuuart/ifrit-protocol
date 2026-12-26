"""How things go down the well: each on a way of its own, turning as it goes, and never against the iron.

The well is a hexagon less than two metres wide, over which lamps hang and in which a line is let down, and an eye is held out
over it. Whoever puts a thing over the rail has all these to miss, and so has every point of it on every floor.
"""

from math import cos, sin

import numpy as np

from .sight import RIGHT, UP

#: Where the line hangs: across and up on the sheet, from the axis of the well.
HANGS = (-0.30, 0.56)
SIXTH = np.radians(np.arange(30, 390, 60))


def turned(angles):
    """Three turns as a scene takes them, about x, y and z, as the matrix that they come to."""
    (a, b, c), (d, e, f) = (cos(turn) for turn in angles), (sin(turn) for turn in angles)
    return np.array([[c, -f, 0], [f, c, 0], [0, 0, 1]]) @ np.array([[b, 0, e], [0, 1, 0], [-e, 0, b]]) @ np.array([[1, 0, 0], [0, a, -d], [0, d, a]])


class Way:
    """The way of a thing: where across and up the sheet its middle is, and by which turns it is brought to how it lies, one after the
    other, each by three angles that swing about a value as time goes on."""

    def __init__(self, name, across, along, *turns):
        self.name, self.across, self.along, self.turns = name, across, along, turns

    def lies(self, since):
        """Its turns at a time, from the one that is made first."""
        return [tuple(middle + far * sin(quick * since + start) for middle, far, quick, start in turn) for turn in self.turns]

    def checked(self, sight, points, seconds=8.0):
        """The way itself, once it is known that nothing on it is touched. ``points`` are the places of the thing about its middle."""
        points = np.asarray(points, float).reshape(-1, 3)
        points = points[np.unique(np.concatenate([np.argsort(points @ way)[-6:] for way in np.random.default_rng(1).normal(size=(160, 3))]))]  # those that stand out
        eye = -sight.lean
        for since in np.arange(0, seconds, 0.05):
            places = points
            for turn in self.lies(since):
                places = places @ turned(turn).T
            across, along = places @ RIGHT + self.across, places @ UP + self.along
            room = {
                "the iron of the edge": sight.of.well - np.max(np.outer(across, np.cos(SIXTH)) + np.outer(along, np.sin(SIXTH))),
                "a lamp": np.min(np.hypot(np.abs(across) - abs(sight.lamps[1] @ RIGHT), along)) - 0.075,
                "the line": np.min(np.hypot(np.clip(np.abs(across + 0.22) - 0.22, 0, None), along - HANGS[1])),
                "the eye": np.min(np.hypot(across, along - eye)) - 0.05}
            nearest = min(room, key=room.get)
            if room[nearest] < 0.01:
                raise ValueError(f"{self.name} comes against {nearest} after {since:.2f} s: there is {room[nearest]:.3f} m between them where 0.01 is wanted, "
                                 f"so bring it nearer the axis of the well than {self.across}, {self.along}, or let it swing less")
        return self
