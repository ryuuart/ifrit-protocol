"""The plate: where the two eyes are, what each of them is given of it, and the three drawings that the etching is made of.

The section is seen from far off, level with the middle of the plate, so what is cut keeps its measure and what lies behind runs to
that middle. The well is seen from over the rail, straight down, so it runs to the point under the eye, and that is laid on the same
place. One point serves the row, the storeys and the well.
"""

from math import hypot

import numpy as np

from sigil import Graphics
from sigil.compositor import shader

from .engraving import WORK, programs
from .figures import Figures, foot, set_down, tall, thrown

WIDTH, HEIGHT = 1920, 1440
SHEET = WIDTH, HEIGHT
COPPER = 52, 40, 1868, 1400                                  # the edge of the plate
PICTURE = 94, 76, 1826, 1278
MIDDLE = 960, 675
ROUND, RING = 300, 338                                       # the roundel, and the band round it that has the letters


class Plate:
    """One building seen by two eyes, and those who are in it."""

    def __init__(self, of, scale, away, eye, focal, dust, folk, falls):
        self.of, self.scale, self.away, self.eye, self.focal = of, scale, away, np.array(eye, float), focal
        self.level = of.high / 2
        self.reached = 0.90 * hypot((PICTURE[2] - PICTURE[0]) / 2, (PICTURE[3] - PICTURE[1]) / 2) / scale
        self.tone, self.bounce = (1.0, 0.300, 3.4), (0.45, 0.08)
        above, below = folk
        shadows = [(*foot(of, who), tall(who)) for who in (*above, *below)]
        self.said = dict(sheet=SHEET, middle=(*MIDDLE, scale, self.level), round=(ROUND, RING), eye=(*eye, focal), picture=PICTURE, away=away, folk=shadows, tone=self.tone,
                         bounce=self.bounce, dust=dust, pitch=(2.5, 3.1), lines=(1.5, 0.8, 0.5), gone=0.025, leather=0.10, reached=self.reached, work=WORK)
        section, well = (self.section, (0.0, self.level, -of.cut - away), lambda up: scale, 1.45), (self.well, eye, lambda up: focal / (eye[1] - up), 1.7)
        said = []
        for people, volumes, (project, from_, unit, pitch) in ((above, falls[0], section), (below, falls[1], well)):
            for who in people:
                said.append((*set_down(of, who, from_), project, self.light(who.room, who.floor), unit(foot(of, who)[1] + 0.9), self.dark, pitch))
            for at, turn, tumble in volumes:
                lamps = self.light(round(at[0] / of.pitch), int(np.floor(at[1] / of.storey)))
                said.append((*thrown(np.array(at), turn, tumble), project, lamps, unit(at[1]), self.dark, pitch))
        self.figures = Figures(SHEET, said)

    def section(self, places):
        """Where on the plate the eye before the cut has places, and how far beyond the cut they are on its look."""
        places = np.asarray(places, float)
        deep = places[..., 2] + self.of.cut
        nearer = self.away / (self.away + deep)
        flat = np.stack([MIDDLE[0] + self.scale * places[..., 0] * nearer, MIDDLE[1] - self.scale * (places[..., 1] - self.level) * nearer], -1)
        return flat, np.linalg.norm(places - (0, self.level, -self.of.cut - self.away), axis=-1) * deep / (deep + self.away)

    def well(self, places):
        """The same for the eye over the well."""
        off = np.asarray(places, float) - self.eye
        unit = self.focal / np.maximum(-off[..., 1], 1e-3)
        return np.stack([MIDDLE[0] + off[..., 0] * unit, MIDDLE[1] - off[..., 2] * unit], -1), np.linalg.norm(off, axis=-1)

    def light(self, room, floor):
        """Of a room, what its two lamps give a place on somebody in it."""
        across, up, along = self.of.lamps[0]
        lamps = [np.array([room * self.of.pitch + side * along, floor * self.of.storey + up, side * across]) for side in (1, -1)]

        def lux(places, faces):
            total = self.bounce[0]
            for lamp in lamps:
                toward = lamp - places
                far = np.linalg.norm(toward, axis=-1)
                total = total + self.of.lumens / (4 * np.pi) * np.clip((toward * faces).sum(-1) / far, 0, None) / np.maximum(far, 0.2)**2
            return total
        return lux

    def dark(self, light):
        return np.clip(self.tone[0] - self.tone[1] * np.log2(1 + light / self.tone[2]), 0, 0.94)

    def etched(self):
        """What is cut, and the hours at which it is: two drawings that stand, so that what reads them has them made once."""
        surfaces, cuts, hours = programs(self.of)
        found = shader(surfaces, **self.said)
        made = []
        for program in (cuts, hours):
            pen = Graphics(*SHEET)
            pen.image(shader(program, found, self.figures.lines, self.figures.covers, **self.said), 0, 0, *SHEET)
            made.append(pen)
        return made
