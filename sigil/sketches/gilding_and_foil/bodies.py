"""The printed things: a book in its case, the same book open on a rest, its wrapper set up on its folds, and the web the gold came off."""

from dataclasses import replace
from functools import lru_cache
from math import cos, exp, pi, sin

import numpy as np

from sigil import Graphics
from sigil.compositor import shader
from sigil.finishing import SMOOTH, sheet
from sigil.world import cuboid, cylinder, group, material, parametric, plane, polyhedron, texture

from gilding_and_foil.artwork import FINISHES, backed, case, spread, wrapper
from gilding_and_foil.shape import BACK_ARC, BOARD, CASE, HIGH, PAGE, SPINE, STIFF, THICK, UNIT, along, cased, screen_at
from gilding_and_foil.stocks import CLOTH_COLOR, cloth, laid

CLOTH = material(CLOTH_COLOR, roughness=0.9)
GOLD = "#ffd679"


def bent(line, high: float, made, segments: int):
    """A sheet stood upright along a line on the table."""
    def point(u: float, v: float):
        x, z = line(u)
        return x, high * (1 - v), z

    return parametric(point, width_segments=segments, height_segments=2, material=made)


@lru_cache(maxsize=2)
def leaves(gilt: bool = False):
    """The edge of a block of leaves, a line for every few of them."""
    pen = Graphics(64, 128)
    pen.clear("#e6dcc4")
    pen.no_stroke()
    chance = np.random.default_rng(3)
    for place in range(44):
        pen.fill(f"rgb(92 74 48 / {chance.uniform(0.10, 0.42):.2f})")
        pen.rect(0, 128 * (place + chance.uniform(0, 0.6)) / 44, 64, chance.uniform(0.5, 1.4))
    return material(color_texture=texture(pen, 64, 128, density=4), roughness=0.85, double_sided=True)


def closed():
    """The book: its cloth is one sheet that was stamped flat, round boards, a block of leaves and the bands at its ends."""
    wide, high = CASE["long"] * UNIT, CASE["high"] * UNIT
    made = sheet((case(), FINISHES), stock=cloth(wide, high), density=1.6)
    # A line of its mesh lies along each edge it is folded over.
    folded = parametric(cased, width_segments=420, height_segments=round(CASE["high"] / STIFF), material=made)
    boards = [cuboid(BOARD - 0.012, HIGH - 0.002, STIFF - 0.004, radius=0.006, position=(BOARD / 2, HIGH / 2, side * (THICK - STIFF) / 2), material=CLOTH) for side in (-1, 1)]
    inside = THICK - 2 * STIFF - 0.004
    block = cuboid(BOARD - 0.05, HIGH - 0.07, inside, position=(BOARD / 2 - 0.045, HIGH / 2, 0), material=material("#e6dcc4", roughness=0.85))
    top = plane(BOARD - 0.05, inside, position=(BOARD / 2 - 0.045, HIGH - 0.0345, 0), rotation=(-pi / 2, 0, 0), material=material(GOLD, metallic=1, roughness=0.24))
    arc, _ = along([(0.86 * x, 0.80 * z) for x, z in BACK_ARC])

    def band(at: float):
        def point(u: float, v: float):
            x, z = arc(u)
            return x + 0.004 + 0.018 * cos(2 * pi * v), at + 0.022 * sin(2 * pi * v), z

        return parametric(point, width_segments=40, height_segments=10, material=material(color_texture=striped(), roughness=0.6))

    return group(folded, *boards, block, top, band(HIGH - 0.020), band(0.03))


@lru_cache(maxsize=1)
def striped():
    """Silk of two colours, sewn over a cord."""
    pen = Graphics(120, 8)
    pen.no_stroke()
    for place in range(30):
        pen.fill("#a8322a" if place % 2 else "#efe2c2")
        pen.rect(4 * place, 0, 4, 8)
    return texture(pen, 120, 8, density=2)


def opened(tilt: float):
    """The book open at its title: a leaf lies on the board at the left, and all the others are at the right."""
    across, down = PAGE
    wide, high = 2 * across * UNIT, down * UNIT
    made = sheet((spread(), FINISHES), stock=laid(wide, high), density=1.6)

    def height(x: float) -> float:
        if x < 0:
            return 0.045 + 0.095 * exp(x / 0.30) + 0.012 * sin(pi * x / across)
        return 0.262 - 0.122 * exp(-x / 0.075) - 0.030 * (x / across) ** 2

    def page(u: float, v: float):
        x = across * (2 * u - 1)
        return 0.985 * x, height(x), down * (v - 0.5)

    def foot(u: float, v: float):
        x = across * (2 * u - 1)
        return 0.985 * x, STIFF + (height(x) - STIFF) * (1 - v), down / 2

    def side(u: float, v: float):
        return 0.985 * across, STIFF + (height(across) - STIFF) * (1 - v), down * (0.5 - u)

    boards = [cuboid(BOARD - 0.02, STIFF, HIGH, radius=0.008, position=(way * (BOARD / 2 + 0.035), STIFF / 2, 0), material=CLOTH) for way in (-1, 1)]
    book = group(parametric(page, width_segments=140, height_segments=2, material=made), parametric(foot, width_segments=140, height_segments=2, material=leaves()),
                 parametric(side, width_segments=2, height_segments=2, material=leaves()), *boards,
                 cuboid(0.12, 0.012, HIGH, position=(0, 0.008, 0), material=CLOTH))
    front, back, wide = HIGH / 2 - 0.10, -HIGH / 2 + 0.16, 1.02
    rise = (front - back) * np.tan(tilt)
    rest = polyhedron([(-wide, 0, front), (wide, 0, front), (wide, 0, back), (-wide, 0, back), (-wide, rise, back), (wide, rise, back)],
                      [(0, 1, 5, 4), (1, 2, 5), (0, 4, 3), (2, 3, 4, 5), (0, 3, 2, 1)], material=material("#3a2c22", roughness=0.7))
    lift = 0.10 * np.tan(tilt)
    return group(rest, group(book, position=(0, HIGH / 2 * sin(tilt) - lift, HIGH / 2 * (cos(tilt) - 1)), rotation=(tilt, 0, 0)))


def screen():
    """The wrapper, open to its five panels and stood on its folds."""
    made = sheet((wrapper(), FINISHES), stock=SMOOTH, density=1.6)
    return bent(screen_at, HIGH, replace(made, clearcoat_roughness=0.06, double_sided=True), 420)


@lru_cache(maxsize=1)
def wound():
    """The end of a roll: the edges of a film that was wound round and round, some turns proud of others."""
    pen, chance = Graphics(200, 200), np.random.default_rng(8)
    pen.no_stroke()
    pen.fill("#a98a4e")
    pen.circle(100, 100, 98)
    pen.no_fill()
    for far in np.arange(50, 97, 1.3):
        pen.stroke(f"rgb({'255 236 190' if chance.random() < 0.4 else '52 36 14'} / {chance.uniform(0.1, 0.5):.2f})")
        pen.stroke_width(chance.uniform(0.4, 1.2))
        pen.circle(100, 100, far)
    return material(color_texture=texture(pen, 200, 200, density=3), metallic=0.5, roughness=0.55, alpha_mode="mask")


WEB, CLEAN = SPINE + 0.10, 0.62          # how wide the web is, and how much of it was not used
ROLL = 0.15


def _web_line():
    """The web from the side: off the top of its roll, down to the table, along it, and up where it curls by itself."""
    line = [(ROLL * sin(turn), ROLL + ROLL * cos(turn)) for turn in np.linspace(-0.5, 0.45, 12)]
    x, y = line[-1]
    slope = -np.tan(0.45)
    for share in np.linspace(0, 1, 40)[1:]:
        line.append((x + 0.80 * share, y * (1 - share) ** 2 * (1 + 2 * share) + 0.80 * slope * share * (1 - share) ** 2 + 0.012))
    x = line[-1][0]
    line += [(x + 0.50 * share, 0.012 + 0.035 * sin(pi * share) ** 2) for share in np.linspace(0, 1, 24)[1:]]
    x, y = line[-1]
    for turn in np.linspace(0, 1.62 * pi, 90)[1:]:
        round_by = 0.205 - 0.019 * turn
        line.append((x + round_by * sin(turn), y + 0.205 - round_by * cos(turn)))
    return along(line)


def web():
    """What is left of the foil once the die of the spine has been through it: gold, but for what is on the book."""
    at, far = _web_line()
    wide, high = far[-1] * UNIT, WEB * UNIT
    whole, gone = Graphics(wide, high), Graphics(wide, high)
    whole.clear(GOLD)
    gone.no_stroke()
    gone.fill("black")
    # The spine lies along the web, its head toward the roll.
    gone.translate(CLEAN * UNIT, (WEB + SPINE) / 2 * UNIT)
    gone.rotate(-pi / 2)
    backed(gone, "black", 0, SPINE * UNIT, HIGH * UNIT)
    cut = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv) * (1.0 - sample(input1, uv).a); }", whole, gone)
    made = material(color_texture=texture(cut, wide, high, density=2), metallic=1, roughness=0.13, alpha_mode="mask", double_sided=True)

    def point(u: float, v: float):
        x, y = at(u)
        return x, y, WEB * (v - 0.5)

    return group(
        parametric(point, width_segments=260, height_segments=4, material=made),
        cylinder(ROLL - 0.004, WEB - 0.004, position=(0, ROLL, 0), rotation=(pi / 2, 0, 0), material=material(GOLD, metallic=1, roughness=0.16)),
        plane(2 * ROLL, 2 * ROLL, position=(0, ROLL, WEB / 2), material=wound()),
        *(cylinder(0.075, 0.02, position=(0, ROLL, way * (WEB / 2 + 0.004)), rotation=(pi / 2, 0, 0), material=material("#7a6248", roughness=0.9)) for way in (-1, 1)),
        *(cylinder(0.052, 0.022, position=(0, ROLL, way * (WEB / 2 + 0.006)), rotation=(pi / 2, 0, 0), material=material("#1a1512", roughness=1)) for way in (-1, 1)))
