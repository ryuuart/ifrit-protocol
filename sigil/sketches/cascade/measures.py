"""Eight cases of when a word is worked out: where it is written, or where it lands. In red, what was measured of each."""

from collections.abc import Callable
from dataclasses import fields
from functools import cache

from sigil import Graphics, kit
from sigil.elements import Tree, box, canvas, image, row, rule, text, var
from sigil.page import Element, Page, div
from sigil.page import row as beside
from sigil.page import text as words

INK, RED, GREY, HAIR, SOFT = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "rule", "sky"))
FIELD, PAPER = kit.PALETTE.cell, kit.PALETTE.background
WIDE, HIGH = 325, 176

def across(pen: Graphics, x: float, y: float, length: float, said: str, side: float = -5) -> None:
    """A red line of a length with a tick at each end, and what it comes to."""
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(1)
    pen.lines([(x, y, x + length, y), (x, y - 3, x, y + 3), (x + length, y - 3, x + length, y + 3)])
    _said(pen, said, x + length / 2, y + side, "center")


def down(pen: Graphics, x: float, y: float, length: float, said: str) -> None:
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(1)
    pen.lines([(x, y, x, y + length), (x - 3, y, x + 3, y), (x - 3, y + length, x + 3, y + length)])
    _said(pen, said, x + 6, y + length / 2 + 3.5)


def _said(pen: Graphics, said: str, x: float, y: float, aligned: str = "left") -> None:
    pen.no_stroke()
    pen.fill(RED)
    pen.text_style(kit.SANS, 10, font_weight=700, font_variant_numeric="tabular-nums")
    pen.text_align(aligned)
    pen.text(said, x, y)


def measured(content, draw: Callable[[Graphics, Tree], None], stylesheet=(), size: float = 13):
    """A specimen on a field, and over it a drawing of what the tree says of it."""
    tree = Tree(WIDE, HIGH, background=FIELD, color=INK, font_family=kit.SANS, font_size=size, line_height=1.3, stylesheet=stylesheet)
    tree.render(content)
    tree.lay_out()
    return kit.well(image(tree), canvas(lambda pen: draw(pen, tree), position="absolute", inset=0), position="relative")


def sizes():
    """Three lists one in another, whose type is a share of what they are in, and the same of the root's."""
    def nested(unit: str, depth: int = 0):
        names = "The harbour", "the quay", "the steps"
        return box(text(names[depth], key=f"{unit}{depth}"), nested(unit, depth + 1) if depth < 2 else None,
                   classes=unit, padding_left=0 if depth == 0 else 12, gap=6)

    def draw(pen: Graphics, tree: Tree) -> None:
        for unit in ("em", "rem"):
            for depth in range(3):
                line = tree.find(f"{unit}{depth}")
                _said(pen, f"{line.inherited['font_size']:.4g}", (140 if unit == "em" else 296), line.origin[1] + line.place.height / 2 + 4, "right")

    return measured(row(box(nested("em"), width=140), box(nested("rem"), width=140), gap=16, padding=16, height="100%", align_items="center"),
                    draw, [rule(".em", font_size="0.8em"), rule(".rem", font_size="0.8rem")], size=22)


def leading():
    """A headline of two lines under a body whose lines are told by a length, and under one whose lines are told by a number."""
    def draw(pen: Graphics, tree: Tree) -> None:
        for key in ("length", "number"):
            title = tree.find(key)
            down(pen, title.origin[0] + 118, title.origin[1], title.place.height / 2, f"{title.place.height / 2:.0f}")

    return measured(row((box(text("High water", key=key, font_size=38, font_weight=700, letter_spacing=-1.2, width=112),
                             text("It comes later", font_size=13), line_height=said, width=140, gap=8)
                         for key, said in (("length", "1.5em"), ("number", 1.0))), gap=16, padding=16, height="100%", align_items="center"), draw)


def rooms():
    """One em of room in small type, in large, and by a name that was stated where the type was of another size."""
    def draw(pen: Graphics, tree: Tree) -> None:
        for key in ("small", "large", "named"):
            placed = tree.find(key)
            across(pen, placed.origin[0], placed.origin[1] - 7, placed.place.padding[3], f"{placed.place.padding[3]:g}")

    def tile(key: str, size: float, room):
        return box(text(f"{size}"), key=key, font_size=size, padding=room, background=PAPER)

    return measured(row(tile("small", 9, "1em"), tile("large", 22, "1em"), tile("named", 34, var("room")), gap=22, padding=16,
                        height="100%", align_items="center", justify_content="center", variables={"room": "1em"}), draw)


def current():
    """One word for four paints, in two boxes that state one color each."""
    def four():
        return box(box(height=8, background="currentcolor"), box(text("Quay"), border=(2, "solid", "currentcolor"), padding=(3, 8)),
                   text("Low water", text_decoration="underline"),
                   row((box(width=16, height=16, border_radius=8, stroke="currentcolor", stroke_width=2, stroke_align="inside",
                            background="currentcolor" if at < 2 else None) for at in range(4)), gap=5),
                   gap=11, width=128)

    return measured(row(box(four(), color=INK), box(four(), color=RED), gap=26, padding=16, height="100%", align_items="center",
                        justify_content="center"), lambda pen, tree: None)


def tokens():
    """A name that stands for another name, where that one is stated anew, and where both are."""
    def button(key: str, **stated):
        return box(row(text("brand", width=44), box(width=52, height=20, background=var("brand")), gap=8, align_items="center"),
                   row(text("accent", width=44), box(width=52, height=20, background=var("accent"), key=key), gap=8, align_items="center"),
                   gap=8, padding=12, background=PAPER, variables=stated)

    def draw(pen: Graphics, tree: Tree) -> None:
        for key, said in (("left behind", "left behind"), ("follows", "follows")):
            place = tree.find(key)
            across(pen, place.origin[0], place.origin[1] + 27, 52, said, 14)

    return measured(row(button("left behind", brand=RED), button("follows", brand=RED, accent=var("brand")), gap=16, padding=(4, 12, 16),
                        height="100%", align_items="center", justify_content="center", font_size=11,
                        variables={"brand": INK, "accent": var("brand")}), draw)


def nearest():
    """Four boxes one in another, each with a tab in the accent that is nearest to it."""
    def nested(*stated):
        first, *rest = stated
        return box(row(box(width=38, height=14, background=var("accent", SOFT)), text(first or "says nothing"), gap=8, align_items="center"),
                   nested(*rest) if rest else None, padding=(8, 10), gap=8, border=(1, "solid", GREY), background=PAPER,
                   variables={"accent": {"says red": RED, "says ink": INK}[first]} if first else None)

    return measured(box(nested(None, "says red", None, "says ink"), padding=(8, 14), height="100%", justify_content="center", font_size=11), lambda pen, tree: None)


def adopted():
    """Two that were made alike before there was a box for either, each with the color and the name of the one it is then put in."""
    first, second = (row(box(width=30, height=30, background=var("figure")), box(text("Made first,"), text("placed after")), gap=10,
                         align_items="center") for _ in range(2))
    return measured(row(box(first, color=RED, variables={"figure": INK}), box(second, color=INK, variables={"figure": RED}), gap=30,
                        height="100%", align_items="center", justify_content="center"), lambda pen, tree: None)


@cache
def half(said: str, look: kit.Palette) -> Element:
    """Half a page of HTML in a palette, made once for each: the colors are its custom properties, and all in it reads those."""
    return div(
        words(said, font_size=22, font_weight=700, letter_spacing=-0.6),
        div((beside(div(width=30, height=12, background=f"var(--{name})"), words(f"--{name}", font_family=kit.MONO, font_size=10), gap=8,
                    align_items="center") for name in ("foreground", "ash", "rule", "cell", "warm")),
            display="flex", flex_direction="column", gap=5, padding_top=9, border_top="1px solid var(--rule)"),
        flex="1", padding=14, display="flex", flex_direction="column", justify_content="space-between", background="var(--background)",
        color="var(--foreground)", style={f"--{each.name}": getattr(look, each.name) for each in fields(look)})


def palettes():
    page = Page(WIDE, HIGH, stylesheet="body { margin: 0; }")
    page.render(beside(half("Paper", kit.PALETTE), half("Dark", kit.DARK), width=WIDE, height=HIGH, font_family=kit.SANS))
    return image(page)


MEASURES = [
    ("An em of an em", sizes, 'font_size="0.8em" · "0.8rem"', "At the left each is a share of the last, and shrinks. At the right all are a share of the root’s."),
    ("A line as a length", leading, 'line_height="1.5em" · 1.0', "Given as a length it was worked out in the body and is handed down in units: the headline’s lines collide."),
    ("Room for the type", rooms, 'padding="1em" · padding=var("room")', "The third takes a name that held 1em. It is an em of the part that takes it, not of the one that said it."),
    ("The color there is", current, 'background="currentcolor"', "A bar, a border, an underline and a ring say one word. Each box states its color once."),
    ("A name for a name", tokens, 'variables={"brand": RED}', "Both boxes state a new brand. The accent was worked out above, so it follows only where it is said again."),
    ("The nearest one", nearest, 'var("accent", SOFT)', "With nobody to ask it is the fallback. After that, the one stated nearest."),
    ("Made before its parent", adopted, "box(first, color=…)", "Both were made alike, before either box. What they look like was settled where they landed."),
    ("A palette handed down", palettes, "half(said, look)", "A page of HTML. One function, kept for each palette, whose colors are names on the box."),
]


def cases():
    return kit.comparison((kit.figure(made(), label=name, code=code, caption=said) for name, made, code, said in MEASURES), columns=4,
                          row_gap=24)
