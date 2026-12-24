"""An invented greenhouse trial ledger, plotted from a small table.

The measurements are illustrative, not a published botanical dataset. The
table is read with Python's csv module and ranked with sorted(); three
small scales (linear, square-root and band) place every mark, and the page
around the two plots is laid out by CSS.

EDIT THESE FIRST
  CSV — the ledger: one specimen a line.
  ROOMS — the ink each greenhouse room is drawn in.
  LIGHT, HEIGHT, RADIUS, BAR, RANK — the scales that turn a measurement into a place.
"""

import csv
from math import sqrt

from sigil import Graphics, kit, sketch
from sigil.page import Element, Page, canvas, column, div, row, text
from sigil.compositor import solid, stack

CSV = """species,light,height,water,room
Maidenhair,36,24,84,A
Bird's nest,44,38,72,A
Staghorn,67,45,44,B
Button fern,28,19,61,A
Boston fern,52,54,92,B
Hart's tongue,39,33,68,A
Blue star,62,48,57,B
Rabbit's foot,57,29,49,B
Holly fern,72,41,53,C
Autumn fern,81,58,66,C
Silver lace,47,27,70,A
Royal fern,88,68,95,C
"""
ROOMS = {"A": "#6c9981", "B": "#c59e68", "C": "#ab7868"}
MEASURES = ("light", "height", "water")
GROUND, INK, ASH, RULE = kit.PALETTE.background, kit.PALETTE.foreground, kit.PALETTE.ash, kit.PALETTE.rule


def read(table: str) -> list[dict]:
    """The ledger as one dictionary a specimen, its measurements as numbers."""
    return [{name: float(value) if name in MEASURES else value for name, value in line.items()}
            for line in csv.DictReader(table.splitlines())]


def linear(domain: tuple[float, float], span: tuple[float, float]):
    """A scale that carries a value of the domain evenly onto the span."""
    (low, high), (start, end) = domain, span
    return lambda value: start + (value - low) / (high - low) * (end - start)


def square_root(domain: tuple[float, float], span: tuple[float, float]):
    """A scale whose span grows with the square root of the value, so a circle's area follows it."""
    (low, high), (start, end) = domain, span
    return lambda value: start + sqrt((value - low) / (high - low)) * (end - start)


def band(count: int, span: tuple[float, float], padding: float):
    """Where the band of each of `count` equal steps starts along the span, and how thick a band is."""
    step = (span[1] - span[0]) / count
    return (lambda index: span[0] + step * (index + padding / 2)), step * (1 - padding)


def ticks(low: float, high: float, step: float) -> list[float]:
    return [low + step * index for index in range(int((high - low) / step) + 1)]


TABLE = read(CSV)
RANKING = sorted(TABLE, key=lambda sample: sample["height"], reverse=True)
LIGHT = linear((20, 100), (52, 530))
HEIGHT = linear((0, 80), (365, 32))
RADIUS = square_root((0, 100), (0, 19))
BAR = linear((0, 80), (0, 130))
RANK, BAND = band(len(RANKING), (12, 361), 0.42)


def scatter(graphics: Graphics) -> None:
    """Light against final height, each specimen a bubble whose area is the water it was given."""
    graphics.clear(GROUND)
    graphics.text_style(kit.MONO, 10)
    graphics.stroke_width(1)
    for tick in ticks(0, 80, 20):
        y = HEIGHT(tick)
        graphics.stroke(RULE)
        graphics.line(52, y, 530, y)
        graphics.fill(ASH)
        graphics.no_stroke()
        graphics.text_align("right", "middle")
        graphics.text(f"{tick:g}", 40, y)
    for tick in ticks(20, 100, 20):
        x = LIGHT(tick)
        graphics.stroke(RULE)
        graphics.line(x, 32, x, 365)
        graphics.fill(ASH)
        graphics.no_stroke()
        graphics.text_align("center", "middle")
        graphics.text(f"{tick:g}", x, 388)
    for sample in TABLE:
        x, y = LIGHT(sample["light"]), HEIGHT(sample["height"])
        graphics.stroke(GROUND)
        graphics.stroke_width(2)
        graphics.fill(ROOMS[sample["room"]])
        graphics.circle(x, y, RADIUS(sample["water"]) * 2)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.circle(x, y, 3)
    graphics.fill(INK)
    graphics.text_align("left", "middle")
    graphics.text_style(font_size=11)
    graphics.text("FINAL HEIGHT / cm", 52, 11)


def bars(graphics: Graphics) -> None:
    """The specimens from tallest to shortest, each a bar along a shared track."""
    graphics.clear(GROUND)
    graphics.text_style(kit.MONO, 10)
    graphics.no_stroke()
    for index, sample in enumerate(RANKING):
        y = RANK(index)
        graphics.fill(RULE)
        graphics.rect(130, y, 130, BAND)
        graphics.fill(ROOMS[sample["room"]])
        graphics.rect(130, y, BAR(sample["height"]), BAND)
        graphics.fill(INK)
        graphics.text_align("left", "middle")
        graphics.text(sample["species"], 0, y + BAND / 2)
        graphics.text_align("right", "middle")
        graphics.text(f"{sample['height']:g}", 275, y + BAND / 2)
    graphics.fill(ASH)
    graphics.text_align("left", "middle")
    graphics.text("0", 130, 388)
    graphics.text_align("right", "middle")
    graphics.text("80 cm", 260, 388)


def figure(label: str, reading: str, size: float, gap: float) -> Element:
    """One figure of the summary: what it counts over the count itself."""
    return column(text(label, classes="label"), text(reading, classes="output", font_size=size), gap=gap)


def legend() -> Element:
    return row(
        (row(div(width=8, height=8, border_radius=4, background=ink), text(f"ROOM {room}", classes="label"),
             gap=7, align_items="center")
         for room, ink in ROOMS.items()),
        gap=19,
    )


def sheet() -> Element:
    summary = row(
        figure("SPECIMENS", f"{len(TABLE):02d}", 33, 5),
        figure("ROOMS", f"{len(ROOMS):02d}", 33, 5),
        figure("OBSERVATION", "Week 08", 25, 9),
        figure("BUBBLE AREA", "Water / ml", 19, 12),
        width=892, justify_content="space-between", padding=(0, 19),
    )
    plots = row(
        column(
            row(text("LIGHT × HEIGHT", classes="label"), legend(), width=560, justify_content="space-between"),
            canvas(scatter, width=560, height=416),
            text("Illustrative measurements  ·  relative light / final height in cm", classes="caption"),
            width=560, gap=15,
        ),
        div(width=1, height=448, background=RULE),
        column(
            text("HEIGHT / SORTED", classes="label"),
            canvas(bars, width=276, height=416),
            text("CSV ROWS → SORTED → BAND SCALE", classes="caption", font_size=9),
            width=276, gap=15,
        ),
        gap=27,
    )
    return kit.page(
        column(summary, plots, gap=24, width=892),
        title="Under glass",
        subtitle="Tables and scales in plain Python / an illustrative trial of light, water and growth",
        footer="csv → rows → sorted → scale · measurements are illustrative",
    )


@sketch(size=(1000, 780), capture_at=0.0)
class DataGarden:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.PAGE_STYLESHEET)

    def draw(self):
        self.page.render(sheet())
        return stack(solid(GROUND), self.page)
