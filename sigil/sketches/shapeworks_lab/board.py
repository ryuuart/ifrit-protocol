"""A board of squares with three bodies on it: a star that is gilded and grained, a disc turned on a lathe, a disc of glass."""

from dataclasses import replace
from math import asin, cos, hypot, pi, sin, tan
from random import Random

import numpy as np

from sigil import Graphics, Image, Path, fills, kit, shapes, solids
from sigil.signals import computed
from sigil.world import (cuboid, camera, environment, group, lumens, material, model, plane, rect_light, scene, spot_light)

from shapeworks_lab.gilding import Gilding, solid
from shapeworks_lab.making import room

INK, RED, GREY, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
BLUE, ORANGE = "#4d7dff", "#ff7d4d"     # two discs painted on the board, one half under the star and one half under the glass
CELL, WIDE, DEEP = 28, 28, 10           # a square of the board, and how many there are across it and down it
FLAT = (-pi / 2, 0, 0)                  # turns what faces the viewer to face up
STAR, DISC, GLASS = -175, 0, 175        # how far along the board the middle of each stands
SMALL, SMALL_WIDE = shapes.star(8, inner_radius=0.7, radius=74), 160
LAMP, LUX = (-420, 900, 330), 2500      # where the lamp stands, and the light it lays on what faces it

RADIUS, HIGH, ROUND = 78, 26, 20        # the disc of glass: how wide from its middle, how thick, how far its rim is rounded
INDEX = 1.5                             # how much glass bends light


def gold():
    return Gilding(SMALL, across=SMALL_WIDE, rim=9).finished()


def chrome():
    return material("#d3d8de", metallic=1, roughness=0.34, anisotropy=0.85)


# A material has one thickness for the whole of a body. It is right under the flat of the disc, and too much at its rim.
def glass():
    return material(roughness=0, transmission=1, thickness=HIGH, ior=INDEX, attenuation_color="#c4e2fb",
                    attenuation_distance=HIGH)


# Each profile is pairs of a radius and a height, from the edge at the foot inward.


def arc(x: float, y: float, radius: float, start: float, end: float, steps: int = 10) -> list[tuple[float, float]]:
    angles = [start + (end - start) * step / steps for step in range(steps + 1)]
    return [(x + radius * cos(angle), y + radius * sin(angle)) for angle in angles]


RIM = [(74, 0), (74, 12), *arc(65, 12, 9, 0, pi / 2), *arc(65, 16, 5, pi / 2, pi)]
FACE = [(60, 15), (0, 15)]              # the tool is drawn across it, and leaves a groove at every turn
TURNED = RIM + FACE
POURED = [(RADIUS, 0), (RADIUS, HIGH - ROUND), *arc(RADIUS - ROUND, HIGH - ROUND, ROUND, 0, pi / 2, 24)[1:], (0, HIGH)]
HOLLOW = 8                              # how wide a hollow of the punch is drawn, about four times what it is
GRAINED = [(74, 0), (74, 5), *arc(65, 5, 9, 0, pi / 2),
           *((x, 14 - 1.8 * (1 - (2 * (x % HOLLOW) / HOLLOW - 1) ** 2)) for x in range(8 * HOLLOW, -1, -1))]


def lean_of_glass(x):
    """The sine of the angle by which the glass leans outward so far from its middle: none on the flat, all at the edge."""
    return np.clip(np.abs(x) - (RADIUS - ROUND), 0, None) / ROUND * np.sign(x)


def height_of_glass(x):
    return HIGH - ROUND + ROUND * np.sqrt(1 - lean_of_glass(x) ** 2)


def bent(x: float) -> float:
    """Where a ray from straight above that meets the glass at ``x`` comes to the board, by the law of refraction."""
    meets = asin(lean_of_glass(x))
    return float(x - height_of_glass(x) * tan(meets - asin(sin(meets) / INDEX)))


def gathered(size: int = 128) -> np.ndarray:
    """How many times brighter the lamp makes the board under the glass, over a square round it: rays traced one by one."""
    toward = np.array(LAMP, float) - (GLASS, 0, 0)
    falls, fine = -toward / np.linalg.norm(toward), 1000
    # Shifted a little by chance, or the even steps of the rays and those of the picture would beat against each other.
    chance = np.random.default_rng(1).random((2, fine * fine))
    x, z = 2 * RADIUS * ((np.indices((fine, fine)).reshape(2, -1) + chance) / fine - 0.5)
    out = np.hypot(x, z)
    x, z, out = (each[out < RADIUS - 0.2] for each in (x, z, out))
    lean = lean_of_glass(out)
    normal = np.stack([x / out * lean, np.sqrt(1 - lean ** 2), z / out * lean], 1)
    facing = -normal @ falls
    ratio = 1 / INDEX
    inside = ratio * falls + (ratio * facing - np.sqrt(1 - ratio ** 2 * (1 - facing ** 2)))[:, None] * normal
    down = height_of_glass(out) / -inside[:, 1]
    # A ray stands for as much light as the patch of the glass it meets, seen from the lamp.
    lit, carried = facing > 0, facing / normal[:, 1]
    lands = np.stack([z + inside[:, 2] * down, x + inside[:, 0] * down], 1)[lit]
    cells, _, _ = np.histogram2d(*lands.T, bins=size, range=[[-RADIUS, RADIUS]] * 2, weights=carried[lit])
    return cells / (fine / size) ** 2 / -falls[1]


def chequered() -> Graphics:
    """The board from above: squares, and two discs, so that what is bent has both a grid and a curve in it."""
    pen = Graphics(WIDE * CELL, DEEP * CELL)
    pen.no_stroke()
    pen.fill(fills.checker("#2b2a27", "#cfcabc", size=CELL))
    pen.rect(0, 0, pen.width, pen.height)
    pen.fill(BLUE + "d9")
    pen.circle(pen.width / 2 - 96, 0.5 * pen.height, 44)
    pen.fill(ORANGE + "d9")
    pen.circle(pen.width / 2 + 116, 0.41 * pen.height, 38)
    return pen


def under_the_glass(squares: Graphics, light: np.ndarray) -> Graphics:
    """What the board gives back of the light that comes through the glass, the brightest as bright as its own colour."""
    # A picture holds light by the power 1/2.2 of it, so that what is dim keeps its steps.
    grey = np.uint8(255 * (light / light.max()) ** (1 / 2.2))
    pixels = np.dstack([grey, grey, grey, np.full_like(grey, 255)])
    pen = Graphics(squares.width, squares.height)
    pen.draw(squares)
    with pen.layer(blend_mode="multiply"):
        pen.no_stroke()
        pen.fill("black")
        pen.rect(0, 0, pen.width, pen.height)
        pen.image(Image.from_rgba8(*grey.shape, pixels.tobytes()), pen.width / 2 + GLASS - RADIUS,
                  pen.height / 2 - RADIUS, 2 * RADIUS, 2 * RADIUS)
    return pen


def grooves(turns: int = 240) -> Graphics:
    """How rough the disc is from its edge to its middle: one groove for each turn under the tool."""
    pen, chance = Graphics(8, 4 * turns), Random(3)
    pen.no_stroke()
    for turn in range(turns):
        level = 255 * chance.uniform(0.55, 1)
        pen.fill(f"rgb({level:.0f} {level:.0f} {level:.0f})")
        pen.rect(0, 4 * turn, 8, 4)
    return pen


def board(time, light: np.ndarray):
    """The three bodies, looked down on, under a lamp that stands still and a window that goes slowly round."""
    squares = chequered()
    lit = LUX * LAMP[1] / hypot(*LAMP)     # what the lamp delivers to a level board, in lux
    top = material(color_texture=squares, roughness=0.5, emissive="white", emissive_strength=lit / pi / 1000 * light.max(),
                   emissive_texture=under_the_glass(squares, light))
    swing = computed(lambda: 0.7 * sin(0.35 * time()))
    return scene(
        cuboid(WIDE * CELL, 9, DEEP * CELL, position=(0, -4.6, 0), radius=1, material=material("#1f1e1b", roughness=0.5)),
        plane(WIDE * CELL, DEEP * CELL, rotation=FLAT, material=top),
        plane(5000, 5000, position=(0, -9, 0), rotation=FLAT, material=material(kit.PALETTE.cell, roughness=1, specular=0)),
        model(solid(SMALL, 28, 9, SMALL_WIDE), position=(STAR, 0, 0), rotation=FLAT, material=gold()),
        group(model(solids.lathe(FACE, segments=128), material=replace(chrome(), roughness_texture=grooves())),
              model(solids.lathe(RIM, segments=128), material=material("#e6eaf0", metallic=1, roughness=0.05)),
              position=(DISC, 0, 0)),
        model(solids.lathe(POURED, segments=128), position=(GLASS, 0.2, 0), material=glass()),
        spot_light(LAMP, radius=70, intensity=lumens(LUX, hypot(*LAMP)), inner_cone_angle=0.5, outer_cone_angle=0.8,
                   shadows=True, shadow_normal_bias=2),
        rect_light(computed(lambda: (420 * sin(swing()), 620, -190)), width=80, height=420,
                   intensity=lumens(110, 780, width=80, height=420)),
        camera((0, 1400, 420), fov=0.158), environment=environment(room(), intensity=800), tonemap="neutral")


# Each cut through its middle, standing on the board.


def on_the_board(pen: Graphics):
    """Sets the pen on the middle of the board, seen from the side, and draws the board."""
    pen.translate(pen.width / 2, pen.height - 16)
    pen.scale(1.55)
    pen.stroke_width(0.8)
    pen.no_stroke()
    for cell in range(-5, 5):
        pen.fill(INK if cell % 2 else HAIR)
        pen.rect(cell * CELL, 1, CELL, 4)


def profile(line: list[tuple[float, float]], spacing: float | None = 7):
    """A body cut through its middle, and, unless ``spacing`` is None, the way it faces at even places along the cut."""
    def draw(pen: Graphics):
        across = [(x, -y) for x, y in [*line, *((-x, y) for x, y in reversed(line))]]
        cut, face = Path.polygon(across), Path.polygon(across, closed=False)
        on_the_board(pen)
        pen.no_stroke()
        pen.fill(HAIR)
        pen.path(cut)
        pen.no_fill()
        pen.stroke(INK)
        pen.path(face)
        if spacing is None:
            return
        pen.stroke(RED)
        for step in range(1, round(face.length() / spacing)):
            x, y, heading = face.point_at_length(step * spacing)
            pen.line(x, y, x - 11 * sin(heading), y + 11 * cos(heading))
    return draw


def rays(pen: Graphics):
    """The glass cut through its middle, and rays from straight above, bent where they meet its rounded rim."""
    profile(POURED, spacing=None)(pen)
    for x in range(-76, 77, 4):
        top, lands = -float(height_of_glass(x)), bent(x)
        pen.stroke(RED)
        pen.line(x, -78, x, top)
        pen.line(x, top, lands, 0)
        if abs(lands - x) > 0.5:
            pen.stroke(GREY + "80")
            pen.line(x, top, x, 0)
