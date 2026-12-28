"""One mark at thousands of places in one call, on a page, in the dark and in a world."""

from functools import cache
from math import pi, tau

import numpy as np

from sigil import Gradient, Graphics, Path, fills, kit, motion
from sigil.color import rgba
from sigil.compositor import shader
from sigil.elements import Element
from sigil.signals import Readable
from sigil.world import camera, cuboid, instances, lathe, material

from .contour import contours
from .field import MILE, WIDTH, Grid
from .pen import CELL, DART, INK, PAPER, RED, filled, lines, pictured, stroked
from .sea import sea
from .streams import streamlines, swelling

TOP, HIGH = 226, 420                            # units: the strip of the chart that is filled
DARTS = 10_000
DARK, DARK_HIGH, FIRE_TOP = "#04070d", 330, 40
SPARKS = 2600
PINS = (84, 52)                                 # across and down the model
BOARD = (6.72, 4.16)                            # its size, in units of the world

#: Cyan to violet in bands that move with the clock, warmed to amber where the noise in ``input0`` runs high.
LIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let level = sample(input0, uv).r;
    let band = 0.5 + 0.5 * sin(9.0 * uv.x + 7.0 * uv.y - params.time * 1.7);
    let cold = mix(vec3<f32>(0.10, 0.62, 0.86), vec3<f32>(0.30, 0.22, 0.86), band);
    return vec4<f32>(mix(cold, vec3<f32>(1.0, 0.62, 0.20), smoothstep(0.60, 0.88, level) * 0.7), 1.0);
}
"""


# On a page.


@cache
def shores() -> list[np.ndarray]:
    """Every line between land and water, those of ponds among them."""
    return contours(sea().grid, sea().height, 0, least=150)


@cache
def strewn() -> tuple[np.ndarray, np.ndarray]:
    """Places over the water of the strip, as even as a grid and yet no grid, with the depth at each, just as many as are asked for."""
    grid = sea().grid
    each = 7.2
    while True:
        columns, rows = np.meshgrid(np.arange(int(WIDTH / each)), np.arange(int(HIGH / each)))
        jitter = np.stack([motion.random((columns, rows), -0.42, 0.42, seed=word) for word in ("across", "down")], axis=-1)
        places = ((np.stack([columns, rows], axis=-1) + 0.5 + jitter) * each).reshape(-1, 2) + (0, TOP)
        places = places[sea().depth(places) > 1]
        if len(places) >= DARTS:
            break
        each *= 0.99
    keep = np.sort(np.random.default_rng(1).permutation(len(places))[:DARTS])
    return places[keep], -grid.at(sea().height, places[keep])


def by_depth(depth: np.ndarray) -> np.ndarray:
    """Red where it is shoal, and through ink to a grey that is hardly seen where it is deep."""
    levels = np.array([1.0, 12.0, 20.0, 70.0, 120.0])
    shades = np.array([rgba(shade) for shade in (RED, RED, INK, "#4a463d", "#968f80")])
    return np.stack([np.interp(depth, levels, shades[:, channel]) for channel in range(shades.shape[1])], axis=1)


def ten_thousand(hour: Readable[float]) -> Element:
    places, depth = strewn()
    shades = by_depth(depth)

    def draw(pen: Graphics) -> None:
        x, y = sea().velocity(places, hour()).T
        fast = np.hypot(x, y) / MILE
        coasts(pen, TOP)
        pen.no_stroke()
        pen.instances(DART, places - (0, TOP), rotate=np.arctan2(y, x), scale=np.column_stack([2.6 + 8.5 * np.minimum(fast / 2.5, 1.2), 2.0 + 1.5 * np.minimum(fast / 2.5, 1.2)]), fill=shades)
    return kit.figure(pictured(draw, HIGH, background=PAPER), label=f"{DARTS:,} darts, and one call", caption="A strip of the chart. Each dart lies along the stream, is as long as the stream is fast, and is red where the water is shoal. All of them turn with the tide.")


def coasts(pen: Graphics, top: float) -> None:
    with pen.state():
        pen.translate(0, -top)
        filled(pen, CELL, "evenodd")
        lines(pen, shores(), closed=True)
        stroked(pen, INK, 1.4)
        lines(pen, shores(), closed=True)


def one_at_a_time(hour: Readable[float]) -> Element:
    """The same call with its arrays given one by one."""
    left, wide, high = 610.0, 340.0, 210.0
    places, depth = strewn()
    inside = (places[:, 0] > left) & (places[:, 0] < left + wide) & (places[:, 1] < TOP + high)
    here, shades = places[inside][::2], by_depth(depth[inside][::2])

    def drawing(has_turn: bool, has_size: bool, has_color: bool):
        def draw(pen: Graphics) -> None:
            x, y = sea().velocity(here, hour()).T
            fast = np.minimum(np.hypot(x, y) / MILE / 2.5, 1.4)
            filled(pen, INK)
            pen.instances(DART, here - (left, TOP), rotate=np.arctan2(y, x) if has_turn else 0, scale=3.0 + 5.0 * fast if has_size else 5.0, fill=shades if has_color else None)
        return draw
    said = (("Where", "instances(DART, places)", "A row (x, y) for each."), ("and which way", "rotate=heading", "One number for each, in radians."),
            ("and how large", "scale=speed", "One number for each, or two for its length and its width."), ("and in what colour", "fill=colours", "A row of four for each. All of them have one shape."))
    return kit.comparison(*(kit.figure(pictured(drawing(count > 0, count > 1, count > 2), high), label=name, code=code, caption=caption) for count, (name, code, caption) in enumerate(said)))


# In the dark.


@cache
def glow() -> Graphics:
    """A soft white light, that a tint gives its colour."""
    pen = Graphics(64, 64)
    pen.no_stroke()
    pen.fill(Gradient.radial(32, 32, 32, [("rgb(255 255 255)", 0), ("rgb(255 255 255 / 0.55)", 0.12), ("rgb(255 255 255 / 0.12)", 0.4), ("rgb(255 255 255 / 0)", 1)]))
    pen.circle(32, 32, 32)
    return pen


@cache
def alight() -> tuple[Path, np.ndarray, np.ndarray, np.ndarray]:
    """The streams of a strip as outlines, a head for every eighth, and places over the water with how hard it is sheared at each."""
    here = sea()
    window = Grid(0, FIRE_TOP, WIDTH, DARK_HIGH, 4)
    velocity = here.grid.at(here.ways[0], np.stack(window.places, axis=-1))
    found = streamlines(window, velocity, 13.0, slowest=0.02, shortest=60)
    outlines = []
    for line in found:
        gone = np.arange(len(line)) * 2.5
        outlines.append(swelling(line, np.clip(0.5 + 1.5 * np.hypot(*here.grid.at(here.ways[0], line).T) / MILE, 0.5, 3.4) * np.minimum(1, np.minimum(gone, gone[-1] - gone) / 40 + 0.05)) - (0, FIRE_TOP))
    speed = np.hypot(*np.moveaxis(here.ways[0], -1, 0)) / MILE
    sheared = np.hypot(*np.moveaxis(here.grid.slope(speed), -1, 0))
    tried = np.random.default_rng(6).uniform((0, FIRE_TOP), (WIDTH, FIRE_TOP + DARK_HIGH), (40_000, 2))
    hard = here.grid.at(sheared, tried) * (here.depth(tried) > 1)
    bright = np.random.default_rng(7).random(len(tried)) < np.minimum(hard / np.quantile(hard, 0.985), 1) ** 1.6
    chosen = np.flatnonzero(bright)[:SPARKS]
    return Path.polygons(outlines), np.array([line[-1] for line in found[::8]]) - (0, FIRE_TOP), tried[chosen] - (0, FIRE_TOP), np.minimum(hard[chosen] / np.quantile(hard, 0.985), 1)


def sea_fire(time: Readable[float]) -> Element:
    streams, heads, sparks, hard = alight()
    phase = motion.random(np.arange(len(sparks)), 0, tau, seed="phase")

    def draw(pen: Graphics) -> None:
        now = time()
        cloud = fills.turbulence(type="fractalNoise", base_frequency=0.006, num_octaves=4, seed=23, x=-16.4 * now)
        pen.no_stroke()
        with pen.layer(blend_mode="plus-lighter", opacity=0.75):
            pen.fill(shader(LIGHT, cloud, time=float(now)))
            pen.path(streams)
        # Each lights when it is stirred and dies away, a little out of step with the next.
        lit = hard * np.maximum(0, np.sin(now * 1.3 + phase)) ** 3
        pen.instances(glow(), sparks, scale=0.06 + 0.24 * lit, tint=np.column_stack([0.35 + 0.6 * lit ** 2, 0.85 + 0.15 * lit, np.ones(len(lit)), 0.15 + 0.85 * lit]), blend_mode="plus-lighter")
        pen.instances(glow(), heads, scale=0.42 + 0.08 * np.sin(now * 1.6 + np.arange(len(heads))), tint=np.tile([1.0, 0.86, 0.62, 0.9], (len(heads), 1)), blend_mode="plus-lighter")
        with pen.state():
            pen.translate(0, -FIRE_TOP)
            filled(pen, DARK, "evenodd")
            lines(pen, shores(), closed=True)
            stroked(pen, "#21303f", 1.2)
            lines(pen, shores(), closed=True)
    return kit.figure(pictured(draw, DARK_HIGH, background=DARK), label="By night", code='pen.instances(glow, places, tint=light, blend_mode="plus-lighter")',
                      caption=f"The north of the chart when the water is alight. It is brightest where it is torn, which is where a fast stream lies beside a slow one: {len(sparks):,} sparks of one soft white mark, each with a tint of its own, added to the light under them. "
                              "The streams are one fill, a shader whose colours are moved by a noise and by the clock, and every eighth ends in a lamp.")


# In a world.


def model_of_the_bed() -> Element:
    """Pins of one length stand through a board, each pushed up as high as the bed is there."""
    here = sea()
    across, down = np.meshgrid((np.arange(PINS[0]) + 0.5) / PINS[0], (np.arange(PINS[1]) + 0.5) / PINS[1])
    on_chart = np.column_stack([across.ravel() * WIDTH, down.ravel() * here.grid.height])
    high = here.grid.at(here.height, on_chart)
    up = 0.10 + (np.clip(high, -100, 60) + 100) / 160 * 1.05
    places = np.column_stack([(across.ravel() - 0.5) * BOARD[0], up, (down.ravel() - 0.5) * BOARD[1]])
    reach = 0.033
    # The head is round, so that somewhere on every pin a lamp is mirrored.
    head = [(reach * np.cos(turn), reach * 0.7 * (np.sin(turn) - 1)) for turn in np.linspace(0, pi / 2, 8)]
    profile = [(0, -1.3), (reach, -1.3), *head[:-1], (0, 0)]
    pins = [instances(lathe(profile, segments=20, material=worn), places[which], color=shades[which])
            for which, worn in ((high <= 0, material("white", metallic=1.0, roughness=0.34)), (high > 0, material("white", roughness=0.28, clearcoat=0.6)))
            for shades in [np.where((high > 0)[:, None], np.array(rgba(RED)[:3]), np.array(rgba("#ffdc8f")[:3]) * (0.55 + 0.45 * np.clip((high[:, None] + 100) / 100, 0, 1)))]]
    wood = material("#2a2622", roughness=0.45, clearcoat=0.4)
    scene = kit.studio(*pins, cuboid(BOARD[0] + 0.36, 0.5, BOARD[1] + 0.36, radius=0.05, position=(0, -0.27, 0), material=wood),
                       camera((-3.2, 4.9, 8.6), (0.05, -0.36, 0.1), fov="25.5deg"), reach=3.4, floor=-0.52, ground="#cfcabd", background="#cfcabd", height=560)
    return kit.figure(scene, label="In a world", code="world.instances(pin, places, color=colours)",
                      caption=f"The bed as a harbour office might keep it: {len(places):,} pins of one length, each pushed up through the board as far as the ground stands there, brass under water and red over it. Two objects, one for the metal and one for the lacquer, with a row of an array for each pin. "
                              "The sketch compute_variant has sets whose bodies are each moved by a rule as well.")


def section(time: Readable[float], hour: Readable[float]) -> list[Element]:
    return [ten_thousand(hour), one_at_a_time(hour), sea_fire(time), model_of_the_bed()]
