"""The stock fills on one shelf, each over the call that made it, with one line read across all of them.

A fill is a rule that answers a colour for every place, so a red line goes
slowly down each swatch, the same line on all, and what the rule answers along
it stands beneath: a strip of the colours themselves, and how light each is.
A field never comes round again, a tile does so after one repeat, and what is
laid from an outline goes by how far away that is. How often a tile comes round
and how much of it is inked are read from its own pixels.

Two large ones show how a rule comes to its answer. Noise is built up octave
by octave, each twice as fine and half as strong as the last. A distance is
the largest circle that fits between a place and the star, and the stops turn
that length into a colour. The two at the foot are not in stock: each is made
of two that are, which stand before it.

EDIT THESE FIRST
  FIELDS, TILES, SHAPED, RAMPS, ROUND: the shelf, a call each. Its words are its caption.
  HALFTONE, RIPPLE: two fills and what is made of both.
  NIGHT and the inks after it: the colours that everything here is mixed from.
  PASS: how many seconds the line takes down the swatches and back.
"""

from collections.abc import Callable
from math import cos, exp, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, io, kit, render, shapes, sketch, use_time
from sigil.color import with_alpha
from sigil.compositor import layer, solid, stack
from sigil.elements import box, canvas, linear_gradient, radial_gradient, rule, text
from sigil.fills import checker, distance, dots, grain, rays, rings, stripes, tile, turbulence
from sigil.filters import blur, contrast, displacement_map

NIGHT, NAVY, BONE, ASH = "#11151c", "#1d2b45", "#ece6d6", "#8a93aa"
GOLD, RED, BLUE = "#f0bf3a", "#c23a2a", "#2f7bd9"
CLEAR, WHITE, BLACK = "transparent", "white", "black"
PAPER, INK, HAIR, WARM = kit.PALETTE.background, kit.PALETTE.foreground, kit.PALETTE.rule, kit.PALETTE.warm
CHANNELS = "#d1493c", "#3f8f5c", "#2f6fc4"      # the lines of red, of green and of blue
PASS = 18

WIDE, HIGH, GAP = 210, 132, 20                  # one swatch, and the gutter between two
STRIP, RISE = 8, 40                             # how tall the strip of colours is, and the line of lightness under it
HALF = 3 * WIDE + 2 * GAP
DENSITY = 2                                     # pixels a unit that the swatches are read at

MIDDLE = {"x": WIDE / 2, "y": HIGH / 2}
DISC = shapes.circle(radius=20, **MIDDLE)
CARD = shapes.xywh(22, 24, 166, 84, corner_radius=14)
TOP = Path.line(0, 0, WIDE, 0)
STAR = shapes.star(6, inner_radius=0.68, radius=58, **MIDDLE)


class Stock(NamedTuple):
    """A fill on the shelf: its name, the call, a remark, and how it is shown.

    ``channels`` draws red, green and blue apart, ``handle`` is the line its colours stand on, and ``bleed`` is how far
    it goes on past the swatch every way.
    """

    name: str
    call: Callable
    remark: str = ""
    ground: str = CLEAR
    channels: bool = False
    handle: tuple | None = None
    bleed: float = 0


# What the fills are laid with. No fill of the stock has these ready, and each is a few lines.


def fading(color, reach, strength=1):
    """Stops for a colour that is strongest at an edge and falls off as light does, with no end that is seen."""
    return [(with_alpha(color, strength * exp(-4.5 * share) * (1 - share)), share * reach) for share in np.linspace(0, 1, 9)]


def staggered(spacing, radius, color):
    """A tile of two dots, the second half a step along and a row further down."""
    drawing = Graphics(spacing, 2 * spacing)
    drawing.no_stroke()
    drawing.fill(color)
    for across, down in (0.5, 0.5), (0, 1.5), (1, 1.5):
        drawing.circle(across * spacing, down * spacing, radius)
    return drawing


def scattered(side, count, smallest, largest, *colors):
    """A tile of dots by chance. One that lies over an edge is drawn at the edge across from it too, so none is cut."""
    drawing, chance = Graphics(side, side), np.random.default_rng(3)
    drawing.no_stroke()
    for index in range(count):
        (x, y), radius = chance.uniform(0, side, 2), chance.uniform(smallest, largest)
        drawing.fill(colors[index % len(colors)])
        for across in (-side, 0, side):
            for down in (-side, 0, side):
                drawing.circle(x + across, y + down, radius)
    return drawing


FIELDS = [
    Stock("Noise, in four channels", lambda: turbulence(type="fractalNoise", base_frequency=0.03, num_octaves=4),
          "Red, green and blue each have a noise of their own, and so has how much they cover.", BLACK, channels=True),
    Stock("Noise, folded", lambda: turbulence(base_frequency=0.02, num_octaves=5),
          "What would fall below zero is folded up again, channel by channel: dark, with creases.", BLACK, channels=True),
    Stock("Grain, drawn out", lambda: turbulence((BLACK, 0.15), (WHITE, 0.85), type="fractalNoise",
                                                 base_frequency=(0.09, 0.5), num_octaves=4),
          "One frequency across and a higher one down: threads, and finer threads in them."),
]

TILES = [
    Stock("Halftone", lambda: tile(staggered(11, 3.4, BONE)), ground=NIGHT),
    Stock("Stripes", lambda: stripes((GOLD, 6), (CLEAR, 10), angle="120deg"), ground=NIGHT),
    Stock("Sequence", lambda: stripes((NAVY, 18), (BONE, 6), (RED, 10), angle="90deg")),
    Stock("Checker", lambda: checker(NAVY, BONE, size=16)),
    Stock("Grid lines", lambda: stack(stripes((ASH, 1), (CLEAR, 19)), stripes((ASH, 1), (CLEAR, 19), angle="90deg")),
          ground=NIGHT),
    Stock("Speckle", lambda: tile(scattered(120, 34, 1.2, 4.2, BONE, GOLD)), ground=NIGHT),
]

SHAPED = [
    Stock("A disc that glows", lambda: distance(DISC, (BLUE, -3), (WHITE, -3), (WHITE, 0), *fading(BLUE, 34)),
          "One list of stops is the fill, the border and the light.", NIGHT),
    Stock("A card with its shadow", lambda: stack(
        distance(CARD, *fading(BLACK, 20, 0.3), y=4), distance(CARD, (RED, -2), (GOLD, -2), (GOLD, 0), (CLEAR, 0))),
        "The same outline twice, once soft and a little lower.", BONE),
    Stock("A star", lambda: distance(STAR, (GOLD, 0), (CLEAR, 0)),
          "Two stops at one place are an edge.", NIGHT),
]

CENTRE = (WIDE / 2, HIGH / 2)
RAMPS = [
    Stock("Linear", lambda: linear_gradient("to bottom right", RED, GOLD, BLUE),
          "Half way along, every channel turns.", channels=True, handle=((0, 0), (WIDE, HIGH))),
    Stock("Radial, to the corner", lambda: radial_gradient(RED, GOLD, BLUE),
          "The last colour is reached in the corner.", channels=True, handle=(CENTRE, (WIDE, HIGH))),
    Stock("Radial, to the side", lambda: radial_gradient(RED, GOLD, BLUE, size="closest-side"),
          "It is reached at the side, and holds from there on.", channels=True, handle=(CENTRE, (WIDE, HIGH / 2))),
]
ROUND = [
    Stock("Rings", lambda: rings((RED, 8), (BONE, 3), (NAVY, 5), **MIDDLE), "Runs of colour, outward."),
    Stock("Rays", lambda: rays(GOLD, NAVY, count=18, **MIDDLE), "Runs of colour, clockwise."),
    Stock("Grain in another", lambda: grain(rays(GOLD, NAVY, count=18, **MIDDLE), amount=0.4, size=2),
          "The same rays, each grain lighter or darker by chance."),
]

# These are lambdas and not functions with a ``def``, since of a lambda the caption prints the call alone.
SCREEN = lambda: dots(WHITE, background=BLACK, spacing=9, radius=2.25, softness=4.5, angle="18deg")
TONE = lambda: distance(TOP, ("#3b3b3b", 0), ("#d3d3d3", HIGH))
SQUARES = lambda: checker(NAVY, ASH, size=14)
SWELL = lambda: blur(stripes(("#80cf80", 23), ("#803180", 23), angle="90deg"), (7, 0))

HALFTONE = [
    Stock("A screen of soft dots", SCREEN, "Light in the middle of a dot, and darker evenly outward."),
    Stock("+ a tone", TONE, "By how far the top edge is: dark there, light at the foot."),
    Stock("= a halftone that swells",
          lambda: stack(contrast(stack(SCREEN(), layer(TONE(), opacity=0.5)), 14), layer(solid(GOLD), blend_mode="multiply")),
          "Where the mean of the two is over a half it prints, as on a printer’s film."),
]
RIPPLE = [
    Stock("A checker", SQUARES, "What is to be moved."),
    Stock("+ a wave", SWELL, "Two stripes, smeared until they rise and fall as one wave. Green says how far down each "
                             "place looks; at a half it looks no further.", bleed=28),
    Stock("= a ripple", lambda: displacement_map(SQUARES(), SWELL(), scale=28),
          "Each column takes its colour from higher up or lower down.", bleed=28),
]


# What a fill answers, read from its own pixels.


def laid(stock: Stock):
    """A swatch of a fill, over its ground."""
    return box(box(background=stock.call(), width=WIDE + 2 * stock.bleed, height=HIGH + 2 * stock.bleed, flex_shrink=0,
                   margin_top=-stock.bleed, margin_left=-stock.bleed),
               background=stock.ground, width=WIDE, height=HIGH, overflow="hidden")


def read(makers: list[Callable], width: float, height: float) -> list[np.ndarray]:
    """The pixels of some swatches of one size, each a row of rows of red, green and blue from 0 to 1.

    An element is drawn by a sketch and by nothing smaller, so the swatches are a sketch of their own, drawn once.
    """
    @sketch(size=(width, height * len(makers)))
    def swatches():
        return box([make() for make in makers], background=kit.PALETTE.cell)

    drawn = render(swatches, 0, pixel_ratio=DENSITY)
    pixels = np.frombuffer(drawn.rgba8(), np.uint8).reshape(len(makers), -1, drawn.width, 4)
    return list(pixels[..., :3] / 255)


def lightness(pixels: np.ndarray) -> np.ndarray:
    return pixels @ (0.2126, 0.7152, 0.0722)


def comes_round(levels: np.ndarray) -> float | None:
    """After how many units down its rows a picture is itself again: 0 where they are all alike, None if it never is."""
    shifts = np.arange(4, len(levels) * 3 // 4)
    apart = np.array([np.abs(levels[shift:] - levels[:-shift]).mean() for shift in shifts])
    if apart.max() < 1e-3:
        return 0
    low = [shift for shift, before, here, after in zip(shifts[1:], apart, apart[1:], apart[2:])
           if here < 0.25 * apart.max() and before >= here < after]
    # The last return, shared among all of them, is finer than a pixel.
    return low[-1] / round(low[-1] / low[0]) / DENSITY if low else None


def measured(pixels: np.ndarray) -> tuple[str, float | None]:
    """How a tile repeats and how much of it is not its commonest colour, in words, and its repeat across."""
    levels = lightness(pixels)
    across, down = comes_round(levels.T), comes_round(levels)
    # Whole repeats alone are weighed, so that a tile cut off at the edge counts for nothing.
    rows, columns = (int(side / DENSITY // length * length * DENSITY) if length else side
                     for side, length in zip(levels.shape, (down, across)))
    pixels = pixels[:rows, :columns]
    colors, counts = np.unique(pixels.reshape(-1, 3), axis=0, return_counts=True)
    away = np.linalg.norm(pixels - colors[counts.argmax()], axis=-1)
    ways = " and ".join(f"{round(length, 1):g} {way}" for length, way in ((across, "across"), (down, "down")) if length)
    said = f"Again every {ways}." if ways else "Never comes round."
    return f"{said}\n{np.mean(away > 0.5 * away.max()):.0%} inked.", across


# How one is shown.


def row_of(pixels: np.ndarray, y: float) -> np.ndarray:
    """What the swatch has at a height, between the two rows of pixels nearest it."""
    row = min(max(y * DENSITY - 0.5, 0), len(pixels) - 1.001)
    return pixels[int(row)] + (pixels[int(row) + 1] - pixels[int(row)]) * (row % 1)


def traced(pen: Graphics, levels: np.ndarray, width: float, color, weight: float = 1.1):
    """A line that is high where the levels are light, over the room that is ``RISE`` tall."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(weight)
    along = (np.arange(len(levels)) + 0.5) * width / len(levels)
    pen.polygon(np.stack([along, RISE * (1 - levels)], 1), closed=False)


def asked(pixels: np.ndarray, line: Callable[[], float], channels=False, across: float | None = None,
          handle: tuple | None = None, under: np.ndarray | None = None):
    """The red line over a swatch, and beneath it what the fill answers there."""
    height, width = (side / DENSITY for side in pixels.shape[:2])
    picture = io.image((pixels * 255).round().astype(np.uint8))

    def draw(pen: Graphics):
        y = line() * height
        if handle:
            (x0, y0), (x1, y1) = handle
            pen.stroke([(INK, 1.2), (BONE, 3.2)])
            pen.line(x0, y0, x1, y1)
            pen.fill(BONE)
            pen.stroke([(INK, 1.2)])
            for share in (0, 0.5, 1):
                pen.circle(x0 + (x1 - x0) * share, y0 + (y1 - y0) * share, 3)
        pen.stroke([(WARM, 1.4), (PAPER, 3.6)])
        pen.line(0, y, width, y)
        pen.translate(0, height + 6)
        pen.image(picture, 0, 0, width, STRIP,
                  source_rect=(0, min(int(y * DENSITY), len(pixels) - 1), pixels.shape[1], 1))
        pen.translate(0, STRIP + 6)
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.lines([(0, 0, width, 0), (0, RISE, width, RISE)])
        found = row_of(pixels, y)
        if under is not None:
            traced(pen, lightness(row_of(under, y)), width, kit.PALETTE.sky)
        if channels:
            for channel, color in enumerate(CHANNELS):
                traced(pen, found[:, channel], width, color)
        else:
            traced(pen, lightness(found), width, INK)
        if across:
            pen.no_stroke()
            pen.fill(WARM)
            pen.rect(0, RISE - 1, across, 3)

    return canvas(draw, position="absolute", inset=0)


DEEP = HIGH + STRIP + RISE + 14                 # a swatch with what is drawn beneath it


def specimen(stock: Stock, pixels: np.ndarray, line, repeats=False):
    """A fill under its name, with the line across it, over its call and what was measured of it."""
    said, across = measured(pixels) if repeats else (stock.remark, None)
    return box(
        text(stock.name, classes="label"),
        box(laid(stock), asked(pixels, line, stock.channels, across, stock.handle), position="relative", height=DEEP),
        text(kit.source(stock.call), classes="code"), text(said, classes="caption"), classes="figure", width=WIDE)


# The two large ones.

FREQUENCY, OCTAVES = 0.03, 4
CLOUD = (NAVY, 0.22), (BONE, 0.78)


def octaves(line):
    """One field in four bands, each with an octave more than the one before it."""
    band, tall = HALF / OCTAVES, HIGH + 36
    noise = lambda count, left: turbulence(*CLOUD, type="fractalNoise", base_frequency=FREQUENCY, num_octaves=count, x=left)

    def field():
        return box([box(width=band, height=tall, background=noise(place + 1, -place * band)) for place in range(OCTAVES)],
                   flex_direction="row", width=HALF)

    whole, smooth = read([field, lambda: box(width=HALF, height=tall, background=noise(1, 0))], HALF, tall)
    heads = [text(f"{place + 1} octave{'s' * (place > 0)}", classes="label", width=band) for place in range(OCTAVES)]
    feet = [text(f"{'and ' * (place > 0)}{1 / FREQUENCY / 2 ** place:.1f} units, {1 / 2 ** place:g} strong",
                 classes="caption", width=band) for place in range(OCTAVES)]
    return box(
        box(heads, flex_direction="row"),
        box(field(), asked(whole, line, under=smooth), position="relative", height=tall + STRIP + RISE + 14),
        box(feet, flex_direction="row"),
        text(kit.source(noise), classes="code"),
        text("The grey line is the first octave alone. Each one added strays half as far as the one before it, and "
             "twice as often.", classes="caption"), classes="figure")


CONTOUR, NEAREST, FARTHEST = 10, -60, 210       # units from one contour to the next, and the two ends of the scale
STOPS = (NAVY, -60), (BLUE, 0), (BONE, 0), (GOLD, 210)


def contoured(path: Path, scale: float = 1):
    """Colours by the distance from a path, with a hairline at every tenth unit."""
    return stack(distance(path, *STOPS, scale=scale),
                 distance(path, ("#0005", 0), ("#0005", 0.7 / scale), (CLEAR, 0.7 / scale), (CLEAR, CONTOUR),
                          repeat=True, scale=scale))


def nearness(time):
    """A place that wanders round a star, the circle that just touches it, and where that length falls on the stops."""
    tall, bar, scale = HIGH + 36, 16, HALF / (FARTHEST - NEAREST)
    star = shapes.star(6, inner_radius=0.55, radius=74, x=HALF / 2, y=tall / 2)

    def draw(pen: Graphics):
        turn = time() * tau / PASS + 0.55
        x, y = HALF / 2 + 236 * cos(turn), tall / 2 + 60 * sin(3 * turn)
        near_x, near_y, _, gap = star.nearest(x, y)
        away = -gap if star.contains(x, y) else gap
        with pen.layer(clip=Path.rect(0, 0, HALF, tall)):
            pen.no_fill()
            pen.stroke([(WARM, 1.6), (PAPER, 4)])
            pen.circle(x, y, gap)
            pen.line(x, y, near_x, near_y)
            pen.no_stroke()
            pen.fill(WARM)
            pen.circle(x, y, 3.5)
            pen.circle(near_x, near_y, 3.5)
        pen.translate((away - NEAREST) * scale, tall + 8)
        pen.fill(WARM)
        pen.stroke([(WARM, 3), (PAPER, 6)])
        pen.line(0, -4, 0, bar + 4)
        pen.no_stroke()
        pen.text_style(kit.SANS, 15, font_weight=700)
        pen.text_align("center", "top")
        pen.text(f"{away:.1f}".replace("-", "−"), max(0, 20 - (away - NEAREST) * scale), bar + 8)

    ends = [text(words, classes="caption") for words in (f"{-NEAREST} inside", f"{FARTHEST} outside")]
    edge = Path.rect(-900, -900, 900 - NEAREST, 1800)
    return box(
        text("How far is it to the star?", classes="label"),
        box(box(background=contoured(star), height=tall),
            box(background=contoured(edge, scale), height=bar, margin_top=8),
            box(ends, flex_direction="row", justify_content="space-between", margin_top=8),
            canvas(draw, position="absolute", inset=0), position="relative", height=tall + STRIP + RISE + 14),
        text(kit.source(lambda: distance(star, *STOPS)), classes="code"),
        text(f"A hairline every {CONTOUR} units. The bar is the same stops laid from a straight edge, so the red mark "
             "is the colour that the place is given.", classes="caption"), classes="figure")


def shelf(stocks: list[Stock], line, repeats=False):
    pixels = read([lambda stock=stock: laid(stock) for stock in stocks], WIDE, HIGH)
    return kit.comparison([specimen(stock, found, line, repeats) for stock, found in zip(stocks, pixels)])


@sketch(size=(1440, 2040), pixel_ratio=2, capture_at=4.75)
def stock_materials():
    time = use_time()

    def line() -> float:
        return 0.5 - 0.47 * cos(time() * tau / PASS)

    return kit.stage(
        kit.section("Fields", kit.columns(octaves(line), shelf(FIELDS, line)), index=1,
                    note="The rule is asked of the place itself, so no two places need be alike."),
        kit.section("Tiles", shelf(TILES, line, repeats=True), index=2,
                    note="The rule is asked of the place within one repeat. The red bar under a line is one repeat."),
        kit.section("Distances", kit.columns(nearness(time), shelf(SHAPED, line)), index=3,
                    note="The rule is asked how far an outline is, less than nothing inside it."),
        kit.columns(
            kit.section("Ramps", shelf(RAMPS, line), index=4,
                        note="The rule is asked how far along a place lies. The lines are red, green and blue."),
            kit.section("Round a point", shelf(ROUND, line), index=5,
                        note="The rule is asked how far out a place is, or which way.")),
        kit.columns(kit.section("Not in stock: a halftone that swells", shelf(HALFTONE, line), index=6),
                    kit.section("Not in stock: a ripple", shelf(RIPPLE, line), index=7)),
        title="The material shelf", stylesheet=[kit.STYLESHEET, rule(".code", font_size=10.5)],
        subtitle="A fill is asked one thing, what colour is here. The red line asks it of every swatch at once, "
                 "and the answers stand beneath: their colours, and a line that is high where they are light.",
        footer="Edit a call, and the words of it, the line and what is measured of a tile follow. The sentences are "
               "written by hand.")
