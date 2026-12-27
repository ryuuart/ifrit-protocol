"""Noise: how it is summed, whether its channels agree, and what each kind is good for, which is one question."""

from __future__ import annotations

from colorsys import rgb_to_hsv
from math import tau

import numpy as np

from sigil import Graphics, Path, filters, io, kit
from sigil.compositor import layer, solid, stack
from sigil.elements import box, canvas, image, row, text
from sigil.fills import dots, turbulence

from .marble import BLEED, BUFF, MADDER, OCHRE, PRUSSIAN, window
from .measured import lightness, pixels

FREQUENCY, OCTAVES, SEED = 0.035, 4, 4
SMALL = 325, 170                                                # a window on a field
PUSH = 46                                                       # how far a push goes from the darkest of a field to its lightest, in units
KRAFT, HUE = "#c99f6b", 33                                      # a brown paper, and where on the circle of colours it is
INK, ASH, RED, PAPER = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm, kit.PALETTE.background
WHOLE = [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1]     # leaves the colours and makes all of it opaque


def apart(kind: str = "fractalNoise", octaves: int = OCTAVES, **at):
    """Three channels that owe each other nothing."""
    return filters.color_matrix(turbulence(type=kind, base_frequency=FREQUENCY, num_octaves=octaves, seed=SEED, **at), WHOLE)


def alike(octaves: int = OCTAVES, frequency=FREQUENCY, **at):
    """One number from black to white, so three channels that agree."""
    return turbulence("black", "white", type="fractalNoise", base_frequency=frequency, num_octaves=octaves, seed=SEED, **at)


KINDS = {
    "Four numbers": (lambda: apart(), 'turbulence(type="fractalNoise")',
                     "Red, green, blue and how opaque it is, each by itself. The last is set to whole here."),
    "Folded": (lambda: apart("turbulence"), 'turbulence(type="turbulence")', "What would fall below nothing is folded up, and leaves creases."),
    "One number": (lambda: alike(), 'turbulence("black", "white")', "Given colours to lie between, it is one number at each place."),
    "One, drawn out": (lambda: alike(frequency=(0.005, 0.14)), "base_frequency=(.005, .14)", "Slow one way and quick the other: a fibre."),
}


def drops(**at):
    return dots(MADDER, PRUSSIAN, OCHRE, PRUSSIAN, spacing=20, radius=(5, 8.5), background=BUFF, seed=2, **at)


def pushed(field):
    """Drops of paint, moved by a field. The field is laid from the corner of the window, though both go on past it."""
    return window(filters.displacement_map(drops(), field(x=BLEED, y=BLEED), scale=PUSH), *SMALL)


def lit(field):
    bright = filters.color_matrix(field, [1, 0, 0, 0, 0.35, 0, 1, 0, 0, 0.35, 0, 0, 1, 0, 0.35, 0, 0, 0, 1, 0])
    return stack(solid(KRAFT), layer(bright, blend_mode="multiply"))


# What is measured of them.

def correlation(found: np.ndarray) -> float:
    """How far red and green rise and fall together: 0 not at all, 1 always."""
    return float(np.corrcoef(found[..., 0].ravel(), found[..., 1].ravel())[0, 1])


def channels(found: np.ndarray):
    return row(*(image(io.image(np.rint(found[..., at] * 255).astype("uint8")), width=103, height=54) for at in range(3)), gap=8)


def agreement(found: np.ndarray, accent: bool = False):
    """Red across against green up, a dot for some of the pixels, and how far the two agree over all of them."""
    chosen = found[::5, ::9].reshape(-1, 3)[:, :2]

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK + "80")
        pen.instances(DOT, np.stack([chosen[:, 0] * pen.width, (1 - chosen[:, 1]) * pen.height], 1))
        pen.text_style(kit.SANS, 9.5)
        pen.fill(ASH)
        pen.text("green", 5, 13)
        pen.text("red", pen.width - 20, pen.height - 5)
    number = kit.numeral(f"{correlation(found):.2f}", minor=True, font_size=44, color=INK, caption="correlation, red to green")
    return row(kit.well(draw, width=103, height=74, padding=0, flex_shrink=0), number, gap=16, align_items="flex-end")


DOT = Path.circle(0, 0, 0.8)


def reach_of(found: np.ndarray) -> tuple[float, float]:
    """How far a push by a field goes along the one diagonal, and how far across that, in units."""
    red, green = (found[..., at].ravel() - 0.5 for at in (0, 1))
    return tuple(float(np.std(part)) * PUSH / 2 ** 0.5 for part in (red + green, red - green))


def looks(found: np.ndarray):
    """From points of what was pushed to the places they show."""
    high, wide = found.shape[:2]
    down, across = np.mgrid[12:high:22, 14:wide:24]
    push = (found[down, across, :2] - 0.5) * PUSH
    ends = np.stack([across, down, across + push[..., 0], down + push[..., 1]], axis=-1).reshape(-1, 4)

    def draw(pen: Graphics):
        pen.stroke([(RED, 1.8), (PAPER, 3.6)])
        pen.lines(ends)
        pen.no_stroke()
        pen.fill(RED)
        for x, y in ends[:, :2].tolist():
            pen.circle(x, y, 2.0)
    return canvas(draw, position="absolute", inset=0)


def hues(found: np.ndarray) -> float:
    """Between how many degrees of the circle of colours nine tenths of the pixels lie."""
    turns = np.array([rgb_to_hsv(*pixel)[0] * 360 for pixel in found[::6, ::6].reshape(-1, 3)])
    return float(np.subtract(*np.percentile((turns - HUE + 180) % 360 - 180, (95, 5))))


def colors_of(found: np.ndarray):
    """Forty-four of the colours that are there, from the darkest to the lightest."""
    chosen = found[9::27, 6::29].reshape(-1, 3)
    chosen = chosen[np.argsort(chosen.sum(axis=1))][np.linspace(0, len(chosen) - 1, 44).astype(int)]
    return kit.strip(["#" + "".join(f"{round(part * 255):02x}" for part in color) for color in chosen], height=16)


def measured() -> dict[str, np.ndarray]:
    asked = {**{name: call() for name, (call, *_) in KINDS.items()}, "push apart": apart(octaves=1), "push alike": alike(octaves=1),
             "lit apart": lit(apart()), "lit alike": lit(alike())}
    return dict(zip(asked, pixels(list(asked.values()), *SMALL, 1)))


# How it is summed.

SUMMED = (PRUSSIAN, 0.24), (BUFF, 0.76)


def octaves(wide: float, high: float):
    """One field in four bands, each with an octave more than the one before it, and its middle line against that of the first octave."""
    band = wide / OCTAVES
    noise = lambda count, left: turbulence(*SUMMED, type="fractalNoise", base_frequency=0.03, num_octaves=count, x=left)
    laid = lambda: box(*(box(width=band, height=high, background=noise(at + 1, -at * band)) for at in range(OCTAVES)), flex_direction="row",
                       width=wide)
    strips = pixels([noise(count + 1, 0) for count in range(OCTAVES)], wide, 20, 1)
    first = lightness(strips[0])[10]
    summed = np.concatenate([lightness(strips[at])[10][round(at * band):round((at + 1) * band)] for at in range(OCTAVES)])

    def draw(pen: Graphics):
        pen.no_fill()
        for levels, color in ((first, kit.PALETTE.sky), (summed, INK)):
            pen.stroke(color)
            pen.stroke_width(1.2)
            pen.polygon(np.stack([np.arange(len(levels)) + 0.5, pen.height * (1 - levels)], 1), closed=False)
    said = row(*(text(f"{'and ' if at else ''}{1 / 0.03 / 2 ** at:.1f} units, {1 / 2 ** at:g} strong", classes="caption",
                      width=band) for at in range(OCTAVES)))
    heads = row(*(text(f"{at + 1} octave{'s' if at else ''}", classes="label", width=band) for at in range(OCTAVES)))
    return heads, laid(), canvas(draw, height=46), said, text(kit.source(noise), classes="code")


def one_look(phase):
    """A stroke of paint under a comb, large: each point of it as it is shown, and the place that it is read from."""
    zoom, reach, apart_ = 4.0, 8.0, 44.0

    def draw(pen: Graphics):
        def offset(x):
            return reach * np.sin(tau * x / apart_ + phase())
        pen.translate(0, pen.height / 2)
        pen.scale(zoom)
        across = pen.width / zoom
        xs = np.linspace(0, across, 160)
        pen.no_fill()
        for y, color, wide in ((-15, OCHRE, 5), (0, PRUSSIAN, 7), (15, MADDER, 5)):
            pen.stroke(color)
            pen.stroke_width(wide)
            pen.polygon(np.stack([xs, y - offset(xs)], 1), closed=False)
        pen.stroke(PAPER)
        pen.stroke_width(0.5)
        pen.stroke_dasharray([1.4, 1.4])
        pen.line(0, 0, across, 0)
        pen.stroke_dasharray(None)
        for x in np.arange(5, across, 7.5):
            shown, spoken = -float(offset(x)), abs(x - 42.5) < 0.1
            pen.stroke([(RED if spoken else "#f4f2edcc", 0.9 if spoken else 0.45)])
            pen.line(x, shown, x, 0)
            pen.no_stroke()
            pen.fill(RED if spoken else PAPER)
            pen.circle(x, shown, 1.5 if spoken else 0.8)
            pen.circle(x, 0, 0.7 if spoken else 0.4)
            pen.no_fill()
    return draw
