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
shadow on it, and the walls of a room are stood up; metal is made rougher; and
each word is said of a place in three pictures and read back from their pixels.

EDIT THESE FIRST, a word or a number each
  PLACES       any of them goes in any call below: ``the_set(PLACES["Room"]())``. ``CARDS`` is the studio's, a line for each panel.
  THINGS       in environment_maps/things.py: a name, a form, a line. One more has a column in every place.
  WHITES       how much light white is made to stand for, a picture each.
  STANDS       where each thing is on the lake bed. EYE: where it is seen from.
  MAKERS, OWN, SHEETS, DIALS: a line more or less, and the rows space themselves.
  SUN, POSTS, WINDOWS, GONE in environment_maps/places.py: where the light comes from. The sheet, the lamp and the shadow follow.
  REST, ROUND  how many seconds the lake stands, and how many it takes to go round.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from math import atan, ceil, degrees, log2, pi, radians
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Image, io, kit, on_mount, shapes, sketch, use_time
from sigil.elements import box, canvas, column, row, rule, text
from sigil.kit import LightPanel
from sigil.motion import smoothstep
from sigil.plot import axis, label, plot, rules
from sigil.signals import computed, signal
from sigil.world import camera, directional_light, environment, group, material, model, plane, scene, texture

from environment_maps import places
from environment_maps.forms import (CROSS, FACES, ROW, TALL, VIEWS, angular, as_a_metal_blurs, cube, from_angular, grounded, laid_out, mixed,
                                    photographed, soft, unwrapped)
from environment_maps.grounds import GROUND, METRE, View, about, drawn_close, dull, glowing, laid, stood_up, surface
from environment_maps.light import (LUMINANCE, SHEET, all_round, bearing, coded, curved, on_a_face, share_of_sphere, smaller, straightened, ways)
from environment_maps.makers import HIGH, STUDIO, WIDE, array, clouds, hall, page, pen, poster, program, sheet_of, still, tree
from environment_maps.places import DUSK, INSIDE, LAKE, NIGHT, ROOM, SUN, TABLE, TRIPOD, UP, YARD, Lamp, Place
from environment_maps.things import (APART, BALL, CHROME, GREY, ROUND as RADIUS, THINGS, Thing, ball, chart, places_in_a_row, shade,
                                     shade_on_the_ground, stood, with_its_own_shade)

CANDELA = 998                                   # of a square metre that shows as white where the exposure is 1
REST, ROUND = 4, 24
SUNLIGHT = 76_000                               # lux on a face square to a sun 24 degrees up, through clear air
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
    place: Place | None = None                  # where it can be asked what a camera sees there
    is_lit: bool = False                        # whether its ground is a colour that waits for light, and takes a lamp's shadow
    walls: tuple = ()                           # the box that a sheet is stood up in, and a thing that stands there
    given: Callable | None = None               # what makes its lamps, where they are lights of a scene already
    around: object = None                       # surroundings that are made already

    def surroundings(self, strength=1.0, turn=None, **said):
        if self.around is not None:
            return self.around
        turned = radians(self.turn) if turn is None else turn
        return environment(texture(self.sheet, WIDE, HIGH), intensity=CANDELA * self.white * strength, rotation=turned, **said)

    @cached_property
    def round_a_body(self) -> "Setting":
        """The same place as what stands on its ground mirrors it."""
        return replace(self, sheet=io.image(coded(with_its_own_shade(self.light, self.lit, self.ground_light), self.white)))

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
                   place=place, is_lit=place.ground is not None)


def drawn(sheet, name="", white=1.0, turn=0.0, walls=()) -> Setting:
    """Any drawing as a place. How much light it has is read from its pixels, and how far off it is, is said: the walls of a box, or none."""
    return Setting(name, sheet, straightened(io.to_array(sheet_of(sheet))[..., :3] / 255) * white, white, turn=turn, walls=walls)


def box_of(half: float, high: float, deep: float | None = None) -> tuple:
    """The walls of a room round a tripod in its middle: how far off those at its sides are, how high it is, and how far off its ends."""
    return ((-half, 0, -(deep or half)), (half, high, deep or half)),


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
    return replace(made, given=lambda: kit.studio_lamps(panels, reach=1.4 * METRE), around=around)


PLACES = {"Lake": lambda: setting(LAKE), "Room": lambda: setting(ROOM), "Yard": lambda: setting(YARD),
          "Dusk": lambda: setting(DUSK), "Night": lambda: setting(NIGHT), "Cards": studio}
SAID = {"Lake": "A dried lake, and a sun 24° up", "Room": "Two windows, and what the walls send on", "Yard": "Cloud, over wet asphalt",
        "Dusk": "The sun has gone, over a quay", "Night": "Seven lamps over a wet street, each a lamp of the scene",
        "Cards": "Four panels, by sigil.kit"}


# The set.

def cove(across, down):
    """Paper from a roll on a wall: up it, round without an edge, and along the floor under the camera."""
    turn = np.clip((down - 0.25) / 0.25, 0, 1) * pi / 2
    high = 1.2 * (1 - np.sin(turn)) + 4 * np.clip(0.25 - down, 0, 1) * 4
    return 12 * (across - 0.5), high, -2.8 + 1.2 * (1 - np.cos(turn)) + 14 * np.clip(down - 0.5, 0, 1)


def ground_of(at: Setting):
    """The ground, and whatever stands round it, from the sheet alone."""
    if at.given is not None:
        return model(surface(cove, 1, 48), material=material(PAPER, roughness=1, specular=0, double_sided=True), cast_shadow=False)
    if at.walls:
        return model(stood_up(*at.walls), material=replace(glowing(io.image(coded(at.light, at.white)), at.white), double_sided=False),
                     cast_shadow=False)         # from outside a wall is not there
    return model(GROUND, material=dull(at.lower_half) if at.is_lit else glowing(at.lower_half, at.white), cast_shadow=False)


@lru_cache(8)
def close(place: Place, turn: float, view: View, wide: int, high: int) -> list:
    return drawn_close(place, turn, view, wide, high)


def standing(at: Setting, things: list[Thing], stands: list, view: View, *, size=None, ground=True, shaded=True, turn=None, strength=1.0,
             said=None, **stated):
    """Some things in a place, on its ground, under its lamps, in the shade that they keep from one another's feet.

    With a ``size``, in units of the page, a place is drawn anew as its camera sees it. Without one the ground is laid from the sheet.
    """
    is_close = size and at.place and ground
    around = (at.round_a_body if is_close else at).surroundings(strength, turn, **(said or {}))
    is_dark = ground and shaded and at.given is None
    here = [*stood(things, stands),
            *(model(form, material=made, cast_shadow=False) for form, made in
              (close(at.place, radians(at.turn), view, *(2 * side for side in size)) if is_close else ())),
            shade_on_the_ground(shade(at.light, at.lit, things, stands, radians(at.turn), casts=at.is_lit or not ground)) if is_dark else None]
    return scene(group(*here, scale=METRE), *(at.given() if at.given else ()),
                 group(at.turned_with_it(None if is_close or not ground else ground_of(at), turn=turn), scale=METRE),
                 view.camera(), **{"environment": around, "background": around, "tonemap": "neutral", **stated})


STRIP = 950, 200                                # one row of the set


def seen_from(wide: float, shape: float, high=0.34, away=3.3, middle=0.19) -> View:
    """A view that has so many metres across in a picture so many times as wide as it is high."""
    return View((0, high, away), (0, middle, 0), 2 * atan(wide / shape / 2 / away))


def the_set(at: Setting, things=THINGS, height=STRIP[1], shape=STRIP[0] / STRIP[1], room=0.0, **stated):
    """Things in a row, each over the middle of a column of its own."""
    view = seen_from(APART * (len(things) + room), shape, **{word: stated.pop(word) for word in ("high", "away", "middle") if word in stated})
    return standing(at, things, places_in_a_row(len(things)), view, size=(round(height * shape), height), height=height, **stated)


# How it is read.

def agreement(first, other) -> str:
    """How far one sheet is from another, pixel by pixel."""
    apart = io.difference(first, other)
    return "the same in every pixel" if not apart.differing else f"{apart.differing:,} pixels apart, by {apart.widest} of 255"


SMALL = 160                                     # pixels across the picture that the light on a ball is read from
ASIDE = 0.9                                     # how far from its middle to its edge a ball is read, on four sides


def metered(make: Callable, wide: int, high: int, within=True) -> np.ndarray:
    """How much light each pixel of a picture has, whatever is in it.

    It is taken as whoever photographs a place for its light takes it: again and again, each time with less of the light, until
    nothing in it is white, or nothing ``within``. Every pixel is then read from the lightest picture that has it. ``make`` is a scene
    of an exposure.
    """
    light = None
    for times in (1, 4, 16, 64, 1024, 16384, 262144):
        pixels = io.to_array(still(lambda: make(1 / times), wide, high))[..., :3]
        read_ = straightened(pixels / 255) @ LUMINANCE * times
        light = read_ if light is None else np.where(is_white, read_, light)
        is_white = (pixels.max(-1) == 255) & (within if times == 1 else is_white)
        if not is_white.any():
            return light
    raise ValueError(f"{is_white.sum()} pixels are white in every picture that was taken of it")


def on_faces(at: Setting, faces: np.ndarray) -> np.ndarray:
    """How much light falls on faces turned some ways in a scene, worked out from the light of the place itself."""
    faces = faces @ about(-radians(at.turn))
    falls = on_a_face(at.light, faces) @ LUMINANCE
    for lamp, brings in at.lit:
        falls = falls + np.clip(faces @ np.array(lamp.way), 0, None) * float(brings @ LUMINANCE)
    return falls


def light_side(at: Setting) -> float:
    """How far round to the right, in degrees, the side is that an upright face has the most light from."""
    if at.given:
        return 180 - degrees(CARDS["Key"].azimuth)
    round_ = np.arange(0, 360, 5)
    return float(round_[np.argmax(on_faces(at, np.array([bearing(each, 0) for each in round_])))])


class Shade(NamedTuple):
    across: float                               # how many times as light a grey ball is toward the light as away from it, both as high
    down: float                                 # and at its top as at its foot


def shade_of(right: float, left: float, top: float, foot: float) -> Shade:
    return Shade(right / max(left, 1e-9), top / max(foot, 1e-9))


def read_ball(at: Setting, **said) -> Shade:
    """The shade on a grey ball, from a picture of it that has the light side on the right."""
    into = np.array(bearing(light_side(at) - 90, 0))
    light = metered(lambda exposure: scene(
        model(BALL, material=GREY), *(at.given() if at.given else ()), at.turned_with_it(),
        camera(tuple(-4 * into), orthographic=2 * RADIUS), environment=at.surroundings(**said), tonemap="none", exposure=exposure,
        width=SMALL, height=SMALL), SMALL, SMALL)
    x, y = np.meshgrid(*[(np.arange(SMALL) + 0.5) / SMALL * 2 - 1] * 2)
    return shade_of(*(float(light[np.hypot(x - at_x, y - at_y) < 0.04].mean())
                      for at_x, at_y in ((ASIDE, 0), (-ASIDE, 0), (0, -ASIDE), (0, ASIDE))))


def reckoned_ball(at: Setting) -> Shade:
    """The same, worked out."""
    side = light_side(at)
    right, toward, up = np.array(bearing(side, 0)), -np.array(bearing(side - 90, 0)), np.array(bearing(0, 90))
    rest = (1 - ASIDE ** 2) ** 0.5
    return shade_of(*on_faces(at, np.array([rest * toward + ASIDE * way for way in (right, -right, up, -up)])))


def range_of(at: Setting) -> float:
    """How many stops lie between the darkest and the brightest there is, where a stop is twice the light."""
    light = at.light @ LUMINANCE
    most = max([float(light.max()), *(float(brings @ LUMINANCE) / lamp.covers for lamp, brings in at.lit)])
    return log2(most / max(float(np.percentile(light, 0.5)), 1e-4))


def lost_past_white(light: np.ndarray, white: float) -> float:
    """How much of all the light a sheet is to hold is over its white, and so cut off."""
    covers = share_of_sphere(light.shape[1], light.shape[0])
    return 1 - float((np.minimum(light, white) @ LUMINANCE * covers).sum() / (light @ LUMINANCE * covers).sum())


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
EYE = View((0.0, 0.40, 1.86), (0.0, 0.125, 0), radians(33))
STANDS = [(-0.56, 0.20), (-0.40, -0.24), (-0.10, 0.16), (0.22, -0.22), (0.35, 0.26), (0.69, -0.18), (0.83, 0.26)]
CHART = (-1.06, 0, -0.12)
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
    low, high = atan(EYE.position[1] / NEAR) * 1.12, 0.0004

    def away(down):
        return EYE.position[1] / np.tan(high + (low - high) * down)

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
    even = shade(np.repeat(at.light.mean(1, keepdims=True), at.light.shape[1], 1), at.lit, THINGS, STANDS, casts=True)
    here = *stood(THINGS, STANDS), group(chart(), position=CHART, rotation=(0, radians(24), 0)), shade_on_the_ground(even)
    around = at.round_a_body.surroundings(turn=turn)
    return scene(group(*here, scale=METRE), group(at.turned_with_it(close_sky(), close_ground(), far_ground(), turn=turn), scale=METRE),
                 EYE.camera(), environment=around, background=around,
                 tonemap="neutral", exposure=1.5, samples=16, height=STAGE[1])


def on_the_sheet(way, turned: float) -> tuple[float, float]:
    """The place on the sheet, as shares of it, of a way in the scene."""
    x, y, z = way
    return float(np.arctan2(x, -z)) / (2 * pi) + 0.5 + turned / 360, float(np.arccos(np.clip(y, -1, 1))) / pi


def round_the_picture(steps: int = 12):
    """Points along the edge of the large picture, once round it and back to the first."""
    wide, high = STAGE
    corners = (1, 1), (wide - 1, 1), (wide - 1, high - 1), (1, high - 1), (1, 1)
    return [(x + (to_x - x) * at / steps, y + (to_y - y) * at / steps)
            for (x, y), (to_x, to_y) in zip(corners, corners[1:]) for at in range(steps)] + [corners[0]]


def rounded(ways_: np.ndarray, times: int = 12) -> np.ndarray:
    """The ways of a ring, the last of which is the first again, with more of them between, along the smoothest line there is."""
    waves, count = np.fft.rfft(ways_[:-1], axis=0), len(ways_) - 1
    more = np.fft.irfft(waves, count * times, axis=0) * times
    more = np.concatenate([more, more[:1]])
    return more / np.linalg.norm(more, axis=-1, keepdims=True)


def line(pen_: Graphics, points, color=RED, wide=1.5):
    pen_.no_fill()
    pen_.stroke(color)
    pen_.stroke_width(wide)
    pen_.polygon(points, closed=False)
    pen_.no_stroke()


def the_sheet(pen_: Graphics, turned: float, reading: Reading, view: list):
    """The sheet of the lake, whole: in red what each ring of the mirror goes round and where the sun is, in white what the stage shows."""
    wide, high = pen_.width, pen_.width / 2
    pen_.image(setting(LAKE).sheet, 0, 0, wide, high)
    pen_.text_style(font_family=kit.SANS, font_size=12, font_weight=700)
    with pen_.layer(clip=shapes.xywh(0, 0, wide, high)):
        for share, (_, ways_) in zip(SHARES, reading.rings):
            x, y, z = rounded(ways_).T
            across, down = wide * (0.5 + np.unwrap(np.arctan2(x, -z)) / (2 * pi) + turned / 360), high * np.arccos(np.clip(y, -1, 1)) / pi
            for once_round in range(-2, 3):
                line(pen_, np.stack([across + once_round * wide, down], -1))
            across = across % wide
            at = np.argmax(across) if share == 1 else np.argmin(np.abs(down - 0.60 * high) + wide * (across > wide / 2))
            pen_.fill("white")
            if share < 1:
                pen_.text(f"{share:g}", across[at] + 8, down[at] + 4)
            else:
                pen_.text("1, its edge", across[at] - 40, down.min() - 14)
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
        pen_.text_align("right")
        pen_.text("The sun, taken out", x - 16, y - 10)
        pen_.text_align("left")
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
        read_, reckoned = read_ball(at), reckoned_ball(at)
        worked_out = "by its sheet alone" if at.given else "worked out"
        rows += [
            column(panorama(at.shown), text(f'the_set(PLACES["{name}"]())', classes="code")),
            column(text(name, classes="label"), text(SAID[name], classes="caption"), figures(
                ("Stops, dark to bright", f"{range_of(at):.1f}"), ("The brightest 1% gives", f"{in_a_hundredth(at):.0%}"),
                ("White on its sheet is", f"{at.white:.1f}"), ("Lost past white", f"{lost_past_white(at.light, at.white):.0%}"),
                ("Toward the light : away", f"{read_.across:.1f} : 1"), (worked_out, f"{reckoned.across:.1f} : 1"),
                ("Top : foot", f"{read_.down:.1f} : 1"), (worked_out, f"{reckoned.down:.1f} : 1")), gap=3),
            the_set(at)]
    return box(*rows, classes="crossing")


# 2. How a sheet is made.

class Maker(NamedTuple):
    name: str
    call: Callable
    remark: str
    white: float = 1.6                          # what white stands for on it
    turn: float = 25
    walls: tuple = ()                           # how far off what is on it is taken to be, where it is not far off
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
    Maker("Lines and arches", lambda: hall(), "A pen, for a place that is ruled.", 3.0, 44, box_of(4.5, 7)),
    Maker("Type", lambda: poster(), "A page, for words. A mirror has them the other way round.", turn=0),
    Maker("What moves", lambda: clouds(time()), "A program, asked anew in every picture. The cloud goes by.", 2.0),
    Maker("What is worked out", lambda: setting(LAKE).shown, "An array, for light that has a cause.", around=lambda: setting(LAKE)),
    Maker("A list of panels", lambda: cards(ONE_CARD),
          "One card at 0°, 45° and 80° up. Straight in the room, it bends on the sheet."),
]
FEW = [THINGS[0], THINGS[2], THINGS[4]]


def few(at: Setting, height=170, **stated):
    """Three of the things from near by, with as much over them as they are high, so that the place is seen behind."""
    return the_set(at, FEW, height=height, shape=1.5, room=0.15, high=0.30, away=1.7, middle=0.27, **stated)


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
        at = maker.around() if maker.around else drawn(sheet, white=maker.white, turn=maker.turn, walls=maker.walls)
        goes = computed(lambda white=maker.white: environment(texture(clouds(seconds()), WIDE, HIGH), intensity=CANDELA * white,
                                                              rotation=radians(maker.turn))) if moves else None
        own.append(kit.figure(picture, few(replace(at, around=goes)), label=maker.name, code=kit.source(maker.call), caption=maker.remark))
    return (kit.columns(kit.comparison(*one), kit.figure(few(drawn(MAKERS[0].call(), white=3.2, turn=-52, walls=box_of(3.5, 5)), height=150), label="In all five",
                                                         caption="The set has one sheet, whoever drew it."), spans=(10, 2)),
            kit.section("What each is good for", kit.comparison(*own), minor=True,
                        note="Whatever draws makes a sheet, so take the maker that the place asks for."))


# 3. Pictures of another shape.

BALL_WHITE = 3.0                                # what white stands for in a photograph of the ball


class Sheet(NamedTuple):
    name: str
    given: Callable
    call: Callable
    remark: str
    walls: tuple
    white: float = 1.6
    turn: float = 0


CUBE = ((-TRIPOD, 0, -TRIPOD), (TRIPOD, 2 * TRIPOD, TRIPOD)),
IN_THE_ROOM = {"walls": (INSIDE, TABLE), "white": BALL_WHITE, "turn": ROOM.turn}
SHEETS = [
    Sheet("Six faces in a row", lambda: laid_out(FACES, ROW), lambda given: cube(given),
          "Each names the way it is seen in, and its bar has a height of its own. It is a room.", CUBE),
    Sheet("The six in a cross", lambda: laid_out(FACES, CROSS), lambda given: cube(given), "Folded otherwise, and told by its shape.", CUBE, turn=90),
    Sheet("Another scene", lambda: laid_out(VIEWS, TALL), lambda given: cube(given),
          "Six cameras in the middle of a court, a right angle wide.", box_of(9.6, 8), turn=-24),
    Sheet("A chrome ball", lambda: room_ball(), lambda given: unwrapped(given),
          "Photographed once, in the room. It has all of it, and what is behind it in a rim.", **IN_THE_ROOM),
    Sheet("The ball from both sides", lambda: (room_ball(), room_ball(-1)), lambda given: unwrapped(*given), "Each where it is good, so neither rim is used.", **IN_THE_ROOM),
    Sheet("An angular map", lambda: angular(ROOM.light, BALL_WHITE), lambda given: from_angular(given),
          "Ahead in the middle, behind all round the edge.", **IN_THE_ROOM),
]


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
            few(drawn(made, white=sheet.white, turn=sheet.turn, walls=sheet.walls), height=140), label=sheet.name, caption=sheet.remark))

    true = io.image(coded(smaller(setting(ROOM).light, WIDE), BALL_WHITE))
    behind = 0.39, 0.44, 0.21                   # the wall with the picture, which is straight behind the ball that is photographed once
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
          256: "The hills and the sky fall into steps of one level.",
          4096: "The sky is of one level, and most of the sun is still cut off."}
LIGHTS = [Thing("Chrome", lambda: ball(CHROME)), Thing("Metal, 0.35", lambda: ball(material("#f2f3f4", metallic=1, roughness=0.35))),
          Thing("Grey", lambda: ball(GREY)), Thing("Black gloss", lambda: ball(material("#0d0d0e", roughness=0.10)))]


def with_its_sun() -> np.ndarray:
    """The lake's sheet with the sun on it, as narrow and as bright as it is."""
    covers = share_of_sphere(*SHEET)
    soft_edge = float((SUN.disc(all_round())[..., 0] * covers).sum()) / SUN.covers     # which has it cover a little more than it does
    return LAKE.light + SUN.disc(all_round(), SUN.wide / soft_edge ** 0.5) * places.color(*LAKE.lit[0][1]) / SUN.covers


def held(white: float) -> Setting:
    """The lake with its sun left on the sheet, where white stands for so much light."""
    light = with_its_sun()
    kept = straightened(coded(light, white) / 255) * white
    ground = setting(LAKE)
    made = Setting("Lake", io.image(coded(light, white)), kept, white, turn=LAKE.turn, is_lit=True)
    made.__dict__["lower_half"] = ground.lower_half             # the ground is of the same colour, whatever is left to light it
    return made


def sayable(at: Setting) -> float:
    """The share of its light that a sheet is given with. What white stands for is no more than 2 to the 24th, and a true sun is over that, so it
    is given with a sixteenth and the camera is opened by as much."""
    return 1 if CANDELA * at.white < 2 ** 24 else 1 / 16


def levels(at: Setting) -> int:
    """How many of the 256 levels of blue are left for the sky, from thirty degrees up."""
    return len(np.unique(io.to_array(at.sheet)[:at.light.shape[0] // 3, :, 2]))


def four_lights(at: Setting, height=196, wide=440, **stated):
    share = sayable(at)
    return standing(at, LIGHTS, places_in_a_row(4, 0.33), seen_from(1.40, wide / height, high=0.30, away=1.7, middle=0.20),
                    height=height, exposure=1.5 / share, strength=share, **stated)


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

    peak = float(bright.max())
    marks = [(log2(white), f"{white:,}") for white in WHITES] + [(log2(peak), "the sun")]
    return plot(rules(x=[at for at, _ in marks], stroke=kit.PALETTE.rule), bars,
                *(label(words, at, 0.74, text_align="left", offset=(4, 0), font_size=11) for at, words in marks),
                axis("x", ticks=range(-6, 18, 2), label="stops from the white of the page: one is twice the light"),
                axis("y", tick_format=".0%", ticks=[0, 0.25, 0.5, 0.75]), x=(-6, 18), y=(0, 0.8), height=250)


def white_is_told():
    whole_ = with_its_sun()
    sun, should = float(whole_.max()), reckoned_ball(setting(LAKE)).across
    cells = []
    for white, name in [*((white, f"White is {white:,}") for white in WHITES), (sun, f"White is the sun's red, {sun:,.0f}")]:
        at = held(white)
        cells.append((four_lights(at, shaded=False), name, levels(at), lost_past_white(whole_, white), read_ball(at, strength=sayable(at)).across,
                      WHITES.get(white, f"To the eye the sun is {float((whole_ @ LUMINANCE).max()):,.0f}. The grey has a light side at last, and there is "
                                 "nothing else left to see. The specks on the metal are the few of its ways that meet the sun.")))
    out = setting(LAKE)
    cells.append((four_lights(out), f"The sun taken out, white {out.white:.1f}", levels(out), 0, read_ball(out).across,
                  "A sheet for the sky and a lamp for the sun: all the levels, all the light, and a shadow."))
    pictures = [kit.figure(picture, figures(("Levels of blue left in the sky", f"{left}"), ("Light lost past white", f"{lost:.0%}"),
                                            ("Grey ball, toward the light : away",
                                             f"{ratio:.1f} : 1, of {should:.1f}" if ratio < 1000 else f"no light in the shade, of {should:.1f} : 1")),
                           label=name, caption=said)
                for picture, name, left, lost, ratio, said in cells]
    aside = replace(out, lit=tuple((replace(lamp, round=lamp.round + 90), brings) for lamp, brings in out.lit))
    return (kit.comparison(*pictures, columns=3), kit.columns(
        kit.section("Where the light is", light_by_stops(), kit.legend([
            (kit.PALETTE.figure, "How much of all that is round is so bright"), (kit.PALETTE.warm, "How much of the light on the ground comes from it")]),
            minor=True, note="The upright lines are the whites above."),
        kit.section("A lamp must agree with its sheet", kit.comparison(
            kit.figure(four_lights(out, height=230, wide=383), label="From where the sun was", caption="Chrome, shade and shadow tell one story."),
            kit.figure(four_lights(aside, height=230, wide=383), label="A quarter round from it",
                       caption="The glow in the chrome is on the right, and the light on the grey comes from the left.")), minor=True),
        spans=(5, 7)))


# 5. Where the ground is.

def ground_steps():
    lake, indoors = replace(setting(LAKE), place=None), replace(setting(ROOM), place=None, walls=(INSIDE, TABLE))
    seen = replace(lake, is_lit=False)
    mean = "rgb({} {} {})".format(*coded(lake.light[len(lake.light) // 2:].mean((0, 1)), lake.white))
    brown = replace(drawn(grounded(lake.sheet, mean), white=lake.white, turn=lake.turn), lit=lake.lit)
    three = [THINGS[0], THINGS[1], THINGS[2], THINGS[5]]

    def cell(at: Setting, high: float, away: float, **said):
        return standing(at, three, places_in_a_row(4, 0.34), View((0.02, high, away), (0.02, 0.17, 0), radians(33)), height=190, samples=16, **said)

    def far_off(at: Setting) -> float:
        """How light the ground is a few metres off."""
        return metered(lambda exposure: standing(at, [], [], View((0, 0.6, 0), (0, 0.55, -1), radians(12)), tonemap="none", exposure=exposure,
                                                 shaded=False, width=300, height=100), 300, 100)[60:].mean()
    gone = far_off(lake) / far_off(seen) - 1
    steps = [
        ("The sheet behind", "background=around", "It is infinitely far off, so nothing stands on it. The camera climbs and the things float.",
         lambda *at: cell(lake, *at, ground=False)),
        ("A ground of one colour", "grounded(sheet, colour)", "The mean of what was there. It lights and it is mirrored, and is as far off as the sky.",
         lambda *at: cell(brown, *at, ground=False)),
        ("The ground laid", "glowing(lower_half, white)", f"Each way under the horizon meets a floor {TRIPOD} m below the tripod. It has a size, "
         "but it was lit when it was seen, and takes no shadow.", lambda *at: cell(seen, *at, shaded=False)),
        ("The ground lit", "dull(lower_half * pi / ground_light)", "Divided by the light that fell on it, it is a colour again, and the sun falls on it "
         f"here. A few metres off it has {abs(gone):.0%} {'more' if gone > 0 else 'less'} light than the sheet.", lambda *at: cell(lake, *at)),
        ("The walls stood up", "stood_up(INSIDE, TABLE)", "Indoors most of what is under the horizon is wall. Each way goes as far as the box that the room is, "
         "or the table in it.", lambda *at: cell(indoors, *at)),
    ]
    return kit.comparison(*(kit.figure(make(0.32, 1.75), make(1.05, 1.55), label=name, code=code, caption=said) for name, code, said, make in steps))


# 6. Rough.

ROUGH = 0, 0.12, 0.25, 0.4, 0.55, 0.75, 1


def rough_rows():
    rows = []
    for name in ("Room", "Night"):
        at = PLACES[name]()
        balls = [Thing(f"{each:g}", lambda each=each: ball(material("#f2f3f4", metallic=1, roughness=each))) for each in ROUGH]
        rows.append(column(
            the_set(at, balls, height=230, shape=1360 / 230),
            kit.comparison(*(column(panorama(io.image(coded(as_a_metal_blurs(at.light, each), at.white / 4))),
                                    row(text(f"{each:g}", classes="said"), text(name, classes="light"), justify_content="space-between"), gap=5)
                             for each in ROUGH), gap=14), gap=8))
    return rows


# 7. What is said of a place.

PAIR = [THINGS[0], THINGS[1]]
PAIRED = [(-0.15, 0.0), (0.15, 0.0)]
SEEN = View((0, 0.27, 1.05), (0, 0.17, 0), radians(24))
PICTURE_OF = 210, 150


def lit(at: Setting, behind=None, things=PAIR, **said):
    """A mirror and a grey ball in a place, and behind them a sheet, where there is one, that is not the one they are lit by."""
    if behind is None:
        return standing(at, things, PAIRED, SEEN, size=PICTURE_OF, height=PICTURE_OF[1], **said)
    over = {"position": "absolute", "inset": 0}
    return box(scene(SEEN.camera(), environment=behind, background=behind, tonemap="neutral", **over),
               standing(at, things, PAIRED, SEEN, background=None, samples=16, **over, **said), position="relative", height=PICTURE_OF[1])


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
    white = max(ROOM.white, NIGHT.white)
    room, street = (io.image(coded(smaller(place.light, WIDE), white)) for place in (ROOM, NIGHT))
    return drawn(mixed(room, street, share, as_light), white=white, turn=ROOM.turn, walls=(INSIDE, TABLE))


def rougher(by: float):
    """The pair, with so much added to how rough each is."""
    return [thing._replace(form=lambda made=made: ball(replace(made, roughness=min(1, made.roughness + by))))
            for thing, made in zip(PAIR, (CHROME, GREY))]


DIALS = [
    Dial("exposure", 1, (0.125, 1, 4), lambda it, lit=lit: lit(of("Room"), exposure=it),
         "The camera's: as it is set for the wall, or for what is out of the window."),
    Dial("turn", 0, (60, 150, 240), lambda it, lit=lit: lit(of("Lake", turn=LAKE.turn + it)),
         "Degrees to the left. The sun, its spot, the shade and the shadow go with the sheet."),
    Dial("diffuse", 1, (0, 0.4, 2), lambda it, lit=lit: lit(of("Dusk"), said={"diffuse": it}), "What is scattered, by the grey ball and by the stones it stands on."),
    Dial("specular", 1, (0, 0.4, 2), lambda it, lit=lit: lit(of("Dusk"), said={"specular": it}), "What is mirrored."),
    Dial("rougher", 0, (0.15, 0.35, 0.7), lambda it, lit=lit: lit(of("Room"), things=rougher(it)), "Added to how rough each body is."),
    Dial("between", 0, (0.25, 0.5), lambda it, lit=lit: lit(between(it)), "How much of the light is the second place's: the room, then the street."),
    Dial("soft", 0, (0, 1.5, 6), lambda it, lit=lit: lit(of("Lake", place=None), behind=shown(soft(setting(LAKE).sheet, it))),
         "The sheet shown behind, blurred by degrees, as a lens has it. The mirror stays sharp."),
    Dial("strength", 1, (0.25, 0.5, 2), lambda it, lit=lit: lit(of("Lake", place=None), behind=shown(setting(LAKE).sheet, strength=it)),
         "How bright it is shown behind. It lights no more for it."),
]


def shown(sheet, strength=1.0):
    return environment(texture(sheet, WIDE, HIGH), intensity=CANDELA * LAKE.white * strength, rotation=radians(LAKE.turn))


def dials():
    masks = {thing.name: io.to_array(still(lambda: scene(group(*stood([thing], [stand]), scale=METRE), SEEN.camera(), ambient_intensity=1000),
                                           *PICTURE_OF))[..., 3] == 255 for thing, stand in zip(PAIR, PAIRED)}

    def measured(at, behind=None, exposure=1, **said) -> dict:
        """How much light either body of ``lit`` has on the mean."""
        light = metered(lambda darker: lit(at, exposure=exposure * darker, tonemap="none", **said), *PICTURE_OF, within=sum(masks.values()) > 0)
        return {name: float(light[mask].mean()) for name, mask in masks.items()}

    def dial(each: Dial):
        before = each.call(each.unsaid, measured)
        cells = [(f"{value:g}", each.call(value), each.call(value, measured)) for value in each.values]
        if each.word == "between":
            cells.append(("0.5, mixed as it is kept", lit(between(0.5, False)), measured(between(0.5, False))))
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
    times = SUNLIGHT / (CANDELA * float(brings @ LUMINANCE))        # how many times as much light there is there as the set is given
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
                    kit.table([(name, f"{float(f'{light * times:.3g}'):,.0f}", f"{float(f'{light:.3g}'):,.0f}") for name, light in (
                        ("Lux from the sky", CANDELA * sky), ("Lux from the sun", CANDELA * sun), ("Sheet's white, cd/m²", CANDELA * at.white),
                        ("The sun, cd/m²", CANDELA * float(brings @ LUMINANCE) / lamp.covers))], heads=("", "there", f"here, −{log2(times):.1f} stops")),
                    kit.listing(kit.source(lamp_of), marked=("directional_light", "angular_size"), font_size=9)),
        spans=(6, 3, 3))


PAGE = 5136 + 174 * len(PLACES) + 297 * ceil((len(WHITES) + 2) / 3) + 271 * ceil(len(DIALS) / 2)


@sketch(size=(1440, PAGE), pixel_ratio=2, capture_at=1)
def environment_maps():
    return kit.stage(
        *head(),
        kit.section("Any place over any surface", crossing(), index=1,
                    note="A row is one call, and another name in it is another row. Each thing takes the place in a way of its own."),
        kit.section("How a sheet is made", *makers(), index=2, note="One studio, said once, by whatever draws."),
        kit.section("Pictures of another shape", *other_shapes(), index=3,
                    note="What was given, the sheet it comes to, and three things in that. A picture of the room is taken for its walls: "
                         f"{lost_past_white(ROOM.light, BALL_WHITE):.0%} of its light, all of it in the windows, is past white."),
        kit.section("How much light a sheet holds", *white_is_told(), index=4,
                    note="The lake with its sun left on. A sheet has 256 levels, so when white stands for more, all else has fewer."),
        kit.section("Where the ground is", ground_steps(), index=5, note="A sheet knows which way, and not how far. Each step from two heights."),
        kit.section("As rough as that", *rough_rows(), index=6,
                    note="Metal from 0 to 1, over the sheet blurred as widely as metal so rough sends light apart. From 0.25 to 0.55 it has a grain, "
                         "where few of the ways that are asked meet a window."),
        kit.section("What is said of a place", dials(), index=7,
                    note="One word each in three pictures, and how many times the light of either body it makes, read back from its pixels."),
        title="A place on one sheet",
        subtitle="All the light round a point, painted, shot or built. Then what stands in it, and what is lost on the way.",
        footer="No word says these yet. A mirror shows neither its neighbours nor its own shadow: the soft dark under each body here is painted on "
               "the sheet it mirrors. A wet ground mirrors the place and not what stands on it. Glass bends only what is in the picture.",
        stylesheet=LOOK)
