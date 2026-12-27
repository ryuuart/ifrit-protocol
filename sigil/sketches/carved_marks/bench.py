"""The bench of someone who cuts letters and sinks dies: the things on it, and what was done to each."""

from dataclasses import replace
from functools import cache
from math import cos, pi, radians, sin

import numpy as np

from sigil import Graphics, Path, kit, paths, shapes, solids
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import Mesh, cuboid, group, instances, lumens, material, model, plane, spot_light

from .bodies import Worked, worked
from .field import Field
from .marks import LARGE, coin, letter, line_of, medal, planks, seal, sized
from .matters import Cut, Laid, Surface, bronze, celadon, enamel, gilt, gold, linear, marble, minium, mixed, oak, over, silver, slate, steel
from .works import chopped, cut, die, matted, pressed, raised, smooth, struck, worn

__all__ = ["LAST", "LINES", "PANELS", "STRIP", "bench", "last_line", "lit", "raking", "sunburst"]

# The inscription: how high a letter is, how far apart two are, and what line is still being cut. Each letter of that one is as far
# as the one before it was a while ago.

LINES = "SENATVS", "POPVLVSQVE", "ROMANVS"
SLAB, HIGH, GAP, LEAD = (2.94, 1.96), 0.272, 0.05, 0.50
DONE, CUT, CHOPPED, ROUGHED, STABBED, DRAWN = range(6)
STATES = {"R": DONE, "O": DONE, "M": CUT, "A": CHOPPED, "N": ROUGHED, "V": STABBED, "S": DRAWN}
ANGLE = 60


def set_out() -> tuple[Path, list[tuple[str, float, float]]]:
    """The three lines as one path, and where each letter of the last begins and ends."""
    letters, last = [], []
    for row, words in enumerate(LINES):
        for name, path, first, end in line_of(words, HIGH, GAP):
            letters.append(path.transformed((1, 0, 0, 1, 0, (row - 1) * LEAD)))
            if row == 2:
                last.append((name, first, end))
    every = Path()
    for path in letters:
        every.extend(path)
    return every, last


INSCRIPTION, LAST = set_out()


def states(at: Field, foot: float) -> np.ndarray:
    """How far each place's letter has come. The last line has its middle at ``foot``."""
    found = np.zeros_like(at.edge, int)
    for name, first, end in LAST:
        found[(at.y < foot + 0.7 * HIGH) & (at.x > first - GAP / 2) & (at.x < end + GAP / 2)] = STATES[name]
    return found


def letters(at: Field, foot: float) -> np.ndarray:
    """Each letter as it stands: cut, or chopped, or roughed out within its lines, or stabbed down its middle, or only drawn."""
    state, whole = states(at, foot), cut(ANGLE)(at)
    down, across = np.gradient(at.edge * at.density)
    middle = smooth(0.80, 0.55, np.hypot(down, across)) * smooth(0.004, 0.010, at.edge)
    half = smooth(0, 1, 0.5 + 0.8 * np.sin(at.along / 0.010))
    blow = at.along / 0.036 + 0.9 * at.noise(0.07, 2, 21)
    broken = 0.55 + 0.45 * np.abs(blow % 1 - 0.3) + 0.35 * at.noise(0.022, 3, 22)                       # a spall to each blow, and none like the last
    rough = 0.72 * whole * np.clip(broken, 0.1, 1.2) * smooth(0.0, 0.006, at.edge - 0.004 * (1 + at.noise(0.02, 2, 28)))
    heights = np.select([state == CHOPPED, state == ROUGHED, state == STABBED, state == DRAWN],
                        [chopped(cut(ANGLE), 0.030, 0.013)(at), rough, -0.016 * middle * (0.55 + 0.45 * half), np.zeros_like(whole)], whole)
    return np.where(state == DONE, worn(cut(ANGLE), 0.0018)(at), heights)


def in_progress(at: Field) -> np.ndarray:
    """The slab: its letters, the band of the claw round its rim, and the arris that was knocked off as it was carried."""
    heights = letters(at, -LEAD)
    rim = np.minimum(at.wide / 2 - np.abs(at.x), at.high / 2 - np.abs(at.y))
    claw = 0.5 + 0.5 * np.sin((at.x * 0.45 + at.y) / 0.0042)
    left = smooth(0.085, 0.075, rim + 0.006 * at.noise(0.2, 2, 23))
    return heights + left * (0.004 - 0.008 * claw * (0.7 + 0.3 * at.noise(0.1, 2, 24))) - 0.05 * smooth(0.022, 0, rim + 0.010 * at.noise(0.09, 4, 25))


@cache
def set_in_red(foot: float) -> Laid:
    """Red lead in what is finished, and the brush that set the rest out, which goes as the chisel comes."""
    return lambda cut_, surface: painted_line(cut_, surface, foot)


def painted_line(cut_: Cut, surface: Surface, foot: float) -> Surface:
    at, state = cut_.at, states(cut_.at, foot)
    painted = minium(cut_, surface)
    share = np.where(state == DONE, 1.0, 0.0)
    surface = replace(surface, color=mixed(surface.color, painted.color, share), rough=mixed(surface.rough, painted.rough, share), metal=0.0)
    left = (state >= ROUGHED) * smooth(-0.001, 0.003, at.edge) * smooth(-0.004, -0.001, cut_.heights)
    wash = left * (0.62 + 0.25 * smooth(0.012, 0.002, at.edge) + 0.18 * at.noise(0.05, 3, 26))
    first = min(first for name, first, _ in LAST if name == "N") - 0.05
    for line in (foot + HIGH / 2, foot - HIGH / 2):
        lies = np.abs(at.y - line + 0.0015 * at.noise(0.3, 2, 27)) < 0.0026
        wash = np.maximum(wash, 0.55 * lies * smooth(first, first + 0.1, at.x) * smooth(1.40, 1.36, at.x))
    return over(surface, np.clip(wash, 0, 1), linear("#b23a26"), 0.9)


def slab() -> Worked:
    return worked(INSCRIPTION, in_progress, marble, set_in_red(-LEAD), size=SLAB, density=440, thick=0.24, seed=3)


STRIP = 2.40, 0.42


def level_line(at: Field) -> np.ndarray:
    return letters(at, 0)


def last_line() -> Worked:
    """The line that is under way by itself, to be looked at close to."""
    line = Path()
    for _, path, _, _ in line_of(LINES[-1], HIGH, GAP):
        line.extend(path)
    return worked(line, level_line, marble, set_in_red(0), size=STRIP, density=1000, every=3, seed=3)


def lying(thing: Worked, x: float, z: float, thick: float, turn: float = 0, tip: float = 0, up: float = 0):
    """A thing on its back, turned on the bench, and tipped up toward the viewer at its far edge."""
    deep = thing.cut.at.high / 2
    return group(thing.body(rotation=(-pi / 2 + tip, 0, 0), position=(0, up + thick * cos(tip) + deep * sin(tip), 0)), position=(x, 0, z), rotation=(0, turn, 0))


def leaning(thing: Worked, x: float, z: float, thick: float, back: float, turn: float = 0, up: float = 0):
    """A thing on its edge, leaning away from the viewer."""
    high = thing.cut.at.high / 2
    return group(thing.body(rotation=(-back, 0, 0), position=(0, up + high * cos(back) + thick * sin(back), 0)), position=(x, 0, z), rotation=(0, turn, 0))


def sunburst(at: Field) -> np.ndarray:
    """A field cut in rays from the middle, each a V, deeper as it goes out."""
    around, out = np.arctan2(at.y, at.x), np.hypot(at.x, at.y)
    ray = np.abs((around / (2 * pi) * 40) % 1 - 0.5) * 2
    return -smooth(0, 0.010, at.edge) * (0.022 + 0.040 * ray * np.minimum(1, out / 0.3))


def turned(at: Field) -> np.ndarray:
    """The face of a disc as it leaves the lathe, in one long groove, with a rim left standing."""
    out = np.hypot(at.x, at.y)
    return 0.0011 * np.sin(out / 0.0036) * smooth(0.268, 0.262, out) + 0.008 * smooth(0.270, 0.276, out)


STENCILLED = 0.62, 0.78


def stencil():
    """A plate with an R gone through it. A bar is left across, or the counter would fall out."""
    wide, high = (LARGE * part for part in STENCILLED)
    mark = paths.subtract(letter("R", 0.66 * high), Path.rect(-0.075 * wide, -high, 0.055 * wide, 2 * high))
    plate = paths.subtract(shapes.xywh(-wide / 2, -high / 2, wide, high, corner_radius=26), mark, Path.circle(0, -0.43 * high, 16))
    return sized(plate, 1 / LARGE)


def planked(cut_: Cut) -> Surface:
    """Boards that have been scrubbed and worked on for years."""
    wood = oak(cut_)
    at = cut_.at
    stain = np.clip(0.5 + 0.7 * at.noise(1.3, 4, 31), 0, 1)
    pale = smooth(0.1, 0.9, at.noise(0.16, 5, 32) - 0.35 * np.hypot((at.x + 0.9) / 1.5, (at.y + 0.6) / 0.5))
    color = wood.color * (np.array([0.24, 0.20, 0.17]) * (0.75 + 0.5 * stain[..., None]))
    return replace(wood, color=mixed(color, linear("#cbbfa4") * 0.55, 0.5 * pale), rough=0.72 - 0.16 * stain)


def ground():
    boards = worked(planks(7.6, 5.0, 0.62, 0.012), cut(70), planked, size=(7.6, 5.0), density=190, thick=0.2, every=6, seed=8)
    return boards.body(rotation=(-pi / 2, 0, 0), position=(0.2, 0, 0.1))


STEEL = material("#6d7278", metallic=1, roughness=0.32)
TUNGSTEN = material("#a9adb1", metallic=1, roughness=0.18)
BEECH = material("#a9855a", roughness=0.6)


def chisel(x: float, z: float, turn: float, long: float = 0.92):
    """An octagon of steel that is drawn out to a flat edge, with a tip of a harder metal let into it."""
    wide = 0.036

    def ring(along: float, half: float, tall: float):
        corner = 0.414
        return [(along, tall * y, half * z_) for y, z_ in ((1, -corner), (1, corner), (corner, 1), (-corner, 1), (-1, corner), (-1, -corner), (-corner, -1), (corner, -1))]
    shape = [(0, 0.01, 0.01), (0, 0.8, 0.8), (0, 0.8, 0.8), (0.03, 1, 1), (0.70, 1, 1), (0.88, 1.25, 0.42), (0.88, 1.25, 0.42), (0.99, 1.3, 0.14), (1, 1.3, 0.03)]
    rows = [[*ring(long * along, wide * half, wide * tall), ring(long * along, wide * half, wide * tall)[0]] for along, half, tall in shape]
    parts = [Mesh.grid([[point for point in row] for row in rows[first:last]]) for first, last in ((0, 6), (6, 9))]
    made = [model(part, material=replace(paint, double_sided=True)) for part, paint in zip(parts, (STEEL, TUNGSTEN))]
    return group(*made, position=(x, wide * 1.0, z), rotation=(0, turn, 0))


def mallet(x: float, z: float, turn: float):
    """A round one, turned from one piece, lying on its side."""
    profile = shapes.curve([(0.001, 0), (0.15, -0.0), (0.185, -0.03), (0.215, -0.30), (0.20, -0.40), (0.10, -0.43), (0.045, -0.47), (0.04, -0.62), (0.05, -0.76), (0.035, -0.80), (0.001, -0.81)])
    return group(model(solids.lathe(profile, segments=96), material=material(color_texture=turned_wood(), roughness=0.55)),
                 position=(x, 0.20, z), rotation=(0.0, turn, -pi / 2 - 0.05))


def turned_wood():
    pen = Graphics(256, 512)
    pen.clear("#a67f52")
    pen.no_stroke()
    chance = np.random.default_rng(4)
    for x, wide, dark in zip(chance.uniform(0, 256, 90), chance.uniform(0.6, 3, 90), chance.uniform(0.05, 0.28, 90)):
        pen.fill(f"rgb(82 48 22 / {dark:.2f})")
        pen.rect(x, 0, wide, 512)
    for y, dark in ((300, 0.3), (304, 0.5), (150, 0.18)):
        pen.fill(f"rgb(60 34 16 / {dark})")
        pen.rect(0, y, 256, 2.5)
    return pen


def chips(count: int, x: float, z: float, wide: float, deep: float, size: float, color: str, seed: int):
    chance = np.random.default_rng(seed)
    out = chance.normal(0, 1, (count, 2)) * (wide, deep)
    large = size * chance.lognormal(0, 0.55, count)
    places = np.column_stack([x + out[:, 0], 0.35 * large, z + out[:, 1]])
    return instances(cuboid(1, 0.55, 0.7, material=material(color, roughness=0.95)), places, rotation=chance.uniform(-0.5, 3, (count, 3)) * (0.4, 2, 0.4),
                     scale=np.column_stack([large] * 3))


# Light. A mark is read by a lamp that is low and far, so that it comes to the whole bench at one slant.

PANELS = {
    "Key": LightPanel("-62deg", "20deg", 9, 4.4, 4.4, "#ffe9cd", 4600, shadows=True),
    "Back": LightPanel("184deg", "24deg", 6, 7, 1.5, "#fff4e4", 190),       # what metal that lies on its back shows to the eye
    "Sky": LightPanel("160deg", "62deg", 6, 6, 2.4, "#d8e4ff", 520),
    "Strip": LightPanel("112deg", "14deg", 6, 1.8, 6, "#eaf0ff", 520),      # for the other wall of a V, as the key leaves the first
    "Card": LightPanel("60deg", "16deg", 6, 2.2, 5, "#fff6e8", 300),
    "Front": LightPanel("-12deg", "48deg", 7, 2.6, 1.6, "#fff3e2", 420),
}
WHITE = 9000                                    # candela per square metre: a lamp is that much brighter than what it lights
MIDDLE = 0.0, 0.4, 0.1


def raking(panel: LightPanel, turn=0.0, target=MIDDLE, cone: float = 28, radius: float = 0.12):
    """The lamp of a panel as a spot.

    workaround: a rectangle of light has a shadow map that looks every way, too coarse for the edge of a letter. A spot's is of its cone.
    """
    def stands():
        turned = replace(panel, azimuth=panel.azimuth + (turn() if callable(turn) else turn))
        return tuple(at + panel.distance * part for at, part in zip(target, turned.direction))
    return spot_light(computed(stands) if callable(turn) else stands(), target, intensity=lumens(panel.illuminance, panel.distance), color=panel.color,
                      outer_cone_angle=radians(cone), inner_cone_angle=radians(0.8 * cone), radius=radius, shadows=True)


def lit(*things, turn=0.0, panels=PANELS, **said):
    """Things on the bench in the studio of its panels, before a wall. ``turn`` turns them all, so that each is mirrored where it stands."""
    rest = {name: panel for name, panel in panels.items() if name != "Key"}
    wall = plane(16, 8, position=(0, 2.5, -4.6), material=material("#8a8274", roughness=1, specular=0))
    on_wall = spot_light((1.6, 3.6, -1.6), (1.4, 1.1, -4.6), intensity=lumens(520, 3.9), color="#ffe6c8", inner_cone_angle="2deg", outer_cone_angle="55deg")
    return kit.studio(*things, wall, on_wall, panels=panels, lamps=[raking(panels["Key"], turn), *kit.studio_lamps(rest, reach=1, target=MIDDLE, turn=turn)],
                      environment=kit.studio_surroundings(panels, turn=turn, ground="#2e2822", wall="#2c2a28", ceiling="#141416", white=WHITE), background="#1c1a17", **said)


def bench():
    """Everything on it, by name, so that a caption finds its thing."""
    silver_piece = worked(coin(0.30), struck(0.022, 0.012), silver, size=(0.62, 0.62), density=620, thick=0.045, every=2, radius=0.295)
    steel_die = worked(coin(0.30).transformed((-1, 0, 0, 1, 0, 0)), die(struck(0.022, 0.012)), steel, size=(0.62, 0.62), density=620, thick=0.34, every=2, radius=0.305)
    blank = worked(Path.circle(3, 3, 0.1), turned, silver, size=(0.62, 0.62), density=620, thick=0.05, radius=0.295, seed=5)
    house = worked(letter("8", 0.80), cut(80), slate, gilt, size=(0.96, 1.24), density=500, thick=0.10, seed=6)
    plaque = worked(letter("AVE", 0.30), matted(raised(0.040, 0.05), 0.033, 0.020, 0.006), bronze, size=(1.16, 0.56), density=560, thick=0.09, seed=7)
    tile = worked(seal(0.56), pressed(0.034, 0.022, 0.014), celadon, size=(0.76, 0.76), density=560, thick=0.09, seed=9)
    badge = worked(medal(0.27), sunburst, gold, enamel((30.0, 6.0, 16.0), 0.15), size=(0.56, 0.56), density=640, thick=0.05, every=2, radius=0.27)
    # Square to the lamp, and before a card that the lamp comes to through it.
    plate = group(model(solids.extrude(stencil(), 0.022), material=material("#e3b566", metallic=1, roughness=0.42)),
                  cuboid(0.5, 0.26, 0.14, position=(0, -STENCILLED[1] / 2 - 0.09, 0), material=material("#4a3524", roughness=0.7)),
                  position=(-1.94, STENCILLED[1] / 2 + 0.22, 1.80), rotation=(0, radians(-56), 0))
    card = cuboid(1.16, 0.78, 0.03, radius=0.004, position=(-1.27, 0.39, 1.66), rotation=(radians(-5), radians(-36), 0), material=material("#d9d2c2", roughness=0.95))
    battens = [cuboid(0.14, 0.09, 0.62, radius=0.008, position=(x, 0.045, -0.62), material=material("#6b4d31", roughness=0.8)) for x in (-1.95, -0.25)]
    return {
        "slab": leaning(slab(), -1.10, -0.62, 0.24, radians(11), 0, 0.09),
        "slate": leaning(house, 1.02, -0.52, 0.10, radians(13), radians(9)),
        "plaque": lying(plaque, 0.66, 0.62, 0.09, radians(-6), radians(30)),
        "die": lying(steel_die, 1.53, 0.02, 0.34, radians(8), 0),
        "piece": lying(silver_piece, 1.50, 0.88, 0.045, radians(14), radians(9)),
        "tile": lying(tile, 2.12, -0.42, 0.09, radians(-14), radians(58)),
        "medal": lying(badge, 2.10, 0.72, 0.05, radians(-12), radians(16)),
        "stencil": group(plate, card),
        "blank": lying(blank, 0.92, 1.22, 0.05, 0.4),
        "tools": group(chisel(-0.90, 0.68, 0.16), mallet(-0.98, 0.14, 0.10)),
        "rest": group(ground(), *battens, chips(420, -0.75, 0.05, 0.85, 0.13, 0.013, "#dccfb2", 3), chips(1500, -0.7, 0.10, 0.95, 0.20, 0.0045, "#e6dcc4", 4)),
    }
