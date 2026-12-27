"""Whole places put round a set, each on one sheet: a dried lake, a room, a yard, dusk on a quay, a street at night, a studio.

What surrounds a scene is one sheet, twice as wide as it is high: across it is
the way round, with straight ahead in the middle, and down it the way from
straight up to straight down. It is light, and not a picture of light, so what
a sheet can hold of a sun decides what stands there. Each place here is worked
out from what is in it, wall by wall and lamp by lamp, as amounts of light. A
place's sun or street lamp is too small and too bright for 256 levels, so it is
taken off its sheet and given to the scene as a lamp of the same bearing, width
and colour.

At the head seven things and a colour chart stand on the lake bed, the sheet
that is round them is read, and one number says what is lost if the sun is left
on it. Then any place is put over any surface; a sheet is made by whatever
draws, and from pictures of other shapes; white is made to stand for more and
more light; the ground is laid, a step at a time, until a thing can throw its
shadow on it; metal is made rougher; and each word is said of a place with
three values and read back from pixels.

EDIT THESE FIRST, a word or a number each
  PLACES       any of them goes in any call below: ``the_set(PLACES["Room"]())``. ``CARDS`` is the studio's, a line for each panel.
  THINGS       in environment_maps/things.py: a name, a form, a line. One more has a column in every place.
  WHITES       how much light white is made to stand for, a picture each.
  STANDS       where each thing is on the lake bed. EYE: where it is seen from.
  MAKERS, OWN, SHEETS, DIALS: a line more or less, and the rows space themselves.
  SUN, POSTS, WINDOWS, QUAY in environment_maps/places.py: where the light comes from. The sheet, the lamp and the shadow follow.
  REST, ROUND  how many seconds the lake stands, and how many it takes to go round.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from math import atan, ceil, log2, pi, radians
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Image, io, kit, on_mount, shapes, sketch, use_time
from sigil.elements import box, canvas, column, row, rule, text
from sigil.kit import LightPanel
from sigil.motion import smoothstep
from sigil.plot import axis, label, plot, rules
from sigil.signals import computed, signal
from sigil.world import Mesh, camera, directional_light, environment, group, material, model, plane, scene, texture

from environment_maps import places
from environment_maps.forms import (CROSS, FACES, ROW, TALL, VIEWS, angular, as_a_metal_blurs, cube, from_angular, grounded, laid_out, mixed,
                                    photographed, soft, unwrapped)
from environment_maps.light import (LUMINANCE, all_round, coded, curved, on_a_face, share_of_sphere, smaller, straightened, ways)
from environment_maps.makers import HIGH, STUDIO, WIDE, array, clouds, hall, page, pen, poster, program, sheet_of, still, tree
from environment_maps.places import DUSK, LAKE, NIGHT, ROOM, SUN, TRIPOD, UP, YARD, Lamp, Place
from environment_maps.things import (APART, BALL, CHROME, GREY, ROUND as RADIUS, THINGS, Thing, ball, chart, places_in_a_row, shade,
                                     shade_on_the_ground, stood)

CANDELA = 998                                   # of a square metre that shows as white where the exposure is 1
REST, ROUND = 4, 24
RED = kit.DARK.warm


# A place, as a scene takes it.

@dataclass(frozen=True, eq=False)
class Setting:
    """What a scene is given of a place: its sheet, the light it was drawn from, its lamps, and the ground laid from it."""

    name: str
    sheet: object                               # a drawing, as it is handed over
    light: np.ndarray
    white: float
    lit: tuple = ()                             # each lamp, and what it brings to a face square to it
    turn: float = 0                             # degrees
    is_lit: bool = False                        # whether its ground is a colour that waits for light, and takes a lamp's shadow
    given: Callable | None = None               # what makes its lamps, where they are lights of a scene already
    around: object = None                       # surroundings that are made already

    def surroundings(self, strength=1.0, turn=None, **said):
        if self.around is not None:
            return self.around
        turned = radians(self.turn) if turn is None else turn
        return environment(texture(self.sheet, WIDE, HIGH), intensity=CANDELA * self.white * strength, rotation=turned, **said)

    def turned_with_it(self, *bodies, turn=None):
        """What goes round as the sheet does: the ground, and the lamps."""
        turned = radians(self.turn) if turn is None else turn
        return group(*bodies, *map(lamp_of, self.lit), rotation=(0, turned, 0))

    @cached_property
    def ground_light(self) -> np.ndarray:
        """How much light falls on the ground, of the sheet and of the lamps."""
        return on_a_face(self.light, UP) + sum((brings * max(lamp.way[1], 0) for lamp, brings in self.lit), np.zeros(3))

    @cached_property
    def shown(self) -> Image:
        """The sheet as light as a picture of it is, for the page."""
        return io.image(coded(smaller(self.light, WIDE), 1.5))

    @cached_property
    def lower_half(self) -> Image:
        """The ground as it was seen, or, where it is lit, as the colour that comes to that in the light that falls on it."""
        low = self.light[len(self.light) // 2:]
        return io.image(coded(low * pi / self.ground_light, 1) if self.is_lit else coded(low, self.white))


def lamp_of(lit: tuple[Lamp, np.ndarray]):
    """The light of a sun or a street lamp, from where it stands on the sheet and as wide."""
    lamp, brings = lit
    most = float(brings.max())
    red, green, blue = np.round(255 * curved(brings / most))
    return directional_light(
        tuple(-part for part in lamp.way),
        color=f"rgb({red} {green} {blue})",
        intensity=CANDELA * most,
        angular_size=radians(lamp.wide), shadows=True)


@lru_cache
def setting(place: Place, turn: float | None = None, white: float | None = None) -> Setting:
    white = white or place.white
    return Setting(place.name, io.image(coded(place.light, white)), place.light, white, place.lit, place.turn if turn is None else turn,
                   is_lit=place is LAKE)


def drawn(sheet, name="", white=1.0, turn=0.0) -> Setting:
    """Any drawing as a place. How much light it has is read from its pixels."""
    return Setting(name, sheet, straightened(io.to_array(sheet_of(sheet))[..., :3] / 255) * white, white, turn=turn)


# A cove of cards and strips round a black room, as things are photographed for a catalogue.
CARDS = {
    "Key": LightPanel("-52deg", "34deg", 5, 2.6, 2.0, "#fff6ea", 2300, shadows=True),
    "Edge": LightPanel("68deg", "14deg", 5, 0.5, 4.4, "#e9f1ff", 800),
    "Back": LightPanel("-150deg", "24deg", 5, 0.7, 3.4, "#ffffff", 700),
    "Top": LightPanel("172deg", "66deg", 5, 5.0, 1.0, "#ffffff", 650, shadows=True),
}
PAPER = "#b9b4aa"


def studio(panels=CARDS) -> Setting:
    around = kit.studio_surroundings(panels, ground=PAPER)
    made = drawn(around.texture.source, "Cards", around.intensity / CANDELA)
    return replace(made, given=lambda: kit.studio_lamps(panels, reach=1.4), around=around)


PLACES = {"Lake": lambda: setting(LAKE), "Room": lambda: setting(ROOM), "Yard": lambda: setting(YARD),
          "Dusk": lambda: setting(DUSK), "Night": lambda: setting(NIGHT), "Cards": studio}
SAID = {"Lake": "A dried lake, and a sun 24° up", "Room": "Two windows, and what the walls send on", "Yard": "Cloud, over wet asphalt",
        "Dusk": "The sun has gone, over a quay", "Night": "Lamps, and a wet street whose shine is laid flat with it",
        "Cards": "Four panels, by sigil.kit"}


# The ground, laid from the lower half of a sheet.

def laid(across, down):
    """Where the way to a place of the sheet's lower half meets the ground, for a tripod as high as the middle of the sheet was."""
    steep = pi / 2 * (0.0006 + 0.9994 * down)
    away = TRIPOD / np.tan(steep)
    return away * np.sin(2 * pi * (across - 0.5)), 0, -away * np.cos(2 * pi * (across - 0.5))


def surface(through: Callable, columns: int, rows: int, facing=None) -> Mesh:
    """A surface through a place for each part of a drawing, all of them asked for at once: across it and down it, from 0 to 1."""
    across, down = np.meshgrid(np.linspace(0, 1, columns + 1), np.linspace(0, 1, rows + 1))
    points = np.stack(np.broadcast_arrays(*through(across, down)), -1)
    return Mesh.grid(points.tolist(), None if facing is None else [[facing] * (columns + 1)] * (rows + 1))


GROUND = surface(laid, 128, 128, facing=UP)


def dull(drawing):
    """A ground that waits for light. One that is fully rough is not evenly dull: it is lighter to who looks along it, and this is nearly even."""
    return material(color_texture=drawing, roughness=0.42, specular=0, double_sided=True)


def glowing(drawing, white: float):
    """A ground that was seen, and so is lit already: as light of its own, of which ``white`` is the most."""
    return material("black", roughness=1, specular=0, emissive="white", emissive_texture=drawing, emissive_strength=white, double_sided=True)


def ground_of(at: Setting):
    if at.given is not None:
        return plane(60, 60, rotation=(-pi / 2, 0, 0), material=material(PAPER, roughness=1, specular=0))
    return model(GROUND, material=dull(at.lower_half) if at.is_lit else glowing(at.lower_half, at.white), cast_shadow=False)


# The set.

def standing(at: Setting, things: list[Thing], stands: list, view, *, ground=True, shaded=True, turn=None, strength=1.0, said=None, **stated):
    """Some things in a place, on its ground, under its lamps, in the shade that they keep from one another's feet."""
    around = at.surroundings(strength, turn, **(said or {}))
    return scene(*stood(things, stands), *(at.given() if at.given else ()), at.turned_with_it(ground_of(at) if ground else None, turn=turn),
                 shade_on_the_ground(shade(at.light, at.lit, things, stands, radians(at.turn), casts=at.is_lit or not ground))
                 if ground and shaded and at.given is None else None,
                 view, **{"environment": around, "background": around, "tonemap": "neutral", **stated})


STRIP = 950, 162                                # one row of the set
AWAY = 6                                        # metres from the set to where it is seen from


def seen_from(wide: float, shape: float, high=0.62, away=AWAY, middle=0.115):
    """A camera far off that has so many metres across in a picture so many times as wide as it is high."""
    return camera((0, high, away), (0, middle, 0), fov=2 * atan(wide / shape / 2 / away))


def the_set(at: Setting, things=THINGS, height=STRIP[1], shape=STRIP[0] / STRIP[1], room=0.0, **stated):
    """Things in a row, each over the middle of a column of its own."""
    return standing(at, things, places_in_a_row(len(things)), seen_from(APART * (len(things) + room), shape), height=height, **stated)


# How it is read.

def agreement(first, other) -> str:
    """How far one sheet is from another, pixel by pixel."""
    apart = io.difference(first, other)
    return "the same in every pixel" if not apart.differing else f"{apart.differing:,} pixels apart, by {apart.widest} of 255"


SMALL = 160                                     # pixels across the picture that the light on a ball is read from
UNDER = 1 / 8                                   # how much darker it is taken, so that nothing is past white


def light_in(picture: Image) -> np.ndarray:
    return straightened(io.to_array(picture)[..., :3] / 255) @ LUMINANCE


@lru_cache
def on_a_ball() -> tuple[np.ndarray, np.ndarray]:
    """Which pixels of the small picture are of the ball, and which way it faces in each."""
    x, y = np.meshgrid(*[(np.arange(SMALL) + 0.5) / SMALL * 2 - 1] * 2)
    within = np.hypot(x, y) < 0.97
    return within, np.stack([x, -y, np.sqrt(np.clip(1 - x * x - y * y, 0, 1))], -1)[within]


def light_to_shade(light: np.ndarray) -> float:
    return float(np.percentile(light, 98) / max(np.percentile(light, 2), 1e-6))


def read_ball(at: Setting, **said) -> float:
    """How many times as light a grey ball is on its light side as on its dark one, read from a picture of it."""
    picture = still(lambda: scene(model(BALL, material=GREY), *(at.given() if at.given else ()), at.turned_with_it(),
                                  camera((0, 0, 4), orthographic=2 * RADIUS), environment=at.surroundings(**said), tonemap="none",
                                  exposure=UNDER, width=SMALL, height=SMALL), SMALL, SMALL)
    return light_to_shade(light_in(picture)[on_a_ball()[0]])


def reckoned_ball(at: Setting) -> float:
    """The same, worked out from the light of the place itself."""
    faces = on_a_ball()[1][::7] @ np.array([[np.cos(radians(at.turn)), 0, np.sin(radians(at.turn))], [0, 1, 0],
                                       [-np.sin(radians(at.turn)), 0, np.cos(radians(at.turn))]])
    falls = on_a_face(at.light, faces) @ LUMINANCE
    for lamp, brings in at.lit:
        falls = falls + np.clip(faces @ np.array(lamp.way), 0, None) * float(brings @ LUMINANCE)
    return light_to_shade(falls)


def range_of(at: Setting) -> float:
    """How many stops lie between the darkest and the brightest there is, where a stop is twice the light."""
    light = at.light @ LUMINANCE
    most = max([float(light.max()), *(float(brings @ LUMINANCE) / lamp.covers for lamp, brings in at.lit)])
    return log2(most / max(float(np.percentile(light, 0.5)), 1e-4))


def in_a_hundredth(at: Setting) -> float:
    """How much of all the light comes from the brightest hundredth of what is round."""
    covers = share_of_sphere(at.light.shape[1], at.light.shape[0]).ravel()
    gives = (at.light @ LUMINANCE).ravel() * covers
    order = np.argsort(-(at.light @ LUMINANCE).ravel())
    first = np.searchsorted(np.cumsum(covers[order]), 4 * pi / 100)
    lamps = sum(float(brings @ LUMINANCE) for _, brings in at.lit)
    return (gives[order[:first]].sum() + lamps) / (gives.sum() + lamps)


# What a mirror sees, asked of the scene.

SHARES = 0.25, 0.5, 0.75, 1                     # how far from the middle of the mirror to its edge each ring goes


class Reading(NamedTuple):
    rings: list = []                            # each as places in the picture, and as the ways the mirror sends them on
    within: tuple = (0,) * len(SHARES)          # how much of all that is round the set each has in it


def solid_angle(a, b, c):
    """How much of all that is round a point lies between three ways from it, out of four pi."""
    return 2 * np.arctan2(np.abs(np.sum(a * np.cross(b, c), -1)), 1 + np.sum(a * b + b * c + c * a, -1))


def read(space, body, middle) -> Reading:
    """What a body mirrors, asked of the scene: which way it faces wherever it is seen. It may be of any shape."""
    middle = np.array(space.project(middle)[:2])

    def sent(place):
        met = space.raycast(*place)[:1]
        if not met or met[0].body is not body:
            return None
        way, facing = np.array(space.ray(*place).direction), np.array(met[0].normal)
        return way - 2 * way @ facing * facing

    shares = np.unique([*SHARES, *np.sin(np.linspace(0, pi / 2, 14))])
    rays = []                                   # from the middle outward, each to the edge there
    for angle in np.linspace(0, 2 * pi, 73):
        way, on, off = np.array([np.cos(angle), np.sin(angle)]), 0, max(space.computed_style.width, 1)
        for _ in range(18):
            between = (on + off) / 2
            on, off = (on, between) if sent(middle + between * way) is None else (between, off)
        rays.append([(middle + share * on * way, sent(middle + share * on * way)) for share in shares])
    found = np.array([[place for place, _ in ray] for ray in rays])
    sends = np.array([[(np.nan,) * 3 if way is None else way for _, way in ray] for ray in rays], float)

    # A body is met on flat faces, so each way is evened with those on either side of it.
    sends[:-1] = sum(np.roll(sends[:-1], by, axis=0) for by in (-1, 0, 1))
    sends[-1] = sends[0]
    sends /= np.linalg.norm(sends, axis=-1, keepdims=True)
    # What lies between four places next to one another sends on a piece of the sky, of two triangles.
    a, b, c, d = sends[:-1, :-1], sends[1:, :-1], sends[1:, 1:], sends[:-1, 1:]
    within = np.cumsum(np.nansum(solid_angle(a, b, c) + solid_angle(a, c, d), axis=0)) / (4 * pi)
    # At its very edge a facet sends on far more than it should, so that ring is evened further.
    sends[:-1, -1] = sum(np.roll(sends[:-1, -1], by, axis=0) for by in range(-3, 4))
    sends[-1, -1] = sends[0, -1]
    sends[:, -1] /= np.linalg.norm(sends[:, -1], axis=-1, keepdims=True)
    at = np.searchsorted(shares, SHARES)
    return Reading([(found[:, each] - space.to_global(0, 0), sends[:, each]) for each in at], tuple(within[at - 1]))


# The stage: the lake, drawn as close as it is looked at.

STAGE = 1360, 640
EYE = {"position": (0.03, 0.36, 1.62), "target": (0.03, 0.125, 0), "fov": "34deg"}
STANDS = [(-0.56, 0.20), (-0.38, -0.22), (-0.11, 0.18), (0.16, -0.20), (0.37, 0.22), (0.65, -0.18), (0.73, 0.22)]
CHART = (-1.0, 0, -0.26)
NEAR = 1.7                                      # metres from the middle to where the ground that is drawn from above ends
SKY = 20                                        # degrees over the horizon that the sky is drawn close


def goes_round():
    """How far the lake has turned by now, in degrees to the left."""
    time = use_time()
    return computed(lambda: 360 * float(smoothstep(0, 1, (time() % (REST + ROUND) - REST) / ROUND)))


def close_ground():
    """The lake bed from straight above, and which way it leans: each plate has a rim that catches the sun."""
    across = 2560
    x, z = np.meshgrid(*[np.float32(2 * NEAR) * ((np.arange(across, dtype=np.float32) + 0.5) / across - 0.5)] * 2)
    cracks = places.plates(3.2 * x, 3.2 * z)
    high = 0.009 * places.rise(x, z, cracks[0])
    step = 2 * NEAR / across
    along_z, along_x = np.gradient(high, step)
    lean = np.stack([-along_x, along_z, np.ones_like(high)], -1)
    lean /= np.linalg.norm(lean, axis=-1, keepdims=True)
    seen = dull(io.image(coded(places.bed(x, z, 0.5, cracks), 1)))
    return plane(2 * NEAR, 2 * NEAR, rotation=(-pi / 2, 0, 0), cast_shadow=False,
                 material=replace(seen, normal_texture=io.image(np.round(127.5 * lean + 127.5).astype(np.uint8))))


def far_ground():
    """The rest of it, out to the hills, drawn as finely as it is seen from the camera's height."""
    low, high = atan(EYE["position"][1] / NEAR) * 1.12, 0.0004

    def away(down):
        return EYE["position"][1] / np.tan(high + (low - high) * down)

    def through(across, down):
        return away(down) * np.sin(2 * pi * (across - 0.5)), -0.004, -away(down) * np.cos(2 * pi * (across - 0.5))

    wide, rows = 6144, 640
    far = away((np.arange(rows, dtype=np.float32) + 0.5) / rows)[:, None]
    level = ways(2 * pi * ((np.arange(wide) + 0.5) / wide - 0.5), np.float32(pi / 2))
    x, z = far * level[..., 0], far * level[..., 2]
    haze = np.exp(-far / 320)[..., None]
    color = places.bed(x, z, np.broadcast_to(far, x.shape)) * haze + places.color(0.36, 0.33, 0.31) * pi / places.desert_day() * (1 - haze)
    return model(surface(through, 192, 64, facing=UP), material=dull(io.image(coded(color, 1))), cast_shadow=False)


def close_sky():
    """The sky over the horizon, on a band that goes round far off. What is shown behind a scene is no finer than its mirrors need."""
    wide, rows = 8192, 720
    top, foot = pi / 2 - radians(SKY), pi / 2 + 0.002
    seen = ways(2 * pi * ((np.arange(wide) + 0.5) / wide - 0.5), (top + (foot - top) * (np.arange(rows) + 0.5) / rows)[:, None])

    def through(across, down):
        return np.moveaxis(980 * ways(2 * pi * (across - 0.5), top + (foot - top) * down), -1, 0)
    light = LAKE.seen(seen) * LAKE.level
    return model(surface(through, 192, 12), material=glowing(io.image(coded(light, 2)), 2), cast_shadow=False)


def the_stage(turned):
    """The seven things and a chart. The sheet, the sky, the ground, the sun and so every shadow turn by one value."""
    turn = computed(lambda: radians(turned()))
    at = setting(LAKE)
    around = at.surroundings(turn=turn)
    return scene(*stood(THINGS, STANDS), group(chart(), position=CHART, rotation=(0, radians(22), 0)),
                 at.turned_with_it(close_sky(), close_ground(), far_ground(), turn=turn),
                 shade_on_the_ground(shade(np.repeat(at.light.mean(1, keepdims=True), at.light.shape[1], 1), at.lit, THINGS, STANDS, casts=True)),
                 camera(**EYE), environment=around, background=around, tonemap="neutral", exposure=1.5, samples=16, height=STAGE[1])


def on_the_sheet(way, turned: float) -> tuple[float, float]:
    """The place on the sheet, as shares of it, of a way in the scene."""
    x, y, z = way
    return float(np.arctan2(x, -z)) / (2 * pi) + 0.5 + turned / 360, float(np.arccos(np.clip(y, -1, 1))) / pi


def round_the_picture(steps: int = 12):
    """Points along the edge of the large picture, once round it."""
    wide, high = STAGE
    corners = (1, 1), (wide - 1, 1), (wide - 1, high - 1), (1, high - 1), (1, 1)
    return [(x + (to_x - x) * at / steps, y + (to_y - y) * at / steps)
            for (x, y), (to_x, to_y) in zip(corners, corners[1:]) for at in range(steps)]


def line(pen_: Graphics, points, color=RED, wide=1.5):
    pen_.no_fill()
    pen_.stroke(color)
    pen_.stroke_width(wide)
    pen_.polygon(points, closed=False)
    pen_.no_stroke()


def the_sheet(pen_: Graphics, turned: float, reading: Reading, view: list):
    """The sheet of the lake, whole: in red what each ring of the mirror goes round and where the sun is, in white what the stage shows."""
    wide, high = pen_.width, pen_.width / 2
    pen_.image(setting(LAKE, white=1.3).sheet, 0, 0, wide, high)
    pen_.text_style(font_family=kit.SANS, font_size=12, font_weight=700)
    with pen_.layer(clip=shapes.xywh(0, 0, wide, high)):
        for share, (_, ways_) in zip(SHARES, reading.rings):
            x, y, z = ways_[~np.isnan(ways_[:, 0])].T
            across, down = wide * (0.5 + np.unwrap(np.arctan2(x, -z)) / (2 * pi) + turned / 360), high * np.arccos(y) / pi
            for once_round in range(-2, 3):
                line(pen_, np.stack([across + once_round * wide, down], -1))
            across = across % wide
            at = np.argmax(across) if share == 1 else np.argmin(np.abs(down - 0.60 * high) + wide * (across > wide / 2))
            pen_.fill("white")
            pen_.text(f"{share:g}", across[at] + 8, down[at] + 4)
        if view:
            points = np.array([on_the_sheet(way, turned) for way in view])
            points[:, 0] = np.unwrap(points[:, 0], period=1)
            for once_round in range(-1, 2):
                line(pen_, (points + (once_round, 0)) * (wide, high), "white", 1.5)
            left, foot = points[:, 0].min() % 1, points[:, 1].max()
            pen_.fill("white")
            pen_.text("The picture above", wide * left, high * foot + 16)
        x, y = wide * (SUN.round / 360 + 0.5), high * (0.5 - SUN.up / 180)
        for dx, dy in ((9, 0), (0, 9)):
            line(pen_, [(x - 2 * dx, y - 2 * dy), (x - dx, y - dy)], wide=2)
            line(pen_, [(x + dx, y + dy), (x + 2 * dx, y + 2 * dy)], wide=2)
        pen_.fill("white")
        pen_.text("The sun, taken out", x + 24, y + 4)
    pen_.text_style(font_family=kit.SANS, font_size=12, font_weight=400)
    pen_.fill(kit.PALETTE.ash)
    for quarter, name in enumerate(("behind", "left", "ahead", "right")):
        x = (quarter / 4 + turned / 360) % 1
        for x in (0, 1) if x == 0 else (x,):
            pen_.text_align("left" if x == 0 else "right" if x == 1 else "center")
            pen_.text(name, wide * x, high + 18)


def whole(drawing, wide=WIDE, high=HIGH, centered=False):
    """A drawing of a known size, all of it, as large as there is room for."""
    def show(pen_: Graphics):
        with pen_.layer():
            size = min(pen_.width / wide, pen_.height / high)
            pen_.translate((pen_.width - size * wide) / 2, (pen_.height - size * high) / 2 if centered else 0)
            pen_.scale(size)
            pen_.image(drawing, 0, 0, wide, high)
    return show


def panorama(drawing, **said):
    return canvas(whole(drawing), **{"width": "100%", "aspect_ratio": "2", **said})


def figures(*pairs):
    """Small lines of a word and what was read."""
    return box(*(row(text(word), text(value, classes="value"), justify_content="space-between") for word, value in pairs), classes="figures")


# 1. Any place over any surface.

def crossing():
    names = kit.comparison(*(column(text(thing.name, classes="label"), text(thing.told, classes="caption"), gap=2, padding=(0, 8, 0, 0))
                             for thing in THINGS), gap=0)
    rows = [box(), box(), names]
    for name, make in PLACES.items():
        at = make()
        rows += [
            column(panorama(at.shown), text(f'the_set(PLACES["{name}"]())', classes="code")),
            column(text(name, classes="label"), text(SAID[name], classes="caption"), figures(
                ("Stops, dark to bright", f"{range_of(at):.1f}"), ("The brightest 1% gives", f"{in_a_hundredth(at):.0%}"),
                ("Light to shade, read", f"{read_ball(at):.1f} : 1"), ("by its sheet alone" if at.given else "worked out", f"{reckoned_ball(at):.1f} : 1")), gap=3),
            the_set(at)]
    return box(*rows, classes="crossing")


# 2. How a sheet is made.

class Maker(NamedTuple):
    name: str
    call: Callable
    remark: str
    white: float = 1.6                          # what white stands for on it
    around: Callable | None = None              # the place, where more is known of it than its sheet


MAKERS = [
    Maker("A pen", lambda: pen(STUDIO), "A gradient and seven rectangles."),
    Maker("A page of HTML", lambda: page(STUDIO), "An element for each, and CSS."),
    Maker("A tree of elements", lambda: tree(STUDIO), "The same boxes, laid out here."),
    Maker("A program", lambda: program(STUDIO), "Asked for each place's colour."),
    Maker("An array", lambda: array(STUDIO), "Numbers worked out by NumPy."),
]
ONE_CARD = {name: LightPanel("-60deg", up, 5, 2.4, 1.5, illuminance=lux)
            for name, up, lux in (("Level", "0deg", 1500), ("Raised", "45deg", 1500), ("Overhead", "80deg", 1500))}


def cards(panels):
    """A list of panels as sigil.kit draws them on a sheet."""
    return kit.studio_surroundings(panels).texture.source


OWN = [
    Maker("Lines and arches", lambda: hall(), "A pen, for a place that is ruled.", 3.0),
    Maker("Type", lambda: poster(), "A page, for words. A mirror has them the other way round."),
    Maker("What moves", lambda: clouds(time()), "A program, asked anew in every picture. The cloud goes by.", 2.0),
    Maker("What is worked out", lambda: setting(LAKE).shown, "An array, for light that has a cause.", around=lambda: setting(LAKE)),
    Maker("A list of panels", lambda: cards(ONE_CARD),
          "One card at 0°, 45° and 80° up. Straight in the room, it bends on the sheet."),
]
FEW = [THINGS[0], THINGS[2], THINGS[4]]


def few(at: Setting, height=166, **stated):
    return the_set(at, FEW, height=height, shape=1.5, room=0.15, **stated)


def makers():
    first = sheet_of(MAKERS[0].call())
    one = [kit.figure(panorama(sheet), label=maker.name, code=kit.source(maker.call),
                      caption=maker.remark if maker is MAKERS[0] else f"{maker.remark} Beside the pen's: {agreement(first, sheet_of(sheet))}.")
           for maker in MAKERS for sheet in (maker.call(),)]
    seconds = use_time()
    own = []
    for maker in OWN:
        # A maker that is a function of the time is asked for its sheet again as that goes on. The ground and the shade are of its first.
        moves = "time" in maker.call.__code__.co_names
        sheet = clouds() if moves else maker.call()
        picture = canvas(lambda pen_: whole(clouds(seconds()))(pen_), width="100%", aspect_ratio="2") if moves else panorama(sheet)
        at = maker.around() if maker.around else drawn(sheet, white=maker.white, turn=25)
        goes = computed(lambda white=maker.white: environment(texture(clouds(seconds()), WIDE, HIGH), intensity=CANDELA * white,
                                                              rotation="25deg")) if moves else None
        own.append(kit.figure(picture, few(replace(at, around=goes)), label=maker.name, code=kit.source(maker.call), caption=maker.remark))
    return (kit.columns(kit.comparison(*one), kit.figure(few(drawn(MAKERS[0].call(), white=3.2, turn=-20), height=150), label="In all five",
                                                         caption="The set has one sheet, whoever drew it."), spans=(10, 2)),
            kit.section("What each is good for", kit.comparison(*own), minor=True,
                        note="Whatever draws makes a sheet, so take the maker that the place asks for."))


# 3. Pictures of another shape.

class Sheet(NamedTuple):
    name: str
    given: Callable
    call: Callable
    remark: str
    white: float = 1.6


SHEETS = [
    Sheet("Six faces in a row", lambda: laid_out(FACES, ROW), lambda given: cube(given),
          "Each names the way it is seen in, and its bar has a height of its own."),
    Sheet("The six in a cross", lambda: laid_out(FACES, CROSS), lambda given: cube(given), "Folded otherwise, and told by its shape."),
    Sheet("Another scene", lambda: laid_out(VIEWS, TALL), lambda given: cube(given),
          "Six cameras in the middle of a court, a right angle wide."),
    Sheet("A chrome ball", lambda: room_ball(), lambda given: unwrapped(given),
          "Photographed once, in the room. It has all of it, and what is behind it in a rim.", 3),
    Sheet("The ball from both sides", lambda: (room_ball(), room_ball(-1)), lambda given: unwrapped(*given), "Each where it is good, so neither rim is used.", 3),
    Sheet("An angular map", lambda: angular(ROOM.light, BALL_WHITE), lambda given: from_angular(given),
          "Ahead in the middle, behind all round the edge.", 3),
]
BALL_WHITE = 3.0                                # what white stands for in a photograph of the ball


def room_ball(side=1) -> Image:
    return photographed(setting(ROOM).surroundings(1 / BALL_WHITE, 0.0), side)


def given_as(picture):
    """What was there before, in a field of one height."""
    several = picture if isinstance(picture, tuple) else (picture,)
    return kit.well(row(*(canvas(whole(each, each.width, each.height, centered=True), flex_grow=1, align_self="stretch") for each in several),
                        gap=6, align_self="stretch", flex_grow=1), dark=True, height=140, padding=8)


def part_of(drawing, left: float, top: float, across: float):
    """A part of a sheet, enlarged: from where, and how much of its width."""
    def show(pen_: Graphics):
        size = pen_.width / across
        with pen_.layer(clip=shapes.xywh(0, 0, pen_.width, pen_.height)):
            pen_.image(drawing, -left * size, -top * size / 2, size, size / 2)
    return show


def other_shapes():
    figures_, sheets = [], {}
    for sheet in SHEETS:
        before = sheet.given()
        made = sheets[sheet.name] = sheet.call(before)
        figures_.append(kit.figure(
            given_as(before), text(kit.source(sheet.given), classes="code"), panorama(made), text(kit.source(sheet.call), classes="code"),
            few(drawn(made, white=sheet.white, turn=0 if sheet.white > 2 else 20), height=140), label=sheet.name, caption=sheet.remark))

    true = io.image(coded(smaller(setting(ROOM).light, WIDE), BALL_WHITE))
    behind = 0.395, 0.355, 0.21                 # the wall with the picture, which is straight behind the ball that is photographed once
    window = [slice(round(HIGH * behind[1]), round(HIGH * (behind[1] + behind[2]))), slice(round(WIDE * behind[0]), round(WIDE * (behind[0] + behind[2])))]

    def off(drawing) -> tuple[float, float]:
        away = np.abs(io.to_array(sheet_of(drawing))[..., :3].astype(int) - io.to_array(true)[..., :3]).mean(-1)
        return float(away.mean()), float(away[window[0], window[1]].mean())

    enlarged = [kit.figure(kit.well(part_of(true, *behind), height=150, padding=0), label="The room's own sheet", caption="As it was worked out.")]
    for name in ("A chrome ball", "The ball from both sides", "An angular map"):
        everywhere, here = off(sheets[name])
        enlarged.append(kit.figure(kit.well(part_of(sheets[name], *behind), height=150, padding=0), label=name,
                                   caption=f"{here:.1f} of 255 off here on the mean, and {everywhere:.1f} over the whole sheet."))
    return (kit.comparison(*figures_),
            kit.section("What is straight behind the ball, enlarged", kit.comparison(*enlarged), minor=True,
                        note="Seen once, that wall is a rim a few pixels wide."))


# 4. How much light a sheet holds.

WHITES = {1: "The sun is cut off. There is a sky, and no shade and no shadow.",
          16: "The sun is one more white cloud. The sky has a third of its levels.",
          64: "Bright specks on the rough metal, where few of its ways meet the sun.",
          256: "The hills and the sky fall into steps of one level."}
HAZY = replace(SUN, wide=2.0)                   # a sun seen through haze: as much light, from a disc four times as wide
LIGHTS = [Thing("Chrome", lambda: ball(CHROME)), Thing("Metal, 0.35", lambda: ball(material("#f2f3f4", metallic=1, roughness=0.35))),
          Thing("Grey", lambda: ball(GREY)), Thing("Black gloss", lambda: ball(material("#0d0d0e", roughness=0.10)))]


def with_its_sun() -> np.ndarray:
    brings = LAKE.lit[0][1]
    return LAKE.light + HAZY.disc(all_round()) * places.color(*brings) / HAZY.covers


def held(white: float) -> Setting:
    """The lake with its sun left on the sheet, where white stands for so much light."""
    light = with_its_sun()
    kept = straightened(coded(light, white) / 255) * white
    ground = setting(LAKE)
    made = Setting("Lake", io.image(coded(light, white)), kept, white, turn=LAKE.turn, is_lit=True)
    made.__dict__["lower_half"] = ground.lower_half             # the ground is of the same colour, whatever is left to light it
    return made


def levels(at: Setting) -> int:
    """How many of the 256 levels of blue are left for the sky, from thirty degrees up."""
    return len(np.unique(io.to_array(at.sheet)[:at.light.shape[0] // 3, :, 2]))


def four_lights(at: Setting, height=196, wide=440, **stated):
    return standing(at, LIGHTS, places_in_a_row(4, 0.33), seen_from(1.46, wide / height, high=0.34, away=2.0, middle=0.14),
                    height=height, exposure=1.5, **stated)


def light_by_stops():
    """Every stop of light there is on that sheet: how much of what is round has it, and how much of the ground's light comes from it."""
    light, sees = with_its_sun(), all_round()
    bright, covers = light @ LUMINANCE, share_of_sphere(*light.shape[1::-1])
    stop, over = np.floor(np.log2(np.maximum(bright, 2 ** -6))).astype(int) + 6, sees[..., 1] > 0
    count = int(stop.max()) + 1
    has = np.bincount(stop.ravel(), covers.ravel(), count) / (4 * pi)
    gives = np.bincount(stop[over], (bright * covers * sees[..., 1])[over], count)
    gives /= gives.sum()

    def bars(pen_: Graphics, field):
        pen_.no_stroke()
        for at, (one, other) in enumerate(zip(has, gives)):
            for share, color, shift in ((one, kit.PALETTE.figure, 0.08), (other, kit.PALETTE.warm, 0.5)):
                (left, top), (right, foot) = field.at(at - 6 + shift, share), field.at(at - 6 + shift + 0.38, 0)
                pen_.fill(color)
                pen_.rect(left, top, right - left, foot - top)

    peak = float(LAKE.lit[0][1] @ LUMINANCE) / HAZY.covers
    marks = [(log2(white), f"{white:,}") for white in WHITES] + [(log2(peak), "the sun")]
    return plot(rules(x=[at for at, _ in marks], stroke=kit.PALETTE.rule), bars,
                *(label(words, at, 0.74, text_align="left", offset=(4, 0), font_size=11) for at, words in marks),
                axis("x", ticks=range(-6, 14, 2), label="stops from the white of the page: one is twice the light"),
                axis("y", tick_format=".0%", ticks=[0, 0.25, 0.5, 0.75]), x=(-6, 14), y=(0, 0.8), height=250)


def white_is_told():
    sun = float((LAKE.lit[0][1] / HAZY.covers).max())
    should = reckoned_ball(replace(held(1), light=with_its_sun()))
    blue = levels(held(1))
    cells = []
    for white, name in [*((white, f"White is {white}") for white in WHITES), (sun, f"White is the sun, {sun:,.0f}")]:
        at = held(white)
        cells.append((four_lights(at, shaded=False), name, levels(at), read_ball(at),
                      WHITES.get(white, "At last the grey has a light side, and there is nothing else left to see. No shadow yet.")))
    out = setting(LAKE, white=1.3)
    cells.append((four_lights(out), "The sun taken out, white 1.3", levels(out), read_ball(out),
                  "A sheet for the sky and a lamp for the sun: all the levels, all the light, and a shadow."))
    pictures = [kit.figure(picture, figures(("Levels of blue left in the sky", f"{left}"),
                                            ("Light to shade on the grey ball",
                                             f"{ratio:.1f} : 1, of {should:.1f}" if ratio < 1000 else f"no light in the shade, of {should:.1f} : 1")), label=name, caption=said)
                for picture, name, left, ratio, said in cells]
    aside = replace(out, lit=tuple((replace(lamp, round=lamp.round + 90), brings) for lamp, brings in out.lit))
    return (kit.comparison(*pictures, columns=3), kit.columns(
        kit.section("Where the light is", light_by_stops(), kit.legend([
            (kit.PALETTE.figure, "How much of all that is round is so bright"), (kit.PALETTE.warm, "How much of the light on the ground comes from it")]),
            minor=True, note="The upright lines are the whites above."),
        kit.section("A lamp must agree with its sheet", kit.comparison(
            kit.figure(four_lights(out, height=230, wide=430), label="From where the sun was", caption="Chrome, shade and shadow tell one story."),
            kit.figure(four_lights(aside, height=230, wide=430), label="A quarter round from it",
                       caption="The glow in the chrome is on the right, and the light on the grey comes from the left.")), minor=True),
        spans=(5, 7)))


# 5. Where the ground is.

def ground_steps():
    lake = setting(LAKE)
    seen = replace(lake, is_lit=False)
    mean = "rgb({} {} {})".format(*coded(lake.light[len(lake.light) // 2:].mean((0, 1)), lake.white))
    brown = replace(drawn(grounded(lake.sheet, mean), white=lake.white, turn=lake.turn), lit=lake.lit)
    three = [THINGS[0], THINGS[1], THINGS[2], THINGS[5]]

    def view(high: float, away: float):
        return camera((0.02, high, away), (0.02, 0.13, 0), fov="30deg")

    def cell(at: Setting, high: float, away: float, **said):
        return standing(at, three, places_in_a_row(4, 0.34), view(high, away), height=206, samples=16, **said)

    lit_far, seen_far = (light_in(still(lambda: standing(at, [], [], camera((0, 0.6, 0), (0, 0.55, -1), fov="12deg"), tonemap="none", exposure=0.5,
                                                         shaded=False, width=300, height=100), 300, 100))[60:].mean() for at in (lake, seen))
    steps = [
        ("The sheet behind", "background=around", "It is infinitely far off, so nothing stands on it. The camera climbs and the things float.",
         lambda *at: cell(lake, *at, ground=False)),
        ("A ground of one colour", "grounded(sheet, colour)", "The mean of what was there. It lights and it is mirrored, and is as far off as the sky.",
         lambda *at: cell(brown, *at, ground=False)),
        ("The ground laid", "glowing(lower_half, white)", f"Each way under the horizon meets a floor {TRIPOD} m below the tripod. It has a size, "
         "but it was lit when it was seen, and takes no shadow.", lambda *at: cell(seen, *at, shaded=False)),
        ("The ground lit", "dull(lower_half * pi / ground_light)", "Divided by the light that fell on it, it is a colour again, and the sun falls on it "
         f"here. Far off it is {abs(lit_far / seen_far - 1):.0%} {'lighter' if lit_far > seen_far else 'darker'} than the sheet.", lambda *at: cell(lake, *at)),
    ]
    return kit.comparison(*(kit.figure(make(0.34, 2.3), make(1.25, 1.95), label=name, code=code, caption=said) for name, code, said, make in steps))


# 6. Rough.

ROUGH = 0, 0.12, 0.25, 0.4, 0.55, 0.75, 1


def rough_rows():
    rows = []
    for name in ("Room", "Night"):
        at = PLACES[name]()
        balls = [Thing(f"{each:g}", lambda each=each: ball(material("#f2f3f4", metallic=1, roughness=each))) for each in ROUGH]
        rows.append(column(
            the_set(at, balls, height=196, shape=1360 / 196),
            kit.comparison(*(column(panorama(io.image(coded(as_a_metal_blurs(at.light, each), at.white / 4))),
                                    row(text(f"{each:g}", classes="said"), text(name, classes="light"), justify_content="space-between"), gap=5)
                             for each in ROUGH), gap=14), gap=8))
    return rows


# 7. What is said of a place.

PAIR = [THINGS[0], THINGS[1]]
PAIRED = [(-0.15, 0.0), (0.15, 0.0)]
SEEN = {"position": (0, 0.30, 1.9), "target": (0, 0.135, 0), "fov": "13.6deg"}


def lit(at: Setting, behind=None, things=PAIR, height=150, **said):
    """A mirror and a grey ball in a place, and behind them a sheet, where there is one, that is not the one they are lit by."""
    if behind is None:
        return standing(at, things, PAIRED, camera(**SEEN), height=height, **said)
    over = {"position": "absolute", "inset": 0}
    return box(scene(camera(**SEEN), environment=behind, background=behind, tonemap="neutral", **over),
               standing(at, things, PAIRED, camera(**SEEN), ground=False, background=None, **over, **said), position="relative", height=height)


class Dial(NamedTuple):
    word: str
    unsaid: float                               # what it is when nothing is said
    values: tuple
    call: Callable                              # ``lit`` is handed to it, so that the same call is measured
    remark: str


def of(name: str, **said) -> Setting:
    return replace(PLACES[name](), **said)


@lru_cache
def between(share: float, as_light=True) -> Setting:
    """The room gone over into the street at night, both drawn for one white."""
    room, street = (io.image(coded(smaller(PLACES[name]().light, WIDE), 8)) for name in ("Room", "Night"))
    return drawn(mixed(room, street, share, as_light), white=8)


def rougher(by: float):
    """The pair, with so much added to how rough each is."""
    return [thing._replace(form=lambda made=made: ball(replace(made, roughness=min(1, made.roughness + by))))
            for thing, made in zip(PAIR, (CHROME, GREY))]


DIALS = [
    Dial("exposure", 1, (0.25, 1, 4), lambda it, lit=lit: lit(of("Room"), exposure=it),
         "The camera's: the window or the wall, and never both."),
    Dial("turn", 0, (60, 150, 240), lambda it, lit=lit: lit(of("Lake", turn=LAKE.turn + it)),
         "Degrees to the left. The sun, the shade and the shadow go with the sheet."),
    Dial("diffuse", 1, (0, 0.4, 2), lambda it, lit=lit: lit(of("Dusk"), said={"diffuse": it}), "What is scattered. The ground is lit already."),
    Dial("specular", 1, (0, 0.4, 2), lambda it, lit=lit: lit(of("Dusk"), said={"specular": it}), "What is mirrored."),
    Dial("rougher", 0, (0.15, 0.35, 0.7), lambda it, lit=lit: lit(of("Room"), things=rougher(it)), "Added to how rough each body is."),
    Dial("between", 0, (0.25, 0.5), lambda it, lit=lit: lit(between(it)), "How much of the light is the second place's: the room, then the street."),
    Dial("soft", 0, (0, 0.7, 3), lambda it, lit=lit: lit(of("Lake"), behind=shown(soft(setting(LAKE).sheet, it))),
         "The sheet shown behind, blurred by degrees, as a lens has it. The mirror stays sharp."),
    Dial("strength", 1, (0.25, 0.5, 2), lambda it, lit=lit: lit(of("Lake"), behind=shown(setting(LAKE).sheet, strength=it)),
         "How bright it is shown behind. It lights no more for it."),
]


def shown(sheet, strength=1.0):
    return environment(texture(sheet, WIDE, HIGH), intensity=CANDELA * LAKE.white * strength, rotation=radians(LAKE.turn))


def dials():
    picture_of = 210, 150
    flat = {"environment": None, "background": None, "ambient_intensity": 1000}
    masks = {thing.name: io.to_array(still(lambda: scene(*stood([thing], [stand]), camera(**SEEN), ambient_intensity=1000), *picture_of))[..., 3] == 255
             for thing, stand in zip(PAIR, PAIRED)}

    def metered(at, behind=None, exposure=1, **said):
        """The pair as ``lit`` has it, but so dark that nothing is past white, and with no curve: a pixel says how much light it had."""
        return lit(at, exposure=exposure * UNDER, tonemap="none", **said)

    def measured(made) -> dict:
        light = light_in(still(lambda: made, *picture_of))
        return {name: float(light[mask].mean()) for name, mask in masks.items()}

    def dial(each: Dial):
        before = measured(each.call(each.unsaid, metered))
        cells = [(f"{value:g}", each.call(value), measured(each.call(value, metered))) for value in each.values]
        if each.word == "between":
            cells.append(("0.5, mixed as it is kept", lit(between(0.5, False)), measured(metered(between(0.5, False)))))
        return kit.section(each.word.capitalize(), kit.listing(kit.source(each.call), marked=each.word), kit.comparison(*(
            column(picture, column(text(name, classes="said"), text("   ".join(
                f"{word} ×{after[thing.name] / before[thing.name]:.2f}" for word, thing in zip(("mirror", "grey"), PAIR)), classes="light"), gap=1), gap=6)
            for name, picture, after in cells)), note=each.remark, code=f"{each.unsaid} unless said", minor=True)

    return kit.comparison(*map(dial, DIALS), columns=2)


# The sheet of it all.

LOOK = [kit.STYLESHEET, rule(".content", gap=34), rule(".said", font_size=13, font_weight=700),
        rule(".light", font_size=11, color=kit.PALETTE.ash, font_variant_numeric="tabular-nums"),
        rule(".crossing", display="grid", grid_template_columns="212px 160px 950px", column_gap=19, row_gap=12, align_items="start"),
        rule(".figures", gap=2, margin_top=4, font_size=11, color=kit.PALETTE.ash),
        rule(".value", color=kit.PALETTE.foreground, font_variant_numeric="tabular-nums")]


def head():
    """The stage, and under it the sheet that is round it, the ball that sees nearly all of it, and what the sheet cannot hold."""
    turned, reading, view = goes_round(), signal(Reading()), signal([])
    stage = the_stage(turned)
    at, turn = setting(LAKE), computed(lambda: radians(turned()))
    mirror = ball(CHROME)
    around = at.surroundings(turn=turn)
    large = scene(mirror, camera((0, RADIUS, 1.5), (0, RADIUS, 0), fov="10.4deg"), environment=around, tonemap="neutral",
                  background=kit.DARK.background, height=288)

    @on_mount
    def ask():
        reading.set(read(large, mirror, (0, RADIUS, 0)))
        view.set([stage.ray(*stage.to_global(x, y)).direction for x, y in round_the_picture()])

    def rings(pen_: Graphics):
        for found, _ in reading().rings:
            line(pen_, found)

    lamp, brings = at.lit[0]
    sun = float(brings @ LUMINANCE) * lamp.way[1]
    sky = float(at.ground_light @ LUMINANCE) - sun
    return stage, kit.columns(
        kit.section("The sheet round it", canvas(lambda pen_: the_sheet(pen_, turned(), reading(), view()), height=360),
                    kit.listing(kit.source(laid), marked=("TRIPOD", "tan"), font_size=9),
                    note="Across is the way round, down is from up to down."),
        kit.section("A mirror, read", box(large, canvas(rings, position="absolute", inset=0), position="relative"),
                    kit.table([(f"Within {share:g} of the way to its edge" if share < 1 else "In all of it",
                                computed(lambda at=at: f"{reading().within[at]:.1%}")) for at, share in enumerate(SHARES)]), note="Of all that is round it"),
        kit.section("What a sheet loses", kit.numeral(f"{100 * sun / (sun + sky):.0f}", "%", font_size=112,
                    caption=f"of the light on the ground is the sun's, which is {lamp.covers / (2 * pi):.4%} of the sky. "
                            "Cut off at white, it is gone, and a mirror hardly shows it."),
                    kit.table([("From the sky, in lux", f"{CANDELA * sky:,.0f}"), ("From the sun", f"{CANDELA * sun:,.0f}"),
                               ("White on the sheet, in cd/m²", f"{CANDELA * at.white:,.0f}"),
                               ("The sun, in cd/m²", f"{CANDELA * float(brings @ LUMINANCE) / lamp.covers:,.0f}")]),
                    kit.listing(kit.source(lamp_of), marked=("directional_light", "angular_size"), font_size=9)),
        spans=(6, 3, 3))


PAGE = 4816 + 174 * len(PLACES) + 297 * ceil((len(WHITES) + 2) / 3) + 271 * ceil(len(DIALS) / 2)


@sketch(size=(1440, PAGE), pixel_ratio=2, capture_at=1)
def environment_maps():
    return kit.stage(
        *head(),
        kit.section("Any place over any surface", crossing(), index=1,
                    note="A row is one call, and another name in it is another row. Each thing takes the place in a way of its own."),
        kit.section("How a sheet is made", *makers(), index=2, note="One studio, said once, by whatever draws."),
        kit.section("Pictures of another shape", *other_shapes(), index=3, note="What was given, the sheet it comes to, and three things in that."),
        kit.section("How much light a sheet holds", *white_is_told(), index=4,
                    note="The lake with its sun left on. A sheet has 256 levels, so when white stands for more, all else has fewer."),
        kit.section("Where the ground is", ground_steps(), index=5, note="A sheet knows which way, and not how far. Each step from two heights."),
        kit.section("As rough as that", *rough_rows(), index=6,
                    note="Metal from 0 to 1, over the sheet blurred as widely as metal so rough sends light apart."),
        kit.section("What is said of a place", dials(), index=7,
                    note="One word each, three values, and how many times the light of either body it makes, read back from its pixels."),
        title="A place on one sheet",
        subtitle="All the light round a point, painted, shot or built. Then what stands in it, and what is lost on the way.",
        footer="Not shown, since no word says it: a body in the mirror of another, or a hot patch of the floor lighting what stands in it.",
        stylesheet=LOOK)
