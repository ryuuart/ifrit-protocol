"""The inventory of Diablo II: what a hero wears over a hoard of ten cells by four, and a shield held over it.

An item covers as many cells as it is large, a sword two by four and a
potion one. All of them lie in the same dark well, so what an item is worth
is told by the hairline round it, in the colour of its quality, and by the
glow of the two best. The held shield goes back and forth between a place
where four others lie, under a red footprint, and the one pocket free for
it, under a green one. A band of light sweeps over the unique items, and the
gold counts up as the picture opens. Beside the panel stand the belt, the
card of the sword and a second grid on the same cell, the Horadric Cube.

Every item is one outline under one run of its own colour, and leather and
stone are noise: no image is read.

EDIT THESE FIRST
  ITEMS: the hoard, each by its shape, its column and row, its cells across and down, its quality and its colour.
  SOCKETS: what may be worn and where, and what is.
  QUALITY: the colour of each quality.
  BLOCKED, FREE, TRAVEL: where the shield is held and when it moves.
"""

from functools import partial

import numpy as np

from sigil import Gradient, Path, fills, io, motion, shapes, sketch
from sigil.color import mix, rgba, with_alpha
from sigil.elements import Shadow, Stroke, box, grid, image, linear_gradient, paint, radial_gradient, row, rule, text
from sigil.signals import computed, signal

SIZE = 900, 880
CELL, GAP = 38, 2
GOLD = 214860

STONE = "#2a2723", "#14120f"  # a plate, from its top to its foot
BRONZE, LIT, DIM = "#8c7247", "#c9a96a", "#4a3b23"
PARCHMENT, ASH, RED = "#c8bc9a", "#7a705c", "#d04040"
FINE = 0.68  # pixels a unit in the image of the leather
QUALITY = {"normal": "#e8e4dc", "magic": "#6969ff", "rare": "#ffff64", "set": "#00ff00", "unique": "#c7b377"}
FITS, BLOCKS = ("#29cc3d", "#59ff73"), ("#e62924", "#ff594d")  # a footprint and its edge

# Each item drawn in a box of 100 by 100, and the discs on it, a middle there and a radius in hundredths of the width.
SHAPES = {
    "sword": ("M50 3L65 14L63 62H37L35 14ZM10 62H90V67.5H10ZM44.5 67.5H55.5V89.5H44.5Z", [(50, 92.5, 10)]),
    "armour": ("M30 10H70L92 26L84 42L82 90H18L16 42L8 26ZM42 10L50 24L58 10Z", []),
    "wand": ("M43 20H57V92H43Z", [(50, 16, 20)]),
    "helm": ("M14 52A36 36 0 0 1 86 52V74H14ZM6 70H94V79H6ZM30 46H70V53H30Z", []),
    "gloves": ("M26 86V40Q26 20 42 20Q56 20 56 40V46L72 36Q82 32 82 48L74 86Z", []),
    "ring": ("M50 10L64 24L50 38L36 24Z", [(50, 56, 30), (50, 56, 17)]),
    "amulet": ("M23.69 28.42A28 28 0 0 1 76.31 28.42M50 52L68 72L50 92L32 72Z", []),
    "potion": ("M42 10H58V26H42ZM36 26Q18 46 22 72Q26 92 50 92Q74 92 78 72Q82 46 64 26Z", []),
    "shield": ("M12 10H88V52Q88 84 50 94Q12 84 12 52Z", [(50, 44, 16)]),
    "boots": ("M30 14H58V62L86 74V88H30Z", []),
    "belt": ("M4 30H96V70H4ZM40 16H60V84H40Z", []),
}
ITEMS = [
    ("sword", 0, 0, 2, 4, "unique", "#b9a06a"),
    ("armour", 2, 0, 2, 3, "set", "#6e8f63"),
    ("wand", 4, 0, 1, 3, "magic", "#6f79c4"),
    ("helm", 5, 0, 2, 2, "rare", "#9aa0a6"),
    ("gloves", 5, 2, 2, 2, "normal", "#8a6a46"),
    ("ring", 7, 0, 1, 1, "rare", "#c7a657"),
    ("amulet", 8, 0, 1, 1, "unique", "#c7b377"),
    ("potion", 9, 0, 1, 1, "normal", "#b03a3a"),
    ("potion", 4, 3, 1, 1, "normal", "#b03a3a"),
    ("potion", 9, 1, 1, 1, "normal", "#3a56b0"),
    ("potion", 9, 2, 1, 1, "normal", "#3a56b0"),
    ("boots", 2, 3, 2, 1, "magic", "#7a6a55"),
]
# A name, a shape, a left and a top, cells across and down, and the quality and the colour of what is worn there.
SOCKETS = [
    ("HELM", "helm", 148, 0, 2, 2, ("rare", "#9aa0a6")),
    ("AMULET", "amulet", 236, 20, 1, 1, None),
    ("WEAPON", "sword", 12, 92, 2, 4, ("unique", "#b9a06a")),
    ("ARMOUR", "armour", 148, 92, 2, 3, ("set", "#6e8f63")),
    ("SHIELD", "shield", 284, 92, 2, 4, None),
    ("RING", "ring", 100, 216, 1, 1, None),
    ("BELT", "belt", 148, 216, 2, 1, ("magic", "#7a6a55")),
    ("RING", "ring", 236, 216, 1, 1, None),
    ("GLOVES", "gloves", 12, 262, 2, 2, None),
    ("BOOTS", "boots", 284, 262, 2, 2, ("normal", "#7a6a55")),
]
STATS = [
    [("STRENGTH", "142", PARCHMENT), ("DEXTERITY", "97", PARCHMENT), ("VITALITY", "206", QUALITY["magic"]),
     ("ENERGY", "68", PARCHMENT)],
    [("DEFENCE", "1,884", PARCHMENT), ("FIRE RES", "+65%", "#e07a3c"), ("COLD RES", "+41%", "#5aa6e0"),
     ("LIGHT RES", "−35%", RED)],
]

BLOCKED, FREE, HELD_ROW = 4, 7, 1  # the columns the shield is held over, and the row
TRAVEL = motion.keyframes([(0, 0), (1.4, 0), (2.2, 1), (3.6, 1), (4.4, 0)], partial(motion.smoothstep, 0, 1))

STYLESHEET = [
    rule(":root", background=linear_gradient("#0d0c0a", "#14120f", "#080706"), color=ASH, font_family="Helvetica"),
    rule(".placed", position="absolute"),
    rule(".middle", align_items="center", justify_content="center"),
    rule(".heading", font_family="Menlo", font_size=12, letter_spacing=4.5, color=LIT),
    rule(".value", font_size=12, letter_spacing=0.5),
    rule(".affix", color=QUALITY["magic"]),
    # A hole in the stone: shade falls in from above, over a hard lip, dark toward the light and lit away from it.
    rule(".well", border_radius=2, background=linear_gradient("#0b0a08", "#1c1a17"), box_shadow=[
        Shadow(0, 2, 6, 1, color="#000000bf", inset=True),
        Shadow(1, 1, color="#0000008c", inset=True), Shadow(-1, -1, color="#6b614f4d", inset=True)]),
    rule(".cell", border_radius=2, background=linear_gradient("#1a1815eb", "#0d0c0beb"), stroke_width=1),
    rule(".footprint", border_radius=2, stroke_width=1.4),
    # A raised plate: its edges catch the light from above and fall into shade below.
    rule(".panel", border_radius=4, background=linear_gradient(*STONE), box_shadow=[
        Shadow(0, 7, 16, color="#000000a6"), Shadow(-1.2, -2.2, 4, 4.3, color="#00000080", inset=True),
        Shadow(1.2, 2.2, 4, 4.3, color=with_alpha(LIT, 0.27), inset=True)],
         stroke=[Stroke(DIM, 1, alignment="inside"), Stroke(BRONZE, 2)]),
    rule(".rivet", width=6, height=6, border_radius=3,
         background=radial_gradient(LIT, (BRONZE, 0.7), DIM, shape="circle", size="farthest-side")),
]


def span(cells):
    """How far so many cells reach, with the gaps between them."""
    return cells * CELL + (cells - 1) * GAP


def art(name, across, down, tint):
    """An item in its own colour, lit from the top left, over a share of the box it is in."""
    data, discs = SHAPES[name]

    def outline(width, height):
        drawn = Path.from_svg(data).transformed((width / 100, 0, 0, height / 100, 0, 0))
        for x, y, radius in discs:
            drawn.extend(shapes.circle(x=x * width / 100, y=y * height / 100, radius=radius * width / 100))
        return drawn

    light = tint if name == "potion" else tuple(min(1, 1.55 * channel + 0.2) for channel in rgba(tint)[:3])
    return box(width=f"{across}%", height=f"{down}%", border_shape=outline, stroke="#080808d9", stroke_width=1.1,
               background=lambda width, height: Gradient.linear(
                   0, 0, 0.35 * width, height, [(0, light), (0.55, tint), (1, mix(tint, "black", 0.68, "srgb"))]))


def well(*content, **placed):
    """One empty cell, or a socket of several, with what is in it at its middle."""
    return box(*content, classes="well middle", **placed)


def gleam(phase):
    """A step that lays a slanting band of light over an item, as far across as a phase from 0 to 1."""
    def step(graphics, placed):
        _, _, width, height = placed.bounds
        with graphics.layer(clip=placed.outline, blend_mode="plus-lighter"):
            graphics.translate(-0.25 * width - 70 + 240 * phase(), height / 2)
            graphics.rotate(0.314)
            graphics.no_stroke()
            graphics.fill(Gradient.linear(-0.15 * width, 0, 0.2 * width, 0,
                                          [(0, "#ffffff00"), (0.5, "#ffffff4d"), (1, "#ffffff00")]))
            graphics.rect(-0.15 * width, -0.9 * height, 0.3 * width, 1.8 * height)
    return step


def item(name, column, line, across, down, quality, tint, phase):
    color, best = QUALITY[quality], quality in ("set", "unique")
    steps = [paint.box, paint.children]
    if best:
        steps = [paint.layer(paint.fill(color), opacity=0.57, blur=6.5), *steps]
    if quality == "unique":
        steps = [*steps, gleam(phase)]
    return box(
        art(name, 76, 80, tint),
        classes="cell middle", grid_column=f"{column + 1} / span {across}", grid_row=f"{line + 1} / span {down}",
        stroke=with_alpha(color, 0.8 if best else 0.34),
        paint=steps,
    )


def lattice(columns, rows, *content, **placed):
    """Wells in columns and rows, and what lies on them."""
    wells = [well(grid_column=index % columns + 1, grid_row=index // columns + 1) for index in range(columns * rows)]
    return grid(wells, *content, gap=GAP, grid_template_columns=f"repeat({columns}, {CELL}px)",
                grid_template_rows=f"repeat({rows}, {CELL}px)", **placed)


def held(share):
    """The shield in the hand, over a footprint that turns from red to green as the place it is over is free."""
    column = computed(lambda: (BLOCKED + (FREE - BLOCKED) * share()) * (CELL + GAP))
    over = dict(left=0, top=HELD_ROW * (CELL + GAP), width=span(2), height=span(3), translate_x=column)
    return [
        box(classes="placed footprint", background=with_alpha(FITS[0], 0.26), stroke=with_alpha(FITS[1], 0.75),
            opacity=share, **over),
        box(classes="placed footprint", background=with_alpha(BLOCKS[0], 0.3), stroke=with_alpha(BLOCKS[1], 0.8),
            opacity=computed(lambda: 1 - share()), **over),
        box(art("shield", 78, 62, "#8895a2"), classes="placed middle", **over),
    ]


def socket(name, shape, left, top, across, down, worn):
    placed = dict(position="absolute", left=33 + left, top=38 + top, width=span(across), height=span(down))
    if worn:
        quality, tint = worn
        return well(box(classes="placed cell", inset=2, stroke=with_alpha(QUALITY[quality], 0.5)),
                    art(shape, 72, 76, tint), **placed)
    narrow = across == 1
    return well(box(art(shape, 64, 68, PARCHMENT), classes="placed middle", inset=0, opacity=0.13),
                text(name, classes="placed", left=-10, right=-10, bottom=3, text_align="center", font_size=7,
                     letter_spacing=0.4 if narrow else 1.3, scale_x=0.86 if narrow else 1), **placed)


def stat(name, figure, color):
    return row(text(name, font_size=10.5, letter_spacing=1.1, translate_y=-1),
               box(height=1, flex_grow=1, margin=(0, 6), background="#6b614f47"),
               text(figure, classes="value", color=color), width=166, align_items="center")


def panel(share, phase):
    """What is worn over what is carried, in one plate of stone framed in bronze."""
    grain = fills.turbulence(type="fractalNoise", base_frequency=0.06, num_octaves=4, seed=7)
    return box(
        box(classes="placed", inset=0, background=grain, opacity=0.16, mix_blend_mode="overlay"),
        (box(classes="placed rivet", left=x, top=y) for x in (8, 416) for y in (8, 676)),
        text("EQUIPPED", classes="placed heading", left=16, top=16),
        (socket(*each) for each in SOCKETS),
        row((box((stat(*each) for each in column), gap=4) for column in STATS), classes="placed", left=43, top=392,
            gap=20),
        text("HOARD", classes="placed heading", left=16, top=492),
        text("10\N{NO-BREAK SPACE}×\N{NO-BREAK SPACE}4", classes="placed", left=398, top=493, font_size=11,
             letter_spacing=2),
        lattice(10, 4, (item(*each, phase) for each in ITEMS), held(share), position="absolute", left=16, top=516),
        classes="placed panel", left=30, top=96, width=430, height=690,
    )


def card():
    """What is told of the sword."""
    color = QUALITY["unique"]
    return box(
        text("Doomslinger", font_family="Papyrus", font_size=17, letter_spacing=1.2, color=color),
        text("Colossus Blade", color=PARCHMENT, letter_spacing=0.8, margin_bottom=6),
        (text(words, classes="affix") for words in (
            "189% Enhanced Damage", "+2 to Fire Skills", "Adds 40-92 Fire Damage", "Ignores Target's Defence")),
        box(width=180, height=1, margin=(7, 0, 5),
            background=linear_gradient("to right", "transparent", with_alpha(color, 0.5), "transparent")),
        text("Required Strength: 189"),
        text("Required Level: 63", color=RED),
        classes="placed", left=500, top=300, width=300, padding=(11, 15, 11, 14), gap=2, align_items="center",
        font_size=11.5, letter_spacing=0.2, border_radius=2, stroke=with_alpha(color, 0.45), background="#050505e6",
        filter="drop-shadow(0 5px 12px #000000b3)",  # which darkens what shows through the card too
        transition="opacity 380ms, translate 460ms", starting_style=dict(opacity=0, translate_y=8),
    )


def belt():
    """Four quick slots, each under the key it is used by."""
    slots = [("potion", "#c24040")] * 3 + [("ring", "#b9a06a")]
    return box(
        text("BELT", classes="heading"),
        row((well(art(name, 60, 70, tint),
                  text(str(key), classes="placed", left=3, top=2, font_size=8, letter_spacing=0.4),
                  width=CELL, height=CELL, position="relative") for key, (name, tint) in enumerate(slots, 1)), gap=GAP),
        classes="placed", left=500, top=150, gap=7,
    )


def cube():
    ring = box(art("ring", 60, 60, "#b9a06a"), classes="middle", grid_column=2, grid_row=2)
    return box(text("HORADRIC CUBE · 3 × 4", classes="heading"), lattice(3, 4, ring),
               classes="placed", left=500, top=560, gap=7)


def purse(gold):
    """A coin and how much there is."""
    coin = radial_gradient("#ffe9a8", ("#d8a93c", "5.4px"), ("#7a5c15", "9px"), at="5px 4px", shape="circle")
    return row(
        box(width=13, height=13, border_radius=6.5, background=coin),
        text(gold, font_size=17, letter_spacing=1.6, color="#d8b95c"),
        text("GOLD", font_size=10, letter_spacing=2.2, translate_y=-1),
        classes="placed", right=30, top=38, padding=(7, 13), gap=9, align_items="center", border_radius=3,
        background=linear_gradient(*STONE), stroke=DIM,
    )


def legend(entries, side, gap, **placed):
    """A row of swatches, each a colour in an edge and its name in a colour."""
    return row(
        (row(box(width=side, height=side, border_radius=side / 6, background=fill, stroke=edge),
             text(name, color=color), gap=0.7 * side, align_items="center") for name, fill, edge, color in entries),
        classes="placed", bottom=26, gap=gap, font_family="Menlo", font_size=10.5, **placed,
    )


def leather():
    """A grain and a grid of gold lines, each beside a dark one, as an image of fewer pixels than the frame has.

    Enlarged to the frame its grain is soft, and a line is bright or faint by how it falls on the pixels.
    """
    width, height = (round(FINE * side) for side in SIZE)
    grain = np.random.default_rng(3).normal(0.5, 0.122, (height, width, 4))

    def lines(color, shift):
        """One line a unit wide every 96, each pixel in the colour by how much of it the lines cover."""
        def covered(count):
            edges = np.arange(count + 1) / FINE - shift
            return np.diff(edges // 96 + np.minimum(edges % 96, 1)) * FINE
        clear = np.outer(1 - covered(height), 1 - covered(width))
        return io.image(1 - clear, colors=(with_alpha(color, 0), color))

    whole = dict(classes="placed", left=0, top=0, width=SIZE[0], height=SIZE[1])
    return [image(io.image(np.clip(grain, 0, 1)), opacity=0.34, **whole),
            image(lines("#9e80421a", 0), **whole), image(lines("#00000038", 1), **whole)]


@sketch(size=SIZE, capture_at=5.1, tags=("Interfaces/Game",))
class LootGrid:
    def setup(self):
        self.time = signal(0.0)
        share = computed(lambda: TRAVEL(self.time() % 4.4))
        ladder = [(name, mix(color, "black", 0.65, "srgb"), color, color) for name, color in QUALITY.items()]
        answers = [(name, with_alpha(fill, 0.3), with_alpha(edge, 0.8), ASH)
                   for name, (fill, edge) in (("fits", FITS), ("blocked", BLOCKS))]
        return box(
            leather(),
            text("HOARD OF THE HORADRIM", classes="placed", left=30, top=34, font_size=23, letter_spacing=3.4,
                 color=PARCHMENT),
            text("grid inventory — generated materials, no sprites", classes="placed", left=30, top=62, font_size=12,
                 letter_spacing=1),
            panel(share, computed(lambda: self.time() * 0.42 % 1)),
            card(), belt(), cube(),
            purse(computed(lambda: str(int(GOLD * min(1, self.time() / 1.6))))),
            legend(answers, 11, 18, left=30),
            legend(ladder, 9, 15, right=30),
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time)
