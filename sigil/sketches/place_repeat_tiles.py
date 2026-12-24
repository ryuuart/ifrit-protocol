"""One star many times over, and one long strip seen through a window that steps along it.

The upper row lays the same star down in chains. A chain moves and turns
by equal steps, but shrinks by an equal share, so its scale is a power of
the copy's number and never reaches nothing. The lower row draws a strip
of stars once, taller than any tile, and shows it a tile at a time: a
window is a clip and a shift. The strip is dark along one side, so that a
tile turned over for a surface that reads it backwards can be told from
one that is not. Nothing moves.

EDIT THESE FIRST
  COPIES — how many stars each chain lays down.
  STEP — how far one copy stands from the next.
  TILES — how many tiles the strip is cut into. It is as long as they need.
"""

import numpy as np

from sigil import Gradient, Graphics, Path, kit, shapes, sketch
from sigil.color import with_alpha
from sigil.elements import row, rule, text

COPIES = 9
STEP = 26
TILES = 4

STAR = shapes.star(6, inner_radius=0.46, waist=0.05, radius=17)
FIGURE, WARM = kit.PALETTE.figure, "rgb(86% 52% 34%)"

CELL, HEIGHT, GAP = 328, 206, 18  # a well's two sides, and what parts it from the next
TILE_WIDTH, TILE_HEIGHT = 44, 128

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".stage", padding=(33, 40, 23)),
    rule(".header", gap=8),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=12),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".content", gap=24),
    rule(".note", margin_bottom=-1),
    rule(".comparison", gap=GAP),
    rule(".figure", gap=7),
    rule(".caption", line_height="13px"),
    rule(".well", height=HEIGHT, margin_bottom=1),
]


def chain(start, step, *, turn=0.0, shrink=1.0, fade=1.0):
    """The star at equal steps, each copy turned that much further, ``shrink`` as large, and the last at ``fade``."""
    index = np.arange(COPIES)

    def draw(graphics):
        graphics.no_stroke()
        graphics.instances(STAR, start + np.outer(index, step), rotate=turn * index, scale=shrink**index,
                           fill=[with_alpha(FIGURE, alpha) for alpha in np.linspace(1, fade, COPIES)])
    return draw


def draw_strip():
    """Three stars for every tile in one column, the first of each three warm, on a ground lit from the right."""
    places = [(TILE_WIDTH / 2, 22 + 42 * index) for index in range(3 * TILES)]
    height = places[-1][1] + 22
    strip = Graphics(TILE_WIDTH, height)
    strip.no_stroke()
    strip.fill(Gradient.linear(0, 0, TILE_WIDTH, 0, [("rgb(9% 10% 12%)", 0), ("rgb(30% 32% 36%)", 1)]))
    strip.rect(0, 0, TILE_WIDTH, height)
    strip.instances(STAR, places, fill=[WARM, FIGURE, FIGURE] * TILES)
    return strip


def tiles(strip, *, mirrored=False):
    """The strip cut into its tiles, side by side with air between them."""
    def draw(graphics):
        scale, air = 1.1, 4
        pitch = TILE_WIDTH * scale + air
        for index in range(TILES):
            with graphics.state():
                graphics.translate((graphics.width - TILES * pitch + air) / 2 + index * pitch, 30)
                graphics.scale(scale)
                with graphics.layer(clip=Path.rect(0, 0, TILE_WIDTH, TILE_HEIGHT)):
                    if mirrored:
                        graphics.translate(TILE_WIDTH, 0)
                        graphics.scale(-1, 1)
                    graphics.translate(0, -index * TILE_HEIGHT)
                    graphics.draw(strip)
    return draw


def cells(*cases):
    return kit.comparison(
        kit.figure(kit.well(call()), label=label, code=kit.source(call), caption=caption)
        for label, call, caption in cases)


@sketch(size=(1100, 890), tags=("Geometry/Layout", "Patterns/Tiling"))
class PlaceRepeatTiles:
    def setup(self):
        strip = draw_strip()

        return kit.stage(
            kit.section("01  COPY A MOTIF", cells(
                ("TRANSLATE", lambda: chain((60, 108), (STEP, 0)),
                 "the plainest chain · position is start + step × index, and every copy is otherwise the same"),
                ("ROTATE AND SHRINK", lambda: chain((58, 52), (STEP, 9), turn=0.18, shrink=0.9),
                 "rotation LINEAR in the index, scale EXPONENTIAL · each copy is nine tenths of the one before it"),
                ("FADE", lambda: chain((60, 108), (STEP, 0), fade=0.12),
                 "the ramp is the alpha of each copy’s own colour, in equal steps from the first to the last · "
                 "where two overlap, the one beneath shows through"),
            ), note="Arrays hold a place, a turn, a scale and a colour for each instance"),
            row(
                kit.section("02  SLICE ONE PICTURE", cells(
                    ("FORWARD", lambda: tiles(strip),
                     "four tiles of one recorded picture, drawn apart · each is a clip and a shift, "
                     "and nothing is drawn anew"),
                    ("MIRRORED", lambda: tiles(strip, mirrored=True),
                     "pre-flipped ACROSS the strip for a consumer whose u runs backwards · legible in a PNG "
                     "either way, which is the trap"),
                ), width=2 * CELL + GAP),
                kit.section(
                    "TWO KINDS OF REPETITION",
                    text("The upper row repeats geometry. Each star has a position, a rotation, a scale and an "
                         "opacity.", classes="caption"),
                    text("The lower row repeats a window over one recorded picture. Mirroring describes how the "
                         "consumer will read that window.", classes="caption"),
                    width=CELL, gap=GAP,
                ),
                gap=GAP, align_items="flex-start",
            ),
            title="Copies and windows",
            subtitle="A repeated motif is a set of instances. A tiled strip is one picture viewed in pieces.",
            footer="Translation and rotation advance linearly; repeated scale multiplies. "
                   "Mirroring belongs to the tile consumer.",
            ruled=True, stylesheet=STYLESHEET,
        )
