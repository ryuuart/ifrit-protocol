"""Geometry wearing a material: an outline that is worked and gilded, three bodies on a board, and one curve drawn four ways.

A star goes through three operations, each a short function from one outline to
the next: bloated about its middle, roughened along its normals, and offset. The
last outline is pushed into a solid, and what the solid wears follows the
outline, though nobody drew that by hand. It is gilded as wood is: red clay,
squares of leaf that lap and tear, and a stone that rubs them to a mirror.

On the board a star, a turned disc and a lens lie in one light. Gold is a colour
that a metal mirrors in, the disc has the grooves its tool left it, and the lens
bends what is under it. Where the lens gathers the lamp's light is traced ray by
ray, and laid on the board.

The loop is one closed curve. It is seen as a line, swept into a tube, swept
again as a band, and strewn with sparks. The band is cut long and short by a word
that never repeats itself: every A of it becomes AB, every B becomes A.

Every eighteen seconds the star is gilded anew and the loop is made again.

EDIT THESE FIRST
  RECIPE: the outline, one operation after another. Change a number, or put one more line in.
  LEAF, CLAY_BARE, SATIN, BURNISHED: how large the squares of leaf are, and what each state of the gilding is.
  DISC, LENS: the profiles that are turned into the disc and the lens. ``INDEX`` is how much the glass bends light.
  loop(): the curve that everything at the foot hangs from. SPARKS: how many are strewn along it.
  WHEN: the seconds at which each part of the making begins and ends.
"""

from collections.abc import Callable
from dataclasses import replace
from functools import cache
from math import asin, atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tan, tau
from random import Random

import numpy as np

from sigil import Gradient, Graphics, Image, Path, curves, fills, kit, motion, paths, shapes, sketch, solids, use_time
from sigil.compositor import shader
from sigil.elements import canvas
from sigil.finishing import BURNISHED_LEAF, CLAY, MATT_LEAF, SMOOTH, sheet
from sigil.signals import computed
from sigil.world import (
    Mesh, camera, cuboid, directional_light, environment, group, instances, lumens, material, model, plane, rect_light, scene,
    sphere, spot_light,
)

INK, RED, GREY, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
FLAT = (-pi / 2, 0, 0)  # turns what faces the viewer to face up
PERIOD = 18.0
WHEN = {"away": (1.8, 3.0), "leaf": (3.8, 9.0), "stone": (10.0, 14.6),
        "line": (3.2, 5.0), "tube": (4.6, 7.0), "band": (6.4, 9.0), "sparks": (8.4, 11.0)}


def share(time: float, part: str) -> float:
    """How far a part of the making has come, from 0 to 1. What stood before is there until it is taken away."""
    begins, ends = WHEN[part]
    return min(max((time % PERIOD - begins) / (ends - begins), 0.0), 1.0)


# 1. The outline. A unit is a millimetre.


def walked(outline: Path, spacing: float) -> list[tuple[float, float, float]]:
    """Places evenly round an outline, about ``spacing`` apart, each with the way the outline heads there."""
    count, length = round(outline.length() / spacing), outline.length()
    return [outline.point_at_length(length * step / count) for step in range(count)]


def bloated(outline: Path, amount: float, spacing: float = 6) -> Path:
    """Swells an outline toward the circle round it, by a power of how far out each place is; below 0 it is puckered."""
    places = walked(outline, spacing)
    reach = max(hypot(x, y) for x, y, _ in places)
    grown = [(hypot(x, y) / reach) ** (2 ** (-1.6 * amount) - 1) for x, y, _ in places]
    return shapes.curve([(x * by, y * by) for (x, y, _), by in zip(places, grown)], closed=True)


def roughened(outline: Path, reach: float, spacing: float, seed: int) -> Path:
    """Moves places of an outline in or out along its normal by chance, and draws the smooth curve through them."""
    moved = []
    for index, (x, y, heading) in enumerate(walked(outline, spacing)):
        out = motion.random(index, -reach, reach, seed=seed)
        moved.append((x + out * sin(heading), y - out * cos(heading)))
    return shapes.curve(moved, closed=True)


RECIPE: list[tuple[str, str, Callable[[Path], Path]]] = [
    ("A star", "star(7, radius=152, …)", lambda _: shapes.star(7, inner_radius=0.55, radius=152)),
    ("Bloated", "bloated(star, 0.25)", lambda star: bloated(star, 0.25)),
    ("Roughened", "roughened(star, 3.2, 8)", lambda star: roughened(star, 3.2, spacing=8, seed=3)),
    ("Offset", "paths.offset(star, 6)", lambda star: paths.offset(star, 6, linejoin="round")),
]


def worked() -> list[Path]:
    """The outline after each line of the recipe."""
    outlines = [Path()]
    for *_, operation in RECIPE:
        outlines.append(operation(outlines[-1]))
    return outlines[1:]


def difference(before: Path | None, after: Path, spacing: float):
    """One operation: the outline it was given as a flat field, the one it answers in ink, and how each place moved."""
    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height / 2 + 4)
        zoom = pen.height / 350
        pen.scale(zoom)
        pen.no_stroke()
        pen.fill(kit.PALETTE.sky + "55")
        pen.path(before or after)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1.3 / zoom)
        pen.path(after)
        if before is None:
            pen.no_stroke()
            pen.fill(RED)
            for corner in paths.corners(after):
                pen.circle(*corner.point, 2.2 / zoom)
            return
        pen.stroke(RED)
        for x, y, _ in walked(before, spacing):
            to_x, to_y, *_ = after.nearest(x, y)
            pen.line(x, y, to_x, to_y)
    return draw


# The gilding: how many millimetres wide a leaf is, and what the star is in each state of the work.

LEAF, PANEL = 80, 340
CLAY_BARE = replace(CLAY, raised=0, bowed=0)
SATIN = replace(MATT_LEAF, leaf=None, raised=0, bowed=0, roughness=0.3, skin=None)
BURNISHED = replace(BURNISHED_LEAF, leaf=None, raised=0, bowed=0, roughness=0.15)
STONE = 26  # how wide a stroke of the stone is


def leaf(x: float, y: float, chance: Random) -> Path:
    """One square of leaf as it comes off the brush: its edges a little ragged, and torn from one of them inward."""
    corners = [(x, y), (x + LEAF, y), (x + LEAF, y + LEAF), (x, y + LEAF)]
    edge = [(ax + (bx - ax) * step / 9 + chance.uniform(-0.7, 0.7), ay + (by - ay) * step / 9 + chance.uniform(-0.7, 0.7))
            for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]) for step in range(9)]
    turn, across = chance.choice((0, pi / 2, pi, -pi / 2)), chance.uniform(-0.32, 0.32) * LEAF
    long, wide = chance.uniform(12, 40), chance.uniform(1.2, 3.4)
    tear = [(-LEAF / 2 - 2, across - wide), (-LEAF / 2 - 2, across + wide)]
    tear += [(-LEAF / 2 + long * step / 4, across + wide * (1 - step / 4) + chance.uniform(-1.5, 1.5)) for step in (1, 2, 3)]
    tear += [(-LEAF / 2 + long, across + chance.uniform(-4, 4))]
    tear += [(-LEAF / 2 + long * step / 4, across - wide * (1 - step / 4) + chance.uniform(-1.5, 1.5)) for step in (3, 2, 1)]
    torn = Path.polygon(tear).transformed((cos(turn), sin(turn), -sin(turn), cos(turn), x + LEAF / 2, y + LEAF / 2))
    return paths.subtract(Path.polygon(edge), torn)


def folds(x: float, y: float, chance: Random) -> Path:
    """The fine creases of one square of leaf, nearly straight, where the brush set it down not quite flat."""
    creases, arched = Path(), [sin(pi * step / 6) for step in range(7)]
    for _ in range(chance.randint(2, 4)):
        from_x, from_y = x + chance.uniform(0.05, 0.95) * LEAF, y + chance.uniform(0.05, 0.95) * LEAF
        heading, long, wide = chance.uniform(0, tau), chance.uniform(0.25, 0.7) * LEAF, chance.uniform(0.5, 1.1)
        ahead, aside = (cos(heading), sin(heading)), (-sin(heading), cos(heading))
        bow = chance.uniform(-3, 3)
        spine = [(from_x + ahead[0] * long * step / 6 + aside[0] * bow * arch,
                  from_y + ahead[1] * long * step / 6 + aside[1] * bow * arch, wide * arch) for step, arch in enumerate(arched)]
        rim = [(px + aside[0] * half, py + aside[1] * half) for px, py, half in spine]
        rim += [(px - aside[0] * half, py - aside[1] * half) for px, py, half in reversed(spine[1:-1])]
        creases = paths.union(creases, Path.polygon(rim))
    return creases


class Gilding:
    """The leaves a star takes, row by row from the top, each lapping those before it, and the strokes of the stone over them."""

    def __init__(self, outline: Path, seed: int = 5):
        star, chance = outline.transformed((1, 0, 0, 1, PANEL / 2, PANEL / 2)), Random(seed)
        self.star, self.laid, self.laps, self.folds = star, [Path()], [Path()], [Path()]
        y = -14.0
        while y < PANEL:
            x = -chance.uniform(10, 60)
            while x < PANEL:
                square = leaf(x, y, chance)
                if paths.intersect(square, star).area() > 60:   # a smaller piece is cut from what is left of another
                    self.laps.append(paths.union(self.laps[-1], paths.intersect(self.laid[-1], square)))
                    self.folds.append(paths.union(self.folds[-1], paths.intersect(folds(x, y, chance), square)))
                    self.laid.append(paths.union(self.laid[-1], square))
                x += LEAF - chance.uniform(2, 4)
            y += LEAF - chance.uniform(2, 4)
        self.leaves = len(self.laid) - 1
        lean = radians(-24)
        middle = PANEL / 2
        self.rubbed, rubbed = [Path()], Path()
        for row in range(round(1.3 * PANEL / STONE)):
            for half in (0, 1) if row % 2 else (1, 0):
                stroke = Path.rounded_rect((half - 1) * (PANEL - STONE), row * STONE - 0.65 * PANEL, PANEL, STONE + 1, STONE / 2.2)
                stroke = stroke.transformed((cos(lean), sin(lean), -sin(lean), cos(lean), middle, middle))
                if paths.intersect(stroke, star).area() > 60:
                    rubbed = paths.union(rubbed, stroke)
                    self.rubbed.append(rubbed)
        self.strokes = len(self.rubbed) - 1

    def gold(self, leaves: int) -> float:
        """How many square millimetres of the star are gold."""
        return paths.intersect(self.star, self.laid[leaves]).area() if leaves else 0.0

    @cache
    def worn(self, leaves: int, strokes: int):
        """What the star is made of once so many leaves are laid and so many strokes are rubbed."""
        stamps = [(Path.rect(0, 0, PANEL, PANEL), CLAY_BARE)]
        if leaves:
            stamps += [(self.laid[leaves], SATIN), (self.laps[leaves], replace(SATIN, struck=0.2, roughness=0.27)),
                       (self.folds[leaves], replace(SATIN, struck=0.5, roughness=0.22))]
        if leaves and strokes:
            bright = paths.intersect(self.laid[leaves], self.rubbed[strokes])
            stamps += [(bright, BURNISHED),
                       (paths.intersect(self.laps[leaves], bright), replace(BURNISHED, roughness=0.13, struck=0.05))]
        return sheet(stamps, stock=SMOOTH, width=PANEL, height=PANEL, density=2)


def solid(outline: Path, depth: float, bevel: float, segments: int = 6) -> Mesh:
    """An outline pushed into a body, and what it wears laid flat over it, bevel and all, as a square of leaf is."""
    # A texture of ``extrude`` covers the face alone and starts anew on the bevel, so each point is given its place here.
    positions, normals, _, indices = solids.extrude(outline, depth, bevel_size=bevel, bevel_thickness=0.8 * depth,
                                                    bevel_segments=segments).measures
    return Mesh.triangles(positions, indices, normals, [(0.5 + x / PANEL, 0.5 - y / PANEL) for x, y, _ in positions])


def gilded(outline: Path, gilding: Gilding, time):
    """The star against a wall, in the state that the work on it has come to."""
    def done(part: str, count: int) -> int:
        return count if time() % PERIOD < WHEN["away"][1] else round(share(time(), part) * count)

    leaves = computed(lambda: done("leaf", gilding.leaves))
    strokes = computed(lambda: done("stone", gilding.strokes))
    turn = computed(lambda: 0.5 * sin(0.35 * time()))
    lamp = rect_light(computed(lambda: (760 * sin(turn() - 0.3), 160, 760 * cos(turn() - 0.3))), width=170, height=480,
                      intensity=lumens(900, 780, width=170, height=480))
    return leaves, strokes, kit.studio(
        model(solid(outline, 34, 9), material=computed(lambda: gilding.worn(leaves(), strokes()))),
        plane(1400, 1200, position=(0, 0, -26), material=material(kit.PALETTE.cell, roughness=1, specular=0)),
        lamp, camera((0, 0, 1500), fov=0.235), reach=170, environment=environment(studio(), intensity=900))


# 2. Gold, chrome and glass, on a board of squares.

CELL, WIDE, DEEP = 28, 28, 10
INDEX = 1.5
STAR, DISC_AT, LENS_AT = (-175, 0), (0, 0), (175, 0)
RADIUS, BOWED = 78, 84      # how wide the lens is from its middle, and the radius that its face is ground to
SEAT = 1                    # how high its edge stands
LAMP, LUX = (-420, 900, 330), 2500      # where the lamp stands, and the light it lays on what faces it


def ground(x: float) -> float:
    """How high the lens stands so far from its middle."""
    return SEAT + sqrt(BOWED * BOWED - x * x) - sqrt(BOWED * BOWED - RADIUS * RADIUS)


def arc(x: float, y: float, radius: float, start: float, end: float) -> list[tuple[float, float]]:
    angles = [start + (end - start) * step / 10 for step in range(11)]
    return [(x + radius * cos(angle), y + radius * sin(angle)) for angle in angles]


# Each a radius and a height, from the edge at the foot inward. The disc has a face, which the tool is drawn across, and a rim.
RIM = [(74, 0), (74, 12), *arc(65, 12, 9, 0, pi / 2), *arc(65, 16, 5, pi / 2, pi)]
FACE = [(60, 15), (0, 15)]
LENS = [(RADIUS, 0), *((RADIUS * cos(step / 96 * pi), ground(RADIUS * cos(step / 96 * pi))) for step in range(48)), (0, ground(0))]
DISC = RIM + FACE


def star_cut() -> list[tuple[float, float]]:
    """The small star cut from point to point: the chamfer is longer there, by the angle of the point."""
    tip = atan2(0.7 * 74 * sin(pi / 8), 74 - 0.7 * 74 * cos(pi / 8))
    return [(74, 0), (74, 24 - 19.2), (74 - 22 / sin(tip), 24), (0, 24)]


def bent(x: float) -> float:
    """Where a ray from straight above that meets the lens at ``x`` comes to the board, by the law of refraction."""
    meets = asin(x / BOWED)
    inside = asin(sin(meets) / INDEX)
    return x - ground(x) * tan(meets - inside)


def gathered(size: int = 128) -> np.ndarray:
    """How many times brighter the lamp makes the board under the lens, over a square round it: rays traced one by one."""
    toward = np.array(LAMP, float) - (LENS_AT[0], 0, LENS_AT[1])
    falls = -toward / np.linalg.norm(toward)
    fine = 1000
    # Shifted a little by chance, or the even steps of the rays and those of the picture would beat against each other.
    x, z = 2 * RADIUS * ((np.indices((fine, fine)).reshape(2, -1) + np.random.default_rng(1).random((2, fine * fine))) / fine - 0.5)
    held = x * x + z * z < (RADIUS - 0.5) ** 2
    x, z = x[held], z[held]
    drop = sqrt(BOWED * BOWED - RADIUS * RADIUS) - SEAT     # how far under the board the ball that the face is part of has its middle
    y = np.sqrt(BOWED * BOWED - x * x - z * z)
    normal = np.stack([x, y, z], 1) / BOWED
    facing = -normal @ falls
    lit = facing > 0
    ratio = 1 / INDEX
    inside = ratio * falls + (ratio * facing - np.sqrt(1 - ratio ** 2 * (1 - facing ** 2)))[:, None] * normal
    down = (y - drop) / -inside[:, 1]
    # A ray stands for as much light as the patch of the face it meets, seen from the lamp.
    carried = (facing / normal[:, 1])[lit]
    lands = np.stack([z + inside[:, 2] * down, x + inside[:, 0] * down], 1)[lit]
    cells, _, _ = np.histogram2d(*lands.T, bins=size, range=[[-RADIUS, RADIUS]] * 2, weights=carried)
    return cells / (fine / size) ** 2 / -falls[1]


def chequered() -> Graphics:
    """The board from above: squares, and two discs, so that what is bent has both a grid and a curve in it."""
    pen = Graphics(WIDE * CELL, DEEP * CELL)
    pen.no_stroke()
    pen.fill(fills.checker("#2b2a27", "#cfcabc", size=CELL))
    pen.rect(0, 0, pen.width, pen.height)
    pen.fill(kit.PALETTE.sky + "e6")
    pen.circle(pen.width / 2 - 96, 0.5 * pen.height, 44)
    pen.fill(RED + "e6")
    pen.circle(pen.width / 2 + 116, 0.41 * pen.height, 38)
    return pen


def under_the_lens(squares: Graphics, light: np.ndarray) -> Graphics:
    """What the board gives back of the light that the lens gathers, the brightest of it as bright as the board's own colour."""
    grey = np.uint8(255 * light / light.max())
    pixels = np.dstack([grey, grey, grey, np.full_like(grey, 255)])
    pen = Graphics(squares.width, squares.height)
    pen.draw(squares)
    with pen.layer(blend_mode="multiply"):
        pen.no_stroke()
        pen.fill("black")
        pen.rect(0, 0, pen.width, pen.height)
        pen.image(Image.from_rgba8(*grey.shape, pixels.tobytes()), pen.width / 2 + LENS_AT[0] - RADIUS,
                  pen.height / 2 + LENS_AT[1] - RADIUS, 2 * RADIUS, 2 * RADIUS)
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


def studio() -> Graphics:
    """What the metals mirror: a grey room with a dark floor, a wide window before the board and a narrow one at the side."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#77756f", 0), ("#c4c1b8", 0.3), ("#6a6862", 0.5), ("#25241f", 0.52), ("#3a372f", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    with pen.layer(blur=3):
        for x, y, wide, high in ((60, 60, 190, 120), (420, 90, 150, 100), (770, 50, 50, 210)):
            pen.rect(x, y, wide, high)
    return pen


SMALL = shapes.star(8, inner_radius=0.7, radius=74)
GOLD = lambda: sheet((Path.rect(0, 0, PANEL, PANEL), BURNISHED), stock=SMOOTH, width=PANEL, height=PANEL)
CHROME = lambda: material("#d3d8de", metallic=1, roughness=0.34, anisotropy=0.85)
# A material has one thickness for the whole of a body, so the lens is given the one at its middle, and its rim bends too much.
GLASS = lambda: material(roughness=0, transmission=1, thickness=ground(0), ior=INDEX)


def board(time, light: np.ndarray):
    """The three bodies, looked down on, under a lamp that stands still and a window that goes slowly round."""
    squares = chequered()
    lit = LUX * LAMP[1] / hypot(*LAMP)     # what the lamp delivers to a level board, in lux
    top = material(color_texture=squares, roughness=0.5, emissive="white", emissive_strength=lit / pi / 1000 * light.max(),
                   emissive_texture=under_the_lens(squares, light))
    swing = computed(lambda: 0.7 * sin(0.35 * time()))
    return scene(
        cuboid(WIDE * CELL, 9, DEEP * CELL, position=(0, -4.6, 0), radius=1, material=material("#1f1e1b", roughness=0.5)),
        plane(WIDE * CELL, DEEP * CELL, rotation=FLAT, material=top),
        plane(5000, 5000, position=(0, -9, 0), rotation=FLAT, material=material(kit.PALETTE.cell, roughness=1, specular=0)),
        model(solid(SMALL, 24, 22, segments=1), position=(STAR[0], 12, STAR[1]), rotation=FLAT, material=GOLD()),
        group(model(solids.lathe(FACE, segments=128), material=replace(CHROME(), roughness_texture=grooves())),
              model(solids.lathe(RIM, segments=128), material=material("#e6eaf0", metallic=1, roughness=0.05)),
              position=(DISC_AT[0], 0, DISC_AT[1])),
        model(solids.lathe(LENS, segments=128), position=(LENS_AT[0], 0.2, LENS_AT[1]), material=GLASS()),
        spot_light(LAMP, radius=70, intensity=lumens(LUX, hypot(*LAMP)), inner_cone_angle=0.5, outer_cone_angle=0.8,
                   shadows=True, shadow_normal_bias=2),
        rect_light(computed(lambda: (420 * sin(swing()), 620, -190)), width=80, height=420,
                   intensity=lumens(110, 780, width=80, height=420)),
        camera((0, 1400, 420), fov=0.19), environment=environment(studio(), intensity=800), tonemap="neutral")


def profile(line: list[tuple[float, float]], spacing: float = 7):
    """A body cut through its middle, with the way it faces at even places along the cut."""
    def draw(pen: Graphics):
        whole = [*line, *((-x, y) for x, y in reversed(line))]
        cut = Path.polygon([(x, -y) for x, y in whole])
        on_the_board(pen)
        pen.no_stroke()
        pen.fill(HAIR)
        pen.path(cut)
        pen.no_fill()
        pen.stroke(INK)
        pen.path(Path.polygon([(x, -y) for x, y in whole], closed=False))
        pen.stroke(RED)
        for x, y, heading in walked(Path.polygon([(x, -y) for x, y in whole], closed=False), spacing)[1:]:
            pen.line(x, y, x - 11 * sin(heading), y + 11 * cos(heading))
    return draw


def on_the_board(pen: Graphics):
    """Sets the pen on the middle of the board, seen from the side, and draws the board."""
    pen.translate(pen.width / 2, pen.height - 16)
    pen.scale(1.55)
    pen.stroke_width(0.8)
    pen.no_stroke()
    for cell in range(-5, 5):
        pen.fill(INK if cell % 2 else HAIR)
        pen.rect(cell * CELL, 1, CELL, 4)


def rays(pen: Graphics):
    """The lens cut through its middle, and rays from straight above bent where they meet it, by the law of refraction."""
    profile(LENS, spacing=1000)(pen)
    for x in range(-72, 73, 8):
        lands = bent(x)
        pen.stroke(RED)
        pen.line(x, -78, x, -ground(x))
        pen.line(x, -ground(x), lands, 0)
        pen.stroke(GREY + "80")
        pen.line(x, -ground(x), x, 0)


# 3. One curve.

SPARKS = 220
WORD = "A"
while len(WORD) < 144:
    WORD = "".join("AB" if letter == "A" else "A" for letter in WORD)
GOLDEN = (1 + sqrt(5)) / 2      # how long a cell for A is, where one for B is 1


def loop(radius: float, bob: float, turn: float = 0.0) -> curves.Curve:
    """A closed curve through eight points of a ring, which rises and falls twice on its way round."""
    return curves.curve([(radius * cos(angle - turn), bob * sin(2 * angle), radius * sin(angle - turn))
                         for angle in np.arange(8) * tau / 8], closed=True)


INNER, OUTER = loop(210, 80), loop(265, 96)


def cells(pen: Graphics, word: str, x: float, y: float, length: float, height: float, colors: dict[str, str], gap: float):
    """A word as a row of cells, long for each A and short for each B."""
    unit = length / (word.count("A") * GOLDEN + word.count("B"))
    pen.no_stroke()
    for letter in word:
        wide = unit * (GOLDEN if letter == "A" else 1)
        pen.fill(colors[letter])
        pen.rect(x, y, wide - gap, height)
        x += wide


def printed() -> Graphics:
    """The band before it is bent: the whole word, once round."""
    pen = Graphics(OUTER.length(), 30)
    pen.clear("#0c0c0b")
    cells(pen, WORD, 0, 0, pen.width, 30, {"A": "#d9d5c9", "B": RED}, 3)
    return pen


# A texture has no offset or repeat of its own, and one on a ribbon that stops short is squeezed to its length. So the band
# is drawn again for each frame, moved on, from the share of the loop where the ribbon begins to the share where it ends.
RUNNING = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = mix(params.begins, params.ends, uv.x);
    return sample(input0, vec2<f32>(fract(along - params.run), uv.y));
}
"""


class Strewn:
    """Sparks on the curve: each at its own place along it, and off it by a noise that drifts."""

    def __init__(self, along: curves.Curve, count: int, reach: float = 26):
        stations = curves.along(along, count)
        self.middle = np.array([station.position for station in stations])
        self.up, self.right = np.array([station.up for station in stations]), np.array([station.right for station in stations])
        self.index, self.share, self.reach = np.arange(count), np.arange(count) / count, reach
        self.size = motion.random(self.index, 0.4, 1.5, seed=9)
        ends = np.array([[1.0, 0.93, 0.8], [1.0, 0.16, 0.22]])
        self.color = ends[0] + (ends[1] - ends[0]) * self.share[:, None]

    def places(self, time: float) -> np.ndarray:
        up, right = (motion.noise((self.index * 7.3, 0.3 * time), -self.reach, self.reach, seed=seed) for seed in (1, 2))
        return self.middle + self.up * up[:, None] + self.right * right[:, None]


def stretch(time: float, part: str) -> tuple[float, float]:
    """The part of the loop that is there: what stood goes from its start on, and what is made comes from the start."""
    away = time % PERIOD < WHEN["away"][1]
    begins, ends = (share(time, "away"), 1.0) if away else (0.0, share(time, part))
    return min(begins, 0.995), max(ends, 0.005)


def between(shares: tuple[float, float]) -> dict[str, str]:
    """Two shares of a curve as where a sweep along it starts and ends."""
    return {"start": f"{100 * shares[0]}%", "end": f"{100 * shares[1]}%"}


def is_there(time: float, part: str) -> bool:
    return share(time, "away") < 1 or share(time, part) > 0.005


STEEL = material("#aeb6c4", metallic=1, roughness=0.3)


class Treatments:
    """The four things that are made of the curve, each as it stands at a time."""

    def __init__(self, time):
        band, strewn = printed(), Strewn(INNER, SPARKS)

        def running():
            begins, ends = stretch(time(), "band")
            return shader(RUNNING, band, run=0.11 * time(), begins=begins, ends=ends)
        paper = material(color_texture=computed(running), roughness=0.7, double_sided=True)

        def sizes():
            away = time() % PERIOD < WHEN["away"][1]
            there = strewn.share >= share(time(), "away") if away else strewn.share < share(time(), "sparks")
            return strewn.size * there

        self.time, self.eye = time, camera((0, 620, 900), fov="27deg")
        self.tube = model(computed(lambda: curves.tube(INNER, 7, **between(stretch(time(), "tube")))), material=STEEL,
                          visible=computed(lambda: is_there(time(), "tube")))
        self.band = model(computed(lambda: curves.ribbon(OUTER, 30, segments=24, **between(stretch(time(), "band")))), material=paper,
                          visible=computed(lambda: is_there(time(), "band")))
        self.sparks = instances(sphere(2.4, material=material(unlit=True)), computed(lambda: strewn.places(time())),
                                scale=computed(sizes), color=strewn.color)

    def line(self, pen: Graphics):
        """The curve as the camera sees it, over whatever has been made of it."""
        time = self.time()
        seen = curves.project(loop(210, 80, 0.2 * time), self.eye, pen.width, pen.height)
        away = time % PERIOD < WHEN["away"][1]
        drawn = 1 - share(time, "away") if away else share(time, "line")
        pen.no_fill()
        pen.stroke(kit.DARK.foreground + "90")
        pen.stroke_dasharray((drawn * seen.length(), 2 * seen.length()))
        pen.path(seen)


def points_and_line(pen: Graphics, eye):
    """The curve as a line, with the eight points it goes through and how far each stands off the ring."""
    pen.no_fill()
    pen.stroke(kit.DARK.ash)
    pen.stroke_width(0.8)
    pen.path(curves.project(loop(210, 0), eye, pen.width, pen.height))
    ends = [curves.project(curves.curve([(x, -0.01, z), (x, y, z)]), eye, pen.width, pen.height) for x, y, z in INNER.points]
    for upright in ends:
        pen.path(upright)
    pen.stroke(kit.DARK.foreground)
    pen.stroke_width(1.5)
    pen.path(curves.project(INNER, eye, pen.width, pen.height))
    pen.no_stroke()
    pen.fill(kit.DARK.warm)
    for upright in ends:
        x, y, _ = upright.point_at_length(upright.length())
        pen.circle(x, y, 3)


def one_at_a_time():
    """Each treatment by itself, as the loop stands at the start, over the call that makes it."""
    eye, strewn = camera((0, 620, 900), fov="29deg"), Strewn(INNER, SPARKS)
    still = lambda: 0.0
    paper = material(color_texture=printed(), roughness=0.7, double_sided=True)
    bodies = [
        ("A line", "curves.project(loop, …)", canvas(lambda pen: points_and_line(pen, eye))),
        ("A tube", "curves.tube(loop, 7)", in_the_dark(still, model(curves.tube(INNER, 7), material=STEEL))),
        ("A band", "curves.ribbon(wider, 30)", in_the_dark(still, model(curves.ribbon(OUTER, 30, segments=24), material=paper))),
        ("Sparks", "instances(sphere(2.4), …)", in_the_dark(still, instances(
            sphere(2.4, material=material(unlit=True)), strewn.places(0), scale=strewn.size, color=strewn.color), bloom=0.12)),
    ]
    return kit.comparison(*(kit.figure(kit.well(body, dark=True, height=160, padding=0, place="stretch"), label=name, code=code)
                            for name, code, body in bodies), columns=2)


def in_the_dark(time, *things, fov="29deg", **stated):
    """What is made of the curve, turning slowly as one body, lit from over the viewer's shoulder and from behind."""
    return scene(group(*things, rotation=(0, computed(lambda: 0.2 * time()), 0)),
                 directional_light((-0.5, -0.8, -0.4), intensity=3000),
                 rect_light((-300, 500, 300), width=500, height=120, intensity=lumens(1600, 600, width=500, height=120)),
                 camera((0, 620, 900), fov=fov), environment=environment(studio(), intensity=260), tonemap="neutral", **stated)


def descent(pen: Graphics):
    """The word from A on, every row drawn to one length: each cell above is cut in the golden ratio, or taken whole."""
    word, y = "A", 0.0
    pen.text_style(kit.MONO, 11)
    while True:
        cells(pen, word, 62, y, pen.width - 62 - 132, 13, {"A": INK, "B": RED}, min(2, 220 / len(word)))
        pen.fill(GREY)
        pen.text_align("right")
        pen.text(f"{len(word)}", 46, y + 11)
        a, b = word.count("A"), word.count("B")
        pen.text(f"{a} : {b}", pen.width - 56, y + 11)
        pen.text(f"{a / b:.3f}" if b else "", pen.width, y + 11)
        pen.text_align("left")
        if len(word) >= len(WORD):
            return
        word, y = "".join("AB" if letter == "A" else "A" for letter in word), y + 17


# The sheet.


def moment(time, parts: list[tuple[str, str]]):
    """A rail with the parts of a making on it, each where it begins, and where the work is."""
    begins, length = WHEN["away"][1], PERIOD - WHEN["away"][1]
    marks = [(max(WHEN[part][0] - begins, 0) / length, name) for part, name in parts]
    return kit.timeline([*marks, (1, "it stands")], at=computed(lambda: max(time() % PERIOD - begins, 0) / length or 1))


@sketch(size=(1200, 2330), capture_at=12.4)
def shapeworks_lab():
    time = use_time()
    outlines = worked()
    gilding = Gilding(outlines[-1])
    leaves, strokes, star = gilded(outlines[-1], gilding, time)
    light = gathered()
    whole = Treatments(time)
    return kit.stage(
        kit.columns(
            kit.section("A worked outline",
                        kit.figure(kit.well(star, height=590, padding=0, place="stretch"),
                                   code="model(solids.extrude(outline, 34, bevel_size=9), material=gilding.worn(leaves, strokes))"),
                        moment(time, [("away", "clay"), ("leaf", "leaf"), ("stone", "the stone")]), index=1,
                        note="The bevel, and all that the metal mirrors, follow it."),
            kit.section("The recipe, line by line",
                        kit.comparison(*(kit.figure(kit.well(difference(before, after, 8), height=150, padding=0), label=name, code=code)
                                         for (name, code, _), before, after in
                                         zip(RECIPE, [None, *outlines], outlines)), columns=2),
                        kit.table([(name, len(paths.corners(outline)), f"{outline.length():,.0f}", f"{abs(outline.area()) / 100:,.0f}")
                                   for (name, *_), outline in zip(RECIPE, outlines)], heads=("", "corners", "round, mm", "area, cm²")),
                        kit.output({"leaves laid": computed(lambda: f"{leaves()} of {gilding.leaves}"),
                                    "gold": computed(lambda: f"{gilding.gold(leaves()) / 100:,.0f} cm²"),
                                    "weight, at 0.1 µm thick": computed(lambda: f"{gilding.gold(leaves()) * 1e-4 * 19.3:.0f} mg"),
                                    "strokes of the stone": computed(lambda: f"{strokes()} of {gilding.strokes}")})),
            spans=(8, 4)),
        kit.section("Gold, chrome and glass",
                    kit.well(board(time, light), height=400, padding=0, place="stretch"),
                    kit.comparison(
                        kit.figure(kit.well(profile(star_cut()), height=140, padding=0), label="Gold", code=kit.source(GOLD),
                                   caption=f"Sixteen facets at {degrees(atan2(19.2, 22)):.0f}°. A "
                                           "smooth metal shows the window only where it faces halfway to it."),
                        kit.figure(kit.well(profile(DISC), height=140, padding=0), label="Chrome", code=kit.source(CHROME),
                                   caption="240 grooves, one a turn. Each "
                                           "spreads light across itself and not along, so the window is drawn out into two fans."),
                        kit.figure(kit.well(rays, height=140, padding=0), label="Glass", code=kit.source(GLASS),
                                   caption=f"It shows the board {1 / bent(1):.2f} times as large, and gathers the "
                                           f"lamp on it to {light.max():.1f} times what falls beside it.")),
                    index=2, note="One light. What differs is what each does with it, and which way it faces."),
        kit.columns(
            kit.section("One curve, four treatments",
                        kit.well(in_the_dark(time, whole.tube, whole.band, whole.sparks, fov="27deg", bloom=0.12),
                                 canvas(whole.line, position="absolute", inset=0), dark=True, height=440, padding=0, place="stretch",
                                 position="relative"),
                        moment(time, [("line", "line"), ("tube", "tube"), ("band", "band"), ("sparks", "sparks")]), index=3),
            kit.section("One at a time", one_at_a_time()),
            spans=(8, 4)),
        kit.section("The word on the band", canvas(descent, height=184), minor=True,
                    note="Every A becomes AB, every B becomes A. An A is as long as the two it becomes, "
                         "so no cut is ever moved. At the right, A to B."),
        title="Geometry wearing a material", subtitle="An outline, a surface and a moving curve meet on one sheet.",
        stylesheet=kit.STYLESHEET,
    )
