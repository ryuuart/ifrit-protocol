"""One dark room and six lamps in it, of which four are lanterns: a flame, and what stands round the flame.

What stands round a flame settles what leaves it. Cut brass throws its cut, enlarged; paper is itself the lamp; a cage
rakes the floor with its wires; a lens sends a cone. The walls do the rest. Every lamp is one row of a list, and of that
row come its body, its light, its place on the plot, its line in the schedule and its name over the picture.

Under the room the light is taken apart: each lamp alone and the sum of them, one body left out of the shadows of one lamp, a lantern of
coloured glass, five shades over four flames, one lamp at five distances, three coloured lanterns whose shadows make a picture, what a
wall gives back, what air shows, and one flame that reaches four words at once. What is said in numbers is read back from pictures that
the sheet takes of itself.

EDIT THESE FIRST, a word or a number each
  LAMPS: a lamp is a row. Its shade, its colour, the light it gives what it is for, how large its flame is and where it hangs.
    One that is told where to shine `to` and how wide a `cone` is a spot. A row more is a lamp more.
  SHADES, FLAMES: what goes round a flame, and how large that is. Any goes over any. A line more is a row or a column more. What each
    shade is made of is in lantern_room.shades, with GLASSES, the four colours of the glass lantern.
  burning(): what one share, from a low flame to a high one, does to a lamp. FLICKER is its two rates.
  SWING: how far a hung lantern swings, in degrees. How long it takes comes of its cord.
  HAZE, SHEETS: how much of what is behind the air of the room hides, and how many sheets stand in for it, far off and near.
  FEW, THIN, COARSE: what the live room makes do with, for the sake of moving. A still has it all.
  RETURNED: the light that comes back off the walls, by hand. LEAK: how much goes through paper, by hand too.
  left_out(body, lamp): which body throws no shadow of which lamp. The bodies are the words of plaster(), the lamps the rows of LAMPS.
  LIME, DADO, PLASTER: what is lit. EXPOSURE, NIGHT: how the picture is taken, and how much light there is from all round.
  WINDOW: where the hole for the moon is, and how large. EYE, DRIFT: where the camera stands, and how far it goes to each side.
  PICTURE: what the three lanterns show. Any drawing goes there, and the bow is in lantern_room.ribbon. SCREEN is how fine its dots are.
"""

import gc
from collections.abc import Callable
from math import atan2, cos, dist, hypot, pi, radians, sin, sqrt, tan, tau
from typing import NamedTuple

import numpy as np

from lantern_room.pictures import EXPOSURE, LUMINANCE, UNIT, coded, developed, linear, luminance, taken
from lantern_room.ribbon import bow
from lantern_room.shades import GLASSES, TIN, caged, canned, glazed, hooded, in_black, louvred, material, papered, pierced, star
from sigil import Frame, Graphics, Session, kit, paths, shapes, sketch, solids, use_frame, use_time
from sigil.color import mix
from sigil.compositor import shader
from sigil.elements import box, canvas, image, row, rule, text
from sigil.fills import turbulence
from sigil.plot import dots, label, line
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import material as worn
from sigil.world import (
    camera, cuboid, cylinder, directional_light, group, lathe, lumens, model, plane, point_light, rect_light, scene, sphere,
    spot_light, texture,
)

NIGHT = 0.004
WIDE, HIGH, BACK, FRONT = 7.6, 3.8, -2.6, 9.4   # the room, in metres. Its front wall is behind the camera
EYE, DRIFT, LOOP = {"position": (0, 1.75, 8.3), "target": (0, 1.55, 0), "fov": "26deg"}, 0.9, 24
HAZE, SHEETS, NEAR = 0.2, (34, 22), 1.68        # the air goes from the back wall to NEAR, and is finer in its last part
FEW, THIN, COARSE = 8, (12, 18), 10             # while it is watched: places each lamp shines from, sheets of air, and how many times those are enlarged
WINDOW = -2.1, 1.35, 1.6, 1.75                  # in the left wall: its far edge, its sill, how wide and how high
SUBJECT = 0, 0.9, 0.1                           # the middle of the plaster, which every lamp is measured to
WIDTH, WICK = 0.018, 0.04                       # half the width of a flame that is seen, and how far under the middle of a lantern its wick is
SWING, FLICKER = 2.2, ((7.3, 2.2), (2.9, 2.6))  # of a flicker, its rates, each with where in its round it begins
LIME, DADO, RAIL = "#b9b2a6", "#6f7a74", 0.95
STAGE = 1360, 700

AMBER, EMBER, ROSE, BLUE, GREEN, MOON, WARM = "#ffa54a", "#ff6420", "#ff6a86", "#4fb4ff", "#6dff7a", "#9fb8ff", "#fff2e0"


# What is lit.

TROWEL = turbulence("black", "white", type="fractalNoise", base_frequency=(0.006, 0.011), num_octaves=4, seed=5)
PLASTER = lambda: material("#d9d5cc", roughness=0.95, specular=0.2)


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


def night(color, bright: float):
    """What is seen through the window: a sky in the moon's light, and bluer than that by as much again."""
    far, sill, wide, high = WINDOW
    return plane(4, 4, position=(-WIDE / 2 - 0.8, sill + high / 2, far + wide / 2), rotation=(0, pi / 2, 0), cast_shadow=False,
                 material=material("black", emissive=coded(linear(color) ** 2), emissive_strength=bright / UNIT))


def fluted(high: float = 0.56, radius: float = 0.23, flutes: int = 16):
    """A length of a fluted column, whose edges are for light from the side."""
    around = np.linspace(0, tau, flutes * 12, endpoint=False)
    out = radius * (1 - 0.13 * np.abs(np.sin(flutes * around / 2)) ** 0.8)
    return solids.extrude(shapes.polygon([*zip(out * np.cos(around), out * np.sin(around))]), high)


AS_IT_IS, CASTS_NONE, TAKES_NONE = {}, {"cast_shadow": False}, {"receive_shadow": False}      # what a body is told of shadows


def plaster(cube=AS_IT_IS, ball=AS_IT_IS, cone=AS_IT_IS, drum=AS_IT_IS, egg=AS_IT_IS):
    """What a drawing school draws from, all of one plaster, on a low round stand. All that differs on it is the light.

    Each of the five is by its name, for what else it is told.
    """
    cast, up = PLASTER(), 0.3
    return group(
        lathe([(0, 0), (1.35, 0), (1.35, up - 0.03), (1.38, up - 0.03), (1.38, up), (0, up)], segments=96,
              material=material("#8f887c", roughness=0.85, specular=0.3)),
        group(cuboid(0.62, 0.62, 0.62, radius=0.008, position=(-0.62, 0.31, -0.12), rotation=(0, 0.5, 0), material=cast, **cube),
              sphere(0.3, position=(0.36, 0.3, 0.5), material=cast, **ball),
              lathe([(0, 0), (0.36, 0), (0, 1.16)], segments=96, position=(0.12, 0, -0.52), material=cast, **cone),
              model(fluted(), position=(0.86, 0.28, -0.16), rotation=(pi / 2, 0, 0), material=cast, **drum),
              model(solids.superellipsoid((0.2, 0.27, 0.2), 2, width_segments=48, height_segments=32), position=(-0.3, 0.2, 0.68),
                    rotation=(0, 0.5, 1.45), material=cast, **egg),
              position=(0, up, 0)),
        position=(0, 0, 0.1))


# The lamps. Lux is what a lamp gives the middle of what it is for, as the eye counts it, with nothing in its way.

class Lamp(NamedTuple):
    name: str
    shade: Callable | None
    color: str
    lux: float
    radius: float                               # of the flame, or of whatever the light leaves from
    at: tuple
    to: tuple | None = None                     # what it is aimed at. One that is not aimed is for the plaster
    cone: float | None = None                   # degrees off its axis, at which the light ends
    soft: float = 0.12                          # how much of the cone its edge takes. Of the moon, how wide that is, in degrees
    hung: bool = False
    seen: float = 0                             # how bright what is seen of it is, in white

    def out(self) -> "Lamp":
        """The same lamp, standing there and not lit."""
        return self._replace(lux=0, seen=0)

    @property
    def behind(self) -> float:
        """How far behind its glass a lens has its light come from, so that the cone is as wide as the glass where it leaves that."""
        return 0.1 / tan(radians(self.cone)) if self.cone else 0

    @property
    def throw(self) -> float:
        return dist(self.at, self.to or SUBJECT)

    @property
    def intensity(self) -> float:
        """What a bare lamp gives, in lumens, that gives as much where this one is aimed."""
        return lumens(self.lux, self.throw + self.behind)

    @property
    def lumens(self) -> float:
        """What leaves this one: of a lamp with a cone, that share of a bare one's light that is in the cone.

        From the whole of it at the inner angle a cone falls to nothing by the square, so its edge has a third of what it would.
        """
        if not self.cone:
            return self.intensity
        inner, outer = (cos(radians(angle)) for angle in (self.cone * (1 - self.soft), self.cone))
        return self.intensity * (1 - inner + (inner - outer) / 3) / 2

    @property
    def cord(self) -> float:
        return HIGH - self.at[1]


LAMPS = [
    Lamp("Pierced brass", pierced, AMBER, 1.1, 0.006, (-1.75, 2.35, -0.7), hung=True, seen=60),
    Lamp("Paper globe", papered, ROSE, 0.23, 0.46, (1.55, 2.4, -1.1), hung=True, seen=3.2),
    Lamp("Storm lantern", caged, BLUE, 0.66, 0.02, (2.45, 0.41, 1.2), seen=24),
    Lamp("Signal lamp", hooded, GREEN, 5.5, 0.03, (-2.3, 1.1, 1.7), to=(2.7, 1.62, -2.6), cone=5, soft=0.3, seen=14),
    Lamp("Moon", None, MOON, 1.5, 0, (-7.0, 6.15, -3), to=SUBJECT, soft=0.5, seen=0.17),
    Lamp("Spot", canned, WARM, 5, 0.03, (0.45, 3.08, 0.35), to=(0.05, 0.6, 0), cone=17, soft=0.42),
]
BRASS, PAPER, STORM, SIGNAL, MOONLIGHT, SPOT = LAMPS


BURNS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let up = 1.0 - uv.y;
    let hot = smoothstep(0.02, 0.4, up) * (1.0 - 0.72 * smoothstep(0.55, 1.0, up));
    return vec4(mix(vec3(0.03, 0.09, 0.5), vec3(1.0), smoothstep(0.02, 0.26, up)) * mix(0.25, 1.0, hot), 1.0);
}
""")                                            # blue at its wick, brightest under its middle and dark again toward its tip


def flicker(time: float) -> float:
    """How high the flame stands, from 0 to 1, by two rates that never come round together, so that it gutters."""
    return 0.5 + 0.25 * sum(sin(rate * time + start) for rate, start in FLICKER)


def burning(high: float) -> dict:
    """What one flame does to four words. A low one is dim, red and short, and since all burn from one wick, its middle is lower."""
    tall = 1.2 + 2 * high
    return {"share": 0.55 + 0.9 * high, "color": mix(EMBER, AMBER, min(1, 0.25 + high)), "up": WIDTH * tall - WICK, "tall": tall}


def now(value):
    """A value as it is, or what a signal holds."""
    return value() if callable(value) else value


def follow(answer: Callable, *by):
    """What a call answers, and where that is by a signal, what it answers from then on."""
    return computed(answer) if any(map(callable, by)) else answer()


def burnt(lamp: Lamp, high) -> dict:
    """What a lamp's light is by how high its flame burns: a number, a signal, or None for one that burns evenly."""
    even = {"share": 1, "color": lamp.color, "up": 0, "tall": 2.2}
    return even if high is None else {word: follow(lambda word=word: burning(now(high))[word], high) for word in even}


def flame(color, radius: float, bright: float, tall=None, up=0.0):
    """What is seen of a flame, which is not what lights: a body that glows gives no light, and stands in none's way.

    It is a drop as many times as high as it is wide as ``tall`` says, and a ball without that.
    """
    said = {"position": (0, up, 0), "cast_shadow": False}
    if tall is None:
        return sphere(radius, material=material("black", emissive=color, emissive_strength=bright / UNIT), **said)
    y = np.linspace(-1, 1, 24)
    drop = [*zip(1.3 * np.sqrt(1 - y ** 2) * (1 - 0.62 * (y + 1) / 2), y)]
    return lathe(drop, segments=32, scale=follow(lambda: (radius, radius * now(tall), radius), tall), **said, material=material(
        "black", emissive=color, emissive_texture=texture(BURNS, 16, 128), emissive_strength=bright / UNIT))


def lit(lamp: Lamp, high=None, shadow_samples=None):
    """A lamp of the list as it stands in its own space: its shade, its flame and its light, which are three things here.

    A colour takes from a light all that it is darker than white, so what is given to the light is as many times more.
    """
    burns = burnt(lamp, high)
    color, share, up = burns["color"], burns["share"], burns["up"]
    given = {"color": color, "intensity": follow(lambda: lamp.intensity * now(share) / luminance(now(color)), share), "radius": lamp.radius,
             "shadows": True, "shadow_samples": shadow_samples}
    if lamp.cone:
        ends, glass = radians(lamp.cone), material("black", emissive=lamp.color, emissive_strength=lamp.seen / UNIT)
        eyes = [] if lamp.shade is canned else [sphere(0.112, scale=(1, 1, 0.5), cast_shadow=False, material=glass),
                                                sphere(0.056, scale=(1, 1, 0.5), position=(0, 0.02, -0.39), cast_shadow=False, material=glass)]
        return [group(*lamp.shade(), cast_shadow=False), *eyes,
                spot_light((0, 0, -lamp.behind), (0, 0, 1), inner_cone_angle=ends * (1 - lamp.soft), outer_cone_angle=ends, **given)]
    if lamp.shade is papered:                   # the paper is what is seen of its flame
        return [*papered(lamp.color, glow=lamp.seen), point_light((0, 0, 0), **given)]
    return [*lamp.shade(), flame(color, WIDTH, lamp.seen, burns["tall"], up), point_light((0, up, 0), **given)]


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


def placed(lamp: Lamp, time=None, high=None, shadow_samples=None):
    """A lamp of the list where it belongs in the room."""
    if lamp.shade is None:
        way = tuple(end - start for start, end in zip(lamp.at, lamp.to))
        return group(directional_light(way, color=lamp.color, intensity=lamp.lux / luminance(lamp.color), angular_size=radians(lamp.soft),
                                       shadows=True, shadow_samples=shadow_samples), night(lamp.color, lamp.seen))
    things = lit(lamp, high, shadow_samples)
    if lamp.hung:
        return hang(lamp, *things, time=time)
    stem = cylinder(0.012, lamp.cord - 0.32, position=(lamp.at[0], HIGH - lamp.cord / 2 + 0.16, lamp.at[2]), material=TIN(),
                    cast_shadow=False) if lamp.shade is canned else None
    return group(group(*things, position=lamp.at, rotation=turned(lamp.at, lamp.to) if lamp.to else (0, 0, 0)), stem)


# Air, and what comes back off a wall. The library has a word for neither.

FACING = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.way * 0.5 + 0.5, 1.0); }"
WAYS = (0.7, 0.35), (-0.35, 0.7), (-0.7, -0.35), (0.35, -0.7)


def air(hides: float, sheets=SHEETS, visible=True, wide: float = WIDE):
    """Air with something in it: clear sheets that face the eye and hide a share between them. Shadows fall on them.

    A sheet is lit by how it faces a lamp, and air is not, so each is told that it faces another way than the one before.
    """
    if not hides:
        return None
    start, turn = BACK + 0.06, 0.9
    made = []
    for count, near, far in ((sheets[0], start, turn), (sheets[1], turn, NEAR)):
        # So little is said by the colour, since a picture has no step as small as what one sheet hides.
        clear = 1, 1, 1, 1 - (1 - hides) ** ((far - near) / (NEAR - start) / count)
        facing = [worn(clear, roughness=1, specular=0, alpha_mode="blend", diffuse_transmission=0.5,
                       normal_texture=texture(shader(FACING, way=(x, y, sqrt(1 - x * x - y * y))), 4, 4)) for x, y in WAYS]
        made += [plane(wide, HIGH, position=(0, HIGH / 2, z), material=facing[at % len(facing)], cast_shadow=False)
                 for at, z in enumerate(np.linspace(near, far, count, endpoint=False))]
    return group(*made, visible=visible)


def bounced(at, to, wide: float, high: float, lux, wall: str, color="#ffffff"):
    """A lit part of a wall as a lamp: as large as that part is, in the wall's colour of the light that falls on it."""
    def back():
        light = linear(wall) * linear(now(color)) / luminance(now(color))
        return light / light.max(), light.max() * now(lux) * wide * high
    return rect_light(at, to, width=wide, height=high, color=follow(lambda: coded(back()[0]), color), intensity=follow(lambda: back()[1], color, lux))


RETURNED = {                                    # a lit wall and a lit floor, each by the lamp that lights it and what that burns with now
    BRASS.name: lambda lux, color: bounced((-WIDE / 2 + 0.02, 1.9, 0.2), (0, 1.2, 0.2), 3, 2.4, follow(lambda: 0.7 * now(lux), lux), LIME, color),
    STORM.name: lambda lux, color: bounced((2.1, 0.02, 1.2), (2.1, 1, 1.2), 2.2, 2.2, follow(lambda: 5.5 * now(lux), lux), "#a59a89", color),
}


def room(lamps=LAMPS, haze: float = HAZE, returned=RETURNED, exposure: float = EXPOSURE, time=None, high=None, eye=EYE, drift=None,
         whole=None, only_air=False, told=AS_IT_IS, **said):
    """The whole room, by any of its lamps, or with ``only_air`` what of their light the air in it sends to the eye.

    ``told`` is what any of the plaster is told besides, by its name: ``{"ball": CASTS_NONE}``.
    ``high`` is how high the flame that gutters stands. ``whole`` is a signal of whether there is the time now for all of the air and
    for even shadows, and without one there is.
    """
    guttering = lambda lamp: high if lamp.name == BRASS.name else None
    x, y, z = eye["position"]
    look = camera((x if drift is None else computed(lambda: x + drift()), y, z), eye["target"], fov=eye["fov"])
    given = {"exposure": UNIT * exposure, "tonemap": "neutral", "background": "#040406", "ambient_intensity": NIGHT, "bloom": 0.05} | said
    if only_air:
        with in_black():
            return scene(*shell(), plaster(**told), *(placed(lamp, time, guttering(lamp), FEW) for lamp in lamps), air(haze, only_air), look,
                         **given | {"background": "black", "ambient_intensity": 0, "bloom": 0})
    back = []
    for lamp in lamps:
        if lamp.name in returned and lamp.lux:
            burns = burnt(lamp, guttering(lamp))
            back.append(returned[lamp.name](follow(lambda lamp=lamp, burns=burns: lamp.lux * now(burns["share"]), burns["share"]), burns["color"]))
    samples = None if whole is None else computed(lambda: 128 if whole() else FEW)
    return scene(*shell(), plaster(**told), *(placed(lamp, time, guttering(lamp), samples) for lamp in lamps), *back,
                 air(haze, visible=True if whole is None else whole), look, **given)


# Pictures that the sheet takes of itself, to be read and added.

def still(made: Callable, width: int, height: int, **placed):
    """What stands still, drawn once by a renderer of its own that is then let go, so that the sheet keeps one for the room alone."""
    @sketch(size=(width, height), pixel_ratio=2)
    def one():
        return made()

    drawn = Session(one).frame(0).draw("device", pixel_ratio=2).image()
    gc.collect()
    return image(drawn, width=width, height=height, **placed)


def by(*lit_by, **said):
    """The room by some of its lamps, to be taken. One that is out still stands there."""
    def made(exposure, **given):
        space = room([lamp if lamp in lit_by else lamp.out() for lamp in LAMPS], high=0.5, exposure=1, **said, **given)
        space.exposure = exposure
        return space
    return made


def one_by_one() -> tuple[list[np.ndarray], np.ndarray, np.ndarray, float]:
    """The room by each lamp alone, by all of them, and the first added up, with how far the last two are apart."""
    *alone, every = taken(660, 340, [*(by(lamp) for lamp in LAMPS), by(*LAMPS)])
    added = sum(alone)
    return alone, every, added, float(np.abs(added - every).mean() / every.mean())


def left_out(body: str, lamp: Lamp, size: tuple, eye: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """One body out of the shadows of one lamp: the room as it is, the room so, what light that let through, and how large a share of the
    lamp's own that is.

    A body says for every lamp at once whether it casts, and a lamp for every body whether its light has shadows. So that lamp is taken
    by itself, once with the body casting none, and the light of the others is added. The body is there in both, and lit as it was where
    it does not shade itself: what casts none casts none on itself either, so the flutes of the drum fill with light.
    """
    others = [each for each in LAMPS if each is not lamp]
    rest, shut, clear = taken(*size, [by(*others, eye=eye), by(lamp, eye=eye), by(lamp, eye=eye, told={body: CASTS_NONE})])
    through = np.maximum(clear - shut, 0)
    return rest + shut, rest + clear, through, float((through @ LUMINANCE).sum() / (clear @ LUMINANCE).sum())


# A lantern of coloured glass, which is as many lanterns as it has colours.

def through_glass() -> tuple[list[np.ndarray], np.ndarray]:
    """The room by the panes of each colour alone, and those pictures added. A body here stops light and gives it no colour, so what
    one lantern of four glasses does is had from four of one glass, at the same place."""
    def by(glass):
        # A glass keeps of a white flame's light what it is brighter than black.
        lamp = Lamp(glass, lambda: glazed(glass), GLASSES[glass], 9 * luminance(GLASSES[glass]), 0.006, (-1.25, 2.3, 1.5), hung=True, seen=30)

        def made(exposure, **given):
            # What the walls give back is laid on as a little light from all round, in the colour of the panes.
            space = room([lamp], haze=0.1, returned={}, exposure=1, **given | {"ambient_intensity": 0.008, "ambient_color": lamp.color})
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
LEAK = 0.16                                     # how much of a flame's light goes through paper. A body lets none through, so it is a lamp more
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
    given = lumens(lux, BEHIND) / luminance(CANDLE)
    through = point_light((0, 0, 0), color=CANDLE, intensity=LEAK * given, radius=0.46) if "Paper" in shade else None
    return group(*SHADES[shade][0](), flame(CANDLE, max(radius, 0.004), 40 if radius < 0.1 else 5), through,
                 point_light(place, color=CANDLE, intensity=given, radius=small, shadows=True))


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

    That is its darkest places against its brightest. Each is a share of what a bare flame of that size gives that place, and of how
    bright the wall is round about there, so that a wall which is only darker toward one side has none. What the lantern itself
    hides is not counted.
    """
    shots = {(shade, radius): taken(*CELL, [lambda **said: before_a_wall(shade, radius, **said)], bloom=0.03,
                                    steps=STEPS if radius > WIDEST and shade != "Nothing" else 1)[0]
             for shade in SHADES for radius in FLAMES.values()}
    beside = np.abs(np.arange(CELL[0]) - CELL[0] / 2) > 127
    away = np.arange(-120, 121)
    bell = np.exp(-0.5 * (away / 48) ** 2)

    def round_about(seen):
        """A picture as it is out of focus, by what is beside the lantern alone."""
        def spread(light):
            for axis in (0, 1):
                light = np.apply_along_axis(np.convolve, axis, light, bell, "full").take(np.arange(120, 120 + light.shape[axis]), axis)
            return light
        return spread(seen * beside) / np.maximum(spread(np.broadcast_to(beside, seen.shape).astype(float)), 1e-9)

    def contrast(shade, radius):
        share = shots[shade, radius].mean(-1) / shots["Nothing", radius].mean(-1)
        low, high = np.percentile(share[:, beside] / round_about(share)[:, beside], (4, 96))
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
                  point_light((x, 0.9, away), color=WARM, intensity=ONE / luminance(WARM), shadows=True)]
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
    """A white screen, and three lanterns side by side behind the camera, each with its slide before its lens.

    The three make a white of as many ``lux``, so each is given what a white lamp would be.
    """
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


def beside_a_wall(wall: str, comes_back: bool = True, **said):
    """A white ball by a wall, under one spot from the side away from the ball's dark half. The wall is what lights that half."""
    lux, x = 3.2, -0.72
    paint = material(wall, roughness=1, specular=0)
    return scene(
        sphere(0.42, position=(0, 0.42, 0), material=PLASTER()),
        plane(3, 2, position=(x, 1, 0.2), rotation=(0, pi / 2, 0), material=paint),
        plane(6, 5, position=(0, 0, 0), rotation=(-pi / 2, 0, 0), material=material("#8f8b84", roughness=0.9, specular=0.2)),
        plane(6, 3, position=(0, 1.5, -1.3), material=material("#55524d", roughness=1, specular=0)),
        spot_light((1.9, 2.1, 1.5), (-0.4, 0.55, 0), color=WARM, intensity=lumens(lux, 3) / luminance(WARM), inner_cone_angle="17deg", outer_cone_angle="24deg",
                   radius=0.02, shadows=True),
        bounced((x + 0.01, 0.75, 0.25), (1, 0.75, 0.25), 1.3, 1.2, 0.7 * lux, wall, WARM) if comes_back else None,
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
        """A name in bold and what is said of it under that, on a bit of paper that keeps what is drawn there from running through them."""
        pen.no_stroke()
        if len(lines) > 1:
            wide = 5.5 * max(len(said) for said, _, _ in lines) + 6
            pen.fill(kit.PALETTE.background)
            pen.rect(at[0] - (3 if align == "left" else wide - 3), at[1] - 11, wide, 13 * len(lines) + 2)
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
        if lamp.hung or lamp is SPOT:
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
        for lamp in LAMPS:                      # as far as each would give 2, 1 and half a lux, were it bare
            if lamp.shade and not lamp.cone:
                for lux in (0.5, 1, 2):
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
        words((place[0] + (unit * max(lamp.radius, 0.12) + 10) * right, place[1] - 1), (lamp.name, 700, None), (f"{lamp.throw:.2f} m" + (" to the wall" if lamp is SIGNAL else " away"), 400, None),
              color=color, align="left" if right > 0 else "right")
    words((left + across + 12, corners[1][1] + 8), ("From above", 700, None), ("Rings are 2, 1 and half", 400, ash), ("a lux from a bare lamp.", 400, ash),
          ("The eye is " + f"{EYE['position'][2] - LOW:.1f} m", 400, ash), ("farther back.", 400, ash))


BARE = {"position": "relative", "padding": 0, "background": "transparent", "border_width": 0}     # a well that is only its pictures
STILL = 1.6                                     # seconds in, at which a still of the page is taken


def by_day():
    """The shades by daylight with no flame in them: three hang from a rail, and three stand."""
    tin, glow = TIN(), 0.3 * UNIT
    # Of the glass lantern all four glasses are seen, so three more are laid over the lead that shuts them.
    glasses = [*glazed("Ruby", glow), *(group(glazed(name, glow)[1], scale=1.025) for name in GLASSES)]
    lens = [sphere(0.112, scale=(1, 1, 0.5), material=material("#1d5a2c", roughness=0.08, clearcoat=1)),
            sphere(0.05, scale=(1, 1, 0.5), position=(0, 0.02, -0.39), material=material("#1d5a2c", roughness=0.08))]
    hung = [(pierced(), 0.66), (papered("#ecc4b4", glow=0), 0.4), (glasses, 0.58)]
    stood = [(louvred(), 0.35, 0), (caged(), 0.4, 0), ([*hooded(), *lens], 1.2, -0.75)]
    return kit.studio(
        *(group(*made, position=(-2.05 + 0.82 * at, 1.56 - top, 0)) for at, (made, top) in enumerate(hung)),
        *(cylinder(0.005, 0.12, position=(-2.05 + 0.82 * at, 1.6, 0), material=tin) for at in range(3)),
        *(group(*made, position=(-1.98 + 0.82 * at, up, 0), rotation=(0, turn, 0)) for at, (made, up, turn) in enumerate(stood, 3)),
        cylinder(0.014, 2.6, position=(-1.27, 1.66, 0), rotation=(0, 0, pi / 2), material=tin),
        *(cylinder(0.014, 1.66, position=(x, 0.83, 0), material=tin) for x in (-2.57, 0.03)),
        *(cylinder(0.12, 0.015, position=(x, 0.008, 0), material=tin) for x in (-2.57, 0.03)),
        camera((-0.05, 3.3, 11), (-0.05, 0.78, 0), fov="15.9deg"), reach=6, floor=0)


BEAM = {"position": (0, 1.75, 8.3), "target": (0.95, 1.2, 0), "fov": "15.5deg"}         # the cone, and where the beam behind it ends
TABLE = {"position": (0.9, 2.6, 5.6), "target": (0, 0.5, 0.1), "fov": "12.6deg"}        # the ball and what stands round it


def each(**changed) -> list[Lamp]:
    """The lamps of the room with a word or two of all of them changed. The paper stays as large as it is."""
    return [lamp._replace(**{word: value for word, value in changed.items() if word != "radius" or lamp is not PAPER}) for lamp in LAMPS]


ACROSS = {"position": (-0.72, 1.75, 6.4), "target": (-0.72, 1.75, -1), "fov": "10deg"}
MARKED = 5, -3                                  # the star that the line is ruled by, by its line and its place in that


def star_on_the_wall(high: float) -> tuple[float, float]:
    """Where the light of that star falls, across and up."""
    hole, flame = star(*MARKED), np.array([0, burning(high)["up"], 0])
    x, y, _ = np.array(BRASS.at) + flame + (hole - flame) * (BACK - BRASS.at[2]) / (hole[2] - flame[2])
    return x, y


def burning_bare(high: float):
    """A flame with no shade round it, on its wick, exposed for what it is and not for what it lights."""
    burns, brass = burning(high), material("#c99046", metallic=1, roughness=0.3)
    return scene(flame(burns["color"], WIDTH, 1.6 * burns["share"], burns["tall"], burns["up"]),
                 cylinder(0.003, 0.014, position=(0, -WICK, 0), material=material("#0a0908")),
                 cylinder(0.03, 0.03, position=(0, -WICK - 0.02, 0), material=brass),
                 point_light((0, burns["up"], 0.03), color=burns["color"], intensity=lumens(4 * burns["share"], 0.1)),
                 camera((0, 0.007, 1), (0, 0.007, 0), orthographic=0.155), exposure=UNIT, tonemap="neutral", background="#0b0a09",
                 ambient_intensity=0.02, bloom=0.12)


@sketch(size=(1440, 7401), capture_at=STILL, pixel_ratio=2)
def lantern_room():
    time = use_time()
    high = computed(lambda: flicker(time()))
    drift = computed(lambda: DRIFT * sin(tau * time() / LOOP))
    # A still may take as long as it needs, and what is watched may not. So the air of the room is all there in the frame of the still,
    # and in every other it is a small picture of fewer sheets, laid over the room as light.
    whole = computed(lambda: abs(time() - STILL) < 1e-6)
    space = room(time=time, high=high, samples=4, drift=drift, whole=whole, position="absolute", inset=0)
    haze = room(time=time, high=high, samples=4, drift=drift, only_air=THIN, position="absolute", left=0, top=0, width=STAGE[0] / COARSE,
                height=STAGE[1] / COARSE, scale=COARSE, transform_origin="0 0", mix_blend_mode="screen")
    veil = box(box(position="absolute", inset=0, background=f"rgb(0 0 0 / {HAZE / 2})"), haze, position="absolute", inset=0,
               display=computed(lambda: "none" if whole() else "block"))
    beside = {BRASS.name: (0, 0.84, 0), PAPER.name: (0, 0.54, 0), STORM.name: (0, 0.76, 0), SIGNAL.name: (0, 0.62, 0), SPOT.name: (0.46, 0.1, 0)}
    names = [(box(text(f"{number}  {lamp.name}", classes=["name", {"live": lamp is BRASS}]), classes="named"),
              tuple(map(sum, zip(lamp.at, beside[lamp.name]))) if lamp.shade else (-1.7, 0.05, 1.05))     # the moon is named in its light
             for number, lamp in enumerate(LAMPS, 1)]

    @use_frame
    def follow_lamps(frame: Frame):
        for name, place in names:
            x, y = space.to_local(*space.project(place)[:2])
            name.translate_x, name.translate_y = x - 80, y - 14

    alone, every, added, apart = one_by_one()
    # A side of a picture that is taken is even, and twice as long as it is shown.
    wide, near = (880, 560), (650, 440)
    notched, whole_disc, shadow, share = left_out("cone", SIGNAL, wide, BEAM)
    on_the_stand, cube_lit, _, _ = left_out("ball", STORM, near, TABLE)
    casting_none, taking_none = taken(*near, [by(*LAMPS, eye=TABLE, told={"ball": says}) for says in (CASTS_NONE, TAKES_NONE)])

    def of_the_cut(shade, radius):
        if shade == "Nothing":
            return "no edge, no contrast"
        return f"edges {100 * edge(shade, radius):.0f} cm wide, contrast {100 * strength[shade, radius]:.0f}%"

    (cells, strength), measured = crossed(), on_the_wall()
    third, quarter = (440, 226), (325, 167)
    panes, glass = through_glass()

    def taken_of(size, lamps=LAMPS, **words):
        return still(lambda: room(lamps, **{"high": 0.7, "samples": 16} | words), *size)

    def seen(size, label, code, caption, lamps=LAMPS, **words):
        return kit.figure(taken_of(size, lamps, **words), label=label, code=code, caption=caption)

    def before_and_after(label, code, caption, eye, lamps=LAMPS, **words):
        """A part of the room as it is, and that part with one thing changed."""
        half = (third[0] - 4) / 2, third[1]
        return kit.figure(kit.well(row(taken_of(half, eye=eye), taken_of(half, lamps, eye=eye, **words), gap=4), **BARE), label=label, code=code, caption=caption)

    def shown(light, label, caption=None, code=None):
        rows, across, _ = light.shape
        return kit.figure(image(developed(light), width="100%", aspect_ratio=across / rows), label=label, code=code, caption=caption)

    def told(word, written):
        return word, *(written(burning(at)) for at in (0, 1)), computed(lambda: written(burning(high())))

    def painted(paint, comes_back, label, code, caption):
        return kit.figure(still(lambda: beside_a_wall(paint, comes_back), 325, 230), label=label, code=code, caption=caption)

    def original(pen):
        pen.scale(pen.width / 1024)
        pen.draw(PICTURE())

    def across(at):
        """The stars by a flame that high, and a line at the height where one of them is when it is half as high."""
        width, tall = 332, 190
        down = tall / 2 - (star_on_the_wall(0.5)[1] - ACROSS["target"][1]) * tall / (2 * (ACROSS["position"][2] - BACK) * tan(radians(5)))
        return kit.figure(kit.well(taken_of((width, tall), [BRASS], haze=0.1, high=at, eye=ACROSS),
                              box(position="absolute", left=0, top=down - 0.5, width="100%", height=1, background="white"),
                                   **BARE), label={0: "Low", 0.5: "Half", 1: "High"}[at], code=f"high={at}")

    pair = [BRASS, SIGNAL]
    low, hot = {"position": (1.4, 1.5, 4.6), "target": (2.5, 0.35, 0.9), "fov": "26deg"}, {"position": (0, 1.75, 8.3), "target": (-1.3, 0.3, 1), "fov": "9deg"}
    return kit.stage(
        box(space, veil, *(name for name, _ in names), classes="room"),
        kit.columns(
            kit.section("The lighting plot", canvas(lambda pen: plan(pen, time(), high()), height=700),
                        note="The same list at one scale: how high each lamp hangs, and how far it is from what it is for."),
            box(kit.section("The schedule", kit.table(
                    [(f"{number}  {lamp.name}", "" if lamp.shade is None else f"{lamp.lumens:.1f}" if lamp.lumens < 10 else f"{lamp.lumens:.0f}",
                      f"{lamp.soft}° wide" if lamp.shade is None else f"{100 * lamp.radius:g} cm", "far" if lamp.shade is None else f"{lamp.throw:.2f} m",
                      f"{lamp.lux:g}", f"{2 * lamp.cone:g}°" if lamp.cone else "") for number, lamp in enumerate(LAMPS, 1)],
                    heads=("Lamp", "lumens", "radius", "throw", "lux", "beam"), marked=0),
                    text("Lux is what gets to the middle of what a lamp is aimed at, with nothing in its way: the wall for the signal lamp and the "
                         "plaster for the others. Lumens are all that leaves it. Both are as the eye counts them, after the colour. A full moon "
                         f"gives about a quarter of a lux, so this one is a stage's, {MOONLIGHT.lux / 0.25:.0f} times that.", classes="caption"),
                    kit.listing(f'Lamp("{BRASS.name}", {BRASS.shade.__name__}, AMBER, lux={BRASS.lux},',
                                f'     radius={BRASS.radius}, at={BRASS.at}, hung={BRASS.hung})',
                                marked=("pierced", "radius"), font_size=10.5)),
                kit.section("What stands round each flame", still(by_day, 440, 262), row(*(
                    box(text(name, classes="code"), text(does, classes="caption", text_align="center"), flex="1 1 0", align_items="center", gap=2)
                    for name, does in (("pierced", "throws its cut"), ("papered", "is the lamp"), ("glazed", "gives colour"), ("louvred", "lays it level"),
                                       ("caged", "throws bars"), ("hooded", "sends a beam")))),
                    note="By day, and none lit."), gap=24),
            spans=(8, 4)),
        kit.section("Light adds", kit.comparison(
            *(shown(light, f"{number}  {lamp.name}") for number, (lamp, light) in enumerate(zip(LAMPS, alone), 1)),
            shown(every, "All six lit"),
            shown(added, "The six pictures, added", f"By this sketch, as light, pixel by pixel. It is {100 * apart:.1f}% off the one beside it."),
            columns=4),
            note="One lamp lit in each, and the others standing there. A shadow is where one is missing, so it has the colour of the rest."),
        kit.section("Left out of a light", kit.comparison(
            shown(notched, "The cone, in the way", "It stands in the beam of the signal lamp. What the lamp sees of it is its tip."),
            shown(whole_disc, "Out of the way of the signal lamp", "The disc is whole, the tip is as green as it was, and every other shadow stands.",
                  'left_out("cone", SIGNAL)'),
            shown(shadow, "What that let through", f"The second less the first, which is the shadow as light: {100 * share:.0f}% of what is seen here of that lamp. The "
                                                   "dim cones in a row are the sheets that stand for air."),
            columns=3), kit.comparison(
            shown(on_the_stand, "The ball, in the way", "It keeps the storm lantern off the cube and the spot off the stand."),
            shown(cube_lit, "Out of the way of one lamp", "The cube has its blue side back. The ball keeps its black foot.", 'left_out("ball", STORM)'),
            shown(casting_none, "Out of the way of all", "It floats, and a star falls where its foot was. A fluted body would lose the shadows in its "
                                                         "flutes too.", "sphere(..., cast_shadow=False)"),
            shown(taking_none, "Nothing in its way", "Not even the walls shade it: the moon comes in through them, and the flame through its brass.",
                  "sphere(..., receive_shadow=False)"),
            columns=4), code="left_out(body, lamp)",
            note="A body is told whether it casts, and not of which lamp. So that lamp is taken alone with the body casting none in it, and its "
                 "light is added to the rest."),
        kit.section("Light through glass", box(
            box(*(kit.figure(image(developed(light[::2, 160:1294:2]), width=212, height=172), label=name, code=f'glazed("{name}")')
                  for name, light in zip(GLASSES, panes)), classes="glasses"),
            image(developed(glass), width=904, height=462), classes="with_glass"),
            note="A body here stops light and gives it no colour. So this is four lanterns, each with one glass open and the rest shut, and "
                 "their light is added."),
        kit.section("Any shade over any flame", box(
            text(""), *(box(text(name, classes="label"), text(f"radius={radius}", classes="code")) for name, radius in FLAMES.items()),
            *(part for shade in SHADES for part in (
                box(text(shade, classes="label"), text(f"Where it is whole it lets {100 * LEAK:.0f}% through: a number given it, and not one that was found.",
                                                       classes="caption") if "Paper" in shade else None, gap=4),
                *(box(image(developed(cells[shade, radius]), width=297, height=164),
                      text(of_the_cut(shade, radius), classes="caption"), gap=4)
                  for radius in FLAMES.values()))),
            classes="crossing"), code="lantern(shade, radius)",
            note="A wall 1.5 m behind. The shade is what is cut out of the light, the flame is how sharply. Contrast is of the cut alone."),
        kit.columns(
            kit.section("How far", still(booths, 900, 268), row(*(
                box(text(f"{away} m", classes="label"), text(f"{lux:.2f} lux", classes="caption"), flex="1 1 0", align_items="center")
                for away, lux in zip(AWAY, measured)), ),
                note="One lamp in five booths. Near the wall a small hot pool, farther a wide dim one."),
            kit.section("One over the square", kit.chart(
                line(lambda away: 1 / away ** 2, stroke=kit.PALETTE.figure),
                line([(0.39, MOONLIGHT.lux), (2.6, MOONLIGHT.lux)], stroke=kit.PALETTE.ash, stroke_dasharray=(3, 3)),
                dots([*zip(AWAY, measured)], radius=4, fill=kit.PALETTE.warm),
                label("the stage's moon, as strong all the way", 2.6, MOONLIGHT.lux, text_align="right", offset=(0, -10)),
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
                       caption="Where one lantern is hidden there is the colour of the other two: cyan, magenta and yellow. Where two are, there is the "
                               "third one's own."),
            box(kit.figure(canvas(original, width=172, height=172), label="The picture",
                           caption="A bow, after the ribbon that Sutton photographed for Maxwell in 1861: three times in black and white, through a red, "
                                   "a green and a blue filter, and each thrown through its filter again."),
                kit.figure(held_to_the_light("Red", 172, 5, 0.42, 0.32), label="The slide for red", caption="It is seen five times as large."), gap=16),
            classes="three")),
        kit.section("Off the wall", kit.comparison(
            painted("#c8352b", False, "The lamp alone", "comes_back=False", "What faces away from it is black."),
            painted("#c8352b", True, "The wall gives back", 'wall="#c8352b"', "The ball and its shadow turn red."),
            painted("#2f7fb0", True, "Another paint", 'wall="#2f7fb0"', "Nothing else is changed."),
            painted(LIMEWASH, True, "Lime", f'wall="{LIMEWASH}"', f"{luminance(LIMEWASH) / luminance('#c8352b'):.0f} times as much light, in no colour.")),
            code="beside_a_wall(wall, comes_back)",
            note="A lit wall is a lamp as large as what is lit of it, in the colour of its paint. Here it is laid on by hand."),
        kit.section("In the air", kit.comparison(
            seen(quarter, "Clear", "haze=0", "Of a beam, its two ends.", pair, haze=0),
            seen(quarter, "Dust", "haze=0.1", "All of its way, and a ray to each star.", pair, haze=0.1),
            seen(quarter, "Smoke", "haze=0.3", "Behind the cone it is dark.", pair, haze=0.3),
            seen(quarter, "Fog", "haze=0.7", "The rays are left, and the wall is going.", pair, haze=0.7)),
            code="room(lamps, haze)",
            note="Each bit of air on the way sends a little to you, and hides a little of what is behind."),
        kit.columns(
            kit.section("The flame now", kit.numeral(computed(lambda: f"{BRASS.lumens * burning(high())['share']:.0f}"), "lm",
                        caption=f"from the pierced brass. It hangs by {BRASS.cord:.2f} m of cord, and so swings once in "
                                f"{tau * sqrt(BRASS.cord / 9.81):.2f} s, its stars with it.")),
            kit.section("One cause, four words", kit.columns(
                kit.chart(computed(lambda: [(at / 20, flicker(time() + at / 20)) for at in range(-60, 61)]), x=(-3, 3), y=(0, 1), at=0, marked=True,
                          height=132, x_ticks={-3: "3 s ago", 0: "now", 3: "in 3 s"}, y_ticks={0: "low", 1: "high"}),
                kit.table([told("intensity", lambda at: f"{BRASS.lumens * at['share']:.0f} lm"),
                           told("position", lambda at: f"{100 * at['up']:+.1f} cm"),
                           told("scale", lambda at: f"{at['tall']:.1f} : 1"),
                           ("color", *(box(width=34, height=12, margin_left="auto", background=burning(at)["color"]) for at in (0, 1)),
                            box(width=34, height=12, margin_left="auto", background=computed(lambda: burning(high())["color"])))],
                          heads=("", "low", "high", "now")), spans=(7, 5)),
                note="A low flame is dimmer, shorter and redder. All burn from one wick, so its middle is lower too."),
            spans=(4, 8)),
        box(*(kit.figure(still(lambda at=at: burning_bare(at), 150, 190), label=f"{name}, with no shade", code=f"burning({at})")
              for at, name in ((0, "Low"), (1, "High"))),
            *map(across, (0, 0.5, 1)), classes="across"),
        text("The light goes from the flame through a hole and on in a straight line, so when the flame goes up its stars go down. The line is where "
             "the middle of one star is by a flame half as high.", classes="caption"),
        kit.section("One thing changed", kit.comparison(
            seen(third, "Clear air", "haze=0", "The colours are stronger, and nothing is between them.", haze=0),
            before_and_after("Nothing comes back", "returned={}", "As it is, and by the lamps alone. What faces away from them is black.", hot, returned={}),
            seen(third, "No moon", "lamps=LAMPS[:4] + LAMPS[5:]", "The cube loses its cold side.", LAMPS[:4] + LAMPS[5:]),
            before_and_after("Every flame a point", "lamps=each(radius=0, soft=0)", "As it is, and with each shadow of a flame cut by a knife.", low, each(radius=0, soft=0)),
            seen(third, "Every lamp white", 'lamps=each(color="#ffffff")', "As much light from the same places, and the forms go flat.",
                 each(color="#ffffff"), high=None),
            seen(third, "Exposed for the lamps", "exposure=1 / 10", "The ribs of the paper and the flames, at the cost of the room.", exposure=1 / 10),
            columns=3), code="room(lamps, haze, returned, exposure)", note="The same room, made again by the same call."),
        title="Lantern room",
        subtitle="A lantern is a flame and what stands round it. The rest is done by the walls.",
        footer=f"By hand: the air is {sum(SHEETS)} thin sheets, and while the page is watched {sum(THIN)} in a picture a tenth as wide. What comes off the "
               f"walls is two flat lamps. A flame wider than 2 cm in the crossing is {STEPS} small ones added. Paper lets no light through here, so the "
               f"globe throws no shadow, and behind the paper that is cut stands a lamp of {LEAK:g} of the flame that throws none. "
               "The hoods of the signal lamp and of the spot throw no shadow of any lamp, since each would shut its own. "
               "A body left out of one lamp is three pictures of the room, so it is not shown moving.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", width=STAGE[0], height=STAGE[1], flex_shrink=0, overflow="hidden", color=kit.DARK.foreground),
            rule(".named", position="absolute", left=0, top=0, width=160, align_items="center"),
            rule(".name", font_size=11.5, font_weight=700, padding=(3, 7), background="rgb(8 8 10 / 0.72)"),
            rule(".live", color=kit.DARK.warm),
            rule(".crossing", display="grid", gap=(14, 12), grid_template_columns="112px repeat(4, 297px)", justify_content="space-between"),
            rule(".with_glass", display="grid", gap=16, grid_template_columns="440px 904px"),
            rule(".glasses", display="grid", gap=(18, 16), grid_template_columns="212px 212px", align_content="space-between"),
            rule(".three", display="grid", gap=16, grid_template_columns="140px 500px 500px 172px"),
            rule(".across", display="grid", gap=16, grid_template_columns="150px 150px 332px 332px 332px"),
            rule(".caption", font_size=11), rule(".code", font_size=10),
        ])
