"""Six finishes on five forms, one word a swap: a row for each finish, and a column for how much of a lobe a form shows."""

from collections.abc import Callable
from dataclasses import replace
from math import pi, radians, tau
from typing import NamedTuple

import numpy as np

from sigil import kit, solids
from sigil.elements import box, row, text
from sigil.world import Material, camera, cuboid, cylinder, group, material, model, plane

from surface_lobes.optics import unit
from surface_lobes.things import BLACKENED, added, skin

METAL = material("#d6d8de", metallic=1, roughness=0.3)
PAINT = material("#9a2414", roughness=0.7)
FINISHES = [
    ("Metal", METAL, METAL),
    ("Brushed upright", replace(METAL, anisotropy=0.9), METAL),
    ("Brushed round", replace(METAL, anisotropy=0.9, anisotropy_rotation="90deg"), METAL),
    ("Velvet", material("#2a0a3c", roughness=1, sheen_color="#e6ccff", sheen_roughness=0.4), material("#2a0a3c", roughness=1)),
    ("Film", replace(METAL, color="#9a9aa2", roughness=0.18, iridescence=1, iridescence_ior=1.33, iridescence_thickness=560),
     replace(METAL, color="#9a9aa2", roughness=0.18)),
    ("Coat", replace(PAINT, clearcoat=1, clearcoat_roughness=0.05), PAINT),
]

WIDE, HIGH, UNIT = 1150, 906, 120               # the picture, and how many units of the page are one of the scene
SEEN_FROM = radians(11)                         # how high the eye stands
ACROSS, DOWN = WIDE / 5, HIGH / 6


# A form is about one unit large, stands at the height -0.47 and wears one material all over, whose texture runs from left to right.

def card(made: Material):
    """Flat, and tipped back by half as much as from the eye up to the lamp, which it mirrors to the eye as the lamp goes by."""
    return group(plane(0.86, 0.9, material=made), cuboid(0.88, 0.92, 0.04, position=(0, 0, -0.021), material=BLACKENED),
                 position=(0, -0.03, 0), rotation=(radians(-20), 0, 0))


def drum(made: Material):
    return model(solids.lathe([(0, 0.45), (0.32, 0.45), (0.345, 0.442), (0.36, 0.42), (0.36, -0.44), (0.34, -0.47)], segments=128,
                              crease_angle="50deg"), material=made)


def ball(made: Material):
    def round_it(u, v):
        down, turn = pi * np.asarray(v), tau * (np.asarray(u) - 0.5)
        return 0.46 * np.sin(down) * np.sin(turn), 0.46 * np.cos(down), 0.46 * np.sin(down) * np.cos(turn)
    return group(model(skin(round_it, 96, 64), material=made), cylinder(0.16, 0.05, position=(0, -0.455, 0), material=BLACKENED))


def cup(made: Material):
    """Half a ball seen from inside, with its rim turned over, tipped back to be looked into."""
    curve = [(0.40 * np.sin(turn), -0.40 * np.cos(turn)) for turn in np.linspace(0, pi / 2, 24)]
    lip = [(0.43 - 0.03 * np.cos(turn), 0.03 * np.sin(turn)) for turn in np.linspace(0.3, pi, 8)]
    outside = [(0.46 * np.sin(turn), -0.46 * np.cos(turn)) for turn in np.linspace(pi / 2, 0, 24)]
    profile = np.array([*curve, *lip, *outside])

    def hollow(u, v):
        turn, at = tau * (np.asarray(u) - 0.5), np.clip(np.asarray(v), 0, 1) * (len(profile) - 1)
        out, up = (np.interp(at, np.arange(len(profile)), profile[:, each]) for each in (0, 1))
        return out * np.sin(turn), up, out * np.cos(turn)
    return group(model(skin(lambda u, v: hollow(1 - np.asarray(u), v), 96, 90), material=made), position=(0, 0.02, 0), rotation=(1.12, 0, 0))


def fold(made: Material):
    """A cloth in folds, which hangs from its upper edge."""
    def hung(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        turn = tau * 2.5 * u + 0.4 * np.sin(4 * u) + 0.4 * v
        return 1.2 * (u - 0.5), 0.45 - 0.92 * v, (0.10 + 0.05 * v) * np.sin(turn) + 0.03 * v
    return group(model(skin(hung, 160, 24), material=replace(made, double_sided=True)),
                 cylinder(0.018, 1.3, position=(0, 0.46, 0), rotation=(0, 0, pi / 2), material=BLACKENED))


class Form(NamedTuple):
    name: str
    said: str
    make: Callable


FORMS = [
    Form("Card", "Flat, so it shows one direction of a lobe: it is lit all over, or it is not.", card),
    Form("Drum", "One line through a lobe, the same at every height.", drum),
    Form("Ball", "All of a lobe at once, once.", ball),
    Form("Cup", "All of it turned inside out: the light lies on the other side.", cup),
    Form("Folds", "The line of the drum over and over, turned in and out by turns.", fold),
]


def crossing(environment, lamps):
    """The whole cabinet is one scene: a shelf for each finish, under the lamp of the large room and in its surroundings."""
    up = np.array([0, np.cos(SEEN_FROM), -np.sin(SEEN_FROM)])
    bodies = []
    for line, (_, made, _) in enumerate(FINISHES):
        # The eye looks down a little, so what is to be so far down the picture is that much farther down the cabinet.
        height = (HIGH / 2 - DOWN * (line + 0.5)) / UNIT / up[1] + 0.04
        bodies.append(cuboid(WIDE / UNIT + 1, 0.03, 1.1, position=(0, height - 0.485, -0.2), material=material("#8d897f", roughness=0.8)))
        for place, form in enumerate(FORMS):
            bodies.append(group(form.make(made), position=((ACROSS * (place + 0.5) - WIDE / 2) / UNIT, height, 0)))
    eye = 40 * unit([0, np.sin(SEEN_FROM), np.cos(SEEN_FROM)])
    picture = kit.studio(
        *bodies, plane(WIDE / UNIT + 2, HIGH / UNIT + 3, position=(0, 0, -0.75), material=material("#77756f", roughness=0.95)),
        camera(tuple(eye.tolist()), orthographic=HIGH / UNIT), environment=environment, lamps=lamps, width=WIDE, height=HIGH, flex_shrink=0)
    names = [box(text(name, font_size=13, font_weight=700),
                 text("\n".join(added(made, bare)) or 'metallic=1\nroughness=0.3', font_family=kit.MONO, font_size=9.5, line_height=1.35),
                 height=DOWN, padding_top=10, border_top=(1, "solid", kit.PALETTE.rule), gap=5) for name, made, bare in FINISHES]
    return box(
        row(box(width=210, flex_shrink=0), *(box(text(form.name, font_size=13, font_weight=700), text(form.said, classes="caption"),
                                                 width=ACROSS, padding_right=18, gap=3) for form in FORMS)),
        row(box(*names, width=210, flex_shrink=0), picture), gap=10)
