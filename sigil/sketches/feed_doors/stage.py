"""The head of the sheet: the country round the field as a relief cut from card, the sky over it as it was heard, and the board of the hall."""

from functools import cache
from math import cos, floor, hypot, pi, radians, sin

import numpy as np

from sigil import Graphics, Path, kit, solids
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import camera, cuboid, cylinder, group, instances, material, model, plane, sphere, texture

from feed_doors.board import ACROSS, WIDE, board
from feed_doors.country import CELLS, FEET, HALF, MAST, ground, heights
from feed_doors.hearing import KEPT

MILES = 20.0                            # to one unit of the scene
LIFT = 4.3                              # how many times higher everything is than it would be
STEP = 500.0                            # feet from one sheet of the relief to the next
THICK = STEP * LIFT / FEET / MILES
SPAN = 40.0                             # miles from the field to the edge of the table, across; it is a little less deep
FAR, NEAR = 35.0, 28.0                  # and to its edges behind and before the field
PIECE = 0.024                           # how long the pieces of a broken pin are
CRAFT = 0.122                           # half the length of a model
LONG = 40.0                             # metres: the aircraft that all the models are of
LARGER = 2 * CRAFT * MILES * 1852 / LONG            # how many times life size a model is
WARM, COOL, WHITE, RED, BLUE = (1.0, 0.80, 0.42), (0.33, 0.42, 0.50), (0.90, 0.89, 0.86), (0.89, 0.0, 0.17), (0.30, 0.62, 0.84)
VIEW = {"position": (0.30, 2.75, 6.5), "target": (0.02, 0.715, -0.6), "fov": "24.4deg"}

PANELS = {                              # what light there is, each as a lamp and as what is mirrored of it
    "Window": LightPanel("-66deg", "24deg", 5.5, 0.34, 0.5, "#ffdcae", 8600, shadows=True),
    "Over": LightPanel("8deg", "66deg", 5, 5, 1.0, "#e6edff", 800),
    "Fill": LightPanel("58deg", "24deg", 7, 5, 4, "#e6eaf2", 1250),
}


def high(feet: float) -> float:
    return feet * LIFT / FEET / MILES


def placed(x: float, y: float, feet: float) -> tuple[float, float, float]:
    """A place of the country, as the scene has it."""
    return x / MILES, max(high(feet), top(x, y) + 0.022), -y / MILES


def top(x: float, y: float) -> float:
    """How high the card lies there."""
    feet = ground(x, y)
    return (floor(feet / STEP) + 1) * THICK if feet > 0 else 0.0


# The relief.

def outlines(level: float) -> list[np.ndarray]:
    """The lines at one height, each closed, in units of the scene with y running down as a path has it."""
    kept = np.array(heights()) - level
    size = 2 * HALF / CELLS
    ends: dict[tuple, list[tuple]] = {}

    def crossed(row: int, column: int, down: int, along: int) -> tuple[tuple, tuple[float, float]]:
        a, b = kept[row, column], kept[row + down, column + along]
        share = a / (a - b)
        return (row, column, down), (-HALF + size * (column + along * share), 4 - HALF + size * (row + down * share))

    points: dict[tuple, tuple[float, float]] = {}
    inside = kept > 0
    for row, column in np.argwhere(~((inside[:-1, :-1] == inside[1:, :-1]) & (inside[:-1, :-1] == inside[:-1, 1:]) & (inside[:-1, :-1] == inside[1:, 1:]))):
        met = []
        for at, step in (((row, column), (0, 1)), ((row, column + 1), (1, 0)), ((row + 1, column), (0, 1)), ((row, column), (1, 0))):
            if inside[at] != inside[at[0] + step[0], at[1] + step[1]]:
                name, place = crossed(*at, *step)
                points[name] = place
                met.append(name)
        for a, b in zip(met[::2], met[1::2]):
            ends.setdefault(a, []).append(b)
            ends.setdefault(b, []).append(a)
    loops = []
    while ends:
        start = here = next(iter(ends))
        loop, came = [], None
        while here in ends:
            loop.append(points[here])
            ways = ends.pop(here)
            came, here = here, next((way for way in ways if way != came and way in ends), start)
        if len(loop) > 8:
            loops.append(np.array(loop) / MILES * (1, -1))
    return loops


def smooth(loop: np.ndarray, rounds: int = 2) -> np.ndarray:
    """A closed line with the corners of its cells taken off."""
    for _ in range(rounds):
        loop = (np.roll(loop, 1, 0) + 2 * loop + np.roll(loop, -1, 0)) / 4
    return loop


@cache
def sheets() -> list:
    """A sheet of card for every step of height, cut along the line that the ground crosses there."""
    peak = max(map(max, heights()))
    cut = []
    for index in range(int(peak // STEP) + 1):
        path = Path.polygons([smooth(loop) for loop in outlines(max(1.0, index * STEP))])
        cut.append(solids.extrude(path, THICK * 0.94, fill_rule="evenodd", bevel_size=0.0035, bevel_segments=1))
    return cut


def relief():
    shades = np.linspace(0, 1, len(sheets()))
    return [model(sheet, position=(0, THICK * (index + 0.5), 0), rotation=(-pi / 2, 0, 0),
                  material=material(tuple(np.array((0.80, 0.755, 0.665)) * (1 - share) + np.array((0.93, 0.915, 0.88)) * share), roughness=0.92))
            for index, (sheet, share) in enumerate(zip(sheets(), shades))]


@cache
def engraved() -> Graphics:
    """The lid of the table: dark lacquer with rings round the field, north, and the scale."""
    unit = 14.0                         # of the drawing to a mile
    pen = Graphics(int(2 * SPAN * unit), int((FAR + NEAR) * unit))
    pen.clear("#1b3b47")
    pen.no_fill()
    middle = SPAN * unit, FAR * unit
    pen.stroke("#7f9aa0")
    for miles in (15, 30, 45):
        pen.stroke_width(2.2)
        pen.circle(*middle, miles * unit)
    pen.stroke_width(1.6)
    for degree in range(0, 360, 5):
        way, long = radians(degree), 1.2 if degree % 30 else 2.4
        inner, outer = 30 * unit, (30 + long) * unit
        pen.line(middle[0] + inner * sin(way), middle[1] - inner * cos(way), middle[0] + outer * sin(way), middle[1] - outer * cos(way))
    pen.no_stroke()
    pen.fill("#a9bcbf")
    pen.text_style(font_family="Helvetica Neue", font_size=30, font_weight=500)
    pen.text_align("center", "alphabetic")
    way = radians(158)
    pen.text("30 MILES", middle[0] + 27.2 * unit * sin(way), middle[1] - 27.2 * unit * cos(way))
    return pen


def table():
    lacquer = material(color_texture=texture(engraved(), density=1.5), roughness=0.22, clearcoat=0.6, clearcoat_roughness=0.12)
    walnut = material("#3a2618", roughness=0.42)
    wide, deep, middle = 2 * SPAN / MILES, (FAR + NEAR) / MILES, (NEAR - FAR) / 2 / MILES
    return group(
        plane(wide, deep, position=(0, 0, middle), rotation=(-pi / 2, 0, 0), material=lacquer),
        cuboid(wide + 0.10, 0.17, deep + 0.10, position=(0, -0.0865, middle), radius=0.014, material=walnut),
        *(cuboid(0.10, 1.4, 0.10, position=(x, -0.86, middle + z), radius=0.01, material=walnut) for x in (-wide / 2 + 0.12, wide / 2 - 0.12) for z in (-deep / 2 + 0.12, deep / 2 - 0.12)))


@cache
def tarmac() -> Graphics:
    """The runway: its number at each end, its bars and its middle line."""
    pen = Graphics(800, 80)
    pen.clear("#2a2b2d")
    pen.no_stroke()
    pen.fill("#e9e6dc")
    for y in range(8, 74, 9):
        pen.rect(16, y, 46, 4.5)
        pen.rect(800 - 62, y, 46, 4.5)
    for x in range(140, 660, 40):
        pen.rect(x, 38, 22, 4)
    pen.text_style(font_family="Helvetica Neue", font_size=40, font_weight=700)
    pen.text_align("center", "middle")
    for x, turned, number in ((94, 90, "09"), (706, -90, "27")):
        pen.push()
        pen.translate(x, 40)
        pen.rotate(radians(turned))
        pen.text(number, 0, 0)
        pen.pop()
    return pen


def field():
    """The runway with its lamps, what stands beside it, and the mast that hears."""
    long, wide, level = 0.46, 0.050, top(0, 0)
    pale, dark = material("#efece4", roughness=0.7), material("#3b3d40", roughness=0.4)
    along = np.linspace(-long / 2, long / 2, 17)
    lamps = np.array([(x, level + 0.004, side * (wide / 2 + 0.008)) for side in (-1, 1) for x in along])
    lead = np.array([(long / 2 + 0.03 * step, level + 0.004, 0) for step in range(1, 8)])
    east, north, _ = MAST
    x, z, foot = east / MILES, -north / MILES, top(east, north)
    return [
        plane(long, wide, position=(0, level + 0.0016, 0), rotation=(-pi / 2, 0, 0), material=material(color_texture=texture(tarmac(), density=1), roughness=0.8)),
        instances(sphere(0.0042, material=material(unlit=True)), np.concatenate([lamps, lead]), color=[(1.0, 0.86, 0.55)] * len(lamps) + [(1.0, 0.97, 0.9)] * len(lead), cast_shadow=False),
        cuboid(0.15, 0.022, 0.030, position=(0.03, level + 0.011, -0.075), radius=0.003, material=pale),
        cuboid(0.030, 0.016, 0.055, position=(-0.02, level + 0.008, -0.105), radius=0.003, material=pale),
        cuboid(0.030, 0.016, 0.055, position=(0.07, level + 0.008, -0.105), radius=0.003, material=pale),
        cylinder(0.006, 0.060, position=(0.13, level + 0.03, -0.09), material=pale), cylinder(0.011, 0.012, position=(0.13, level + 0.064, -0.09), material=dark),
        cylinder(0.0022, 0.15, position=(x, foot + 0.075, z), material=material("#c9ccd1", metallic=1, roughness=0.3)),
        *(cuboid(0.034, 0.002, 0.002, position=(x, foot + 0.085 + 0.014 * step, z), material=material("#c9ccd1", metallic=1, roughness=0.3)) for step in range(5))]


# The aircraft.

@cache
def parts() -> tuple:
    """An aircraft in six bodies, its nose at -z, 2 units long."""
    wing = Path.polygon([(0, -0.34), (0.10, -0.32), (0.98, 0.26), (0.98, 0.36), (0.36, 0.14), (0.10, 0.12), (-0.10, 0.12), (-0.36, 0.14), (-0.98, 0.36), (-0.98, 0.26), (-0.10, -0.32)])
    tail = Path.polygon([(0, 0.66), (0.36, 0.88), (0.36, 0.95), (0, 0.88), (-0.36, 0.95), (-0.36, 0.88)])
    fin = Path.polygon([(0.56, -0.06), (0.84, -0.42), (0.96, -0.42), (0.92, -0.02)])
    body = solids.lathe([(0.0, 1.0), (0.035, 0.985), (0.075, 0.93), (0.105, 0.83), (0.112, 0.7), (0.112, -0.42), (0.085, -0.7), (0.035, -0.95), (0.0, -0.98)], segments=24)
    engine = solids.lathe([(0.0, 0.10), (0.046, 0.10), (0.056, 0.06), (0.052, -0.09), (0.03, -0.12), (0.0, -0.12)], segments=16)
    return ((body, (-pi / 2, 0, 0), (0, 0, 0)), (solids.extrude(wing, 0.028, bevel_size=0.01), (-pi / 2, 0, 0), (0, -0.03, 0)),
            (solids.extrude(tail, 0.022, bevel_size=0.008), (-pi / 2, 0, 0), (0, 0.03, 0)), (solids.extrude(fin, 0.022, bevel_size=0.008), (0, -pi / 2, 0), (0, 0.03, 0)),
            (engine, (-pi / 2, 0, 0), (0.36, -0.085, -0.10)), (engine, (-pi / 2, 0, 0), (-0.36, -0.085, -0.10)))


def spun(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Two turns as one, each four numbers: first ``b`` and then ``a``."""
    ax, ay, az, aw = np.moveaxis(a, -1, 0)
    bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], axis=-1)


def about(axis: int, angle) -> np.ndarray:
    angle = np.asarray(angle, dtype=float)
    turn = np.zeros((*angle.shape, 4))
    turn[..., axis], turn[..., 3] = np.sin(angle / 2), np.cos(angle / 2)
    return turn


def carried(points: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """Points turned."""
    vector = np.zeros((len(turn), 4))
    vector[:, :3] = points
    return spun(spun(turn, vector), turn * (-1, -1, -1, 1))[:, :3]


def fleet(crowd):
    """All the aircraft, a body at many places for each of their parts. ``crowd`` answers a row for each of where it is, how it is turned and its colour."""
    painted = material(roughness=0.38, clearcoat=0.35, clearcoat_roughness=0.15)
    made = []
    for mesh, lies, off in parts():
        own = spun(about(2, lies[2]), spun(about(1, lies[1]), about(0, lies[0])))
        made.append(instances(model(mesh, material=painted), computed(lambda off=off: crowd()[0] + CRAFT * carried(np.tile(off, (len(crowd()[0]), 1)), crowd()[1])),
                              rotation=computed(lambda own=own: spun(crowd()[1], np.tile(own, (len(crowd()[0]), 1)))), scale=CRAFT, color=computed(lambda: crowd()[2])))
    return made


def within(x: float, y: float) -> bool:
    return abs(x) < SPAN - 1 and -NEAR + 0.4 < y < FAR - 1


def scene(sky, now, drums, moved, lamps, red: int, **stated):
    """The whole of it. ``now`` answers the time of the sky and is read so that everything follows it."""

    def flying():
        now()
        return [one for one in sky.seen() if within(*one.carried(sky.now))]

    def crowd():
        rows = []
        for one in flying():
            x, y = one.carried(sky.now)
            bank = 0.0
            if len(one.headings) > 4 and one.believed("speed", sky.now):          # it leans as far as it turned of late
                (was, before), (at, by) = one.headings[-5], one.headings[-1]
                bank = max(-0.55, min(0.55, 0.22 * (by - before) / max(at - was, 0.1)))
            color = WHITE if not one.believed("place", sky.now) else RED if one.address == red else BLUE
            rows.append((placed(x, y, one.feet), one.heading, bank, color))
        if not rows:
            return np.zeros((0, 3)), np.zeros((0, 4)), np.zeros((0, 3))
        at, heading, bank, color = (np.array(each, dtype=float) for each in zip(*rows))
        return at, spun(about(1, -np.radians(heading)), about(2, -bank)), color

    crowded = computed(crowd)

    def beads():
        """The marks of every trail: where, how large, and in what colour."""
        now()
        rows = []
        for one in sky.seen():
            tint = np.array(RED if one.address == red else WARM)
            here = one.carried(sky.now)
            for at, x, y, feet in one.trail:
                if within(x, y) and hypot(x - here[0], y - here[1]) > 1.1 * CRAFT * MILES:
                    age = min(1.0, (sky.now - at) / KEPT)
                    faded = tint * (1 - age) ** 1.2 + np.array(COOL) * (1 - (1 - age) ** 1.2) if one.address != red else tint * (1 - 0.55 * age) + np.array((0.35, 0.25, 0.27)) * 0.55 * age
                    rows.append((placed(x, y, feet), 0.0125 * (1 - 0.62 * age), faded))
        if not rows:
            return np.zeros((0, 3)), np.zeros(0), np.zeros((0, 3))
        return tuple(np.array(each, dtype=float) for each in zip(*rows))

    marked = computed(beads)

    def lost():
        """Dots from where one was heard last to where it would be by now."""
        now()
        return np.array([placed(one.x + share * (one.carried(sky.now)[0] - one.x), one.y + share * (one.carried(sky.now)[1] - one.y), one.feet)
                         for one in flying() if not one.believed("place", sky.now) for share in np.linspace(0, 0.93, 14)] or np.zeros((0, 3)))

    def feet_of_pins():
        return np.array([(at[0], top(at[0] * MILES, -at[2] * MILES), at[2]) for at in crowded()[0]] or np.zeros((0, 3)))

    def pinned():
        """Where every length of brass stands and how long it is. A pin is one of them, or in pieces once the height is too old."""
        rows = []
        for one, at, foot in zip(flying(), crowded()[0], feet_of_pins()):
            long = max(at[1] - foot[1], 1e-3)
            if one.believed("height", sky.now):
                rows.append(((at[0], foot[1] + long / 2, at[2]), (1, long, 1)))
            else:
                rows += [((at[0], low + PIECE / 2, at[2]), (1, PIECE, 1)) for low in np.arange(foot[1], at[1] - PIECE, 1.9 * PIECE)]
        return tuple(np.array(each, dtype=float) for each in zip(*rows)) if rows else (np.zeros((0, 3)), np.ones((0, 3)))

    pins = computed(pinned)

    brass = material("#e0b468", metallic=0.5, roughness=0.45)
    dot = material(unlit=True)
    share = 2.80 / (ACROSS * WIDE)
    return kit.studio(
        table(), *relief(), *field(), *fleet(crowded),
        instances(cylinder(0.0032, 1.0, material=brass), computed(lambda: pins()[0]), scale=computed(lambda: pins()[1])),
        instances(cylinder(0.011, 0.004, material=brass), computed(lambda: feet_of_pins() + (0, 0.002, 0))),
        instances(sphere(1.0, material=dot), computed(lambda: marked()[0]), scale=computed(lambda: marked()[1]), color=computed(lambda: marked()[2]), cast_shadow=False),
        instances(sphere(0.0055, material=material("#e8e4da", unlit=True)), computed(lost), cast_shadow=False),
        board(drums, moved, lamps, rods=12, position=(0.02, 1.35, -2.3), rotation=(0.05, 0, 0), scale=share),
        plane(24, 9, position=(0, 3.0, -4.3), material=material("#a7a094", roughness=0.95)),
        camera(VIEW["position"], VIEW["target"], fov=VIEW["fov"]),
        panels=PANELS, reach=1.7, floor=-1.5, ground="#6d665b", **stated)
