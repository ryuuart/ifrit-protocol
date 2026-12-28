"""A film worn by a thing: a zoetrope, a drum with twelve pictures of one beat on a strip inside it and a slit over against each.

A lamp hangs over it. Its light goes out through the slits and lies on the table in bars. The drum is turned one picture at a time, so that every place on
the strip has the next picture in it at once: the insects beat, and stay where they are.
"""

from math import cos, floor, pi, sin, tau

import numpy as np

from sigil import kit
from sigil.elements import Element
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import Mesh, camera, cylinder, group, lathe, material, model, point_light

from . import films
from .look import taken

PICTURES = 12
A_SECOND = 12                                   # pictures that go by
RADIUS, THICK = 2.2, 0.07
STRIP = 0.03, 0.90                              # how high the paper begins and ends
SLIT = 1.04, 1.80                               # and the slits
RIM = 1.98
OPEN = 0.17                                     # how wide a slit is
FLOOR = -0.98
LAMP = 2.55                                     # how high the lamp hangs

PANELS = {
    "Window": LightPanel("-48deg", "20deg", 5, 2.0, 3.4, "#c4d8ff", 1250, shadows=True),
    "Door": LightPanel("128deg", "34deg", 5, 1.6, 2.4, "#ffd2a0", 520),
}


def bent(radius: float, low: float, high: float, start: float, end: float, inward: bool, steps: int = 12) -> Mesh:
    """A sheet bent round the axis, seen from outside or from inside, its texture upright and unmirrored from there."""
    turns = np.linspace(start, end, steps + 1)[::-1 if inward else 1]
    around = np.stack([np.sin(turns), np.zeros_like(turns), np.cos(turns)], -1)
    points = np.stack([around * radius + (0, high, 0), around * radius + (0, low, 0)])
    faces = np.broadcast_to(around * (-1 if inward else 1), points.shape)
    return Mesh.grid(points.tolist(), faces.tolist())


def lid(low_radius: float, high_radius: float, height: float, start: float, end: float, up: bool, steps: int = 12) -> Mesh:
    """A flat ring, or a part of one."""
    turns = np.linspace(start, end, steps + 1)
    around = np.stack([np.sin(turns), np.zeros_like(turns), np.cos(turns)], -1)
    rows = [around * high_radius + (0, height, 0), around * low_radius + (0, height, 0)]
    points = np.stack(rows if not up else rows[::-1])
    faces = np.broadcast_to(np.array((0, 1 if up else -1, 0)), points.shape)
    return Mesh.grid(points.tolist(), faces.tolist())


def cheek(turn: float, low: float, high: float, side: int) -> Mesh:
    """The end of the wall where a slit is cut through it."""
    out = np.array((sin(turn), 0, cos(turn)))
    face = np.array((cos(turn), 0, -sin(turn))) * side
    across = (RADIUS, RADIUS + THICK) if side < 0 else (RADIUS + THICK, RADIUS)
    points = [[(out * radius + (0, height, 0)).tolist() for radius in across] for height in (high, low)]
    return Mesh.grid(points, [[face.tolist()] * 2] * 2)


def zoetrope(time, width: float, height: float) -> Element:
    lacquer = material("#0b0b0e", roughness=0.32, clearcoat=1, clearcoat_roughness=0.05, double_sided=True)
    inside = material("#0b0a09", roughness=0.8, double_sided=True)
    brass = material("#e0ad52", metallic=1, roughness=0.22)
    paper = material("#a89d86", roughness=0.9, double_sided=True)
    part, gap = tau / PICTURES, OPEN / RADIUS
    drum = []
    for low, high in ((0, SLIT[0]), (SLIT[1], RIM)):
        drum += [model(bent(RADIUS + THICK, low, high, 0, tau, False, 96), material=lacquer), model(bent(RADIUS, low, high, 0, tau, True, 96), material=inside)]
    drum += [model(lid(RADIUS, RADIUS + THICK, SLIT[0], 0, tau, True, 96), material=inside), model(lid(RADIUS, RADIUS + THICK, SLIT[1], 0, tau, False, 96), material=inside),
             cylinder(RADIUS + THICK, 0.05, position=(0, -0.02, 0), material=inside), model(bent(RADIUS - 0.012, *STRIP, 0, tau, True, 96), material=paper)]
    for place in range(PICTURES):
        middle = place * part
        start, end = middle - part / 2 + gap / 2, middle + part / 2 - gap / 2
        drum += [model(bent(RADIUS + THICK, *SLIT, start, end, False), material=lacquer), model(bent(RADIUS, *SLIT, start, end, True), material=inside),
                 model(cheek(start, *SLIT, -1), material=inside), model(cheek(end, *SLIT, 1), material=inside)]
        # Round the inside the pictures run from left to right, and that is against the way the angle grows.
        ink = material(color_texture=taken(films.one_beat(), (-place % PICTURES) / PICTURES), alpha_mode="blend", roughness=0.9, double_sided=True)
        drum.append(model(bent(RADIUS - 0.024, *STRIP, middle - part / 2 + 0.01, middle + part / 2 - 0.01, True), material=ink))
    for radius, tube, high in ((RADIUS + THICK / 2, 0.062, RIM), (RADIUS + THICK, 0.045, 0.0)):
        drum.append(lathe([(radius + tube * cos(turn), high + tube * sin(turn)) for turn in np.linspace(-pi, pi, 17)], segments=128, material=brass))
    foot = lathe([(0.0, -0.05), (0.30, -0.06), (0.20, -0.14), (0.12, -0.24), (0.11, -0.42), (0.20, -0.50), (0.24, -0.56), (0.16, -0.62), (0.18, -0.70), (0.55, -0.80), (0.92, -0.86), (1.0, -0.92), (1.0, FLOOR), (0.0, FLOOR)],
                 segments=96, material=brass)
    shade = lathe([(0.07, 0.42), (0.09, 0.30), (0.20, 0.22), (0.36, 0.06), (0.42, -0.02), (0.405, -0.02), (0.34, 0.05), (0.18, 0.19), (0.05, 0.26)], segments=64, position=(0, LAMP, 0),
                  material=material("#e0ad52", metallic=1, roughness=0.3, double_sided=True))
    lamp = point_light((0, LAMP - 0.06, 0), color="#ffc985", intensity=1150000, radius=0.10, shadows=True)
    return kit.studio(
        group(*drum, rotation=computed(lambda: (0, -floor(time() * A_SECOND + 1e-6) * part, 0))), foot, shade, cylinder(0.02, 6, position=(0, LAMP + 3.3, 0), material=brass), lamp,
        camera((0.0, 5.7, 9.2), (0, 0.42, 0.0), fov="28deg"), panels=PANELS, reach=2.6, floor=FLOOR, ground="#6b5342", width=width, height=height)
