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
from sigil.elements import Tree, box, row, rule, text
from sigil.plot import area, axis, dots, label, line, plot, rules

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
STYLESHEET = [
    kit.stylesheet(spacious=False, plain=True),
    rule(".well", width=368, height=196, padding=12),
    rule(".track", background=COLORS.cell),
]


def wave(x: float) -> float:
    """A damped swing across the chart's domain, 0 to 1."""
    return exp(-2.2 * x) * cos(9 * x)


CHART = plot(
    axis("x", ticks=(0, 0.5, 1), tick_format="g"),
    axis("y", ticks=(-1, 0, 1), line=False),
    rules(y=0, stroke=COLORS.rule),
    area(wave, base=0, fill=COLORS.figure + "40"),
    line(wave, stroke=COLORS.figure, stroke_width=2),
    dots([(index / 8, wave(index / 8)) for index in range(9)], fill=RUST),
    label("e^-2.2x cos 9x", 0.62, 0.8, color=COLORS.foreground),
    x=(0, 1), y=(-1, 1), height=172, color=COLORS.ash, letter_spacing=0.5,
)


def scrolling(at: float):
    rows = box((text(f"row {index:02}", classes="code") for index in range(7)), gap=6, flex_grow=1)
    return row(rows, kit.scrollbar(view=150, content=600, at=at, margin=2), gap=12, height=150)


def specimens(time: float):
    level = 0.5 + 0.4 * sin(time * 1.7)
    disc = box(width=80, height=80, margin=(50, 0, 0, 120), border_radius=40, background=GOLD)
    return [
        ("CHART", "plot, axes, rules, area, trace, marks, label", CHART),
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
            kit.thumbnail(disc, size=(320, 180), width=160, background=TEAL), "revision 12", "dropped 0",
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
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET, font_family=SANS, font_size=11)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                (kit.figure(kit.well(picture), label=name, caption=caption)
                 for name, caption, picture in specimens(self.context.clock.time)),
                grid_auto_flow="row", grid_template_columns="repeat(3, 1fr)",
            ),
            title="Kit pieces.",
            subtitle="The sketch kit's pieces in Python, each a record of keyword properties",
            footer="sigil.kit · legend, meter, gauge, ticker, timeline, scrollbar, console, instrument, panel, title_card",
            ruled=True,
        ))
        return self.tree
