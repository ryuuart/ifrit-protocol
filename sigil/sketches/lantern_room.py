"""One dark room and six lamps in it, of which four are lanterns: a flame, and what stands round the flame.

What stands round a flame settles what leaves it. Cut brass throws its cut, enlarged; paper is itself the lamp; a cage
rakes the floor with its wires; a lens sends a cone. The walls do the rest. Every lamp is one row of a list, and of that
row come its body, its light, its place on the plot, its line in the schedule and its name over the picture.

Under the room the light is taken apart: each lamp alone and the sum of them, a lantern of coloured glass, five shades over four flames, one lamp at
five distances, three coloured lanterns whose shadows make a picture, what a wall gives back, what air shows, and one flame
that reaches four words at once. What is said in numbers is read back from pictures that the sheet takes of itself.

EDIT THESE FIRST, a word or a number each
  LAMPS: a lamp is a row. Its shade, its colour, the light it gives the plaster, how large its flame is and where it hangs.
    One that is told where to shine `to` and how wide a `cone` is a spot. A row more is a lamp more.
  SHADES, FLAMES: what goes round a flame, and how large that is. Any goes over any. A line more is a row or a column more.
  burning(): what one share, from a low flame to a high one, does to a lamp. FLICKER is its two rates.
  SWING: how far a hung lantern swings, in degrees. How long it takes comes of its cord.
  HAZE, SHEETS: how much of what is behind the air of the room hides, and how many sheets stand in for it, far off and near.
  GLASSES: the four colours of the glass lantern.
  RETURNED: the light that comes back off the walls, by hand.
  LIME, DADO, PLASTER: what is lit. EXPOSURE, NIGHT: how the picture is taken, and how much light there is from all round.
  WINDOW: where the hole for the moon is, and how large. EYE, DRIFT: where the camera stands, and how far it goes to each side.
  PICTURE: what the three lanterns show. Any drawing goes there. SCREEN is how fine its dots are.
"""

import gc
from collections.abc import Callable
from math import atan2, cos, dist, hypot, pi, radians, sin, sqrt, tan, tau
from typing import NamedTuple

import numpy as np

from sigil import Frame, Gradient, Graphics, Image, Session, kit, paths, shapes, sketch, solids, use_frame, use_time
from sigil.color import mix
from sigil.compositor import shader
from sigil.elements import box, canvas, image, row, rule, text
from sigil.fills import turbulence
from sigil.plot import dots, label, line
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import (
    camera, cuboid, cylinder, directional_light, group, lathe, lumens, material, model, plane, point_light, rect_light, scene, sphere,
    spot_light, texture, torus,
)

UNIT = 998                                      # the exposure at which a lux on white shows as a part in pi of white
EXPOSURE, NIGHT = 1.0, 0.004
WIDE, HIGH, BACK, FRONT = 7.6, 3.8, -2.6, 9.4   # the room, in metres. Its front wall is behind the camera
EYE, DRIFT, LOOP = {"position": (0, 1.75, 8.3), "target": (0, 1.55, 0), "fov": "26deg"}, 0.9, 24
HAZE, SHEETS, NEAR = 0.2, (34, 22), 1.68        # the air goes from the back wall to NEAR, and is finer in its last part
WINDOW = -2.1, 1.35, 1.6, 1.75                  # in the left wall: its far edge, its sill, how wide and how high
SUBJECT = 0, 0.9, 0.1                           # the middle of the plaster, which every lamp is measured to
SWING, FLICKER = 2.2, ((7.3, 2.2), (2.9, 2.6))  # of a flicker, its rates, each with where in its round it begins
LIME, DADO, RAIL = "#b9b2a6", "#6f7a74", 0.95
STAGE = 1360, 700

AMBER, EMBER, ROSE, BLUE, GREEN, MOON, WARM = "#ffa54a", "#ff6420", "#ff6a86", "#4fb4ff", "#6dff7a", "#9fb8ff", "#fff2e0"


# What is lit.

TROWEL = turbulence("black", "white", type="fractalNoise", base_frequency=(0.006, 0.011), num_octaves=4, seed=5)
PLASTER = lambda: material("#d9d5cc", roughness=0.95, specular=0.2)
TIN = lambda: material("#23262a", metallic=0.7, roughness=0.5, double_sided=True)


def limed(color):
    """A wall that was laid on by hand, for light that comes along it to catch."""
    return material(color, roughness=1, specular=0, normal_texture=texture(normal(TROWEL, depth=5), 1024, 512))


def boards() -> Graphics:
    """A floor of planks, no two of one tone, with a dark gap between them."""
    pen, chance, wide = Graphics(1024, 1616), np.random.default_rng(3), 1024 / 28
    pen.clear("#3a332b")
    pen.no_stroke()
    for at in range(28):
        y = -chance.uniform(0, 500)
        while y < pen.height:
            long = chance.uniform(320, 620)
            pen.fill(mix("#958a7b", "#b5aa99", float(chance.uniform())))
            pen.rect(at * wide + 0.6, y, wide - 1.2, long - 1.4)
            y += long
    return pen


def wall(long: float, hole=None):
    """A wall that faces z: lime over a painted dado, with a rail between them and a board at the foot.

    It has a back, since a face alone stops no light that comes from behind it.
    """
    over = shapes.xywh(-long / 2, -HIGH, long, HIGH - RAIL)
    if hole:
        over = paths.subtract(over, shapes.xywh(*hole))
    under, paint = shapes.xywh(-long / 2, -RAIL, long, RAIL), material(DADO, roughness=0.6)
    return [model(solids.extrude(over, 0.14), position=(0, 0, -0.07), material=limed(LIME)),
            model(solids.extrude(under, 0.14), position=(0, 0, -0.07), material=limed(DADO)),
            cuboid(long, 0.05, 0.05, radius=0.012, position=(0, RAIL, 0.02), material=paint),
            cuboid(long, 0.14, 0.03, radius=0.01, position=(0, 0.07, 0.012), material=paint)]


def shell():
    """The room with nothing in it: a floor, a ceiling, four walls, and a window of nine panes."""
    long, middle, (far, sill, wide, high) = FRONT - BACK, (FRONT + BACK) / 2, WINDOW
    left, iron = -WIDE / 2, TIN()
    return [
        plane(WIDE, long, position=(0, 0, middle), rotation=(-pi / 2, 0, 0),
              material=material(color_texture=boards(), roughness=0.62, specular=0.4)),
        cuboid(WIDE + 0.4, 0.2, long + 0.4, position=(0, HIGH + 0.1, middle), material=material(LIME, roughness=1, specular=0)),
        group(*wall(WIDE), position=(0, 0, BACK)),
        group(*wall(WIDE), position=(0, 0, FRONT), rotation=(0, pi, 0)),
        group(*wall(long), position=(WIDE / 2, 0, middle), rotation=(0, -pi / 2, 0)),
        group(*wall(long, (middle - far - wide, -sill - high, wide, high)), position=(left, 0, middle), rotation=(0, pi / 2, 0)),
        *(cuboid(0.05, high, 0.035, position=(left - 0.06, sill + high / 2, far + wide * at / 3), material=iron) for at in range(4)),
        *(cuboid(0.05, 0.035, wide, position=(left - 0.06, sill + high * at / 3, far + wide / 2), material=iron) for at in range(4)),
    ]


def night(bright: float):
    """What is seen through the window."""
    far, sill, wide, high = WINDOW
    return plane(4, 4, position=(-WIDE / 2 - 0.8, sill + high / 2, far + wide / 2), rotation=(0, pi / 2, 0), cast_shadow=False,
                 material=material("black", emissive="#2c3f78", emissive_strength=bright / UNIT))


def drum(high: float = 0.56, radius: float = 0.23, flutes: int = 16):
    """A length of a fluted column, whose edges are for light from the side."""
    around = np.linspace(0, tau, flutes * 12, endpoint=False)
    out = radius * (1 - 0.13 * np.abs(np.sin(flutes * around / 2)) ** 0.8)
    return solids.extrude(shapes.polygon([*zip(out * np.cos(around), out * np.sin(around))]), high)


def plaster():
    """What a drawing school draws from, all of one plaster, on a low round stand. All that differs on it is the light."""
    cast, up = PLASTER(), 0.3
    return group(
        lathe([(0, 0), (1.35, 0), (1.35, up - 0.03), (1.38, up - 0.03), (1.38, up), (0, up)], segments=96,
              material=material("#8f887c", roughness=0.85, specular=0.3)),
        group(cuboid(0.62, 0.62, 0.62, radius=0.008, position=(-0.62, 0.31, -0.12), rotation=(0, 0.5, 0), material=cast),
              sphere(0.3, position=(0.36, 0.3, 0.5), material=cast),
              lathe([(0, 0), (0.36, 0), (0, 1.16)], segments=96, position=(0.12, 0, -0.52), material=cast),
              model(drum(), position=(0.86, 0.28, -0.16), rotation=(pi / 2, 0, 0), material=cast),
              model(solids.superellipsoid((0.2, 0.27, 0.2), 2, width_segments=48, height_segments=32), position=(-0.3, 0.2, 0.68),
                    rotation=(0, 0.5, 1.45), material=cast),
              position=(0, up, 0)),
        position=(0, 0, 0.1))


# What stands round a flame. The flame is at 0, and a shade knows nothing of it.

STARS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let line = (uv.y - 0.14) * params.lines / 0.72;
    let odd = 0.5 * abs(floor(line) % 2.0);
    let star = abs(vec2(fract(uv.x * params.round + odd), fract(line)) - 0.5);
    let hole = vec2(fract(uv.x * params.round + odd + 0.5), fract(line)) - 0.5;
    let points = min(max(star.x, star.y), (star.x + star.y) * 0.7071);
    let open = max(1.0 - smoothstep(0.235, 0.25, points), 1.0 - smoothstep(0.10, 0.115, length(hole)));
    return vec4(params.metal.rgb, 1.0 - open * step(0.0, line) * step(line, params.lines));
}
""", round=20, lines=9, metal="#c99046")        # two squares laid over one another, with a round hole between each two

RIBS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let up = (uv.y - 0.5) * 2.0;
    let rib = 0.6 + 0.4 * smoothstep(0.03, 0.2, abs(fract(uv.y * 17.0) - 0.5));
    let at = vec2(abs(fract(uv.x * params.cuts + 0.5) - 0.5) * 6.2832 / params.cuts, (uv.y - 0.5) * 1.6);
    let moon = step(length(at), 0.34) * step(0.27, length(at - vec2(0.0, 0.13)));
    return vec4(params.color.rgb * rib * mix(1.0, mix(0.32, 1.0, exp(-2.6 * up * up)), params.lit), 1.0 - moon * step(0.5, params.cuts));
}
"""                                             # hoops across paper, brightest where that is nearest to its flame


def pierced():
    """A brass lantern, cut through by a drawing, with a neck and a drop soldered on."""
    cut = material(color_texture=texture(STARS, 2048, 1024), metallic=1, roughness=0.35, alpha_mode="mask", double_sided=True)
    solid = material("#c99046", metallic=1, roughness=0.3, double_sided=True)
    y = np.linspace(-0.6, 0.52, 40)
    return [lathe([*zip(0.345 * np.cos((y + 0.04) / 0.62 * pi / 2 * 0.98).clip(0.02) ** 0.62, y)], segments=96, material=cut),
            lathe([(0.13, 0.49), (0.09, 0.53), (0.02, 0.58), (0.035, 0.63), (0, 0.66)], segments=48, material=solid),
            lathe([(0, -0.72), (0.03, -0.69), (0.015, -0.65), (0.07, -0.61), (0.135, -0.57)], segments=48, material=solid)]


def papered(color=ROSE, cuts: int = 0, glow: float = 3.2, radius: float = 0.46):
    """A paper globe. The renderer lets no light through a body, so a whole one casts no shadow and its flame is as large
    as it is; the glow of its skin is a drawing. One that is cut casts, and is dark but for the cut."""
    y, card = np.linspace(-0.8, 0.8, 33) * radius, material("#0f0d0c", double_sided=True)
    ribbed, lit_through = (texture(shader(RIBS, color=color, cuts=cuts, lit=lit), 2048, 1024) for lit in (0, 1))
    skin = material(color_texture=ribbed, roughness=0.9, emissive_texture=lit_through, emissive_strength=glow / UNIT, alpha_mode="mask",
                    double_sided=True)
    return [lathe([*zip(np.sqrt(radius ** 2 - y ** 2), y)], segments=96, material=skin, cast_shadow=bool(cuts)),
            *(torus(0.28, 0.012, position=(0, side * 0.8 * radius, 0), material=card, cast_shadow=bool(cuts)) for side in (-1, 1)),
            lathe([(0, 0.83 * radius), (0.28, 0.81 * radius)], segments=48, material=card, cast_shadow=bool(cuts))]


GLASSES = {"Ruby": "#ff2412", "Amber": "#ff9d12", "Cobalt": "#2348ff", "Emerald": "#12d25a"}
PANES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = uv.x * params.round;
    let up = (uv.y - 0.08) * params.lines / 0.84;
    let at = vec2(along + up * 0.5, along - up * 0.5);
    let pane = floor(at);
    let level = pane.x - pane.y;
    let place = floor((pane.x + pane.y) * 0.5);
    let glass = 2.0 * (((level % 2.0) + 2.0) % 2.0) + (((place % 2.0) + 2.0) % 2.0);
    let edge = 0.5 - max(abs(fract(at.x) - 0.5), abs(fract(at.y) - 0.5));
    let is = step(params.lead, edge) * step(abs(glass - params.only), 0.5) * step(0.0, up) * step(up, params.lines);
    return vec4(params.color.rgb * mix(0.35, 1.0, smoothstep(0.0, 0.5, edge)), mix(1.0 - is, is, params.inside));
}
"""                                             # quarries of glass set in lead, of which one colour is open and the others are shut


def glazed(glass: str):
    """A lantern of coloured glass, by one of its colours: the panes of that are holes, with what is seen of them behind, and the
    rest is lead."""
    color, only = GLASSES[glass], [*GLASSES].index(glass)
    lead, panes = (texture(shader(PANES, round=18, lines=13, lead=0.06, only=only, inside=inside, color=color if inside else "#0b0b0c"),
                           2048, 1024) for inside in (0, 1))
    y = np.linspace(-0.44, 0.4, 40)
    out = 0.31 * np.cos((y - 0.02) / 0.46 * pi / 2 * 0.95).clip(0.02) ** 0.42
    solid = material("#17181a", metallic=0.6, roughness=0.5, double_sided=True)
    return [lathe([*zip(out, y)], segments=96, material=material(color_texture=lead, metallic=0.5, roughness=0.6, alpha_mode="mask",
                                                                 double_sided=True)),
            lathe([*zip(out - 0.006, y)], segments=96, cast_shadow=False, material=material(
                "black", color_texture=panes, emissive=color, emissive_strength=1.6 / UNIT, alpha_mode="mask", double_sided=True)),
            lathe([(0.2, 0.37), (0.1, 0.45), (0.03, 0.5), (0.04, 0.55), (0, 0.58)], segments=48, material=solid),
            lathe([(0, -0.56), (0.03, -0.54), (0.02, -0.5), (0.1, -0.46), (0.2, -0.41)], segments=48, material=solid)]


def caged():
    """A storm lantern: a tank, a hood, six wires and two rings."""
    tin = TIN()
    around = [tau * at / 6 + 0.2 for at in range(6)]
    return [*(cylinder(0.01, 0.48, position=(0.19 * sin(angle), 0, 0.19 * cos(angle)), material=tin) for angle in around),
            *(torus(0.195, 0.008, position=(0, y, 0), material=tin) for y in (-0.09, 0.09)),
            lathe([(0, -0.4), (0.21, -0.4), (0.24, -0.38), (0.21, -0.24), (0.1, -0.22), (0, -0.22)], segments=64, material=tin),
            lathe([(0, 0.24), (0.25, 0.23), (0.09, 0.37), (0.08, 0.46), (0.1, 0.47), (0.1, 0.5), (0, 0.5)], segments=64, material=tin),
            torus(0.2, 0.006, position=(0, 0.5, 0), rotation=(pi / 2, 0.5, 0), material=tin)]


def louvred(apart: float = 0.1, rings: int = 8):
    """Tin rings that lie level, the flame between the middle two, so that light leaves in flat sheets."""
    tin = TIN()
    levels = [apart * (at - (rings - 1) / 2) for at in range(rings)]
    return [*(lathe([(0.2, y), (0.3, y), (0.3, y + 0.004), (0.2, y + 0.004), (0.2, y)], segments=64, material=tin) for y in levels),
            *(cylinder(0.008, levels[-1] - levels[0], position=(0.3 * sin(angle), 0, 0.3 * cos(angle)), material=tin)
              for angle in (0.5, 0.5 + tau / 3, 0.5 + 2 * tau / 3)),
            lathe([(0.3, levels[-1]), (0.05, levels[-1] + 0.14), (0, levels[-1] + 0.14)], segments=64, material=tin)]


def hooded():
    """A railwayman's hand lamp, which looks along z through a lens at 0."""
    tin = TIN()
    return [cuboid(0.3, 0.42, 0.3, radius=0.02, position=(0, 0, -0.24), material=tin),
            cuboid(0.32, 0.44, 0.01, position=(0, 0, -0.4), material=material("black", specular=0)),
            cylinder(0.1, 0.1, position=(0, 0.26, -0.24), material=tin), cylinder(0.13, 0.03, position=(0, 0.32, -0.24), material=tin),
            group(lathe([(0.115, 0), (0.115, 0.12), (0.13, 0.12), (0.13, 0), (0.115, 0)], segments=48, material=tin),
                  position=(0, 0, -0.1), rotation=(pi / 2, 0, 0)),
            torus(0.13, 0.01, position=(0, 0.33, -0.24), rotation=(pi / 2, 0, 0), material=tin),
            *(cylinder(0.018, 1, position=(0.15 * sin(angle), -0.7, 0.15 * cos(angle) - 0.24), material=tin) for angle in (0.5, 2.6, 4.7)),
            cylinder(0.2, 0.035, position=(0, -0.225, -0.24), material=tin)]


def canned():
    """The housing of the spot in the ceiling."""
    return [group(lathe([(0.1, 0), (0.1, 0.3), (0.05, 0.36), (0, 0.36)], segments=48, material=TIN()), rotation=(-pi / 2, 0, 0),
                  position=(0, 0, 0.12))]


# The lamps. Lux is what a lamp would give the plaster with nothing in its way.

class Lamp(NamedTuple):
    name: str
    shade: Callable | None
    color: str
    lux: float
    radius: float                               # of the flame, or of whatever the light leaves from
    at: tuple
    to: tuple | None = None
    cone: float | None = None                   # degrees off its axis, at which the light ends
    soft: float = 0.12                          # how much of the cone its edge takes
    hung: bool = False
    seen: float = 0                             # how bright what is seen of it is, in white

    def out(self) -> "Lamp":
        """The same lamp, standing there and not lit."""
        return self._replace(lux=0, seen=0)

    @property
    def throw(self) -> float:
        return dist(self.at, SUBJECT)

    @property
    def cord(self) -> float:
        return HIGH - self.at[1]


LAMPS = [
    Lamp("Pierced brass", pierced, AMBER, 2.6, 0.006, (-1.75, 2.35, -0.7), hung=True, seen=60),
    Lamp("Paper globe", papered, ROSE, 0.8, 0.46, (1.55, 2.4, -1.1), hung=True, seen=3.2),
    Lamp("Storm lantern", caged, BLUE, 1.6, 0.02, (2.45, 0.41, 1.2), seen=12),
    Lamp("Signal lamp", hooded, GREEN, 16, 0.03, (-2.3, 1.1, 1.7), to=(2.7, 1.62, -2.6), cone=6, soft=0.3, seen=14),
    Lamp("Moon", None, MOON, 3, 0, (-7.0, 6.15, -3), to=SUBJECT, seen=0.9),
    Lamp("Spot", canned, WARM, 3.2, 0.03, (0.5, 3.6, 1.5), to=(0.05, 0.6, 0), cone=19, soft=0.42),
]
BRASS, PAPER, STORM, SIGNAL, MOONLIGHT, SPOT = LAMPS


def flicker(time: float) -> float:
    """How high the flame stands, from 0 to 1, by two rates that never come round together, so that it gutters."""
    return 0.5 + 0.25 * sum(sin(rate * time + start) for rate, start in FLICKER)


def burning(high: float) -> dict:
    """What one flame does to four words. A low one is dim, red and short, and it stands lower in its shade."""
    return {"share": 0.55 + 0.9 * high, "color": mix(EMBER, AMBER, min(1, 0.25 + high)), "up": 0.04 * (high - 0.5), "tall": 1.2 + 2 * high}


STEADY = burning(0.5)


def flame(color, radius: float, bright: float, tall=2.2, up=0.0):
    """What is seen of a flame, which is not what lights: a body that glows gives no light, and stands in none's way."""
    return sphere(max(radius, 0.018), scale=(1, tall, 1), position=(0, up, 0), cast_shadow=False,
                  material=material("black", emissive=color, emissive_strength=bright / UNIT))


def lit(lamp: Lamp, high=None):
    """A lamp of the list as it stands in its own space: its shade, its flame and its light, which are three things here.

    ``high`` is how high its flame burns, a number or a signal, and None for one that burns evenly.
    """
    given = {"color": lamp.color, "intensity": lumens(lamp.lux, lamp.throw), "radius": lamp.radius, "shadows": True}
    if lamp.cone:
        # A lens sends light as from a point behind it, so that the cone is as wide as the glass where it leaves that.
        ends, behind = radians(lamp.cone), 0.1 / tan(radians(lamp.cone))
        glass = None if lamp.shade is canned else sphere(0.112, scale=(1, 1, 0.35), cast_shadow=False, material=material(
            "black", emissive=lamp.color, emissive_strength=lamp.seen / UNIT))
        return [group(*lamp.shade(), cast_shadow=False), glass,
                spot_light((0, 0, -behind), (0, 0, 1), inner_cone_angle=ends * (1 - lamp.soft), outer_cone_angle=ends, **given)]
    seen = {"color": lamp.color}
    place = 0, 0, 0
    if high is not None:
        now = {word: computed(lambda word=word: burning(high())[word]) if callable(high) else burning(high)[word] for word in STEADY}
        full = given["intensity"]
        given |= {"color": now["color"], "intensity": computed(lambda: full * now["share"]()) if callable(high) else full * now["share"]}
        seen, place = {"color": now["color"], "tall": now["tall"], "up": now["up"]}, (0, now["up"], 0)
    if lamp.shade is papered:                   # the paper is what is seen of its flame
        return [*papered(lamp.color, glow=lamp.seen), point_light(place, **given)]
    return [*lamp.shade(), flame(radius=lamp.radius, bright=lamp.seen, **seen), point_light(place, **given)]


def hang(lamp: Lamp, *things, time=None):
    """What hangs from the ceiling by a cord, and swings as long a cord does."""
    period = tau * sqrt(lamp.cord / 9.81)
    turn = (lambda to, off: computed(lambda: radians(to) * sin(tau * time() / period + off))) if time is not None else (lambda to, off: 0)
    return group(cylinder(0.006, lamp.cord, position=(0, -lamp.cord / 2, 0), material=material("#141210"), cast_shadow=False),
                 group(*things, position=(0, -lamp.cord, 0)),
                 position=(lamp.at[0], HIGH, lamp.at[2]), rotation=(turn(0.45 * SWING, 1.3 + lamp.at[0]), 0, turn(SWING, lamp.at[0])))


def turned(at, to):
    """The turns that bring what looks along z to look from one place to another."""
    x, y, z = (end - start for start, end in zip(at, to))
    return atan2(-y, hypot(x, z)), atan2(x, z), 0


def placed(lamp: Lamp, time=None, high=None):
    """A lamp of the list where it belongs in the room."""
    if lamp.shade is None:
        way = tuple(end - start for start, end in zip(lamp.at, lamp.to))
        return group(directional_light(way, color=lamp.color, intensity=lamp.lux, angular_size="0.5deg", shadows=True), night(lamp.seen))
    if lamp.hung:
        return hang(lamp, *lit(lamp, high), time=time)
    return group(*lit(lamp, high), position=lamp.at, rotation=turned(lamp.at, lamp.to) if lamp.to else (0, 0, 0))


# Air, and what comes back off a wall. The library has a word for neither.

FACING = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.way * 0.5 + 0.5, 1.0); }"
WAYS = (0.7, 0.35), (-0.35, 0.7), (-0.7, -0.35), (0.35, -0.7)


def air(hides: float, wide: float = WIDE):
    """Air with something in it: clear sheets that face the eye and hide a share between them. Shadows fall on them.

    A sheet is lit by how it faces a lamp, and air is not, so each is told that it faces another way than the one before.
    """
    if not hides:
        return []
    start, turn = BACK + 0.06, 0.9
    made = []
    for sheets, near, far in ((SHEETS[0], start, turn), (SHEETS[1], turn, NEAR)):
        # So little is said by the colour, since a picture has no step as small as what one sheet hides.
        clear = 1, 1, 1, 1 - (1 - hides) ** ((far - near) / (NEAR - start) / sheets)
        worn = [material(clear, roughness=1, specular=0, alpha_mode="blend", diffuse_transmission=0.5,
                         normal_texture=texture(shader(FACING, way=(x, y, sqrt(1 - x * x - y * y))), 4, 4)) for x, y in WAYS]
        made += [plane(wide, HIGH, position=(0, HIGH / 2, z), material=worn[at % len(worn)], cast_shadow=False)
                 for at, z in enumerate(np.linspace(near, far, sheets, endpoint=False))]
    return made


def bounced(at, to, wide: float, high: float, lux: float, wall: str, lamp: str = "#ffffff"):
    """A lit part of a wall as a lamp: as large as that part is, in the wall's colour of the light that falls on it."""
    color = tuple(a * b for a, b in zip(linear(wall), linear(lamp)))
    most = max(color)
    return rect_light(at, to, width=wide, height=high, intensity=lux * most * wide * high, color=coded(np.array(color) / most))


def linear(color: str) -> np.ndarray:
    """A colour as light, from 0 to 1."""
    return decoded(np.array([int(color[at:at + 2], 16) for at in (1, 3, 5)]) / 255)


def decoded(shown: np.ndarray) -> np.ndarray:
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def coded(light: np.ndarray) -> tuple:
    return tuple(float(part) for part in encoded(light))


def encoded(light: np.ndarray) -> np.ndarray:
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)


RETURNED = {
    BRASS.name: lambda: bounced((-WIDE / 2 + 0.02, 1.9, 0.2), (0, 1.2, 0.2), 3, 2.4, 1.3, LIME, AMBER),
    STORM.name: lambda: bounced((2.1, 0.02, 1.2), (2.1, 1, 1.2), 2.2, 2.2, 4, "#a59a89", BLUE),
}


def room(lamps=LAMPS, haze: float = HAZE, returned=RETURNED, exposure: float = EXPOSURE, time=None, high=None, eye=EYE, drift=None, **said):
    """The whole room, by any of its lamps. ``high`` is how high the flame that gutters stands. Answers the scene and its lamps."""
    standing = {lamp.name: placed(lamp, time, high if lamp.name == BRASS.name else None) for lamp in lamps}
    back = [call() for name, call in (returned or {}).items() if any(lamp.name == name and lamp.lux for lamp in lamps)]
    x, y, z = eye["position"]
    look = camera((x if drift is None else computed(lambda: x + drift()), y, z), eye["target"], fov=eye["fov"])
    given = {"exposure": UNIT * exposure, "tonemap": "neutral", "background": "#040406", "ambient_intensity": NIGHT, "bloom": 0.05} | said
    return scene(*shell(), plaster(), *standing.values(), *back, *air(haze), look, **given), standing


# Pictures that the sheet takes of itself, to be read and added.

def taken(width: int, height: int, scenes: list[Callable], steps: int = 1, **said) -> list[np.ndarray]:
    """Pictures of scenes as light: rows of pixels of red, green and blue, where 1 is white and more is brighter than white.

    Each is taken twice, as a photographer brackets, and what is burnt out in the first is read from the second. The first may be
    many frames laid over one another, for a scene that is told which of its ``steps`` it is at.
    """
    given = {"tonemap": "none", "bloom": 0, "ambient_intensity": 0, "samples": 4} | said

    def one(made):
        @sketch(size=(width, height))
        def picture():
            time = use_time()                   # a second is a frame, and the one before the first is the dark one
            at = {"step": computed(lambda: max(0, round(time()) - 1))} if steps > 1 else {}
            return made(exposure=computed(lambda: UNIT * EXPOSURE / (12 if time() < 0.5 else 1)), **at, **given)

        session = Session(picture)

        def frame(at):
            return decoded(np.frombuffer(session.frame(at).draw("device", pixel_ratio=1).image().rgba8(), np.uint8)
                           .reshape(height, width, 4)[..., :3] / 255)

        short, long = frame(0), sum(frame(at + 1) for at in range(steps)) / steps
        gc.collect()                            # a session is a ring of references, and keeps its renderer until those are collected
        return np.where(long.max(-1, keepdims=True) < 0.9, long, short * 12)

    return [one(made) for made in scenes]


def still(made: Callable, width: int, height: int, **placed):
    """What stands still, drawn once by a renderer of its own that is then let go, so that the sheet keeps one for the room alone."""
    @sketch(size=(width, height), pixel_ratio=2)
    def one():
        return made()

    drawn = Session(one).frame(0).draw("device", pixel_ratio=2).image()
    gc.collect()
    return image(drawn, width=width, height=height, **placed)


def developed(light: np.ndarray) -> Image:
    """Light as a picture, by the curve of a film: each part of it short of white however bright it is."""
    shown = np.clip(255 * encoded(1 - np.exp(-1.7 * light)), 0, 255).astype(np.uint8)
    height, width, _ = shown.shape
    return Image.from_rgba8(width, height, np.dstack([shown, np.full((height, width), 255, np.uint8)]).tobytes())


def one_by_one() -> tuple[list[np.ndarray], np.ndarray, np.ndarray, float]:
    """The room by each lamp alone, by all of them, and the first added up, with how far the last two are apart.

    A lamp that is out still stands there.
    """
    def by(*lit_by):
        def made(exposure, **given):
            space, _ = room([lamp if lamp in lit_by else lamp.out() for lamp in LAMPS], high=0.5, exposure=1, **given)
            space.exposure = exposure
            return space
        return made

    *alone, every = taken(660, 340, [*(by(lamp) for lamp in LAMPS), by(*LAMPS)])
    added = sum(alone)
    return alone, every, added, float(np.abs(added - every).mean() / every.mean())


# A lantern of coloured glass, which is as many lanterns as it has colours.

def through_glass() -> tuple[list[np.ndarray], np.ndarray]:
    """The room by the panes of each colour alone, and those pictures added. A body here stops light and gives it no colour, so what
    one lantern of four glasses does is had from four of one glass, at the same place."""
    def by(glass):
        lamp = Lamp(glass, lambda: glazed(glass), GLASSES[glass], 9, 0.006, (-1.25, 2.3, 1.5), hung=True, seen=30)

        def made(exposure, **given):
            # What the walls give back is laid on as a little light from all round, in the colour of the panes.
            space, _ = room([lamp], haze=0.1, returned=None, exposure=1, **given | {"ambient_intensity": 0.008, "ambient_color": lamp.color})
            space.exposure = exposure
            return space
        return made

    alone = taken(1800, 920, [by(glass) for glass in GLASSES])
    return alone, sum(alone)


# Any shade over any flame.

SHADES = {                                      # each with how far from the flame it stands
    "Nothing": (lambda: [], None),
    "Pierced brass": (pierced, 0.34),
    "Louvred tin": (louvred, 0.3),
    "Wire cage": (caged, 0.19),
    "Paper, cut": (lambda: papered("#ffc98a", cuts=8, glow=0.9), 0.46),
}
FLAMES = {"A pinhole": 0, "A candle": 0.015, "A mantle": 0.05, "A globe": 0.15}
CANDLE, BEHIND, CELL = "#ffb765", 1.5, (594, 328)  # its colour, how far the wall is behind each, and a picture's size
WIDEST, STEPS = 0.02, 96                        # what a flame may be before it is taken in steps, and how many


def spots(radius: float) -> np.ndarray:
    """Places in a ball that together look, from every side, like a disc as bright all over as a glowing ball is."""
    turn = np.linspace(0, pi / 2, 400)
    share = np.cumsum(np.sin(turn) ** 2)
    at = (np.arange(STEPS) + 0.5) / STEPS
    out = radius * np.sin(np.interp((at * 0.618 * STEPS) % 1, share / share[-1], turn))
    around, up = tau * np.arange(STEPS) * 0.6180339887, 1 - 2 * at
    return np.stack([out * np.sqrt(1 - up ** 2) * np.cos(around), out * up, out * np.sqrt(1 - up ** 2) * np.sin(around)], 1)


def lantern(shade: str, radius: float, lux: float = 3, step=None):
    """Any shade over any flame: a body and a light at one place.

    The renderer sees what is in a lamp's way from the middle of the lamp alone, so behind a hole a wide one keeps a bright core
    that none has. A wide flame is therefore a small one that goes to one place in it after another, for a long exposure to add.
    """
    small, place = radius, (0, 0, 0)
    if step is not None and radius > WIDEST:
        places, small = spots(radius), 0.012
        place = tuple(computed(lambda axis=axis: float(places[step()][axis])) for axis in range(3))
    through = point_light((0, 0, 0), color=CANDLE, intensity=lumens(0.16 * lux, BEHIND), radius=0.46) if "Paper" in shade else None
    return group(*SHADES[shade][0](), flame(CANDLE, radius, 40 if radius < 0.1 else 5, 1), through,
                 point_light(place, color=CANDLE, intensity=lumens(lux, BEHIND), radius=small, shadows=True))


def before_a_wall(shade: str, radius: float, step=None, **said):
    """A lantern before a wall and nothing else: a cell of the crossing."""
    return scene(lantern(shade, radius, step=step), plane(9, 7, position=(0, 0, -BEHIND), material=limed(LIME)),
                 camera((0, 0, 7), (0, 0, 0), fov="16.6deg"), background="black", **said)


def edge(shade: str, radius: float) -> float:
    """How wide the edge of a shadow is on the wall, in metres: as wide as the flame looks from there through the shade."""
    _, near = SHADES[shade]
    return 2 * radius * (BEHIND - near) / near


def crossed() -> tuple[dict, dict]:
    """Every shade over every flame: the pictures, and how strongly each shade is drawn on the wall, from 0 to 1.

    That is its darkest places against its brightest, each as a share of what a bare flame of that size gives that place. What the
    lantern itself hides is not counted.
    """
    shots = {(shade, radius): taken(*CELL, [lambda **said: before_a_wall(shade, radius, **said)], bloom=0.03,
                                    steps=STEPS if radius > WIDEST and shade != "Nothing" else 1)[0]
             for shade in SHADES for radius in FLAMES.values()}
    beside = [*range(0, 170), *range(424, CELL[0])]

    def contrast(shade, radius):
        seen, bare = (shots[each, radius][:, beside].mean(-1) for each in (shade, "Nothing"))
        low, high = np.percentile(seen / bare, (4, 96))
        return (high - low) / (high + low)

    return shots, {each: contrast(*each) for each in shots}


# One lamp and how far it is.

AWAY = 0.4, 0.8, 1.2, 1.6, 2.4
ONE = lumens(1, 1)                              # what gives a lux at one metre


def booths(**said):
    """Five booths, and in each the same lamp farther from the wall. They are seen from in front and above, by no perspective."""
    pale, dark = material("#dcd8cf", roughness=1, specular=0), material("#2b2a28", roughness=1, specular=0)
    wide, high, deep = 1.7, 1.75, 2.8
    lamps = []
    for at, away in enumerate(AWAY):
        x = wide * (at - 2)
        lamps += [cylinder(0.012, 0.86, position=(x, 0.43, away), material=TIN()), cylinder(0.09, 0.02, position=(x, 0.01, away), material=TIN()),
                  sphere(0.045, position=(x, 0.9, away), cast_shadow=False, material=material("black", emissive=WARM, emissive_strength=30 / UNIT)),
                  point_light((x, 0.9, away), color=WARM, intensity=ONE, shadows=True)]
    return scene(*lamps, cuboid(5 * wide, high, 0.1, position=(0, high / 2, -0.05), material=pale),
                 cuboid(5 * wide, 0.1, deep, position=(0, -0.05, deep / 2), material=pale),
                 *(cuboid(0.03, high, deep, position=(wide * (at - 2.5), high / 2, deep / 2), material=dark) for at in range(6)),
                 camera((0, 5.09, 11.4), (0, 0.18, 0), orthographic=5 * wide * 268 / 900),
                 **{"exposure": UNIT * 1.4, "tonemap": "neutral", "background": "black", "ambient_intensity": 0.02, "bloom": 0.02} | said)


def on_the_wall() -> list[float]:
    """What the lamp gives the wall straight before it, in lux, read from a picture of the wall for each distance."""
    def facing(away):
        return lambda **said: scene(plane(1, 1, material=material(roughness=1, specular=0)), point_light((0, 0, away), intensity=ONE),
                                    camera((0, 0, 3), orthographic=0.02), **said)
    return [pi * float(shot.mean()) for shot in taken(16, 16, [facing(away) for away in AWAY])]


# Three lanterns make a colour.

SCREEN = 140


def bow() -> Graphics:
    """A bow of tartan ribbon on a pale ground: two ends, four loops and a knot, each a length of one ribbon seen from the front."""
    pen = Graphics(1024, 1024)
    pen.clear("#dcd6ca")

    def ribbon(shape, long, wide, folded):
        """A length of ribbon from the knot out, in the shape it is folded to, dark where it goes into the knot and pale over its bend."""
        with pen.layer(clip=shape):
            pen.no_stroke()
            pen.fill("#b91f2b")
            pen.rect(0, -wide, long, 2 * wide)
            for at in range(-1, round(long / (1.5 * wide)) + 1):
                for middle, color, thick in ((0.32, "#17613d", 0.4), (0.62, "#1b3a8c", 0.16), (0.86, "#f5d438", 0.05)):
                    pen.fill(color + "b0")
                    pen.rect(1.5 * wide * (at + middle - thick / 2), -wide, 1.5 * wide * thick, 2 * wide)
            for middle, color, thick in ((-0.5, "#17613d", 0.42), (0.5, "#17613d", 0.42), (0, "#1b3a8c", 0.24),
                                         (-0.14, "#f5d438", 0.06), (0.14, "#f5d438", 0.06)):
                pen.fill(color + "c0")
                pen.rect(0, wide * (middle - thick / 2), long, wide * thick)
            if folded:
                pen.fill(Gradient.linear(0, 0, long, 0, [("#0a0810d0", 0), ("#0a081000", 0.42), ("#fffaf000", 0.6), ("#fffaf070", 0.82),
                                                         ("#0a081060", 1)]))
                pen.rect(0, -wide, long, 2 * wide)
        pen.no_fill()
        pen.stroke("#17101a")
        pen.stroke_width(7)
        pen.path(shape)

    def laid(angle, long, wide, end=False):
        along = np.linspace(0, 1, 40)
        half = wide * (0.22 + 0.78 * np.sin(0.5 * pi * along.clip(0, 0.75) / 0.75)) * (1 - ((along - 0.75).clip(0) / 0.25) ** 3 * 0.75)
        tail = [(0, -0.3 * wide), (long, -wide), (0.86 * long, 0), (long, wide), (0, 0.3 * wide)]
        with pen.state():
            pen.translate(512, 440)
            pen.rotate(radians(angle))
            ribbon(shapes.polygon(tail if end else [*zip(long * along, half), *zip(long * along[::-1], -half[::-1])]), long, wide, not end)

    for angle in (62, 118):
        laid(angle, 520, 105, end=True)
    for angle, long, wide in ((-38, 400, 120), (-142, 400, 120), (4, 470, 150), (176, 470, 150)):
        laid(angle, long, wide)
    with pen.state():
        pen.translate(512, 360)
        pen.rotate(pi / 2)
        ribbon(shapes.xywh(0, -72, 160, 144, corner_radius=34), 160, 100, False)
    return pen


PICTURE = bow
SLIDE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cell = uv * params.screen;
    let seen = sample(input0, (floor(cell) + 0.5) / params.screen).rgb;
    let clear = pow(dot(seen, params.through), 2.2) * step(max(abs(uv.x - 0.5), abs(uv.y - 0.5)), 0.49);
    let at = fract(cell) - 0.5;
    let round = step(length(at), sqrt(clear / 3.1416));
    let between = step(sqrt((1.0 - clear) / 3.1416), length(0.5 - abs(at)));
    return vec4(vec3(0.0), 1.0 - select(round, between, clear > 0.5));
}
"""                                             # holes, as large as there is of one colour in the picture, and where that is much, dots
THREE = {"Red": ("#ff0000", (1, 0, 0)), "Green": ("#00ff00", (0, 1, 0)), "Blue": ("#0000ff", (0, 0, 1))}


def pawn():
    """A chessman, to stand before the screen."""
    profile = [(0.2, 0), (0.2, 0.06), (0.15, 0.1), (0.155, 0.14), (0.08, 0.24), (0.055, 0.44), (0.12, 0.47), (0.12, 0.5), (0.06, 0.52)]
    head = [(0.115 * sin(turn), 0.62 - 0.115 * cos(turn)) for turn in np.linspace(0.5, pi, 16)]
    return lathe([(0, 0), *profile, *head], segments=64, scale=1.25, material=PLASTER())


def three_lanterns(on=tuple(THREE), slides: bool = True, before=None, stand: float = 0, lux: float = 2.7, **said):
    """A white screen, and three lanterns side by side behind the camera, each with its slide before its lens."""
    away, near, wide, middle = 4.0, 0.06, 2.2, (0, 1.5, 0)
    white, black, picture = material(roughness=1, specular=0), material("black", double_sided=True), PICTURE()
    things = []
    for at, name in enumerate(THREE):
        if name in on:
            color, through = THREE[name]
            lamp = 0.55 * (at - 1), middle[1], away
            x, y, z = (start + near * (end - start) for start, end in zip(lamp, middle))
            size, edge = near * wide, 0.06
            things.append(spot_light(lamp, middle, color=color, intensity=lumens(lux, away), inner_cone_angle="21deg" if slides else "26deg",
                                     outer_cone_angle="22deg" if slides else "28deg", shadows=True))
            if slides:
                holes = texture(shader(SLIDE, picture, screen=SCREEN, through=through), 1024, 1024, density=2)
                cut = material(color_texture=holes, alpha_mode="mask", double_sided=True)
                things += [plane(size, size, position=(x, y, z), material=cut),
                           *(plane(edge, size + 2 * edge, position=(x + side * (size + edge) / 2, y, z), material=black) for side in (-1, 1)),
                           *(plane(size, edge, position=(x, y + side * (size + edge) / 2, z), material=black) for side in (-1, 1))]
    look = camera((0, 1.5, 3.5), middle, fov="35.8deg") if slides else camera((stand, 1.6, 7), (-0.06, 1.12, 0), fov="14.6deg")
    return scene(*things, before, plane(6, 6, position=middle, material=white), look,
                 **{"exposure": UNIT, "tonemap": "none", "background": "black", "ambient_intensity": 0.004} | said)


def held_to_the_light(name: str, size: float, times: float, over: float, down: float):
    """A slide as it is, before a white sheet, and so near that its holes are seen."""
    cut = shader(SLIDE, PICTURE(), screen=SCREEN, through=THREE[name][1])
    return box(image(cut, width=size * times, height=size * times, position="absolute", left=-over * size * times, top=-down * size * times),
               width=size, height=size, position="relative", overflow="hidden", background="white")


# Off the wall.

LIMEWASH = "#e6e2da"


def beside_a_wall(wall: str, comes_back: bool, **said):
    """A white ball by a wall, under one spot from the side away from the ball's dark half. The wall is what lights that half."""
    lux, x = 3.2, -0.72
    paint = material(wall, roughness=1, specular=0)
    return scene(
        sphere(0.42, position=(0, 0.42, 0), material=PLASTER()),
        plane(3, 2, position=(x, 1, 0.2), rotation=(0, pi / 2, 0), material=paint),
        plane(6, 5, position=(0, 0, 0), rotation=(-pi / 2, 0, 0), material=material("#8f8b84", roughness=0.9, specular=0.2)),
        plane(6, 3, position=(0, 1.5, -1.3), material=material("#55524d", roughness=1, specular=0)),
        spot_light((1.9, 2.1, 1.5), (-0.4, 0.55, 0), color=WARM, intensity=lumens(lux, 3), inner_cone_angle="17deg", outer_cone_angle="24deg",
                   radius=0.02, shadows=True),
        bounced((x + 0.01, 0.75, 0.25), (1, 0.75, 0.25), 1.3, 1.2, 0.7 * lux, wall) if comes_back else None,
        camera((0.15, 0.85, 4), (-0.08, 0.48, 0), fov="19deg"),
        **{"exposure": UNIT, "tonemap": "neutral", "background": "black", "ambient_intensity": 0.01} | said)


# The room on paper.

LOW = 2.55                                      # as far toward the eye as the plan is drawn


def plan(pen: Graphics, time: float, high: float):
    """The room as whoever hangs its lamps draws it, from the front and under that from above, at one scale and in one line."""
    unit, gap = 73, 34
    left, across, base = pen.width / 2 - unit * WIDE / 2, unit * WIDE, 8 + unit * HIGH
    front = lambda x, y: (pen.width / 2 + unit * x, base - unit * y)
    above = lambda x, z: (pen.width / 2 + unit * x, base + gap + unit * (z - BACK))
    ink, ash, pale, red = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.rule, kit.PALETTE.warm
    far, sill, wide, tall = WINDOW
    moon = np.subtract(SUBJECT, MOONLIGHT.at)
    now = {lamp.name: lamp.at[0] + (lamp.cord * radians(SWING) * sin(time / sqrt(lamp.cord / 9.81) + lamp.at[0]) if lamp.hung else 0)
           for lamp in LAMPS}

    def words(at, *lines, color=ink, align="left"):
        """A name in bold and what is said of it under that."""
        pen.no_stroke()
        pen.text_align(align)
        for number, (said, weight, tone) in enumerate(lines):
            pen.fill(tone or color)
            pen.text_style(font_family=kit.SANS, font_size=11 if weight > 400 else 10.5, font_weight=weight)
            pen.text(said, at[0], at[1] + 13 * number)
        pen.no_fill()

    def drawn(color, width, dash=()):
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(width)
        pen.stroke_dasharray(dash)

    drawn(pale, 1)
    for lamp in LAMPS:                          # what is over what, from one drawing to the other
        if lamp.shade:
            x, y = front(now[lamp.name], lamp.at[1])
            pen.line(x, y, x, above(0, lamp.at[2])[1])

    # From the front.
    with pen.layer(clip=shapes.xywh(left, base - unit * HIGH, across, unit * HIGH)):
        pen.no_stroke()
        pen.fill("rgb(20 20 17 / 0.10)")
        falls = [np.array([-WIDE / 2, y]) + moon[:2] * (y / -moon[1]) for y in (sill, sill + tall)]
        pen.polygon([front(-WIDE / 2, sill), front(-WIDE / 2, sill + tall), front(*falls[1]), front(*falls[0])])
        for lamp in LAMPS:
            if lamp.cone:
                start, way = np.array(lamp.at[:2]), np.subtract(lamp.to, lamp.at)[:2] * (1.5 if lamp is SPOT else 1)
                out = np.array([-way[1], way[0]]) / np.linalg.norm(way) * tan(radians(lamp.cone)) * dist(lamp.at, lamp.to) * (1.5 if lamp is SPOT else 1)
                pen.polygon([front(*start), front(*(start + way + out)), front(*(start + way - out))])
    drawn(pale, 1)
    pen.line(*front(-WIDE / 2, RAIL), *front(WIDE / 2, RAIL))
    drawn(ink, 1.2)
    pen.fill(kit.PALETTE.background)
    pen.rect(*front(-1.38, 0.3), unit * 2.76, unit * 0.3)
    pen.polygon([front(-0.24, 0.3), front(0.12, 1.46), front(0.48, 0.3)])
    pen.rect(*front(-1.03, 0.92), unit * 0.82, unit * 0.62)
    pen.rect(*front(0.63, 0.86), unit * 0.46, unit * 0.56)
    pen.circle(*front(0.36, 0.6), unit * 0.3)
    pen.ellipse(*front(-0.3, 0.5), unit * 0.27, unit * 0.2)
    for lamp in LAMPS:
        if lamp.hung:
            drawn(red if lamp is BRASS else ink, 1)
            pen.line(*front(lamp.at[0], HIGH), *front(now[lamp.name], lamp.at[1]))
    turn = np.linspace(-pi / 2, pi / 2, 20)
    bodies = {BRASS.name: [(0.345 * cos(a) ** 0.62, 0.7 * a / pi * 2) for a in turn], PAPER.name: [(0.46 * cos(a), 0.37 * sin(a)) for a in turn],
              STORM.name: [(0.24, -0.39), (0.21, -0.24), (0.19, -0.22), (0.19, 0.22), (0.25, 0.23), (0.09, 0.37), (0.09, 0.5)],
              SIGNAL.name: [(0.2, -1.08), (0.15, -0.22), (0.15, 0.2), (0.1, 0.22), (0.1, 0.34)], SPOT.name: [(0.12, -0.12), (0.12, 0.2)]}
    for number, lamp in enumerate(LAMPS, 1):
        if not lamp.shade:
            continue
        color, right, half = red if lamp is BRASS else ink, bodies[lamp.name], unit * max(x for x, _ in bodies[lamp.name])
        drawn(color, 1.4)
        pen.fill(kit.PALETTE.background)
        pen.polygon([front(now[lamp.name] + side * x, lamp.at[1] + y) for side, some in ((1, right), (-1, right[::-1])) for x, y in some])
        if lamp is BRASS:
            pen.no_stroke()
            pen.fill(kit.PALETTE.rose)
            pen.circle(*front(now[lamp.name], lamp.at[1]), 4 + 7 * high)
        x, y = front(now[lamp.name], lamp.at[1])
        words((x, y + 4), (f"{number}", 700, None), color=color, align="center")
        words((x + half + 7, y + 4), (f"{lamp.at[1]:.2f} m", 400, None), color=color)
    drawn(ink, 5)
    pen.lines([(left, base, left, front(0, sill)[1]), (left, front(0, sill + tall)[1], left, front(0, HIGH)[1]),
               (left, base, left + across, base), (left, front(0, HIGH)[1], left + across, front(0, HIGH)[1]),
               (left + across, base, left + across, front(0, HIGH)[1])])
    drawn(ink, 1)
    for side in (-2, 2):
        pen.line(left + side, front(0, sill)[1], left + side, front(0, sill + tall)[1])
    words((left - 12, front(0, sill + tall / 2)[1]), (f"5  {MOONLIGHT.name}", 700, None), (f"{MOONLIGHT.lux:g} lux", 400, None), align="right")
    words((left + across + 12, front(0, HIGH)[1] + 8), ("From the front", 700, None), (f"{WIDE:g} by {HIGH:g} m", 400, ash))

    # From above.
    corners = above(-WIDE / 2, LOW), above(-WIDE / 2, BACK), above(WIDE / 2, BACK), above(WIDE / 2, LOW)
    with pen.layer(clip=shapes.xywh(*corners[1], across, unit * (LOW - BACK))):
        drawn(pale, 1)
        for lamp in LAMPS:                      # as far as each would give 8, 4 and 2 lux, were it bare
            if lamp.shade and not lamp.cone:
                for lux in (2, 4, 8):
                    pen.circle(*above(lamp.at[0], lamp.at[2]), unit * lamp.throw * sqrt(lamp.lux / lux))
        eye_x, _, eye_z = EYE["position"]
        eye_x += DRIFT * sin(tau * time / LOOP)
        ahead = np.array([-eye_x, -eye_z]) / hypot(eye_x, eye_z)
        aside = np.array([-ahead[1], ahead[0]]) * tan(radians(13)) * STAGE[0] / STAGE[1]
        drawn(kit.PALETTE.sky, 1)
        for side in (-1, 1):
            pen.line(*above(eye_x, eye_z), *above(*(np.array([eye_x, eye_z]) + 13 * (ahead + side * aside))))
        pen.no_stroke()
        pen.fill("rgb(20 20 17 / 0.10)")
        for lamp in LAMPS:
            if lamp.cone:
                start, way, out = np.array(lamp.at)[[0, 2]], np.subtract(lamp.to, lamp.at)[[0, 2]], tan(radians(lamp.cone)) * dist(lamp.at, lamp.to)
                if lamp is SPOT:
                    pen.circle(*above(lamp.to[0], lamp.to[2]), unit * out)
                else:
                    side = np.array([-way[1], way[0]]) / np.linalg.norm(way) * out
                    pen.polygon([above(*start), above(*(start + way + side)), above(*(start + way - side))])
        reach = [np.array([-WIDE / 2, z]) + moon[[0, 2]] * (y / -moon[1])
                 for y, z in ((sill, far), (sill, far + wide), (sill + tall, far + wide), (sill + tall, far))]
        pen.fill("rgb(20 20 17 / 0.16)")
        pen.polygon([above(*each) for each in reach])
        drawn(ash, 1)
        for z, to in ((far, reach[3]), (far + wide, reach[2])):
            pen.line(*above(-WIDE / 2, z), *above(*to))
    drawn(ink, 1.2)
    pen.circle(*above(0, 0.1), unit * 1.38)
    pen.fill(kit.PALETTE.background)
    pen.polygon([above(-0.62 + 0.438 * cos(a), -0.02 + 0.438 * sin(a)) for a in np.radians([45, 135, 225, 315]) - 0.5])
    for x, z, radius in ((0.12, -0.42, 0.36), (0.86, -0.06, 0.23), (0.36, 0.6, 0.3)):
        pen.circle(*above(x, z), unit * radius)
    pen.ellipse(*above(-0.3, 0.78), unit * 0.27, unit * 0.2)
    drawn(ink, 5)
    pen.lines([(*corners[0], *above(-WIDE / 2, far + wide)), (*above(-WIDE / 2, far), *corners[1]), (*corners[1], *corners[2]),
               (*corners[2], *corners[3])])
    drawn(ink, 1)
    for side in (-2, 2):
        pen.line(left + side, above(0, far)[1], left + side, above(0, far + wide)[1])
    middle = above(SUBJECT[0], SUBJECT[2])
    for number, lamp in enumerate(LAMPS, 1):
        if not lamp.shade:
            continue
        color, place = red if lamp is BRASS else ink, above(now[lamp.name], lamp.at[2])
        if not lamp.cone:
            drawn(color, 1, (3, 3))
            pen.line(*place, *middle)
        drawn(color, 1.4)
        pen.fill(kit.PALETTE.background)
        if lamp.cone:
            with pen.state():
                pen.translate(*place)
                pen.rotate(atan2(lamp.to[2] - lamp.at[2], lamp.to[0] - lamp.at[0]))
                pen.polygon([(-16, -10), (4, -10), (11, -5), (11, 5), (4, 10), (-16, 10)])
        else:
            pen.circle(*place, max(12, unit * (lamp.radius if lamp.radius > 0.1 else 0)))
            if lamp is BRASS:
                pen.no_stroke()
                pen.fill(kit.PALETTE.rose)
                pen.circle(*place, 4 + 7 * high)
        words((place[0], place[1] + 4), (f"{number}", 700, None), color=color, align="center")
        right = 1 if lamp.at[0] > 0.1 or lamp is SIGNAL else -1
        words((place[0] + (unit * max(lamp.radius, 0.12) + 10) * right, place[1] - 1), (lamp.name, 700, None), (f"{lamp.throw:.2f} m away", 400, None),
              color=color, align="left" if right > 0 else "right")
    words((left + across + 12, corners[1][1] + 8), ("From above", 700, None), ("Rings are 8, 4 and", 400, ash), ("2 lux from a bare lamp.", 400, ash),
          ("The eye is " + f"{EYE['position'][2] - LOW:.1f} m", 400, ash), ("farther back.", 400, ash))


def by_day():
    """The shades by daylight, with no flame in them."""
    each = [group(*made, position=(x, y, 0)) for made, x, y in (
        (pierced(), -1.56, 0.72), (papered("#ecc4b4", glow=0), -0.72, 0.37), (louvred(), 0.12, 0.35), (caged(), 0.96, 0.4))]
    return kit.studio(*each, group(*hooded(), position=(1.76, 0.94, 0), rotation=(0, 0.75, 0)), camera((0, 2.6, 9), (0.12, 0.62, 0), fov="15.5deg"),
                      reach=6, floor=0)


MOMENTS = 0.62, 1.05, 1.6, 2.4                  # of the four stills of one flame, in seconds


@sketch(size=(1440, 6620), capture_at=1.6, pixel_ratio=2)
def lantern_room():
    time = use_time()
    high = computed(lambda: flicker(time()))
    space, _ = room(time=time, high=high, samples=4, drift=computed(lambda: DRIFT * sin(tau * time() / LOOP)), position="absolute", inset=0)
    beside = {BRASS.name: (0, 0.84, 0), PAPER.name: (0, 0.54, 0), STORM.name: (0, 0.76, 0), SIGNAL.name: (0, 0.62, 0)}
    shone = {MOONLIGHT.name: (-1.7, 0.05, 1.05), SPOT.name: (0.45, 2.98, 1.1)}      # these two are out of the picture, and are named in their light
    names = [(text(f"{number}  {lamp.name}", classes=["name", {"live": lamp is BRASS}]),
              shone.get(lamp.name) or tuple(map(sum, zip(lamp.at, beside.get(lamp.name, (0, 0.6, 0)))))) for number, lamp in enumerate(LAMPS, 1)]

    @use_frame
    def follow(frame: Frame):
        for name, place in names:
            x, y = space.to_local(*space.project(place)[:2])
            name.translate_x, name.translate_y = x - 80, y - 14

    alone, every, added, apart = one_by_one()

    def of_the_cut(shade, radius):
        if shade == "Nothing":
            return "no edge, no contrast"
        return f"edges {100 * edge(shade, radius):.0f} cm wide, contrast {100 * strength[shade, radius]:.0f}%"

    (cells, strength), measured, amber = crossed(), on_the_wall(), lumens(BRASS.lux, BRASS.throw)
    third, quarter = (440, 226), (325, 167)
    panes, glass = through_glass()

    def seen(size, label, code, caption, lamps=LAMPS, **words):
        return kit.figure(still(lambda: room(lamps, **{"high": 0.7, "samples": 16} | words)[0], *size), label=label, code=code, caption=caption)

    def shown(light, label, caption=None):
        return kit.figure(image(developed(light), width="100%", aspect_ratio=660 / 340), label=label, caption=caption)

    def told(word, written):
        return word, *(written(burning(at)) for at in (0, 1)), computed(lambda: written(burning(high())))

    def painted(paint, comes_back, label, code, caption):
        return kit.figure(still(lambda: beside_a_wall(paint, comes_back), 325, 230), label=label, code=code, caption=caption)

    def original(pen):
        pen.scale(pen.width / 1024)
        pen.draw(PICTURE())

    pair, close = [BRASS, SIGNAL], {"position": (-1.3, 1.9, 6.4), "target": (-1.25, 2, -1), "fov": "19deg"}
    lime, red = (float(linear(color) @ (0.2126, 0.7152, 0.0722)) for color in (LIMEWASH, "#c8352b"))
    return kit.stage(
        box(space, *(name for name, _ in names), classes="room"),
        kit.columns(
            kit.section("The lighting plot", canvas(lambda pen: plan(pen, time(), high()), height=700),
                        note="The same list at one scale: how high each lamp hangs, and how far it is from the middle of the plaster."),
            box(kit.section("The schedule", kit.table(
                    [(f"{number}  {lamp.name}", "" if lamp.shade is None else f"{lumens(lamp.lux, lamp.throw):,.0f}",
                      "0.5°" if lamp.shade is None else f"{100 * lamp.radius:g} cm", "far" if lamp.shade is None else f"{lamp.throw:.2f} m",
                      f"{lamp.lux:g}", f"{lamp.cone:g}°" if lamp.cone else "") for number, lamp in enumerate(LAMPS, 1)],
                    heads=("Lamp", "lumens", "flame", "throw", "lux", "cone"), marked=0),
                    text("Lux is what each would give the plaster with nothing in its way. Its lumens come of that and of the throw. The brass is given at half flame.",
                         classes="caption"),
                    kit.listing(f'Lamp("{BRASS.name}", {BRASS.shade.__name__}, AMBER, lux={BRASS.lux},',
                                f'     radius={BRASS.radius}, at={BRASS.at}, hung={BRASS.hung})',
                                marked=("pierced", "radius"), font_size=10.5)),
                kit.section("What stands round each flame", still(by_day, 440, 262), row(*(
                    box(text(name, classes="code"), text(does, classes="caption", text_align="center"), flex="1 1 0", align_items="center", gap=2)
                    for name, does in (("pierced", "throws its cut"), ("papered", "is the lamp"), ("louvred", "lays it level"), ("caged", "throws bars"),
                                       ("hooded", "sends a cone")))),
                    note="By day, and none lit."), gap=24),
            spans=(8, 4)),
        kit.section("Light adds", kit.comparison(
            *(shown(light, f"{number}  {lamp.name}") for number, (lamp, light) in enumerate(zip(LAMPS, alone), 1)),
            shown(every, "All six lit"),
            shown(added, "The six pictures, added", f"By this sketch, as light, pixel by pixel. It is {100 * apart:.1f}% off the one beside it."),
            columns=4),
            note="One lamp lit in each, and the others standing there. A shadow is where one is missing, so it has the colour of the rest."),
        kit.section("Light through glass", box(
            box(*(kit.figure(image(developed(light[::2, 160:1294:2]), width=212, height=172), label=name, code=f'glazed("{name}")')
                  for name, light in zip(GLASSES, panes)), classes="glasses"),
            image(developed(glass), width=904, height=462), classes="glazed"),
            note="A body here stops light and gives it no colour. So this is four lanterns, each with one glass open and the rest shut, and "
                 "their light is added."),
        kit.section("Any shade over any flame", box(
            text(""), *(box(text(name, classes="label"), text(f"radius={radius}", classes="code")) for name, radius in FLAMES.items()),
            *(part for shade in SHADES for part in (
                text(shade, classes="label"),
                *(box(image(developed(cells[shade, radius]), width=297, height=164),
                      text(of_the_cut(shade, radius), classes="caption"), gap=4)
                  for radius in FLAMES.values()))),
            classes="crossing"), code="lantern(shade, radius)",
            note="A wall 1.5 m behind. The shade is what is cut out of the light, the flame is how sharply."),
        kit.columns(
            kit.section("How far", still(booths, 900, 268), row(*(
                box(text(f"{away} m", classes="label"), text(f"{lux:.2f} lux", classes="caption"), flex="1 1 0", align_items="center")
                for away, lux in zip(AWAY, measured)), ),
                note="One lamp in five booths. Near the wall a small hot pool, farther a wide dim one."),
            kit.section("One over the square", kit.chart(
                line(lambda away: 1 / away ** 2, stroke=kit.PALETTE.figure),
                line([(0.39, MOONLIGHT.lux), (2.6, MOONLIGHT.lux)], stroke=kit.PALETTE.ash, stroke_dasharray=(3, 3)),
                dots([*zip(AWAY, measured)], radius=4, fill=kit.PALETTE.warm),
                label("the moon, as strong all the way", 2.6, MOONLIGHT.lux, text_align="right", offset=(0, -10)),
                x=(0.39, 2.6), y=(0, 7), x_ticks={away: f"{away}" for away in AWAY}, height=268),
                text("Lux on the wall, by metres. The dots are read from pictures.", classes="caption")),
            spans=(8, 4)),
        kit.section("Three lanterns make a colour", box(
            box(*(kit.figure(still(lambda name=name: three_lanterns((name,)), 140, 140), label=name) for name in THREE), gap=12),
            kit.figure(still(three_lanterns, 500, 500), label="The three on one screen",
                       caption="A slide is black, with holes as large as there is of one colour. The picture is made of shadows and nothing else."),
            kit.figure(still(lambda: three_lanterns(slides=False, stand=2, lux=2.1, before=group(
                pawn(), cuboid(5, 0.9, 0.7, position=(0, -0.45, 0), material=PLASTER()), position=(0, 0.48, 1.5))), 500, 500),
                       label="No slides, and a chessman before it",
                       caption="Each of its shadows is where one lantern is hidden, in the colour of the other two."),
            box(kit.figure(canvas(original, width=172, height=172), label="The picture",
                           caption="A bow of tartan ribbon, as Sutton took it for Maxwell in 1861: three times in black and white, each through "
                                   "a coloured glass, and each thrown through that glass again."),
                kit.figure(held_to_the_light("Red", 172, 5, 0.42, 0.32), label="The slide for red", caption="It is seen five times as large."), gap=16),
            classes="three")),
        kit.section("Off the wall", kit.comparison(
            painted("#c8352b", False, "The lamp alone", "returned=None", "What faces away from it is black."),
            painted("#c8352b", True, "The wall gives back", 'bounced("#c8352b")', "The ball and its shadow turn red."),
            painted("#2f7fb0", True, "Another paint", 'bounced("#2f7fb0")', "Nothing else is changed."),
            painted(LIMEWASH, True, "Lime", f'bounced("{LIMEWASH}")', f"{lime / red:.0f} times as much light, in no colour.")),
            note="A lit wall is a lamp as large as what is lit of it, in the colour of its paint. Here it is laid on by hand."),
        kit.section("In the air", kit.comparison(
            seen(quarter, "Clear", "haze=0", "Of a beam, its two ends.", pair, haze=0),
            seen(quarter, "Dust", "haze=0.1", "All of its way, and a ray to each star.", pair, haze=0.1),
            seen(quarter, "Smoke", "haze=0.3", "Behind the cone it is dark.", pair, haze=0.3),
            seen(quarter, "Fog", "haze=0.7", "The rays are left, and the wall is going.", pair, haze=0.7)),
            note="Each bit of air on the way sends a little to you, and hides a little of what is behind."),
        kit.columns(
            kit.section("The flame now", kit.numeral(computed(lambda: f"{amber * burning(high())['share']:.0f}"), "lm",
                        caption=f"from the pierced brass. It hangs by {BRASS.cord:.2f} m of cord, and so swings once in "
                                f"{tau * sqrt(BRASS.cord / 9.81):.2f} s, its stars with it.")),
            kit.section("One cause, four words", kit.columns(
                kit.chart(computed(lambda: [(at / 20, flicker(time() + at / 20)) for at in range(-60, 61)]), x=(-3, 3), y=(0, 1), at=0, marked=True,
                          height=132, x_ticks={-3: "3 s ago", 0: "now", 3: "in 3 s"}, y_ticks={0: "low", 1: "high"}),
                kit.table([told("intensity", lambda now: f"{amber * now['share']:.0f} lm"),
                           told("position", lambda now: f"{100 * now['up']:+.1f} cm"),
                           told("scale", lambda now: f"{now['tall']:.1f} : 1"),
                           ("color", *(box(width=34, height=12, margin_left="auto", background=burning(at)["color"]) for at in (0, 1)),
                            box(width=34, height=12, margin_left="auto", background=computed(lambda: burning(high())["color"])))],
                          heads=("", "low", "high", "now")), spans=(7, 5)),
                note="A low flame is dimmer, shorter, redder and lower, so every star on the wall moves up."),
            spans=(4, 8)),
        kit.comparison(seen(quarter, f"{at} s", f"high={flicker(at):.2f}", None, [BRASS], haze=0.1, eye=close, high=flicker(at)) for at in MOMENTS),
        kit.section("One thing changed", kit.comparison(
            seen(third, "Clear air", "haze=0", "The colours are stronger, and nothing is between them.", haze=0),
            seen(third, "Nothing comes back", "returned=None", "Where no lamp reaches, it is black.", returned=None),
            seen(third, "No moon", "lamps=[...]", "The cube loses its cold side.", [lamp for lamp in LAMPS if lamp is not MOONLIGHT]),
            seen(third, "Every flame a point", "radius=0", "All the edges are cut with a knife.",
                 [lamp._replace(radius=0) if lamp is not PAPER else lamp for lamp in LAMPS]),
            seen(third, "Every lamp white", 'color="white"', "As much light from the same places, and the forms go flat.",
                 [lamp._replace(color="#ffffff") for lamp in LAMPS], high=None),
            seen(third, "Exposed for the lamps", "exposure=1 / 10", "The ribs of the paper and the flames, at the cost of the room.", exposure=1 / 10),
            columns=3), note="The same room, made again by the same call."),
        title="Lantern room",
        subtitle="A lantern is a flame and what stands round it. The rest is done by the walls.",
        footer="By hand: the air is 56 thin sheets, what comes off the walls is two flat lamps, and a flame wider than 2 cm in the crossing is 96 "
               "small ones added. The paper globe throws no shadow, since one that did would shut its own flame in.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", width=STAGE[0], height=STAGE[1], flex_shrink=0, overflow="hidden", color=kit.DARK.foreground),
            rule(".name", position="absolute", left=0, top=0, width=160, text_align="center", font_size=11.5, font_weight=700),
            rule(".live", color=kit.DARK.warm),
            rule(".crossing", display="grid", gap=(14, 12), grid_template_columns="112px repeat(4, 297px)", justify_content="space-between"),
            rule(".glazed", display="grid", gap=16, grid_template_columns="440px 904px"),
            rule(".glasses", display="grid", gap=(18, 16), grid_template_columns="212px 212px", align_content="space-between"),
            rule(".three", display="grid", gap=16, grid_template_columns="140px 500px 500px 172px"),
            rule(".caption", font_size=11), rule(".code", font_size=10),
        ])
