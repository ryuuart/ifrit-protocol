"""The targeting screen of Vagrant Story: a wire sphere of reach round a swordsman, and the limbs of his enemy priced.

World time has stopped, so the camera and the two figures stand still. The
sphere turns, and the ring round the chosen limb swells and shrinks. The
sphere is wire in the scene, so the figures and the floor cut through it.
Over the finished frame lie the gauges, the card of the chosen limb and the
strip of all six, set in letters of whole pixels, each pixel shown three
units wide. A type size is too coarse a dial for letters this small, so each
is drawn large and its strokes are then laid on pixels one by one.

Every number is worked out as the game does it, in whole numbers. The hit
rate shown is held to 100, and then ten more are added when the attacker is
the player, so the card names the rate he is shown beside the rate he has.

EDIT THESE FIRST
  RISK      his RISK, from 0 to 100. It moves its gauge and both hit rates.
  SELECTED  which of the six limbs is aimed at, from 0 to 5.
  REACH     how far he reaches, from 0 to 31; the sphere is 24 units larger for each.
  WEDGE     how many of the 32 divisions round him his attack covers.
"""

from math import ceil, cos, radians, sin
from typing import NamedTuple

import numpy as np

from sigil import Graphics, io, motion, render_cpu, shapes, sketch, solids, text
from sigil.compositor import stack
from sigil.elements import box, image, rule
from sigil.world import (
    World, camera, directional_light, group, lumens, material, model, plane, point_light, scene, torus,
)

RISK = 34
SELECTED = 2
REACH = 9
WEDGE = 12


class Limb(NamedTuple):
    """One limb of the enemy: what the card says of it, and the solid it is in the scene."""

    name: str
    health: int
    most: int
    agility: int
    evasion: int
    armour: str
    physical: int
    at: tuple
    radii: tuple
    exponent: float


LIMBS = [
    Limb("HEAD", 88, 120, 6, 40, "HOUNSKULL", 18, (0, 158, 0), (15, 18, 15), 2.4),
    Limb("BODY", 210, 260, 2, 18, "CUIRASS", 31, (0, 108, 0), (24, 34, 16), 3),
    Limb("R.ARM", 96, 140, -3, 92, "VAMBRACE", 14, (-27, 110, 4), (9, 32, 9), 2),
    Limb("L.ARM", 132, 140, 1, 55, "GAUNTLET", 16, (27, 110, 4), (9, 32, 9), 2),
    Limb("R.LEG", 148, 180, 0, 30, "GREAVE", 21, (-13, 38, 0), (11, 38, 11), 2),
    Limb("L.LEG", 180, 180, 4, 12, "SABATON", 23, (13, 38, 0), (11, 38, 11), 2),
]
CONDITIONS = [(0.999, "EXCELLENT"), (0.7, "GOOD"), (0.45, "WOUNDED"), (0.2, "DAMAGED"), (0, "CRITICAL")]
ATTACKER_AGILITY, ENEMY_AGILITY = 36, 35

BONE, CYAN, AMBER, BLOOD = "#e8e4d8", "#7fd8e8", "#d8a038", "#a81820"
STYLESHEET = [
    rule(".plate", position="absolute", stroke="rgb(232 228 216 / 55%)", stroke_width=2, stroke_align="center"),
    rule(".placed", position="absolute"),
    rule(".gauge", position="absolute", left=122, width=276, height=28, padding=4, background="rgb(8 10 18 / 86%)",
         stroke="rgb(232 228 216 / 72%)", stroke_width=2, stroke_align="inside"),
    rule(".words", position="absolute", image_rendering="pixelated", filter="drop-shadow(3px 3px 0 black)"),
]

LARGE = dict(font_size=13.5, condensed=0.89)  # capitals ten pixels tall, where the size for the rest makes six
FINE = 8  # samples a pixel each way, that a letter is drawn at before it is laid on pixels
RADIUS = 24 * REACH
SWORDSMAN, ENEMY = (-142, 0, 46), (-16, 0, -70)
# What a camera set for a level of 9.7 stops divides the light by, given back: a light that delivers 1 then shows a
# white matte surface at one part in pi of white.
EXPOSURE = 1.2 * 2 ** 9.7


def printed_rate(limb):
    """The hit rate in per cent, as it is shown: the attacker's agility, less what RISK takes of it, over the limb's."""
    difference = ATTACKER_AGILITY * (100 - RISK) // 100 - (ENEMY_AGILITY + limb.agility) + 100
    return min(max(difference, 0), 100)


def condition(limb):
    return next(name for least, name in CONDITIONS if limb.health / limb.most >= least)


def covered(outlines):
    """The pixels that strokes drawn ``FINE`` times over cover, row by row.

    They are the pixels whose middles lie in a stroke, and for a stroke that
    passes between two middles the pixel its own middle is in, so that no
    stem is lost however thin it is.
    """
    lines = outlines[FINE // 2::FINE]
    pixels = lines[:, FINE // 2::FINE].copy()
    for row, line in zip(pixels, lines):
        edges = np.flatnonzero(np.diff(line, prepend=False, append=False))
        row[(edges[::2] + edges[1::2]) // (2 * FINE)] = True
    return pixels


def words(content, left, top, color=BONE, *, font_size=9, condensed=0.95):
    """Words in letters of whole pixels, cut to their ink, each pixel three units wide.

    ``left`` and ``top`` are taken to the nearest place on the screen's grid
    of type, whose columns are 2.5 units apart and whose rows are 4.
    """
    line = text.layout(content, font_family="Helvetica", font_size=font_size)
    pen = Graphics(FINE * 160, FINE * 20)
    pen.no_stroke()
    pen.fill("white")
    pen.scale(FINE)
    for glyph in line.glyphs:
        with pen.state():
            # Every letter starts on a whole pixel, and half a sample down, where a row of samples has its middle.
            pen.translate(4 + int(condensed * glyph.x + 1 / 8), 15 + 1 / (2 * FINE))
            pen.scale(condensed, 1)
            pen.path(line.outline(glyph))
    outlines = io.to_array(render_cpu(pen.finish(), FINE * 160, FINE * 20))[..., 3] > 127
    pixels = covered(outlines) | covered(outlines.T).T
    rows, columns = np.nonzero(pixels)
    ink = pixels[rows.min():rows.max() + 1, columns.min():columns.max() + 1]
    height, width = ink.shape
    return image(io.image(255 * ink.astype(np.uint8), colors=("transparent", color)), classes="words",
                 left=ceil(2.5 * round(left / 2.5)), top=4 * int(top / 4 + 0.5), width=3 * width, height=3 * height)


def plate(left, top, width, height, opacity):
    return box(classes="plate", left=left, top=top, width=width, height=height,
               background=f"rgb(11 14 25 / {opacity:.0%})")


def gauge(name, share, reading, bar, color=BONE):
    return box(
        words(name, 22, 4, color),
        box(box(width=f"{share:.2%}", height="100%", background=bar), classes="gauge"),
        words(reading, 122, 36, color),
        classes="placed",
    )


def overlay():
    """The gauges, the card of the chosen limb and the strip of all six."""
    limb = LIMBS[SELECTED]
    rate = printed_rate(limb)
    gauges = [
        gauge("HP", 268 / 340, "268/340", "#6bc773"),
        gauge("MP", 91 / 160, "91/160", "#5c94eb"),
        gauge("RISK", RISK / 100, f"RATE {(RISK + 150) * 100 // 256}", BLOOD if RISK >= 50 else AMBER, AMBER),
    ]
    return box(
        plate(34, 698, 452, 226, 0.72),
        (box(each, classes="placed", left=34, top=712 + 68 * index) for index, each in enumerate(gauges)),

        plate(800, 160, 452, 384, 0.78),
        words(f"TARGET  {limb.name}", 822, 180, CYAN, **LARGE),
        words("DULLAHAN  UNDEAD", 822, 216),
        words(limb.armour, 822, 242),
        words(f"HP {limb.health}/{limb.most}  {condition(limb)}", 822, 268),
        words(f"PHYS {limb.physical}  EVA {(255 - limb.evasion) * 100 // 255}%  BYTE {limb.evasion}", 822, 294),
        words("PRINTED", 822, 330), words(f"{rate}%", 822, 352, **LARGE),
        words("TRUE", 1032, 330, AMBER), words(f"{rate + 10}%", 1032, 352, AMBER, **LARGE),
        words("ACTOR 0 TAKES +10", 822, 396, AMBER),
        words("AFTER THE CLAMP", 822, 420, AMBER),
        words("WEAPON KATANA", 822, 456),
        words(f"REACH {REACH}   ANGLE {WEDGE}", 822, 480),
        words("32 DIVISIONS, 11.25 DEG", 822, 504),

        plate(514, 806, 730, 94, 0.66),
        (box(words(each.name, 0, 0, CYAN if each is limb else BONE),
             words(f"{each.health}/{each.most}", 0, 32, CYAN if each is limb else BONE),
             classes="placed", left=534 + 119 * index, top=824)
         for index, each in enumerate(LIMBS)),
        stylesheet=STYLESHEET,
    )


# A wire is its own light: no lamp in the room shades it. The faint ones are greys, so that what reads as cyan is the
# ring round the limb and the directions the attack covers.
WIRE = 0.95  # half the thickness of a wire
FAINT, FAINTER, EQUATOR, LIT = (
    material(color, unlit=True, alpha_mode="blend")
    for color in ("rgb(87 87 87 / 34%)", "rgb(77 77 77 / 30%)", "rgb(127 158 158 / 62%)", "rgb(127 216 232 / 92%)"))


def ring(radius, wire, **placed):
    """A hoop of wire lying flat, turned on a lathe because at this size the corners of a torus() would show."""
    return model(solids.lathe(shapes.circle(radius=WIRE, x=radius, y=0), segments=96), material=wire, **placed)


def sphere_of_reach():
    """Eight hoops through the poles and five level ones, about the middle of the sphere."""
    upright = [group(ring(RADIUS, FAINT, rotation=(radians(90), 0, 0)), rotation=(0, radians(22.5 * index), 0))
               for index in range(8)]
    level = [ring(RADIUS * cos(radians(latitude)), EQUATOR if latitude == 0 else FAINTER,
                  position=(0, RADIUS * sin(radians(latitude)), 0)) for latitude in (-52, -26, 0, 26, 52)]
    return upright, level


def divisions():
    """The 32 directions of an attack as ticks on the floor, those it covers long and bright."""
    for index in range(32):
        angle = radians(11.25 * index)
        length, wire = (34, LIT) if index < WEDGE else (15, FAINT)
        yield group(plane(4, length, rotation=(radians(-90), 0, 0), material=wire),
                    position=(RADIUS * cos(angle), 6, -RADIUS * sin(angle)), rotation=(0, -angle, 0))


def figure(skin):
    return [model(solids.superellipsoid(limb.radii, limb.exponent, width_segments=20, height_segments=14),
                  position=limb.at, material=skin)
            for limb in LIMBS]


SPHERE = sphere_of_reach()
ENEMY_BODY = figure(material((0.22, 0.24, 0.30), roughness=0.28))
ROOM = [
    plane(1800, 1800, rotation=(radians(-90), 0, 0), material=material((0.112, 0.104, 0.116), roughness=0.9)),
    plane(2400, 1200, position=(0, 300, -900), material=material((0.088, 0.086, 0.104), roughness=0.95)),
    group(figure(material((0.62, 0.60, 0.55), roughness=0.44)), position=SWORDSMAN, rotation=(0, radians(72), 0)),
    group(divisions(), position=SWORDSMAN),
    directional_light((-0.42, -0.74, -0.52), color=(0.62, 0.72, 1), intensity=2.3),
    point_light((-330, 240, 300), color=(1, 0.58, 0.26), intensity=lumens(2.5, 500), range=1100),
    directional_light((0.34, -0.42, 0.84), color=(0.44, 0.50, 0.66), intensity=0.85),
    camera((-108, 334, 988), (-24, 104, 0), fov=radians(38), near=4, far=4096),
]


@sketch(size=(1280, 960), capture_at=2.2, tags=("Interfaces/Game",))
class VagrantStoryTarget:
    def setup(self):
        self.world = World(*self.context.size)
        return overlay()

    def draw(self):
        time = self.context.clock.time
        limb = LIMBS[SELECTED]
        swell = motion.sine(time, 0, 9, frequency=0.67)
        marker = torus(max(limb.radii[0], limb.radii[2]) + 42 + swell, 3.2, position=limb.at,
                       material=material(CYAN, unlit=True))
        x, y, z = SWORDSMAN
        self.world.render(scene(
            ROOM,
            group(ENEMY_BODY, marker, position=ENEMY, rotation=(0, radians(-104), 0), scale=1.34),
            group(SPHERE, position=(x, y + 104, z), rotation=(0, radians(26 * time), 0)),
            background="#040508", ambient_intensity=0.04, exposure=EXPOSURE, tonemap="reinhard-luminance",
        ))
        return stack(self.world, self.context.tree)
