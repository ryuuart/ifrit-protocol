"""Nine pieces of a sketch's furniture on one sheet, each a function from what it says.

A plot with its layers, a key, meters and a dial, a ticker over a
timeline, a scrollbar, a console of rows, an instrument, a panel and a
title card. The meters, the dial and the scrollbar swing with the clock,
and the ticker creeps past.

EDIT THESE FIRST
  wave — the curve the chart traces and marks.
  KEY — the legend's colours and what they stand for.
  LOG — the console's rows and the colour each is set in.
"""

from math import cos, exp, sin

from sigil import kit, shapes, sketch
from sigil.elements import Tree, box, canvas, row, rule, text

CELL = 368
COLORS = kit.PALETTE
TEAL, RUST, GOLD, SLATE = "#356c69", "#bd704c", "#bd994f", "#536b9c"
KEY = [
    (TEAL, "settled", "at rest"),
    (GOLD, "running", "a motion writes it"),
    (RUST, "declared", "live, may move"),
    (SLATE, "described", "a tween to come"),
]
LOG = [
    ("door open on udp 27025", COLORS.ink),
    ("revision 12 from 127.0.0.1", COLORS.ink),
    ("one arrival was no cue", GOLD),
    ("schema missing: build it", RUST),
    ("replaying the recording", COLORS.ink),
]
SANS, MONO = "system-ui", "Menlo"
SHEET = [
    kit.sheet(spacious=False),
    rule("box", position="relative"),    # what stands freely in a box is measured against that box
    rule(".title", weight=400, letter_spacing=-0.2),
    rule(".header", gap=6, padding_bottom=8.5, border_width=(0, 0, 1, 0), border_color=COLORS.rule, margin_bottom=8.5),
    rule(".footer", padding_top=8.5, border_width=(1, 0, 0, 0), border_color=COLORS.rule, margin_top=8.5),
    rule(".figure", gap=7),
    rule(".specimen", width=CELL, height=196, padding=12, border_radius=0, align_items="stretch",
         justify_content="flex-start"),
    rule(".frame", fill=COLORS.cell, border_width=1, border_color=COLORS.rule, border_radius=6),
    rule(".control", family=MONO, ink=COLORS.ash),
    rule(".readout", letter_spacing=0.5, ink=COLORS.figure),
    rule(".eyebrow", family=MONO, size=9.5, letter_spacing=1.6, ink=COLORS.ash),
    rule(".region", family=MONO, size=11.5, letter_spacing=1.4),
]


def wave(x: float) -> float:
    """A damped swing across the chart's domain, 0 to 1."""
    return exp(-2.2 * x) * cos(9 * x)


def chart(graphics) -> None:
    left, right, top, bottom = 10, graphics.width - 10, 10, graphics.height - 10

    def at(x, y):
        return left + x * (right - left), bottom - (y + 1) / 2 * (bottom - top)

    curve = [at(step / 240, wave(step / 240)) for step in range(241)]
    graphics.stroke(COLORS.rule)
    graphics.line(*at(0, 0), *at(1, 0))
    graphics.stroke(COLORS.ash)
    graphics.line(left, bottom, right, bottom)
    for x in (0, 0.5, 1):
        graphics.line(at(x, -1)[0], bottom, at(x, -1)[0], bottom + 5)
    for y in (-1, 0, 1):
        graphics.line(left - 5, at(0, y)[1], left, at(0, y)[1])

    graphics.no_stroke()
    graphics.text_font(SANS, 11)
    graphics.text_style(letter_spacing=0.5)
    graphics.fill(COLORS.ash)
    graphics.text_align("center", "top")
    for x in (0, 0.5, 1):
        graphics.text(f"{x:g}", at(x, -1)[0], bottom + 8)
    graphics.text_align("right", "center")
    for y in (-1, 0, 1):
        graphics.text(f"{y}", left - 8, at(0, y)[1])

    graphics.fill(COLORS.figure + "40")
    graphics.polygon([at(0, 0), *curve, at(1, 0)])
    graphics.no_fill()
    graphics.stroke(COLORS.figure)
    graphics.stroke_weight(2)
    graphics.polygon(curve, closed=False)
    graphics.no_stroke()
    graphics.fill(RUST)
    for index in range(9):
        graphics.circle(*at(index / 8, wave(index / 8)), 6)
    graphics.fill(COLORS.ink)
    graphics.text_align("center", "center")
    graphics.text("e^-2.2x cos 9x", *at(0.62, 0.8))


def legend():
    return box((row(box(width=10, height=10, fill=color), text(label, classes="label"), text(note, classes="caption"),
                    gap=4, align_items="center") for color, label, note in KEY), gap=5)


def meter(level: float, label: str, bar: str = COLORS.figure):
    return box(
        row(text(label, classes="caption"), text(f"{level * 100:.0f}%", classes="readout"),
            justify_content="space-between"),
        box(box(width=f"{level * 100}%", height="100%", fill=bar), height=6, fill=COLORS.cell),
        width=220, gap=4)


def gauge(level: float):
    def ring(share, color):
        band = shapes.sector(start="135deg", stop=f"{135 + 270 * share}deg", inner=5 / 6)
        return box(position="absolute", inset=0, fill=color, shape=shapes.contain(band, view_box=(-1, -1, 2, 2)))

    return box(ring(1, COLORS.cell), ring(level, COLORS.figure), text(f"{level:.2f}", classes="readout"),
               width=72, height=72, align_items="center", justify_content="center")


def meters(time: float):
    level = 0.5 + 0.4 * sin(time * 1.7)
    return box(meter(level, "load"), meter(0.82, "queue", RUST), gauge(level), gap=14)


def ticker(time: float):
    words = row((text(each) for each in ("DOOR OPEN", "REVISION 12", "ONE ARRIVAL WAS NO CUE")),
                classes="control", gap=18, width=330, flex_shrink=0)
    return box(row(words, words, gap=10, translate_x=time * 0.25 % 340 - 340), width=320, height=22, overflow="hidden")


def timeline(*marks: tuple[float, str]):
    return box(
        ((box(position="absolute", top=6, left=f"{at * 100}%", width=1, height=5, fill=COLORS.ash),
          text(label, classes="eyebrow", position="absolute", top=11, left=f"{at * 100}%",
               translate_x="-50%")) for at, label in marks),
        width=320, height=6, fill=COLORS.rule)


def scrolling(time: float, view: float = 150, content: float = 600):
    thumb = view * view / content
    at = 0.5 + 0.5 * sin(time)
    return row(
        box((text(f"row {index:02}", classes="control") for index in range(7)), gap=6, flex_grow=1),
        box(box(height=thumb, translate_y=at * (view - thumb), fill=COLORS.figure),
            width=8, margin=2, fill="#2a3038"),
        gap=12, height=view)


def console():
    return box((text(line, ink=color) for line, color in LOG), classes="frame", height=120, padding=(6.2, 11),
               gap=5, border_radius=0, family=MONO)


def region(heading: str, *content, **declared):
    return box(row(text(heading, classes="region"), box(classes="hairline")), *content, gap=14, **declared)


def instrument():
    picture = box(box(position="absolute", top=50, left=120, width=80, height=80, border_radius=40, fill=GOLD),
                  position="absolute", inset=0, width=320, height=180, fill=TEAL, scale=0.5, transform_origin="left top")
    return row(
        region("PICTURE", box(picture, classes="frame", height=90, overflow="hidden"), width=160),
        region("READINGS", box(text("revision 12"), text("dropped 0"), classes="frame control", padding=17, gap=4),
               flex_grow=1),
        gap=24, padding=(20, 24), margin=-12, flex_grow=1, fill=COLORS.ground)


def panel():
    return box(
        box(text("REGION", classes="eyebrow"),
            row(text("Panel", classes="title"), text("eyebrow, title and note over a well", classes="caption"),
                justify_content="space-between", align_items="center"), gap=4),
        text("A region of the sheet, in its own well."),
        classes="frame", padding=11, gap=7)


def title_card(time: float):
    return row(
        box(text("PLATE 9", classes="eyebrow"), text("Kit pieces", classes="title", margin_top=6),
            text("nine pieces, one sheet", classes="subtitle", margin_top=6),
            box(height=1, fill=COLORS.rule, margin_top=9), flex_grow=1),
        box(text("set from keywords alone"), text(f"at {time:.1f} s"), gap=5, align_items="flex-end", ink=COLORS.ash),
        align_items="flex-end")


def piece(label: str, caption: str, *picture):
    return kit.figure(kit.well(*picture, classes="specimen"), label=label, caption=caption)


@sketch(size=(1280, 900), capture_at=1.2)
class PythonKitPieces:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET, family=SANS, size=11, line_height=None)

    def draw(self):
        time = self.context.clock.time
        self.tree.render(kit.stage(
            kit.comparison(
                piece("CHART", "plot, axes, rules, area, trace, marks, label", canvas(chart, height=170)),
                piece("LEGEND", "the key to a picture", legend()),
                piece("METER", "two bars and a dial", meters(time)),
                piece("TICKER", "a strip that runs past, over a timeline",
                      box(ticker(time), timeline((0, "0s"), (0.5, "cue"), (1, "4s")), gap=10)),
                piece("SCROLLBAR", "a thumb sized from what it measures", scrolling(time)),
                piece("CONSOLE", "a ring of rows in one voice", console()),
                piece("INSTRUMENT", "a picture beside its readings", instrument()),
                piece("PANEL", "a region with its heading", panel()),
                piece("TITLE CARD", "eyebrow, title, subtitle, notes", title_card(time)),
                grid_auto_flow="row", grid_template_columns="repeat(3, 1fr)",
            ),
            title="Kit pieces.",
            subtitle="The sketch kit's pieces in Python, each a record of keyword properties",
            footer="sigil.sketch.kit · chart, legend, meter, ticker, scrollbar, console, instrument, panel, titleCard",
        ))
        return self.tree
