"""An open star journal: four constellations of tinted light over a page of night sky, the leather showing at its edges.

A constellation is a chart of 31 squares a side, its stars joined by links.
Each link is a soft band with a bright line down its middle, between two
dashed rules whose dashes stand by turns, and is laid twice. Every star and
every laying of a link glows and fades by a period of its own, so no two
charts shimmer alike. The links are drawn in from star to star as the page
opens, chart after chart, and the gilt arrows that turn the page breathe.

EDIT THESE FIRST
  CHARTS — each constellation's colour, corner on the page, stars and links; a star is a square across and down.
  SILVER, PALED — the page's own light, and how far every colour is brought toward it.
  TICKS — the periods the stars and links take in turn, in twentieths of a second to a radian.
  RUNS — the sky: the swings across and down each run of stars follows, then how far apart, large and bright they are.
"""

import functools
import math
from dataclasses import dataclass

import numpy as np

from sigil import Gradient, Graphics, Path, brush, color, fills, motion, shapes, sketch
from sigil.elements import box, canvas, image, linear_gradient, radial_gradient, rule, text

WIDTH, PAGE_HEIGHT, BAND = 1200, 750, 78
UNIT = 3                                    # the journal is drawn on a grid of its own, three units to a step
SQUARE = 95 / 31 * UNIT
LINK = 4 * UNIT                             # how wide the body of a link is

LEATHER, WARM, DARK = "#2c1602", "#634913", "#0a0800"
GILT, OLIVE, DIM_OLIVE = "#9b7a2d", "#7d6c00", "#574e25"
SILVER, PALED = (0.80, 0.84, 0.93), 0.66
TICKS = 12, 16, 15, 16, 15, 20, 12, 18, 20, 19, 18, 17, 13, 20, 14, 18, 15, 13, 20, 19, 14, 18, 21, 15, 13, 16, 21

TAPER = 0.4 + 0.6 * np.sqrt(np.sin(np.linspace(0, np.pi, 33)).clip(0))      # a link is full in the middle
POINT = shapes.star(4, inner_radius=0.24, waist=0.047)

RUNS = [                                    # swings across and down, phase, units from star to star, size, opacity
    (3, 4, 40, 78, 0.9, 0.30), (5, 6, 90, 96, 0.6, 0.20), (7, 5, 20, 112, 0.5, 0.14),
    (2, 9, 65, 134, 1.5, 0.55), (9, 8, 15, 88, 0.7, 0.24), (4, 11, 75, 168, 2.1, 0.75),
]


def across(steps):
    return steps * UNIT - 30


@dataclass(frozen=True)
class Chart:
    name: str
    color: str
    corner: tuple[float, float]             # in steps of the grid, as is where the name stands
    named: tuple[float, float]
    stars: list[tuple[int, int]]
    links: list[tuple[int, int]]            # each two stars, counted from 1
    size: float = 1

    def place(self, star: int):
        return tuple(across(edge) + SQUARE * square for edge, square in zip(self.corner, self.stars[star - 1]))

    def shade(self, brightness: float, opacity: float):
        paled = color.mix(self.color, SILVER, PALED, space="srgb")
        return *(min(channel * brightness, 1) for channel in paled[:3]), opacity


CHARTS = [
    Chart("DISCIDIA", "#e01903", (45, 55), (85, 145),
          [(7, 2), (3, 6), (5, 12), (20, 11), (15, 17), (26, 21), (23, 27), (15, 25)],
          [(1, 2), (2, 3), (2, 4), (4, 5), (5, 7), (6, 7), (7, 8)]),
    Chart("ARMARA", "#b7bbb8", (109.5, 91.5), (165, 195),
          [(8, 4), (9, 15), (11, 26), (19, 25), (23, 14), (23, 4), (15, 7)],
          [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 1), (2, 5), (2, 7), (5, 7)], size=1.1),
    Chart("VICIO", "#00bdad", (200, 45), (240, 135),
          [(3, 8), (13, 9), (6, 23), (14, 16), (23, 24), (22, 16), (24, 4)],
          [(1, 2), (2, 7), (3, 4), (4, 7), (5, 6), (6, 7)]),
    Chart("AEVITAS", "#2ee400", (280, 110), (320, 200),
          [(15, 14), (7, 12), (3, 6), (21, 8), (25, 2), (13, 21), (9, 26), (17, 28), (27, 17)],
          [(1, 2), (2, 3), (1, 4), (4, 5), (1, 6), (6, 7), (6, 8), (4, 9)]),
]

STYLESHEET = [
    rule(":root", background="black", font_family="Menlo, SF Mono, Monaco, monospace"),
    rule(".leather, .page, .sky, .name, .arrow, .tab, .band", position="absolute"),
    rule(".leather", inset=(0, 0, BAND), background_blend_mode=["overlay", "normal"], background=[
        fills.turbulence("black", "white", type="fractalNoise", base_frequency=0.9, num_octaves=4, seed=21),
        radial_gradient(WARM, (LEATHER, 0.52), (DARK, 0.95))]),
    rule(".page", inset=(0, 15, BAND), background_blend_mode="screen", background=[
        radial_gradient("#181218", ("#0b080b", 0.354), ("black", 0.708), at="42% 38%"),
        radial_gradient("#120d12", ("#120d1240", 0.18), ("#120d1200", 0.36), at="78% 74%"), "black"]),
    rule(".sky", inset=0),
    rule(".name", font_family="Baskerville, Charter, Palatino, serif", font_size=19, letter_spacing=2.4,
         color="#ddddddbb"),
    rule(".arrow", width=30 * UNIT, height=15 * UNIT, background=linear_gradient(OLIVE, DIM_OLIVE),
         border_shape=shapes.arrow(width=0.17, head_width=0.5, head_length=0.42), stroke=color.with_alpha(GILT, 0.7),
         stroke_width=1.2),
    rule(".tab", left=across(402.75), width=72 * UNIT, height=15 * UNIT, stroke="#c2993899",
         stroke_width=1.2, stroke_align="inside",
         background=linear_gradient("to right", LEATHER, ("#231202", 0.6), DARK)),
    rule(".chosen", width=67 * UNIT, stroke="#c29938",
         background=linear_gradient("to right", WARM, ("#231202", 0.6), DARK)),
    rule(".band", inset="auto 0 0", height=BAND, padding=(2, 34, 0), gap=7, justify_content="center",
         background="#080706"),
    rule(".title", font_size=15, letter_spacing=1.8, color="#b8a880"),
    rule(".caption", font_size=12, letter_spacing=0.1, line_height=1.57, width=800, color="#ada691"),
]


def sky() -> Graphics:
    """Six runs of small stars, each strewn as if it went eighty times round nine points of a swinging figure."""
    pen = Graphics(WIDTH, PAGE_HEIGHT)
    pen.no_stroke()
    chance = np.random.default_rng(8000)
    for swings_across, swings_down, phase, spacing, size, opacity in RUNS:
        turned = np.linspace(0, 2 * math.tau, 10)
        corners = np.stack([600 + 645 * np.sin(swings_across * turned + math.radians(phase)),
                            375 + 435 * np.sin(swings_down * turned)], axis=1)
        reached = np.concatenate([[0], np.hypot(*np.diff(corners, axis=0).T).cumsum()])
        along = chance.uniform(0, reached[-1], int(80 * reached[-1] / spacing))
        places = np.stack([np.interp(along, reached, side) for side in corners.T], axis=1)
        places += chance.uniform((-spacing / 2, -300), (spacing / 2, 300), places.shape)
        pen.fill(color.with_alpha("#8f8fb3", opacity))
        pen.instances(shapes.star(4, inner_radius=0.26, waist=0.042, radius=0.68 * size), places,
                      scale=chance.uniform(0.15, 1.85, len(places)))
    return pen


@functools.lru_cache
def band(length: float, width: float) -> Path:
    return brush.ribbon(Path.lines([(0, 0, length, 0)]), width * TAPER)


def draw_link(pen, chart: Chart, length: float):
    """A link lying along the x axis: a bloom, a body and a line down it, between two dashed rules."""
    for width, opacity in ((2.1 * LINK, 0.055), (LINK, 0.135)):
        pen.fill(chart.shade(1, opacity))
        pen.path(band(length, width))
    pen.stroke_linecap("round")
    for width, brightness, opacity in ((25 / 64, 1, 0.309), (9 / 64, 1.45, 0.58)):
        pen.stroke(chart.shade(brightness, opacity))
        pen.stroke_width(width * LINK)
        pen.line(0, 0, length, 0)
    pen.stroke(chart.shade(1.35, 0.52))
    pen.stroke_width(1.4)
    for side, offset in ((0.95, 0), (-0.95, 5.8)):
        pen.stroke_dasharray([2.2, 9.4], offset)
        pen.line(0, side * LINK, length, side * LINK)


def draw_star(pen, chart: Chart, star: int):
    """A pointed star with a white heart in a halo, the larger the more links meet at it."""
    size = 2 * SQUARE * (0.74 + 0.15 * min(sum(star in link for link in chart.links), 4))
    pen.fill(Gradient.radial(0, 0, 1.054 * size, [
        (chart.shade(1, opacity), place) for place, opacity in ((0, 0.6), (0.22, 0.3), (0.55, 0.09), (1, 0))]))
    pen.circle(0, 0, 1.054 * size)
    pen.fill(chart.shade(1.15, 0.74))
    with pen.state():
        pen.scale(size / 2)
        pen.path(POINT)
    with pen.layer(blend_mode="plus-lighter"):
        pen.fill((0.92, 0.94, 1, 0.52))
        pen.circle(0, 0, 0.17 * size)


def glow(time: float, ticks: int) -> float:
    return motion.sine(time, 0.3875, 0.7375, period=math.tau * ticks / 20)


@sketch(size=(WIDTH, PAGE_HEIGHT + BAND), capture_at=6)
class AstralTome:
    def setup(self):
        self.sky = sky()

    def draw(self):
        breath = motion.sine(self.context.clock.time, 1 - 1 / 32, 1 + 1 / 32, frequency=5 / math.tau)
        return box(
            box(classes="leather"), box(classes="page"), image(self.sky, classes="sky"),
            canvas(self.constellations, classes="sky"),
            (text(chart.name, classes="name", left=across(chart.named[0]) - 4.3 * len(chart.name),
                  top=across(chart.named[1])) for chart in CHARTS),
            box(classes="arrow", left=across(367), top=across(125), scale=breath),
            box(classes="arrow", left=across(197), top=across(230), scale=breath, rotate="180deg"),
            (box(classes="tab chosen" if index == 1 else "tab", top=across(20 + 18 * index)) for index in range(4)),
            box(text("ASTRAL SORCERY · THE CONSTELLATION JOURNAL", classes="title"),
                text("Page 1 of 4 · Four square charts follow the journal's staggered layout; each star keeps its own "
                     "twinkle rhythm.", classes="caption"), classes="band"),
            stylesheet=STYLESHEET)

    def constellations(self, pen):
        time = self.context.clock.time
        pen.no_stroke()
        for order, chart in enumerate(CHARTS):
            for index, ticks in enumerate(TICKS[:2 * len(chart.links)]):
                laid, link = divmod(index, len(chart.links))
                (x, y), (to_x, to_y) = map(chart.place, chart.links[link])
                length = math.hypot(to_x - x, to_y - y)
                start = 0.16 * order + 0.025 * (2 * link + laid)
                drawn = motion.tween(time, 0, length + 28, "520ms", start, "quad-out")
                with pen.state():
                    pen.translate(x, y)
                    pen.rotate(math.atan2(to_y - y, to_x - x))
                    pen.scale(1, chart.size)
                    with pen.layer(opacity=glow(time, ticks), clip=Path.rect(-14, -14, drawn, 28)):
                        draw_link(pen, chart, length)
        for order, chart in enumerate(CHARTS):
            for star, ticks in enumerate(TICKS[2 * len(chart.links):][:len(chart.stars)], 1):
                with pen.state():
                    pen.translate(*chart.place(star))
                    pen.scale(chart.size * motion.tween(time, 0, 1, "380ms", 0.16 * order + 0.025 * star, "quad-out"))
                    with pen.layer(opacity=glow(time, ticks)):
                        draw_star(pen, chart, star)
