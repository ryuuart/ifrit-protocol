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

from sigil import kit, sketch
from sigil.elements import Tree, box, canvas, row, rule, text

COLORS = kit.PALETTE
TEAL, RUST, GOLD, SLATE = "#356c69", "#bd704c", "#bd994f", "#536b9c"
KEY = [
    (TEAL, "settled", "at rest"),
    (GOLD, "running", "a motion writes it"),
    (RUST, "declared", "live, may move"),
    (SLATE, "described", "a tween to come"),
]
LOG = [
    "door open on udp 27025",
    "revision 12 from 127.0.0.1",
    ("one arrival was no cue", "warn"),
    ("schema missing: build it", "fail"),
    "replaying the recording",
]
SANS = "system-ui"
SHEET = [
    kit.sheet(spacious=False, plain=True),
    rule(".well", width=368, height=196, padding=12),
    rule(".track", fill=COLORS.cell),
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


def scrolling(at: float):
    rows = box((text(f"row {index:02}", classes="code") for index in range(7)), gap=6, flex_grow=1)
    return row(rows, kit.scrollbar(view=150, content=600, at=at, margin=2), gap=12, height=150)


def specimens(time: float):
    level = 0.5 + 0.4 * sin(time * 1.7)
    disc = box(width=80, height=80, margin=(50, 0, 0, 120), border_radius=40, fill=GOLD)
    return [
        ("CHART", "plot, axes, rules, area, trace, marks, label", canvas(chart, height=170)),
        ("LEGEND", "the key to a picture", kit.legend(KEY)),
        ("METER", "two bars and a dial", box(
            kit.meter(level, "load", f"{level:.0%}"), kit.meter(0.82, "queue", "82%", bar=RUST),
            kit.gauge(level, f"{level:.2f}"), gap=14, width=220)),
        ("TICKER", "a strip that runs past, over a timeline", box(
            kit.ticker("DOOR OPEN", "REVISION 12", "ONE ARRIVAL WAS NO CUE", scrolled=-0.25 * time, gap=18,
                       height=22, classes="code"),
            kit.timeline([(0, "0s"), (0.5, "cue"), (1, "4s")]), gap=10, width=320)),
        ("SCROLLBAR", "a thumb sized from what it measures", scrolling(0.5 + 0.5 * sin(time))),
        ("CONSOLE", "a ring of rows in one voice",
         kit.console(LOG, visible=5, levels={"warn": GOLD, "fail": RUST}, height=120)),
        ("INSTRUMENT", "a picture beside its readings", kit.instrument(
            kit.thumbnail(disc, size=(320, 180), width=160, fill=TEAL), "revision 12", "dropped 0",
            picture_label="PICTURE", readings_label="READINGS")),
        ("PANEL", "a region with its heading", kit.panel(
            "A region of the sheet, in its own well.",
            eyebrow="REGION", title="Panel", note="eyebrow, title and note over a well")),
        ("TITLE CARD", "eyebrow, title, subtitle, notes", kit.title_card(
            "Kit pieces", eyebrow="PLATE 9", subtitle="nine pieces, one sheet",
            notes=["set from keywords alone", f"at {time:.1f} s"], ruled=True)),
    ]


@sketch(size=(1280, 900), capture_at=1.2)
class PythonKitPieces:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET, family=SANS, size=11)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                (kit.figure(kit.well(picture), label=label, caption=caption)
                 for label, caption, picture in specimens(self.context.clock.time)),
                grid_auto_flow="row", grid_template_columns="repeat(3, 1fr)",
            ),
            title="Kit pieces.",
            subtitle="The sketch kit's pieces in Python, each a record of keyword properties",
            footer="sigil.sketch.kit · chart, legend, meter, ticker, scrollbar, console, instrument, panel, titleCard",
            ruled=True,
        ))
        return self.tree
