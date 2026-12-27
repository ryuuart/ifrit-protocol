"""The things on the table and the drawings they are made from, in centimetres, each standing at y = 0 about its own middle.

A drawing is a Path, a profile or a curve and is named in capitals; a thing
is a mesh that a maker answers when it is handed one, or several of them.
"""

from functools import reduce
from math import atan, cos, cosh, pi, sin, tau

import numpy as np

from sigil import Path, curves, paths, shapes, solids
from sigil import text as typesetting
from sigil.compositor import shader
from sigil.world import Mesh, material, parametric, polyhedron, texture
from .carving import across, cut, face, moved

RED = "#e4002b"


CHROME = material("#d6d8dc", metallic=1, roughness=0.07)
BRASS = material("#d3a24e", metallic=1, roughness=0.17)
GLAZE = material("#e4dfd3", roughness=0.16)
SOAP = material("#b9b184", roughness=0.34)
RESIN = material("#2b2d33", roughness=0.22)
IVORY = material("#efe6d2", roughness=0.5)
DRAWN = material(RED, roughness=0.7, specular=0.4, double_sided=True)


# Profiles, from the foot up: a radius and a height a step. A third number bends the way there out, and one below 0 bends it in:
# 1 is half a round.

def profile(*steps, count: int = 10) -> list[tuple[float, float]]:
    line = [steps[0]]
    for radius, height, *bend in steps[1:]:
        if bend:
            (x, y), half = line[-1], 2 * atan(abs(bend[0]))
            along, long = np.array([radius - x, height - y]), np.hypot(radius - x, height - y)
            out = np.array([along[1], -along[0]]) / long * np.sign(bend[0])
            size = long / 2 / sin(half)
            for turn in np.linspace(-half, half, count + 1)[1:-1]:
                line.append(tuple(np.array([x, y]) + along * (0.5 + size * sin(turn) / long) + out * size * (cos(turn) - cos(half))))
        line.append((radius, height))
    return line


ROOK = profile((0, 0), (1.74, 0), (1.74, 0.42), (1.5, 0.86, 0.6), (1.5, 1), (0.94, 2.4, -0.3), (0.82, 4, -0.03), (1, 4.1), (1, 4.4, 1),
               (1.18, 4.5), (1.4, 6.2, -0.1), (1.02, 6.2), (1.02, 5.35), (0, 5.35))
KING = profile((0, 0), (1.95, 0), (1.95, 0.46), (1.66, 0.98, 0.6), (1.66, 1.12), (1, 2.9, -0.32), (0.8, 5.5, -0.03), (1.02, 5.6),
               (1.02, 5.9, 1), (1.24, 6), (1.24, 6.2, 1), (0.9, 6.3), (1.22, 7.75, -0.14), (1.22, 7.88), (0.3, 8.4, 0.3), (0.3, 8.5), (0, 8.5))
FOOT = profile((0, 0), (1.85, 0), (1.85, 0.46), (1.58, 0.94, 0.6), (1.58, 1.08), (1.2, 1.6, -0.4), (1.46, 1.7), (1.46, 1.95, 1), (1.1, 2.05), (0, 2.05))
BALUSTER = profile((0, 0), (0.24, 0), (0.24, 0.9), (0.13, 1.05), (0.13, 1.2), (0.12, 3, 0.16), (0.2, 3.1), (0.2, 3.3, 1), (0.11, 3.4),
                   (0.15, 5.4), (0.24, 5.5), (0.24, 6.5), (0, 6.5))
NEWEL = profile((0, 0), (0.62, 0), (0.62, 1.4), (0.4, 1.7), (0.4, 1.9), (0.34, 5.4, 0.12), (0.5, 5.6), (0.5, 5.9, 1), (0.4, 6),
                (0.62, 6.3), (0.62, 8.5), (0.75, 8.6), (0.75, 8.8), (0.3, 9), (0.3, 9.9, 0.9), (0, 9.98))
POST = profile((0, 0), (1.3, 0), (1.3, 0.9), (0.95, 1.3, -0.5), (0.95, 32.9), (1.25, 33.1), (1.25, 33.5, 1), (0.8, 33.7), (0.45, 34),
               (0.45, 35.8, 1), (0, 35.9))
PLINTH = profile((0, 0), (11.4, 0), (11.4, 0.5), (10.8, 1.1, -0.5), (10.8, 1.25), (10.5, 1.6, 0.5), (0, 1.6))

# The leg, all in one turning. Between STEM's two heights it is a plain rod, and that part is twisted afterwards.
STEM = 6.4, 19.6
LEG = profile((0, 0), (1.2, 0), (2, 1.3, 0.35), (1.15, 3, 0.35), (1.15, 3.3), (0.95, 3.8, -0.6), (1.4, 3.9), (1.4, 4.1), (2.1, 4.75, 0.6),
              (1.4, 5.4, 0.6), (1.4, 5.7), (1.5, 6.2, -0.4), *((1.5, height) for height in np.linspace(*STEM, 100)), (1.5, 19.8),
              (1.4, 20.3, -0.4), (1.4, 20.6), (2, 21.2, 0.6), (1.4, 21.8, 0.6), (1.4, 22.3), (0, 22.3))
TWIST, STARTS = 2.25, 2

EGG = [(3 * abs(cos(turn)) ** 0.8, 4 + 4 * np.sign(sin(turn)) * abs(sin(turn)) ** 0.8) for turn in np.linspace(-pi / 2, pi / 2, 81)]


# Outlines, y down, as a path has it.

def letter(words: str, size: float, **style) -> Path:
    """Letters as an outline, their middle at the origin."""
    outline = typesetting.layout(words, font_size=size, **{"font_family": "Helvetica Neue", "font_weight": 700} | style).outline()
    x, y, wide, high = outline.bounds()
    return outline.transformed((1, 0, 0, 1, -x - wide / 2, -y - high / 2))


def round_cross() -> Path:
    """A cross pattee, each arm wider toward its end."""
    arm = [(0.13, -0.13), *((0.13 + 0.3 * at * at, -0.13 - 0.52 * at) for at in np.linspace(0.1, 1, 10))]
    arm += [(-x, y) for x, y in reversed(arm)]
    return Path.polygon([(x * cos(turn) - y * sin(turn), x * sin(turn) + y * cos(turn))
                         for turn in (0, -pi / 2, pi, pi / 2) for x, y in arm])


CROSS = round_cross()
HORSE = Path.from_svg("M-1.3 0C-1.6-.9-.95-1.6-.42-2.2C-.55-2.3-.8-2.25-1-2.1C-1.25-1.9-1.4-1.62-1.7-1.56C-2.05-1.5-2.35-1.78-2.24-2.12"
                      "C-2.1-2.6-1.52-3.1-1.28-3.62C-1.1-4-.86-4.22-.5-4.36L-.32-4.98L.1-4.42C1.1-4.2 1.72-3.2 1.72-2C1.72-1.1 1.4-.6 1.45 0Z")
NUT = paths.subtract(shapes.regular_polygon(6, radius=1.55), shapes.circle(radius=0.7))
PIPE = paths.subtract(shapes.circle(radius=0.85), shapes.circle(radius=0.68))
KNURL = shapes.parametric(lambda turn: ((1.86 + 0.07 * cos(44 * turn)) * cos(turn), (1.86 + 0.07 * cos(44 * turn)) * sin(turn)), samples=528)
STRING = shapes.xywh(-0.22, -1.35, 0.44, 2.6)
RAIL = Path.from_svg("M-.55 .42L-.55 .12Q-.86-.1-.68-.4Q-.4-.72 0-.72Q.4-.72 .68-.4Q.86-.1 .55 .12L.55 .42Z")


def tread(radius: float, turn: float, nosing: float = 0.3) -> Path:
    """A winder seen from above: from the post out to a radius, a little wider than its share of the turn."""
    half = radius * turn / 2
    return Path.polygon([(0.5, -0.5), (radius, -half), (radius, half + nosing), (0.5, 0.5 + nosing / 2)])


# Curves.

def helix(radius: float, rise: float, turns: float, up: float = 0, start: float = 0, count: int = 24) -> curves.Curve:
    """A climb round the y axis, from the front to the right. It keeps level, so its right is straight out from the axis."""
    steps = round(count * turns)
    return curves.curve([(radius * sin(start + tau * turns * at / steps), up + rise * at / steps, radius * cos(start + tau * turns * at / steps))
                         for at in range(steps + 1)], upright=True)


#: A riser, half a round and a drop, by points close enough that a smooth curve through them is straight and round.
SPOUT = curves.curve([(0, 8 + 0.8 * at, 0) for at in range(12)] + [(4.8 - 4.8 * cos(turn), 17.6 + 4.8 * sin(turn), 0)
                                                                 for turn in np.linspace(0, pi, 25)] + [(9.6, 16.9, 0), (9.6, 16.2, 0)])


def hanging(start, end, longer: float) -> curves.Curve:
    """A chain between two places, as many times longer than the straight way: a catenary, whose slack is found by halving."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    level, drop = np.hypot(*(end - start)[[0, 2]]), end[1] - start[1]
    want = np.sqrt((longer * np.linalg.norm(end - start)) ** 2 - drop * drop)
    low, high = 1e-3 * level, 1e3 * level
    for _ in range(80):
        middle = np.sqrt(low * high)
        low, high = (middle, high) if 2 * middle * np.sinh(min(level / 2 / middle, 300)) > want else (low, middle)
    lowest = level / 2 - low * np.arctanh(drop / (longer * np.linalg.norm(end - start)))
    base = start[1] - low * cosh(lowest / low)
    return curves.curve([(*(start + (end - start) * at)[:1], base + low * cosh((at * level - lowest) / low), (start + (end - start) * at)[2])
                         for at in np.linspace(0, 1, 25)])


# A shell, by two numbers from 0 to 1.

WHORLS, GROWS = 3, 3                            # how many turns it has, and how many times larger each is than the one before
MOUTH, STOUT, SHELL_WALL = 2.6, 0.48, 0.13      # how far out the middle of its mouth is, and as shares: of that its half width, of this its wall


def whorl(turns, within: bool = False):
    """How far from the axis the middle of the tube is after some turns, and how far from there its outside is, or its inside.

    At the tip the wall has no thickness yet, so the inside begins where the outside does.
    """
    out = MOUTH * GROWS ** (turns - WHORLS)
    return out, out * STOUT * (1 - within * SHELL_WALL * np.minimum(turns / 0.3, 1))


def whorled(u: float, v: float) -> tuple[float, float, float]:
    """A place on the shell. u goes once round the tube; v goes out along it on the outside, over the lip and back to the tip within."""
    lip = float(np.clip((v - 0.49) / 0.02, 0, 1))
    turns = WHORLS * min((0.5 - abs(v - 0.5)) / 0.49, 1)
    out, outside = whorl(turns)
    reach = outside + (whorl(turns, within=True)[1] - outside) * lip
    around, round_it = tau * turns - 0.35, tau * u
    level = out + reach * cos(round_it)
    return level * cos(around), level * sin(around), reach * sin(round_it)


# What it wears is drawn over the same two numbers: rust laid down across the coil as it grew, and pearl from the lip on.
GROWTH = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = uv.y / 0.49 * params.whorls;
    let side = abs(fract(uv.x + 0.5) - 0.5) * 2.0;
    let wander = noise(vec2(side * 2.4, along * 6.0)) + 0.3 * noise(vec2(uv.x * 23.0, along * 26.0));
    let band = smoothstep(0.42, 0.62, 0.5 + 0.5 * sin(6.2832 * (along * 8.0 + 0.9 * wander + 0.5 * side)));
    let grown = band * smoothstep(0.5, 1.1, along) * (1.0 - smoothstep(params.whorls - 0.7, params.whorls - 0.25, along)) * smoothstep(1.0, 0.45, side + 0.3 * wander);
    let line = 0.06 * noise(vec2(uv.x * 2.0, along * 90.0));
    let outside = mix(vec3(0.80, 0.70, 0.55), vec3(0.42, 0.13, 0.045), grown) * (1.0 - line);
    let pearl = vec3(0.80, 0.77, 0.74);
    return vec4(select(outside, pearl, uv.y > 0.495), 1.0);
}
"""
SHELL = material(color_texture=texture(shader(GROWTH, whorls=WHORLS), 1024, 2048), roughness=0.24, double_sided=True)


# A die of twelve, corner by corner: its top, two rings about its waist, its foot. A face is five of the corners, anticlockwise from outside.

GOLDEN = (1 + 5 ** 0.5) / 2
FACE = 1.6                                      # from the middle of a face to a corner of it, and all else is that by the golden ratio
CORNERS = [(FACE * out * sin(tau * (at + half) / 5), FACE * up, FACE * out * cos(tau * (at + half) / 5))
           for out, up, half in ((1, GOLDEN ** 2 / 2, 0), (GOLDEN, 1 / GOLDEN / 2, 0), (GOLDEN, -1 / GOLDEN / 2, 0.5), (1, -GOLDEN ** 2 / 2, 0.5))
           for at in range(5)]
FACES = [
    (19, 18, 17, 16, 15),
    (6, 10, 15, 16, 11), (7, 11, 16, 17, 12), (8, 12, 17, 18, 13), (9, 13, 18, 19, 14), (5, 14, 19, 15, 10),
    (0, 5, 10, 6, 1), (1, 6, 11, 7, 2), (2, 7, 12, 8, 3), (3, 8, 13, 9, 4), (4, 9, 14, 5, 0),
    (0, 1, 2, 3, 4),
]
NUMBERS = ["1", "2", "9.", "10", "5", "6.", "3", "8", "7", "11", "4", "12"]     # on each face, so that two that are opposite add to 13


# Things.

WALL, FLOOR = 0.35, 0.8                         # how thick the bottle is at its side and at its foot
SLOTS, SLOT_WIDE, SLOT_LOW = [0, pi / 3, 2 * pi / 3], 0.5, 5.36


def strand_depth(height, deep: float = 0.23):
    """How far the leg's strands stand out and in at a height, as a share of its radius, dying away at both ends of the stem."""
    low, high = STEM
    fades = np.clip(np.minimum(height - low, high - height) / 1.1, 0, 1)
    return deep * fades * fades * (3 - 2 * fades)


def twisted_leg(turns: float = TWIST, starts: int = STARTS) -> Mesh:
    """The leg's turning, its rod drawn into strands that go round as they go up."""
    low, high = STEM

    def rule(points):
        x, y, z = points.T
        share = np.clip((y - low) / (high - low), 0, 1)
        wave = 1 + strand_depth(y) * np.cos(starts * (np.arctan2(x, z) - tau * turns * share))
        return np.stack([x * wave, y, z * wave], axis=1)
    return moved(solids.lathe(LEG, segments=96), rule)


def superellipse(turn, exponent):
    """A place on the curve |x|^n + |y|^n = 1, by a turn from the front to the right."""
    side, front = np.sin(turn), np.cos(turn)
    return np.sign(side) * np.abs(side) ** (2 / exponent), np.sign(front) * np.abs(front) ** (2 / exponent)


def eased(sections, height):
    """How far across and of what exponent a body is at a height, going softly from each section that was drawn to the next."""
    heights, wide, exponents = np.array(sections, float).T
    at = np.clip(np.searchsorted(heights, height, side="right") - 1, 0, len(heights) - 2)
    share = np.clip((height - heights[at]) / (heights[at + 1] - heights[at]), 0, 1)
    share = share * share * (3 - 2 * share)
    return tuple(values[at] + (values[at + 1] - values[at]) * share for values in (wide, exponents))


def blown(sections, wall: float = WALL, top: float | None = None, floor: float = FLOOR, segments: int = 128) -> Mesh:
    """A vessel through superellipses, each a height, how far across and an exponent: a turned one whose rounds are then drawn square.

    It is turned a unit in radius, its inside a wall's width less, so its foot, its lip and its inside are closed by the lathe.
    """
    top = sections[-1][0] if top is None else top
    up = np.unique(np.concatenate([np.linspace(0, top, 60), [floor], [height for height, *_ in sections if height <= top]]))
    inner = up[up >= floor][::-1]
    line = [(0, 0), *((1, height) for height in up), *((1 - 2 * wall / float(eased(sections, height)[0]), height) for height in inner)]

    def rule(points):
        x, y, z = points.T
        wide, exponent = eased(sections, y)
        side, front = superellipse(np.arctan2(x, z), exponent)
        reach = np.hypot(x, z) * wide / 2
        return np.stack([side * reach, y, front * reach], axis=1)
    return moved(solids.lathe([*line, (0, inner[-1])], segments=segments), rule)


def ring_at(sections, height, proud: float = 0.03) -> curves.Curve:
    """The outline of a vessel at one height, as a line that lies on it."""
    wide, exponent = eased(sections, height)
    places = (superellipse(turn, exponent) for turn in np.linspace(0, tau, 96, endpoint=False))
    return curves.curve([(side * (wide / 2 + proud), height, front * (wide / 2 + proud)) for side, front in places], closed=True)


def slot(turn: float, wide: float = SLOT_WIDE, low: float = SLOT_LOW, long: float = 2.2) -> list[curves.Frame]:
    """A bar across a rook's head: the six faces of a tool."""
    side, front = sin(turn), cos(turn)
    return [across((0, low, 0), (0, -1, 0)), across((0, 7, 0), (0, 1, 0)),
            *(across((way * wide / 2 * front, 0, -way * wide / 2 * side), (way * front, 0, -way * side)) for way in (1, -1)),
            *(across((way * long * side, 0, way * long * front), (way * side, 0, way * front)) for way in (1, -1))]


def castle() -> list[Mesh]:
    """The rook: what three bars leave of its turning, and the faces that each of them left."""
    return reduce(lambda body, turn: cut(body, *slot(turn)), SLOTS, [solids.lathe(ROOK)])


def shell() -> Mesh:
    return parametric(whorled, width_segments=72, height_segments=400).mesh


def lowest(mesh: Mesh) -> np.ndarray:
    """The place that a mesh would come down on."""
    return np.array(min(mesh.measures[0], key=lambda point: point[1]))


def die() -> Mesh:
    return polyhedron(CORNERS, FACES).mesh


def numerals(size: float = 1.15) -> list[Mesh]:
    """The die's numbers, each laid on its face."""
    laid = []
    for number, named in zip(NUMBERS, FACES):
        middle = np.mean([CORNERS[at] for at in named], axis=0)
        laid.append(face(letter(number, size), across(middle, -middle), 0.006))
    return laid


def horse_head(bevel: float = 0.42) -> Mesh:
    """The knight's outline pushed, then thinned toward the ear and the muzzle."""
    def rule(points):
        x, y, z = points.T
        return np.stack([x, y, z * (1.12 - 0.09 * y - 0.05 * np.clip(-x - 0.4, 0, 2))], axis=1)
    return moved(solids.extrude(HORSE, 1.9, bevel_size=bevel, bevel_thickness=0.72, bevel_segments=8), rule)
