"""The picture at the head: four printed things on a bench, between a window and a lamp."""

from math import asin, atan2, degrees, radians, sin, tau

import numpy as np

from sigil import kit
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import camera, group, material, parametric

from gilding_and_foil.bodies import closed, opened, screen, web

SIZE = 1360, 800
EYE, AIM, LENS = (0.0, 3.3, 9.6), (0.06, 0.78, 0.0), "19.2deg"
STOOD, TURNED = (-1.95, 0.0, 0.15), radians(30)      # where the closed book stands, and how far round its board faces
BENCH = "#8b8378"
SWAY, LOOP = radians(5), 16                          # the book is turned by hand, a little to each side
PANELS_TURN = -0.6                                   # and the light goes against it by so much of that


def sway(seconds: float) -> float:
    return SWAY * sin(tau * seconds / LOOP)


def mirrored(eye, at, turned: float) -> tuple[float, float]:
    """Where an upright face that is turned so far to the right sends the line of sight: how far round and how high, in degrees."""
    facing = np.array([sin(turned), 0, np.cos(turned)])
    sight = np.subtract(eye, at)
    sight = sight / np.linalg.norm(sight)
    sent = 2 * (facing @ sight) * facing - sight
    return degrees(atan2(sent[0], sent[2])), degrees(asin(sent[1]))


ROUND, UP = mirrored(EYE, np.add(STOOD, (0.6, 1.2, 0.5)), TURNED)
#: All that metal has to show. The lamp stands a few degrees off where the front board mirrors the eye, so that a part of the board burns.
PANELS = {
    "Lamp": LightPanel(f"{ROUND - 4}deg", f"{UP + 12}deg", 5, 0.9, 3.4, "#ffe9cc", 700),
    "Window": LightPanel("-60deg", "32deg", 5, 3.0, 3.4, "#e6eeff", 3300, shadows=True),
    "Over": LightPanel("175deg", "50deg", 5, 6, 2.2, "#f6f8ff", 1100, shadows=True),
    "Strip": LightPanel("-94deg", "-4deg", 5, 0.55, 5, "#fff4e2", 420),
    "Back": LightPanel("183deg", "17deg", 5, 2.2, 1.6, "#fff6e8", 400),
    "Fill": LightPanel("10deg", "60deg", 6, 5, 2, "#fff5ea", 500),
}


#: What each thing in the picture is, and what it is printed with.
NAMED = [
    ("The case", "Green cloth over boards, with a rounded back. Gold foil, and a frame pushed down with no foil at all."),
    ("The web", "The foil as it comes, on its roll. Where the die has been the metal is gone, and the web is clear."),
    ("The wrapper", "One solid of ink. A net in varnish, a title in raised foil, and a fruit in silver foil under a clear film."),
    ("The title", "Black and red from raised type, an initial in burnished leaf, a plate in shell gold, and a device pushed up."),
]


def bench():
    """A table that goes up behind as one sheet, so that no line runs between the two."""
    def point(u: float, v: float):
        behind = max(0.0, 0.4 - v)
        return 16 * (u - 0.5), 27 * behind ** 2, -2.6 + 11 * (v - 0.4) if v > 0.4 else -2.6 - 4 * behind

    return parametric(point, width_segments=2, height_segments=120, material=material(BENCH, roughness=0.7))


def picture(time, size=SIZE):
    turn = computed(lambda: PANELS_TURN * sway(time()))
    return kit.studio(
        bench(),
        group(closed(), position=STOOD, rotation=computed(lambda: (0, TURNED + sway(time()), 0))),
        group(screen(), position=(-1.0, 0, -1.5), rotation=(0, radians(-3), 0)),
        group(opened(radians(14)), position=(1.18, 0, 0.62), rotation=(0, radians(-13), 0), scale=0.94),
        group(web(), position=(-1.72, 0, 1.62), rotation=(0, radians(-9), 0)),
        camera(EYE, AIM, fov=LENS), panels=PANELS, reach=1.2, target=(0, 0.7, 0), turn=turn,
        environment=kit.studio_surroundings(PANELS, turn=turn, ground=BENCH, wall="#2b2826"), background="#3a3630", width=size[0], height=size[1])
