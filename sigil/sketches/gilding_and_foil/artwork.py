"""The three sheets as they are handed to the printer: flat, and every finish a colour.

A unit is a quarter of a millimetre, so that the grain of a sheet is as fine
beside the type as it is in the hand.
"""

from dataclasses import replace

from sigil import Graphics, Path, fills, paths
from sigil.elements import Tree, box, canvas, rule, text
from sigil.finishing import (BLIND_EMBOSS, BURNISHED_LEAF, DEBOSS, FILMED_FOIL, FOIL, INK, METALLIC_INK, RAISED_FOIL, VARNISH)
from sigil.text import hyphenate

from gilding_and_foil.die import net, pomegranate
from gilding_and_foil.shape import BOARD, CASE, FLAP, HIGH, PAGE, SPINE, UNIT, WRAPPER

ROMAN, HAIRLINED = "Iowan Old Style, Charter, Georgia, serif", "Didot, Bodoni 72, serif"

GILT, RAISED, FILMED, LEAF, SHELL = "#d9a520", "#c07a12", "#7f8fd0", "#f0b400", "#a8874a"
GLOSS, PRESSED, PUSHED = "#3f7a6d", "#8d8672", "#c9bfa6"
BLACK, RED, NIGHT, PAPER = "#1c1b18", "#b3261e", "#161a2c", "#efe7d6"

GRAINS = fills.turbulence(("#303030", 0.3), ("#d0d0d0", 0.7), type="fractalNoise", base_frequency=0.4, num_octaves=2, seed=5)
#: What each colour of the three sheets is printed in: said once, and handed to every one of them.
FINISHES = {
    GILT: replace(FOIL, roughness=0.2, struck=-1.0, reach=0.24),
    RAISED: replace(RAISED_FOIL, reach=0.25),
    FILMED: replace(FILMED_FOIL, film=(170, 290)),
    LEAF: replace(BURNISHED_LEAF, leaf=70, seed=5),
    SHELL: replace(METALLIC_INK, color="#b98a35", metallic=1, roughness=0.36, skin=GRAINS),
    GLOSS: replace(VARNISH, bowed=0),
    PRESSED: replace(DEBOSS, raised=-3),
    PUSHED: replace(BLIND_EMBOSS, raised=3),
    BLACK: replace(INK, struck=-0.8, pressed=0.5),
    RED: replace(INK, color=RED, struck=-0.8, pressed=0.5),
    NIGHT: replace(INK, color=NIGHT),
}


def frame(pen: Graphics, color: str, left: float, top: float, width: float, height: float, *lines: tuple[float, float]) -> None:
    """Rules round a field, each so far in from its edge and so thick."""
    pen.no_fill()
    pen.stroke(color)
    for inward, thick in lines:
        pen.stroke_width(thick)
        pen.path(Path.rect(left + inward, top + inward, width - 2 * inward, height - 2 * inward))
    pen.no_stroke()
    pen.fill(color)


def drawn(draw, width: float, height: float) -> Tree:
    """A sheet that is all drawing."""
    tree = Tree(width, height)
    tree.render(canvas(draw, width=width, height=height))
    return tree


def case() -> Tree:
    """The case before it is folded round its book: a turn-in, the back board, a joint, the spine, a joint, the front board, a turn-in."""
    wide, high = CASE["long"] * UNIT, HIGH * UNIT
    front, back, spine = (CASE[name] * UNIT for name in ("front", "back", "spine"))
    board, across = BOARD * UNIT, SPINE * UNIT

    def draw(pen: Graphics) -> None:
        def lettered(said: str, left: float, width: float, line: float, size: float, spaced: float) -> None:
            pen.text(said, left, line, font_family=HAIRLINED, font_size=size, font_weight=700, letter_spacing=spaced, text_align="center", width=width)

        frame(pen, GILT, front, 0, board, high, (30, 5), (40, 1.4))
        inner, top = 49, 252
        net(pen, GILT, front + inner, top, board - 2 * inner, high - top - inner, 3, 3, fruit=0.385)
        frame(pen, GILT, front + inner, top, board - 2 * inner, high - top - inner, (0, 1.4))
        for line, thick in ((242, 3.4),):
            pen.rect(front + inner, line - thick / 2, board - 2 * inner, thick)
        lettered("THE BOOK", front, board, 126, 68, 6)
        lettered("OF THE ART", front, board, 198, 55, 5)
        # On the spine rules go all the way over, for there the light runs along them.
        for line, thick in ((26, 5), (36, 1.4), (150, 1.4), (158, 4), (high - 158, 4), (high - 150, 1.4), (high - 36, 1.4), (high - 26, 5)):
            pen.rect(spine + 3, line - thick / 2, across - 6, thick)
        for place in range(4):
            pen.path(pomegranate(spine + across / 2, 228 + place * (high - 2 * 228) / 3, 58))
        lettered("CENNINO", spine, across, 88, 23, 1)
        lettered("CENNINI", spine, across, 120, 23, 1)
        frame(pen, PRESSED, front, 0, board, high, (13, 8))
        frame(pen, PRESSED, back, 0, board, high, (13, 8), (30, 3))
        pen.path(pomegranate(back + board / 2, high / 2, 210))

    return drawn(draw, wide, high)


def wrapper() -> Tree:
    """The wrapper: a flap, the back, the spine, the front and a flap, all of it dark ink, with the net in clear varnish."""
    wide, high = WRAPPER["long"] * UNIT, HIGH * UNIT
    front, spine, flap = (WRAPPER[name] * UNIT for name in ("front", "spine", "flap"))
    board, across, narrow = BOARD * UNIT, SPINE * UNIT, FLAP * UNIT
    middle, low, radius = front + board / 2, 0.555 * high, 206

    def ground(pen: Graphics) -> None:
        pen.no_stroke()
        pen.fill(NIGHT)
        pen.rect(0, 0, wide, high)
        # Nothing is laid on a fold, where varnish would crack.
        rest = paths.union(Path.rect(narrow, 0, spine - narrow - 14, high), Path.rect(spine + 14, 0, across - 28, high))
        with pen.layer(clip=rest):
            net(pen, GLOSS, spine + across / 2 - 6 * 150, 0, 12 * 150, high, 12, 4, fruit=0.385)
        # A die that covers another shows both, so the great fruit and the letters have a field of their own.
        pen.no_stroke()
        pen.fill(NIGHT)
        pen.path(Path.rect(front, 0, board, high))
        pen.path(Path.rect(spine + across / 2 - 31, high / 2 - 306, 62, 612))
        frame(pen, GLOSS, front, 0, board, high, (30, 3), (40, 1.4))
        frame(pen, GLOSS, spine + across / 2 - 31, high / 2 - 306, 62, 612, (0, 3), (8, 1.4))
        pen.fill(FILMED)
        pen.path(pomegranate(middle, low, radius))

    title = [text(said, position="absolute", left=front, width=board, top=top, font_family=HAIRLINED, font_size=size, font_weight=700, letter_spacing=spaced,
                  text_align="center", line_height=1, color=RAISED) for said, top, size, spaced in (("THE BOOK", 84, 68, 6), ("OF THE ART", 164, 54, 5))]
    along = text("THE BOOK OF THE ART", position="absolute", left=spine + across / 2 - 300, top=high / 2 - 20, width=600, height=40, font_family=HAIRLINED, font_size=34,
                 font_weight=700, letter_spacing=5, line_height=1, text_align="center", color=RAISED, rotate="90deg")
    tree = Tree(wide, high, font_family=ROMAN, color=PAPER, stylesheet=[rule(".flap", position="absolute", top=70, width=narrow - 56, font_size=19, line_height=1.32, gap=12, hanging_punctuation="force-end")])
    tree.render([
        canvas(ground, position="absolute", inset=0), *title, along,
        box(text("Of the laying of gold", font_size=25, font_style="italic", color=GILT, line_height=1.15),
            text(hyphenate("How a ground is built up of gesso and clay, how leaf is laid on it, and with what stone, and on what sort of day, it is rubbed until it can hold a window."), text_align="justify"),
            classes="flap", left=flap + 26),
        box(text("Of this wrapper", font_size=25, font_style="italic", color=GILT, line_height=1.15),
            text(hyphenate("One solid of night blue, a net in clear varnish over it, a title in raised foil, and one fruit in silver foil under a clear film."), text_align="justify"),
            classes="flap", left=30),
    ])
    return tree


def spread() -> Tree:
    """The title page and the plate that faces it, one sheet with the fold down its middle."""
    wide, high = 2 * PAGE[0] * UNIT, PAGE[1] * UNIT
    half = wide / 2

    def plate(pen: Graphics) -> None:
        left, top, across, down = 74, 84, half - 74 - 96, high - 84 - 120
        frame(pen, SHELL, left, top, across, down, (0, 4), (9, 1.4))
        net(pen, SHELL, left + 16, top + 16, across - 32, down - 32, 2, 3, fruit=0.40)

    def stamp(pen: Graphics) -> None:
        pen.no_stroke()
        pen.fill(PUSHED)
        pen.path(pomegranate(half + 16 + (half - 16) / 2, 688, 46))

    tree = Tree(wide, high, font_family=ROMAN, color=BLACK, stylesheet=[
        rule(".line", position="absolute", left=half + 16, width=half - 16, text_align="center", line_height=1)])

    def line(top: float, *said, **style):
        return text(*said, classes="line", top=top, **style)

    tree.render([
        canvas(plate, position="absolute", inset=0), canvas(stamp, position="absolute", inset=0),
        line(92, "THE BOOK", font_size=66, letter_spacing=6),
        line(170, "OF THE ART", font_size=50, letter_spacing=5, color=RED),
        line(238, "of Cennino Cennini", font_size=33, font_style="italic"),
        line(300, "a handbook for painters,", font_size=21),
        line(328, "with the chapters on the laying of gold", font_size=21),
        line(392, "C", font_size=236, font_weight=700, color=LEAF),
        line(764, "at the sign of the pomegranate", font_size=20, font_variant_caps="all-small-caps", letter_spacing=2),
    ])
    return tree
