"""The picture at the head: four printed things on a bench, between a window and three narrow lamps."""

from dataclasses import dataclass
from math import asin, atan2, cos, radians, sin, tau

import numpy as np

from sigil import kit
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import camera, group, lumens, material, parametric, rect_light

from gilding_and_foil.bodies import closed, opened, screen, web
from gilding_and_foil.shape import BOARD, HIGH, THICK

SIZE = 1360, 800
EYE, AIM, LENS = (0.0, 3.3, 9.6), (0.06, 0.78, 0.0), "19.2deg"
STOOD, TURNED = (-1.72, 0.0, 0.10), radians(46)      # where the closed book stands, and how far round its board faces
SCREEN, FANNED = (-0.95, 0.0, -1.5), radians(-3)     # and the wrapper
BENCH = "#8b8378"
SWAY, LOOP = radians(7), 16                          # the book is turned by hand, a little to each side
LAMP_TURN = -0.6                                     # and the lamp goes against it by so much of that


def sway(seconds: float) -> float:
    return SWAY * sin(tau * seconds / LOOP)


def stood(place, at, turned: float) -> np.ndarray:
    """A place of a thing, once the thing is turned and stands where it does."""
    x, y, z = place
    return np.array([at[0] + x * cos(turned) + z * sin(turned), at[1] + y, at[2] - x * sin(turned) + z * cos(turned)])


def mirrored(eye, at, facing: float) -> tuple[float, float]:
    """Where an upright face that looks so far to the right sends the line of sight: how far round and how high, in radians."""
    away = np.array([sin(facing), 0, cos(facing)])
    sight = np.subtract(eye, at)
    sight = sight / np.linalg.norm(sight)
    sent = 2 * (away @ sight) * away - sight
    return atan2(sent[0], sent[2]), asin(sent[1])


@dataclass(frozen=True)
class Lamp:
    """A lit face that stands where one face of a printed thing mirrors the eye, or a few degrees aside of there.

    It is a lamp alone and is not drawn into the surroundings, so what it lights and what mirrors it know it in one place."""

    at: tuple[float, float, float]      # the middle of the face that is to mirror it
    facing: float                       # how far to the right that face looks
    aside: float                        # how far round from where that face sends the line of sight
    away: float
    width: float
    height: float
    color: str
    lux: float

    def stands(self, turned: float = 0.0) -> np.ndarray:
        around, up = mirrored(EYE, self.at, self.facing)
        around += self.aside + turned
        return np.add(self.at, self.away * np.array([sin(around) * cos(up), sin(up), cos(around) * cos(up)]))

    def light(self, turned=None):
        size = {"width": self.width, "height": self.height}
        return rect_light(tuple(self.stands()) if turned is None else computed(lambda: tuple(self.stands(turned()))), self.at, color=self.color,
                          intensity=lumens(self.lux, self.away, **size), **size)


FACE = BOARD / 2, HIGH / 2, THICK / 2                 # the middle of the front board, on the book
#: The three that gold and varnish are to show, each stood from the face that shows it.
LAMPS = {
    "Lamp": Lamp(tuple(stood(FACE, STOOD, TURNED)), TURNED, radians(3), 8.0, 1.12, 7.0, "#ffe9cc", 3000),
    "Spine": Lamp(tuple(stood((-0.18, HIGH / 2, 0.05), STOOD, TURNED)), TURNED - radians(84), 0.0, 5.0, 0.6, 5.0, "#fff4e2", 1900),
    "Pane": Lamp(tuple(stood((1.15, HIGH / 2, -0.2), SCREEN, FANNED)), radians(19), radians(7), 14.0, 4.2, 12.0, "#dfeaff", 700),
}
#: And the room they stand in, which is dark where the boards look, so that a lamp has an edge.
PANELS = {
    "Window": LightPanel("-60deg", "32deg", 5, 3.0, 3.4, "#e6eeff", 3300, shadows=True),
    "Over": LightPanel("175deg", "50deg", 5, 6, 2.2, "#f6f8ff", 1100, shadows=True),
    "Back": LightPanel("183deg", "17deg", 5, 2.2, 1.6, "#fff6e8", 400),
    "Fill": LightPanel("10deg", "50deg", 6, 5, 2, "#fff5ea", 650),
    # Pale, and before the front of the wrapper, for a clear film has a colour only while there is light to take one from.
    "Card": LightPanel("17deg", "-9deg", 5, 1.5, 2.6, "#fbf6ec", 420),
}

#: What each thing in the picture is, and what it is printed with.
NAMED = [
    ("The case", "Green cloth over boards, with a rounded back. A lamp burns down the round of it, and another crosses the front as the book is turned. The outer frame is pushed down, with no foil."),
    ("The web", "What is left of the foil the spine was stamped from, at its true size. Where the die has been the metal is gone, and the web is clear."),
    ("The wrapper", "One solid of ink. The net is clear varnish, and is only darker than the ink where no light lies on it. The title is raised foil, and the fruit silver foil under a film."),
    ("The title", "Black and red from raised type, an initial in burnished leaf, a plate in shell gold, and a device pushed up."),
]


def bench():
    """A table that goes up behind as one sheet, so that no line runs between the two."""
    def point(u: float, v: float):
        behind = max(0.0, 0.4 - v)
        return 16 * (u - 0.5), 27 * behind ** 2, -2.6 + 11 * (v - 0.4) if v > 0.4 else -2.6 - 4 * behind

    return parametric(point, width_segments=2, height_segments=120, material=material(BENCH, roughness=1, specular=0))


def picture(time, size=SIZE):
    return kit.studio(
        bench(),
        group(closed(), position=STOOD, rotation=computed(lambda: (0, TURNED + sway(time()), 0))),
        group(screen(), position=SCREEN, rotation=(0, FANNED, 0)),
        group(opened(radians(14)), position=(1.18, 0, 0.62), rotation=(0, radians(-13), 0), scale=0.94),
        group(web(), position=(-1.72, 0, 1.62), rotation=(0, radians(-9), 0)),
        LAMPS["Lamp"].light(lambda: LAMP_TURN * sway(time())), LAMPS["Spine"].light(), LAMPS["Pane"].light(),
        camera(EYE, AIM, fov=LENS), panels=PANELS, reach=1.2, target=(0, 0.7, 0),
        environment=kit.studio_surroundings(PANELS, ground="#2a2622", wall="#1d1a18", ceiling="#141312"), background="#3a3630", width=size[0], height=size[1])
