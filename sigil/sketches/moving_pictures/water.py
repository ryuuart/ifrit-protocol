"""The pond a darter hovers over, by day and at dusk: a bank out of focus, still water that gives it back, and one reed that is in focus."""

from functools import cache
from math import sin
from random import Random

from sigil import Gradient, Graphics, Image, Path
from sigil.compositor import stack
from sigil.filters import displacement_map
from sigil.fills import turbulence

from .look import still

WIDTH, HEIGHT = 1280, 720
SHORE = 0.60                                    # how far down the picture the water begins

DAY = {"sky": ("#0e1f1c", "#3f5a2e", "#8f9a4a"), "leaves": ("#b9c45a", "#6f8f3c", "#e8d98a", "#2f5a3c"), "strength": 0.34, "reed": ("#c9d27a", "#1a2a16"), "deep": "#07130f"}
DUSK = {"sky": ("#1a1530", "#7a3350", "#ff9a4a"), "leaves": ("#ff9a4a", "#ffc27a", "#a3405a", "#4a2850"), "strength": 0.24, "reed": ("#ff9a5a", "#140c14"), "deep": "#0c0a18"}


def _pen() -> Graphics:
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    return graphics


def _bank(palette, chance: Random) -> Graphics:
    """What stands behind the water, as a lens that is set for something nearer shows it: each spot of light is a disc."""
    high, middle, low = palette["sky"]
    pen, shore = _pen(), HEIGHT * SHORE
    pen.fill(Gradient.linear(0, 0, 0, shore, [(high, 0), (middle, 0.62), (low, 1)]))
    pen.rect(0, 0, WIDTH, shore)
    for _ in range(38):                         # stems, dark and very soft
        x, wide = chance.uniform(-40, WIDTH), chance.uniform(14, 60)
        pen.fill(_faint(palette["deep"], chance.uniform(0.10, 0.42)))
        pen.polygon([(x, shore), (x + wide, shore), (x + wide * 0.6 + chance.uniform(-60, 60), shore - chance.uniform(180, 460)), (x + wide * 0.4, shore - 120)])
    return pen


def _faint(color: str, alpha: float) -> str:
    return f"{color[:7]}{round(255 * alpha):02x}"


def _discs(palette, chance: Random) -> Graphics:
    pen, shore = _pen(), HEIGHT * SHORE
    with pen.layer(blend_mode="plus-lighter"):
        for _ in range(74):
            y = shore * chance.betavariate(2.4, 1.7)
            pen.fill(_faint(chance.choice(palette["leaves"]), palette["strength"] * chance.uniform(0.15, 0.9)))
            pen.circle(chance.uniform(-20, WIDTH + 20), y, chance.uniform(12, 42))
    return pen


def reed(palette, *, x: float = 1118, top: float = 60) -> Graphics:
    """One bulrush at the right, lit down one edge, with a leaf that has bent over; beneath, what the water has of it."""
    pen, (lit, dark) = _pen(), palette["reed"]
    shore = HEIGHT * 0.80
    for sign, share in ((1, 1.0), (-1, 0.5)):
        with pen.layer(opacity=share):
            def at(y):
                return y if sign > 0 else 2 * shore - y
            pen.fill(Gradient.linear(x - 4, 0, x + 4, 0, [(dark, 0), (dark, 0.55), (lit, 1)]))
            pen.polygon([(x - 3.5, at(shore)), (x - 2, at(top)), (x + 2, at(top)), (x + 3.5, at(shore))])
            pen.fill(Gradient.linear(x - 13, 0, x + 13, 0, [("#1c0f08", 0), ("#4a2712", 0.7), (lit, 0.97), (lit, 1)]))
            low, high = sorted((at(top + 34), at(top + 176)))
            pen.rect(x - 12, low, 24, high - low, 12)
            leaf = Path()
            leaf.move_to(x - 4, at(shore))
            leaf.bezier_curve_to(x - 26, at(shore - 190), x - 70, at(shore - 330), x - 190, at(shore - 292))
            leaf.bezier_curve_to(x - 84, at(shore - 296), x - 40, at(shore - 170), x + 6, at(shore))
            leaf.close()
            pen.fill(Gradient.linear(x - 190, 0, x, 0, [(lit, 0), (dark, 1)]))
            pen.path(leaf)
    return pen


@cache
def ground(dusk: bool) -> Image:
    """The pond with nothing over it."""
    palette, chance = (DUSK, Random(21)) if dusk else (DAY, Random(8))
    bank = stack(stack(_bank(palette, chance)).blurred(22), stack(_discs(palette, chance)).blurred(1.6))
    behind = still(bank, WIDTH, HEIGHT)
    shore = HEIGHT * SHORE
    water = _pen()
    water.scale(1, -1)
    water.image(behind, 0, -2 * shore)
    deep = _pen()
    deep.fill(Gradient.linear(0, shore, 0, HEIGHT, [(_faint(palette["deep"], 0.10), 0), (_faint(palette["deep"], 0.80), 1)]))
    deep.rect(0, shore, WIDTH, HEIGHT - shore)
    ripple = turbulence(type="fractalNoise", base_frequency=(0.004, 0.05), num_octaves=3)
    moved = displacement_map(stack(water).blurred(3), ripple, scale=34)
    edge = _pen()
    edge.fill(_faint(palette["deep"], 0.72))
    for x in range(-40, WIDTH + 40, 22):        # what grows along the far bank, and its other half in the water
        high = 5 + 15 * chance.random() ** 2 + 16 * max(0.0, sin(x / 173) * sin(x / 61 + 1))
        edge.polygon([(x, shore + 3), (x + 34, shore + 3), (x + 22, shore - high), (x + 11, shore - high * 0.8)])
        edge.polygon([(x, shore), (x + 34, shore), (x + 22, shore + high * 0.7), (x + 11, shore + high * 0.5)])
    return still(stack(behind, _below(moved, shore), deep, stack(edge).blurred(4.5)), WIDTH, HEIGHT, ground="#000000")          # what was made soft has let go of its edges, and a painting covers all


def _below(drawing, shore: float) -> Graphics:
    """A drawing kept to what is under the shore."""
    pen = _pen()
    with pen.layer(clip=Path.rect(0, shore, WIDTH, HEIGHT - shore)):
        # What was moved aside at the edges of the picture left them bare, and a little larger they are out of it. A picture is made of the drawing
        # first: a drawing that is given a size is drawn in that much room, and not larger.
        pen.image(still(drawing, WIDTH, HEIGHT), -30, -12, WIDTH + 80, HEIGHT + 24)
    return pen
