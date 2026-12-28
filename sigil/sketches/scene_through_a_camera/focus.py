"""What is in focus: a lens with an opening, made of many pictures taken from all over it, and guessed from one picture and its depth."""

from dataclasses import replace
from functools import cache
from math import pi, sqrt

import numpy as np

from sigil import io, kit, scales
from sigil.elements import Element, text
from sigil.plot import label, rules
from sigil.world import Object, camera, material

from scene_through_a_camera.lens import FILM_HIGH, axes, fov
from scene_through_a_camera.masonry import many, sheets, turned
from scene_through_a_camera.page import RED, framed
from scene_through_a_camera.square import BALL, BALL_AT, BULBS, EXPOSURE, NORTH, TREE, forms
from scene_through_a_camera.square import PLACES as BULBS_HANG
from scene_through_a_camera.stills import DENSITY, photographed, pixels

WIDE, HIGH, LENS, OPENING = 326, 217, 50, 0.16  # the pictures, the lens, and how wide it is open in metres
EYE, TOWARD = (-8.7, 0.95, 10.0), (-8.75, 1.32, 0.0)
PLACES = 48                                     # how many places of the opening a picture is taken from
HEADROOM = 6.0                                  # how many times brighter than white a light may be before it is lost
FARTHEST = 60.0

GOLDEN = pi * (3 - sqrt(5))
SPREAD = np.sqrt((np.arange(PLACES) + 0.5) / PLACES)
DISC = np.column_stack([SPREAD * np.cos(np.arange(PLACES) * GOLDEN), SPREAD * np.sin(np.arange(PLACES) * GOLDEN)])     # places spread evenly over a disc of radius 1


def linear(coded: np.ndarray) -> np.ndarray:
    return np.where(coded <= 0.04045, coded / 12.92, ((coded + 0.055) / 1.055) ** 2.4)


def coded(light: np.ndarray) -> np.ndarray:
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)


def neutral(light: np.ndarray) -> np.ndarray:
    """The curve that the other photographs go through, for light that was added up here first."""
    least = light.min(axis=2, keepdims=True)
    light = light - np.where(least < 0.08, least - 6.25 * least**2, 0.04)
    peak = np.maximum(light.max(axis=2, keepdims=True), 1e-6)
    start = 0.8 - 0.04
    pressed = 1 - (1 - start) ** 2 / (peak + 1 - 2 * start)
    share = 1 - 1 / (0.15 * (peak - pressed) + 1)
    return np.where(peak < start, light, light * pressed / peak * (1 - share) + pressed * share)


def developed(light: np.ndarray) -> object:
    return io.image((coded(neutral(light)) * 255).round().astype(np.uint8))


def light_at(eye, toward, millimetres: float, width: int, height: int) -> np.ndarray:
    """The light that falls on each pixel, taken dark enough to keep what is brighter than white."""
    view = camera(tuple(eye), tuple(toward), fov=fov(millimetres))
    return linear(pixels(photographed(view, width, height, exposure=EXPOSURE / HEADROOM, tonemap="none"))) * HEADROOM


def slid(picture: np.ndarray, across: float, down: float) -> np.ndarray:
    """A picture moved by a part of a pixel, its edges held."""
    for axis, by in ((1, across), (0, down)):
        whole = int(np.floor(by))
        part, places = by - whole, np.arange(picture.shape[axis])
        one, two = (np.take(picture, np.clip(places - whole - step, 0, picture.shape[axis] - 1), axis=axis) for step in (0, 1))
        picture = one * (1 - part) + two * part
    return picture


def opened(eye, toward, millimetres: float, opening: float, focused: list[float], width: int, height: int) -> list[object]:
    """Pictures through a lens so wide open, one for each distance in ``focused``: the mean of what is seen from places all over the opening.

    From a place to one side everything is seen moved the other way, the near things most. Sliding each picture back by as much as things
    at one distance have moved leaves those where they were and all the rest spread over a disc, which is what a lens does.
    """
    ahead, right, above = axes(eye, toward)
    zoom = height * DENSITY * millimetres / FILM_HIGH                     # pixels to a metre, a metre off
    whole = [0.0 for _ in focused]
    for x, y in DISC * opening / 2:
        aside = right * x + above * y
        light = light_at(np.asarray(eye) + aside, np.asarray(toward) + aside, millimetres, width, height)
        for number, distance in enumerate(focused):
            whole[number] = whole[number] + slid(light, zoom * x / distance, -zoom * y / distance) / PLACES
    return [developed(light) for light in whole]


@cache
def _ramp():
    return material(color_texture=io.image(np.repeat(np.arange(256, dtype=np.uint8)[None, :, None], 3, axis=2)), unlit=True, double_sided=True)


# A picture tells 256 greys apart. Each of these spans is given all of them, in a picture of its own, so that a ball is round in it and not in steps.
SPANS = [(2.0, 6.5), (6.5, 12.0), (12.0, 24.0), (24.0, FARTHEST)]


def how_far(eye, toward, millimetres: float, width: int, height: int) -> np.ndarray:
    """The distance of what each pixel shows. Every corner of the square is given its distance as the place it takes on a ramp of greys."""
    ahead, _, _ = axes(eye, toward)
    lamp = turned([(0, 0.075), (0.053, 0.053), (0.075, 0), (0.053, -0.053), (0, -0.075)], 12)
    solids = [*forms().values(), many(lamp, BULBS_HANG, np.zeros((BULBS, 3)), np.ones(BULBS)), sheets([[(-52, 0, 52), (52, 0, 52), (52, 0, -52), (-52, 0, -52)]])]
    view = camera(tuple(eye), tuple(toward), fov=fov(millimetres))

    def read(near: float, far: float) -> np.ndarray:
        things = []
        for form in solids:
            # Past either end of the ramp its last grey is held, so what is nearer than the span is black and what is farther white.
            share = ((form.points - eye) @ ahead - near) / (far - near)
            things.append(Object(replace(form, uvs=np.column_stack([(share * 255 + 0.5) / 256, np.full(len(share), 0.5)])).mesh(), _ramp()))
        shown = pixels(photographed(view, width, height, things, moved=False, lit=[], environment=None, background="white", tonemap="none", samples=1))[..., 0]
        return near + shown * (far - near)

    # Where the ground runs away from the eye one pixel holds more than a whole span, and only the picture of all of them can say which it is in.
    rough = read(0, FARTHEST)
    told = rough
    for near, far in SPANS:
        told = np.where((rough >= near) & (rough < far), np.clip(read(near, far), rough - 0.5, rough + 0.5), told)
    return told


def guessed(light: np.ndarray, far: np.ndarray, distance: float, zoom: float) -> np.ndarray:
    """The same lens from one picture: each pixel gathers from those round it whose disc is wide enough to reach it."""
    size = np.clip(zoom * OPENING / 2 * (1 / distance - 1 / np.maximum(far, 0.5)), -40, 40)
    radius = np.abs(size)
    widest, (rows, columns) = radius.max(), np.indices(far.shape)
    total, weight = light * 0.05, np.full((*far.shape, 1), 0.05)
    for x, y in DISC * widest:
        r, c = np.clip(rows + round(y), 0, far.shape[0] - 1), np.clip(columns + round(x), 0, far.shape[1] - 1)
        theirs = radius[r, c]
        # What lies behind does not spread over what is sharp before it.
        reach = np.where(far[r, c] > far + 0.3, np.minimum(theirs, radius), theirs)
        share = np.clip(reach - np.hypot(x, y) + 1, 0, 1)[..., None] / np.maximum(theirs, 0.7)[..., None] ** 2
        total, weight = total + light[r, c] * share, weight + share
    return total / weight


def in_focus() -> list[Element]:
    ahead, _, _ = axes(EYE, TOWARD)
    subjects = [("the ball", float(np.dot(np.subtract((-10, BALL, BALL_AT), EYE), ahead))), ("the tree", float(np.dot(np.subtract((TREE[0], 2, TREE[1]), EYE), ahead))), ("the arches", float(np.dot(np.subtract((-7, 3, NORTH), EYE), ahead)))]
    distances = [distance for _, distance in subjects]
    zoom = HIGH * DENSITY * LENS / FILM_HIGH
    pinhole, far = light_at(EYE, TOWARD, LENS, WIDE, HIGH), how_far(EYE, TOWARD, LENS, WIDE, HIGH)
    many_ = opened(EYE, TOWARD, LENS, OPENING, distances, WIDE, HIGH)
    nearest = float(far.min())
    depth = io.image(np.repeat((255 * (1 - np.log(FARTHEST / np.maximum(far, nearest)) / np.log(FARTHEST / nearest)))[..., None], 3, axis=2).astype(np.uint8))
    first = [kit.figure(framed(developed(pinhole), WIDE, HIGH), label="Through a pinhole", caption="What a camera here sees. Everything is sharp.")]
    second = [kit.figure(framed(depth, WIDE, HIGH), label="How far each pixel is, near in black", caption="The square once more, each corner given its distance by hand as a grey, for want of a word that tells it.")]
    third = [text("One picture does not hold what is behind the edge of a near thing, and a wide lens sees round it. So the guess is wrong in rings: round the ball and the tree where they are out of focus. It is wrong round each bulb, because its glow is drawn on a card and has no distance of its own. And it is wrong a little at every fine edge, in leaves and in the joints of the brick, which forty-eight pictures smooth and one does not.", classes="caption", width=WIDE)]
    for (name, distance), picture in zip(subjects, many_):
        one = guessed(pinhole, far, distance, zoom)
        off = np.abs(coded(neutral(one)) - pixels(picture)).max(axis=2)
        first.append(kit.figure(framed(picture, WIDE, HIGH), label=f"Focused on {name}", caption=f"{distance:.1f} m. The mean of {PLACES} pictures."))
        second.append(kit.figure(framed(developed(one), WIDE, HIGH), label="The same from one picture", caption="Each pixel spread by its distance."))
        third.append(kit.figure(framed(io.image(np.repeat((255 * (1 - np.clip(off * 2.5, 0, 1)))[..., None], 3, axis=2).astype(np.uint8)), WIDE, HIGH, border=(1, "solid", kit.PALETTE.rule)), label="One less the other, in ink", caption=f"{(off > 0.1).mean():.1%} of it is off by more than a tenth of white."))
    eye, toward = (13.0, 24.0, 24.0), (-4.6, 1.0, -2.0)
    middle = float(np.linalg.norm(np.subtract(toward, eye)))
    wide, high = 672, 336
    toy, = opened(eye, toward, 40, 2.4, [middle], wide, high)
    # A point is spread over a disc as wide as the opening looks from there, less what it looks from where the lens is focused.
    lines = {name: [(z, OPENING * zoom / DENSITY * abs(1 / distance - 1 / z)) for z in np.geomspace(3, 40, 90)] for name, distance in subjects}
    chart = kit.chart(lines, rules(y=1, stroke=RED, stroke_dasharray=(3, 3)), label("sharp below here", 3.1, 1, text_align="left", offset=(0, -8), color=RED), x=scales.log((3, 40)), x_ticks={z: f"{z}" for z in (3, 5, 8, 12, 20, 40)}, y=(0, 24), y_ticks=(0, 10, 20), height=218,
                      names_at={"the ball": 24, "the tree": 34, "the arches": 4.3})
    at_forty = OPENING * zoom / DENSITY * abs(1 / distances[0] - 1 / 40)
    return [
        kit.comparison(*first), kit.comparison(*second), kit.comparison(*third),
        kit.columns(
            kit.figure(framed(toy, wide, high), label="Open as wide as a gate", caption=f"From {eye[1]:.0f} m up, through an opening of 2.4 m, focused on the middle of the square. The eye has only met so shallow a focus close to small things, so it takes the square for a toy."),
            kit.figure(chart, label="How wide a point is spread, in units of the page, by how far off it stands", caption=f"Across, in metres. A picture above is {WIDE} units wide, and the lens is open {OPENING * 1000:.0f} mm, more than any 50 mm lens is, so that it shows at this size. Focused on the ball, a bulb at 40 m is a disc {at_forty:.0f} units across."),
            spans=(6, 6)),
    ]
