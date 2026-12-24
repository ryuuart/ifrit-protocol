"""The targeting screen of Vagrant Story: a wire sphere of reach round a swordsman, and the limbs of his enemy priced.

World time has stopped, so the camera and the two figures stand still. The
sphere turns, and the ring round the chosen limb swells and shrinks. The
sphere is wire in the scene, so the figures and the floor cut through it.
Over the finished frame lie the gauges, the card of the chosen limb and the
strip of all six, set in letters of whole pixels, each pixel shown three
units wide.

Every number is worked out as the game does it, in whole numbers. The hit
rate shown is held to 100, and then ten more are added when the attacker is
the player, so the card names the rate he is shown beside the rate he has.

EDIT THESE FIRST
  RISK      his RISK, from 0 to 100. It moves its gauge and both hit rates.
  SELECTED  which of the six limbs is aimed at, from 0 to 5.
  REACH     how far he reaches, from 0 to 31; the sphere is 24 units larger for each.
  WEDGE     how many of the 32 divisions round him his attack covers.
"""

from math import cos, radians, sin
from typing import NamedTuple

import numpy as np

from sigil import Graphics, io, motion, render_cpu, shapes, sketch, solids, text
from sigil.compositor import stack
from sigil.elements import box, image, rule
from sigil.world import World, camera, group, lamp, lumens, material, scene, shape, sheet, sun, torus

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
    rule(".plate", position="absolute", stroke="rgb(232 228 216 / 55%)", stroke_width=2, stroke_alignment="center"),
    rule(".gauge", position="absolute", left=156, width=276, height=28, padding=4, background="rgb(8 10 18 / 86%)",
         stroke="rgb(232 228 216 / 72%)", stroke_width=2, stroke_alignment="inside"),
    rule(".words", position="absolute", image_rendering="pixelated", filter="drop-shadow(3px 3px 0 black)"),
]

RADIUS = 24 * REACH
SWORDSMAN, ENEMY = (-142, 0, 46), (-16, 0, -70)


def printed_rate(limb):
    """The hit rate in per cent, as it is shown: the attacker's agility, less what RISK takes of it, over the limb's."""
    difference = ATTACKER_AGILITY * (100 - RISK) // 100 - (ENEMY_AGILITY + limb.agility) + 100
    return min(max(difference, 0), 100)


def condition(limb):
    return next(name for least, name in CONDITIONS if limb.health / limb.most >= least)


def words(content, left, top, color=BONE, large=False):
    """Words in letters of whole pixels, cut to their ink, each pixel three units wide.

    A letter is stretched to a whole number of pixels each way before it is
    drawn, so that its stems and bars lie on pixels and none is lost between
    two. A pixel is the letter's once the letter covers 0.38 of it.
    """
    size, narrowed = (14, 0.855) if large else (9, 0.95)
    line = text.layout(content, font_family="Helvetica", font_size=size)
    pen = Graphics(200, 24)
    pen.no_stroke()
    pen.fill("white")
    for glyph in line.glyphs:
        outline = line.outline(glyph)
        start, over, end, under = outline.bounds()
        if start < end:
            across, down = max(1, int(narrowed * (end - start) + 0.45)), max(1, int(under - over + 0.1))
            if content[glyph.character] == "+":
                across = down = 5  # odd, so that its arms cross on a pixel
            with pen.state():
                pen.translate(4 + round(narrowed * (glyph.x + start)), 16 + round(under - 0.2) - down)
                pen.scale(across / (end - start), down / (under - over))
                pen.translate(-start, -over)
                pen.path(outline)
    covered = io.to_array(render_cpu(pen.finish(), 200, 24))[..., 3] > 0.38 * 255
    rows, columns = np.nonzero(covered)
    ink = covered[rows.min():rows.max() + 1, columns.min():columns.max() + 1]
    height, width = ink.shape
    return image(io.image(255 * ink.astype(np.uint8), colors=("transparent", color)),
                 classes="words", left=left, top=top, width=3 * width, height=3 * height)


def plate(left, top, width, height, opacity):
    return box(classes="plate", left=left, top=top, width=width, height=height,
               background=f"rgb(11 14 25 / {opacity:.0%})")


def gauge(name, share, reading, top, bar, color=BONE):
    return [words(name, 57, top + 4, color),
            box(box(width=f"{share:.2%}", height="100%", background=bar), classes="gauge", top=top),
            words(reading, 157, top + 36, color)]


def overlay():
    """The gauges, the card of the chosen limb and the strip of all six."""
    limb = LIMBS[SELECTED]
    rate = printed_rate(limb)
    return box(
        plate(34, 698, 452, 226, 0.72),
        gauge("HP", 268 / 340, "268/340", 712, "#6bc773"),
        gauge("MP", 91 / 160, "91/160", 780, "#5c94eb"),
        gauge("RISK", RISK / 100, f"RATE {(RISK + 150) * 100 // 256}", 848, BLOOD if RISK >= 50 else AMBER, AMBER),

        plate(800, 160, 452, 384, 0.78),
        words(f"TARGET  {limb.name}", 823, 180, CYAN, large=True),
        words("DULLAHAN  UNDEAD", 823, 216),
        words(limb.armour, 823, 244),
        words(f"HP {limb.health}/{limb.most}  {condition(limb)}", 823, 268),
        words(f"PHYS {limb.physical}  EVA {(255 - limb.evasion) * 100 // 255}%  BYTE {limb.evasion}", 823, 296),
        words("PRINTED", 823, 332), words(f"{rate}%", 823, 352, large=True),
        words("TRUE", 1033, 332, AMBER), words(f"{rate + 10}%", 1033, 352, AMBER, large=True),
        words("ACTOR 0 TAKES +10", 823, 396, AMBER),
        words("AFTER THE CLAMP", 823, 420, AMBER),
        words("WEAPON KATANA", 823, 456),
        words(f"REACH {REACH}   ANGLE {WEDGE}", 823, 480),
        words("32 DIVISIONS, 11.25 DEG", 823, 504),

        plate(514, 806, 730, 94, 0.66),
        ([words(each.name, 533 + 119 * index, 824, CYAN if each is limb else BONE),
          words(f"{each.health}/{each.most}", 533 + 119 * index, 856, CYAN if each is limb else BONE)]
         for index, each in enumerate(LIMBS)),
        stylesheet=STYLESHEET,
    )


# A wire is its own light: no lamp in the room shades it.
FAINT, FAINTER, EQUATOR, LIT = (
    material(color, unlit=True, alpha="blend")
    for color in ("rgb(87 87 87 / 34%)", "rgb(77 77 77 / 30%)", "rgb(127 158 158 / 62%)", "rgb(127 216 232 / 92%)"))


def ring(radius, wire, **placed):
    """A hoop of wire lying flat."""
    return shape(solids.lathe(shapes.circle(radius=1.1, x=radius, y=0), segments=96), material=wire, **placed)


def sphere_of_reach():
    """Eight hoops through the poles and five level ones, about the middle of the sphere."""
    upright = [group(ring(RADIUS, FAINT, rotate=(radians(90), 0, 0)), rotate=(0, radians(22.5 * index), 0))
               for index in range(8)]
    level = [ring(RADIUS * cos(radians(latitude)), EQUATOR if latitude == 0 else FAINTER,
                  at=(0, RADIUS * sin(radians(latitude)), 0)) for latitude in (-52, -26, 0, 26, 52)]
    return upright, level


def divisions():
    """The 32 directions of an attack as ticks on the floor, those it covers long and bright."""
    for index in range(32):
        angle = radians(11.25 * index)
        length, wire = (34, LIT) if index < WEDGE else (15, FAINT)
        yield group(sheet(4, length, rotate=(radians(-90), 0, 0), material=wire),
                    at=(RADIUS * cos(angle), 6, -RADIUS * sin(angle)), rotate=(0, -angle, 0))


def figure(skin):
    return [shape(solids.superellipsoid(limb.radii, limb.exponent, columns=20, rows=14), at=limb.at, material=skin)
            for limb in LIMBS]


SPHERE = sphere_of_reach()
ENEMY_BODY = figure(material((0.22, 0.24, 0.30), roughness=0.28))
ROOM = [
    sheet(1800, 1800, rotate=(radians(-90), 0, 0), material=material((0.112, 0.104, 0.116), roughness=0.9)),
    sheet(2400, 1200, at=(0, 300, -900), material=material((0.088, 0.086, 0.104), roughness=0.95)),
    group(figure(material((0.62, 0.60, 0.55), roughness=0.44)), at=SWORDSMAN, rotate=(0, radians(72), 0)),
    group(divisions(), at=SWORDSMAN),
    # At this exposure a light that delivers 1 shows a white matte surface at one part in pi of white.
    sun((-0.42, -0.74, -0.52), color=(0.62, 0.72, 1), illuminance=2.3),
    lamp((-330, 240, 300), color=(1, 0.58, 0.26), intensity=lumens(2.5, 500), range=1100),
    sun((0.34, -0.42, 0.84), color=(0.44, 0.50, 0.66), illuminance=0.85),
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
        marker = torus(max(limb.radii[0], limb.radii[2]) + 42 + swell, 3.2, at=limb.at,
                       material=material(CYAN, unlit=True))
        x, y, z = SWORDSMAN
        self.world.render(scene(
            ROOM,
            group(ENEMY_BODY, marker, at=ENEMY, rotate=(0, radians(-104), 0), scale=1.34),
            group(SPHERE, at=(x, y + 104, z), rotate=(0, radians(26 * time), 0)),
            background="#040508", ambient=0.04, exposure=998, tonemap="reinhard-luminance",
        ))
        return stack(self.world, self.context.tree)
