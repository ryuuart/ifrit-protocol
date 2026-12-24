"""Drawings masked by other drawings, a tile repeated each way, and one picture cut from a sheet of them.

Each figure stands over the call that made it. The first row is one
picture, whole and then shown only where a word, or the light of a
gradient, lets it. The two rows after are one leaf repeated in CSS's words
for a background. The last row is a sheet of four marks as an image, one
of them cut out of it, that one repeated, and the picture again behind a
gradient's edge, which is a wipe once its stops move. Nothing moves here.

EDIT THESE FIRST
  draw_picture(), draw_word(), draw_leaf(), draw_sheet() — what is masked, what masks it, and what is repeated.
  FIGURES — the calls, shown as they are written.
"""

import sigil
from sigil import Gradient, Graphics, Path, kit, shapes, sketch
from sigil.elements import Tree, box, grid, image, linear_gradient, text
from sigil.fills import frame, region, tile
from sigil.masks import mask

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 262, 120


def draw_picture() -> Graphics:
    """A low sun over two hills."""
    canvas = Graphics(WIDTH, HEIGHT)
    canvas.no_stroke()
    canvas.fill(Gradient.linear(0, 0, 0, HEIGHT, [(0, PALETTE.cool), (1, PALETTE.warm)]))
    canvas.rect(0, 0, WIDTH, HEIGHT)
    canvas.fill(PALETTE.foreground)
    canvas.circle(178, 58, 44)
    canvas.fill(PALETTE.rose)
    canvas.ellipse(60, 134, 260, 110)
    canvas.fill(PALETTE.figure)
    canvas.ellipse(220, 142, 240, 90)
    return canvas


def draw_word() -> Graphics:
    canvas = Graphics(WIDTH, HEIGHT)
    canvas.text_font(kit.SANS, 84)
    canvas.text_style(font_weight=800)
    canvas.text_align("center", "middle")
    canvas.text("MASK", WIDTH / 2, HEIGHT / 2)
    return canvas


def draw_leaf() -> Graphics:
    """A tile 44 units a side that is not the same turned over."""
    canvas = Graphics(44, 44)
    canvas.no_stroke()
    canvas.fill(PALETTE.rule)
    canvas.rect(0, 0, 44, 44)
    canvas.fill(PALETTE.cool)
    canvas.path(Path.from_svg("M 6 38 C 6 16 16 6 38 6 C 38 28 28 38 6 38 Z"))
    canvas.fill(PALETTE.warm)
    canvas.circle(10, 10, 8)
    return canvas


def draw_sheet() -> sigil.Image:
    """Four marks in one image, each 48 pixels a side."""
    canvas = Graphics(192, 48)
    canvas.no_stroke()
    marks = [shapes.star(radius=20), shapes.regular_polygon(6, radius=20), shapes.circle(radius=18),
             shapes.regular_polygon(3, radius=20)]
    for index, (mark, color) in enumerate(zip(marks, (PALETTE.warm, PALETTE.cool, PALETTE.rose, PALETTE.sky))):
        canvas.fill(PALETTE.rule if index % 2 else PALETTE.cell)
        canvas.rect(index * 48, 0, 48, 48)
        with canvas.state():
            canvas.translate(index * 48 + 24, 24)
            canvas.fill(color)
            canvas.path(mark)
    return sigil.render_cpu(canvas.finish(), 192, 48)


# What the calls are written with.
picture, word, leaf, sheet = draw_picture(), draw_word(), draw_leaf(), draw_sheet()

FIGURES = [
    lambda: picture,
    lambda: mask(picture, word),
    lambda: mask(picture, word, invert=True),
    lambda: mask(picture, linear_gradient("black", "white"), mode="luminance"),

    lambda: tile(leaf),
    lambda: tile(leaf, repeat="repeat-x"),
    lambda: tile(leaf, repeat="repeat-y"),
    lambda: tile(leaf, repeat="no-repeat", position="center"),

    lambda: tile(leaf, repeat="space"),
    lambda: tile(leaf, repeat="round"),
    lambda: tile(leaf, repeat="reflect"),
    lambda: tile(leaf, size=22, position=(11, 0)),

    lambda: sheet,
    lambda: frame(sheet, 2, columns=4),
    lambda: tile(region(sheet, 48, 0, 48, 48), size=24),
    lambda: mask(picture, linear_gradient("to right", ("black", 0.4), ("transparent", 0.7))),
]


def figure(call):
    """What a call answers, over the call, on a ground that shows where it is clear."""
    shown = image(call(), width=WIDTH, height=HEIGHT, object_fit="contain")
    return box(box(shown, height=HEIGHT, background=PALETTE.cell, overflow="hidden"),
               text(kit.source(call), font_size=9.5, color=PALETTE.ash, font_family=kit.MONO), gap=8, min_width=0)


@sketch(size=(1160, 712))
class MasksAndTiles:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("Masks and tiles", font_size=18, font_weight=600),
            grid([figure(call) for call in FIGURES], grid_template_columns="repeat(4, 1fr)", gap=(16, 20)),
        ])
        return self.tree
