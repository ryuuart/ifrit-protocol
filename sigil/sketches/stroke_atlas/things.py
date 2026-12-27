"""Small things of a page, each held together by one line of its own, and the words that say that line.

A thing is a form and a call. The call is only what the line is told, so what is
shown under the thing is the whole of it, and any call goes on any form.
"""

from collections.abc import Callable
from typing import NamedTuple

from sigil import Graphics, Path, kit, shapes
from sigil.elements import Stroke, box, canvas, linear_gradient, row, text

INK, RED, ASH, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
PAPER, WHITE = kit.PALETTE.background, "#ffffff"
#: A circle that starts at its top, as a clock does, so that a share of the way round it is told from there.
CIRCLE = Path.from_svg("M0 -1A1 1 0 0 1 0 1A1 1 0 0 1 0 -1Z")
STAR = shapes.star(12, inner_radius=0.8)


def small(*said, **declared):
    return text(*said, **{"font_size": 9.5, "line_height": 1.2, "color": ASH} | declared)


def words(*said, **declared):
    return text(*said, **{"font_size": 13, "font_weight": 700, "line_height": 1.15} | declared)


# The forms. Each takes the line it is to have, and lays it where such a thing has one.

def total(line):
    figures = [row(small(name), small(sum_, color=INK), justify_content="space-between") for name, sum_ in
               (("Leather, one skin", "64.00"), ("Leaf, three books", "41.50"), ("Finishing", "120.00"))]
    return box(*figures, row(words("Total"), words("225.50"), justify_content="space-between", padding=(3, 0, 4), **line),
               width=130, gap=3)


def field(line):
    return box(small("Name of the binder"), words("Claude de Picques", font_weight=500), width=130, gap=4, padding_bottom=4, **line)


def quotation(line):
    return box(words("“The lower line simply stops.”", font_weight=500), small("On interlacing"), width=132, gap=5,
               padding=(3, 0, 3, 11), **line)


def ticket(line):
    return row(box(words("Reading room"), small("Seat 14, until six"), padding=(10, 12), width=100, height=58, gap=3,
                   background=WHITE, **line),
               box(words("14"), padding=(10, 0), width=36, height=58, align_items="center", background=WHITE), gap=0)


def key(line):
    return box(words("esc", font_weight=500), width=62, height=58, padding=(6, 8), background="#d5d0c4", **line)


def tab(line):
    return box(row(box(words("Front"), padding=(6, 13), background=WHITE, **line), box(small("Back"), padding=(9, 13)),
                   align_items="flex-end"),
               box(height=30, width=132, background=WHITE), gap=0)


def coupon(line):
    return box(small("Cut here, tear there, fold and keep.", color=INK), width=116, height=64, padding=10, justify_content="center",
               background=WHITE, **line)


def button(line):
    return box(words("Bind it", color=PAPER), padding=(9, 20), background=INK, border_radius=6, **line)


def plate(line):
    return box(words("PULL", color=PAPER, letter_spacing=3), padding=(20, 26), background=INK, border_radius=4, **line)


def photograph(line):
    def hills(pen: Graphics):
        pen.clear("#c9c4b8")
        pen.no_stroke()
        pen.fill(PAPER)
        pen.circle(82, 22, 9)
        for shade, points in (("#8f897b", [(0, 52), (28, 24), (52, 44), (80, 30), (116, 56), (116, 76), (0, 76)]),
                              ("#3b3a35", [(0, 66), (36, 50), (70, 62), (116, 44), (116, 76), (0, 76)])):
            pen.fill(shade)
            pen.polygon(points)
    return box(canvas(hills, width=116, height=76), background=WHITE, **line)


def drop(line):
    return box(small("Drop a scan here", color=INK), width=124, height=66, align_items="center", justify_content="center", **line)


def label(line):
    return box(words("N° 7", color=PAPER), small("Folio", color=PAPER), width=92, height=56, align_items="center",
               justify_content="center", background="#6d1b1f", border_radius=4, **line)


def seal(line):
    return box(words("1504", color=PAPER), width=70, height=70, align_items="center", justify_content="center", background=RED,
               border_shape=STAR, **line)


def badge(line):
    return box(words("14", font_size=22), width=62, height=44, align_items="center", justify_content="center", background=WHITE,
               border_radius=22, **line)


def lens(line):
    return box(width=70, height=70, border_radius=35, background="#2b2a28", **line)


def upload(line, reading=""):
    return box(words(reading), width=70, height=70, align_items="center", justify_content="center", border_shape=CIRCLE, **line)


def card(line):
    return box(small("Looking for the book", color=INK), width=120, height=56, align_items="center", justify_content="center",
               background=WHITE, border_radius=10, **line)


def selection(line):
    return box(words("Cut round this", font_size=15), padding=(12, 9), **line)


def nameplate(line):
    return box(words("BINDERY", letter_spacing=2, font_size=11.5), width=128, height=54, align_items="center", justify_content="center",
               background=WHITE, **line)


def tag(line):
    return box(words("To the finisher", font_size=11.5), width=128, height=44, align_items="center", justify_content="center",
               background="#e6cfa0", **line)


def track(line):
    return box(small("Legs 1 and 3", color=INK), width=128, height=58, border_radius=29, align_items="center",
               justify_content="center", **line)


class Thing(NamedTuple):
    name: str
    form: Callable
    call: Callable[[], dict]
    marked: str | tuple[str, ...]


STILL = [
    Thing("A total", total, lambda: dict(border_top=(1, "solid", INK), border_bottom=(5, "double", INK)), ("double", "border_bottom")),
    Thing("A field to fill in", field, lambda: dict(border_bottom=(1.5, "solid", INK)), "border_bottom"),
    Thing("A quotation", quotation, lambda: dict(border_left=(6, "solid", RED)), "border_left"),
    Thing("A ticket and its stub", ticket, lambda: dict(border_right=(4, "dotted", INK)), "dotted"),
    Thing("A key, lit from above", key,
          lambda: dict(border_width=(3, 6, 10, 6), border_color=(PAPER, "#b9b3a5", "#8f897b", "#b9b3a5"), border_radius=8), "border_color"),
    Thing("The tab in front", tab, lambda: dict(border_width=(4, 1, 0, 1), border_color=(RED, HAIR), border_radius=(9, 9, 0, 0)),
          "border_width"),
    Thing("A coupon", coupon, lambda: dict(border=(4, "solid", INK), border_style="solid dashed dotted double"), "border_style"),
    Thing("What the keyboard is on", button, lambda: dict(outline=(3, "solid", RED), outline_offset=4), "outline_offset"),
    Thing("An enamel sign", plate, lambda: dict(outline=(1.5, "solid", PAPER), outline_offset=-7), "outline_offset"),
    Thing("A photograph in mounts", photograph, lambda: dict(stroke=INK, stroke_width=6, stroke_corners=15), "stroke_corners"),
    Thing("A scan over its place", drop,
          lambda: dict(stroke=INK, stroke_width=2, stroke_dasharray=(9, 6), border_radius=10, outline=(2, "dashed", RED), outline_offset=5),
          ("stroke_dasharray", "dashed")),
    Thing("A beaded label", label,
          lambda: dict(stroke="#f3c66b", stroke_width=4, stroke_dasharray="0 8", stroke_linecap="round"), "stroke_linecap"),
    Thing("A wafer seal", seal,
          lambda: dict(border=(5, "solid", PAPER), stroke=[Stroke(PAPER, 2.4, dasharray=(1, 4)), Stroke(INK, 7)], stroke_linejoin="round",
                       outline=(1, "solid", RED), outline_offset=9), ("border", "dasharray", "stroke_linejoin")),
    Thing("A cased badge", badge,
          lambda: dict(stroke=[Stroke(PAPER, 1.5), Stroke(INK, 5, align="outside"), Stroke(RED, 6, align="inside")]), "align"),
    Thing("The rim of a lens", lens, lambda: dict(stroke=linear_gradient("160deg", PAPER, INK), stroke_width=9), "linear_gradient"),
    Thing("A name plate", nameplate, lambda: dict(border=(6, "double", INK), border_radius=(13, 0), corner_shape="notch"),
          "corner_shape"),
    Thing("A tag with two corners cut", tag, lambda: dict(border=(2, "solid", INK), border_radius=(0, 16), corner_shape="bevel"),
          "border_radius"),
    Thing("Two legs of a relay", track,
          lambda: dict(stroke=[Stroke(INK, 2, end=0.25), Stroke(RED, 7, start=0.5, end=0.75), Stroke(ASH, 0.8)], stroke_linecap="square"),
          ("start", "end", "stroke_linecap")),
]


def moving(tail, head, marched) -> list[Thing]:
    """The lines that go by the time: from which share of the way round to which one is drawn, and how far dashes have marched."""
    return [
        Thing("What is being read", card, lambda: dict(stroke=RED, stroke_width=3, stroke_start=tail, stroke_end=head),
              ("stroke_start", "stroke_end")),
        Thing("What is chosen", selection,
              lambda: dict(stroke=INK, stroke_width=1.5, stroke_dasharray=(6, 4), stroke_dashoffset=marched), "stroke_dashoffset"),
    ]
