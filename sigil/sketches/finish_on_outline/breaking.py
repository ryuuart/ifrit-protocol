"""Where a finish breaks: an edge wider than the stroke, a picture too faint to have one, letters that join, and size."""

from functools import lru_cache, partial

import numpy as np

from sigil import Graphics, Path, glyphs, io, kit, paths, render_cpu
from sigil.color import css, mix
from sigil.elements import Shadow, box, image, paint, text
from sigil.filters import bevel as raised
from sigil.signals import computed
from sigil.text import layout

from finish_on_outline.coats import lit, mirrored
from finish_on_outline.crossing import JOINED_WORD, SCRIPT
from finish_on_outline.edges import deepest, fitted, lettered, moved, pill, silhouette
from finish_on_outline.finishes import INK, NIGHT, RED, SILVER, STONE, gel
from finish_on_outline.kingfisher import SIZE as DRAWN, kingfisher

# An edge wider than the stroke.

EDGES = 2, 6, 12, 20, 32
THICK_AND_THIN = fitted(lettered("R", size=200, font_family="Didot", font_weight=700), 150, 132)
STEM = deepest(THICK_AND_THIN)
CUT_BY = {
    "paint.bevel": lambda edge: dict(paint=[paint.fill(SILVER), paint.bevel(depth=edge / 2, size=edge)]),
    "filters.bevel": lambda edge: dict(background=SILVER, filter=partial(raised, size=edge, depth=edge)),
    "by distance": lambda edge: dict(paint=lit(SILVER, width=edge)),
}
SAID = {
    "paint.bevel": "Two shadows cast in from the outline. Wider, they cross, and wash the letter out.",
    "filters.bevel": "The letter blurred, and lit as a hill. Wider than the stroke, the blur takes the top off it, and it fades.",
    "by distance": "Cut at one slope from every side. It goes no deeper than the middle of the stroke: there is a ridge, and nothing changes.",
}


def wider():
    """One letter with thick and thin strokes, cut by wider and wider edges, three ways."""
    _, _, wide, high = THICK_AND_THIN.bounds()
    rows = [box(), *(text(f"{edge}", classes="edge_of", color=RED if edge > STEM else INK) for edge in EDGES)]
    for name, declared in CUT_BY.items():
        rows.append(box(text(name, classes="label"), text(SAID[name], classes="caption"), classes="beside_row"))
        rows += [kit.well(box(width=wide, height=high, border_shape=THICK_AND_THIN, **declared(edge)), background=STONE, height=156, padding=0)
                 for edge in EDGES]
    return box(*rows, display="grid", grid_template_columns=f"132px repeat({len(EDGES)}, minmax(0px, 1fr))", gap=8)


def left_flat():
    """How deep each edge goes and what is left flat between two of them."""
    return kit.table([(f"{edge}", f"{min(edge, STEM):.1f}", f"{max(2 * (STEM - edge), 0):.1f}") for edge in EDGES],
                     heads=("Asked for", "is so deep", "leaves flat"))


def through_the_stem():
    """How high the metal stands across the thickest stroke, for each edge."""
    whole = 2 * STEM
    across = [whole * step / 60 for step in range(61)]
    return kit.chart({f"{edge}": [(x, min(x, whole - x, edge)) for x in across] for edge in EDGES[:4]}, marked=f"{EDGES[3]}",
                     names_at={"2": whole * 0.5, "6": whole * 0.5, "12": whole * 0.27, "20": whole * 0.6},
                     x_ticks={0: "one side", STEM: "the middle", whole: "the other"}, y_ticks=(0, 6, 12), height=170)


# A picture too faint to have an edge.

FAINT = 0.7, 0.51, 0.49, 0.3


def discs() -> Graphics:
    """Three discs that overlap. No path says what they are together."""
    pen = Graphics(*DRAWN)
    pen.no_stroke()
    pen.fill(SILVER)
    for x, y, radius in ((44, 40, 25), (78, 30, 28), (68, 76, 30)):
        pen.circle(x, y, radius)
    return pen


def edged(drawing: Graphics, edge: Path | None):
    """A drawn thing with a red line and a shade along its edge, or along its box where it has none."""
    width, height = DRAWN
    outline = edge or Path.rect(0, 0, width, height)
    return box(image(drawing, width=width, height=height), width=width, height=height, flex_shrink=0, border_shape=lambda *_: outline, scale=1.15,
               paint=[paint.shadow(Shadow(2, 4, 5, color="#00000066")), paint.children, paint.stroke(RED, 1.4, align="outside")])


def faint():
    whole = silhouette(kingfisher(), *DRAWN)
    shown = []
    for opacity in FAINT:
        drawing = kingfisher(opacity)
        edge = silhouette(drawing, *DRAWN)
        said = "No place on it is half there, so it wears its box."
        if edge:
            lost, bill = 1 - abs(edge.area() / whole.area()), edge.bounds()[0] - whole.bounds()[0]
            said = (f"Its edge is found, but where the drawing softens to a point it is under a half: "
                    f"{bill:.0f} units of the bill stand outside, and {lost:.0%} of the bird."
                    if bill > 2 else "Its edge is found, to within two units of the tip of the bill.")
        shown.append(kit.figure(kit.well(edged(drawing, edge), height=170, padding=0), label=f"{opacity:.0%} opaque", caption=said))
    three = discs()
    shown.append(kit.figure(kit.well(edged(three, silhouette(three, *DRAWN)), height=170, padding=0), label="Three discs",
                            caption="Drawn together they have one edge, though three paths made them."))
    return kit.comparison(shown)


LOWEST = 0.45                                   # where the chart of it is cut off


def covers():
    """How opaque each is along a line through its middle, against the one half an edge is looked for at."""
    width, height = DRAWN
    lines = {}
    for opacity in FAINT[1:3]:
        pixels = io.to_array(render_cpu(kingfisher(opacity).finish(), width, height, pixel_ratio=1))
        lines[f"{opacity:.0%}"] = [(x, max(float(share), LOWEST)) for x, share in enumerate(pixels[26, :, 3] / 255)]
    return kit.chart({**lines, "one half": [(0, 0.5), (width - 1, 0.5)]}, marked="one half", names_at={"51%": 72, "49%": 72, "one half": 118},
                     x_ticks={0: "its left", 48: "the eye", width - 1: "its right"}, y_ticks=(0.46, 0.48, 0.5, 0.52), y=(LOWEST, 0.53), height=188)


# Letters that join.


def by_letter() -> list[Path]:
    """Each letter of the word by itself, where it stands in it."""
    set_ = layout(JOINED_WORD, font_size=222, **SCRIPT)
    letters = []
    for piece in glyphs.split(set_):
        for glyph in piece.glyphs:
            letters.append(paths.union(moved(set_.outline(glyph), glyph.x, glyph.y)))
    left, top, _, _ = paths.union(*letters).bounds()
    return [moved(letter, -left, -top) for letter in letters]


JOINED = by_letter()


def script(*outlines):
    """Each outline finished by itself, in one bath with the rest."""
    _, _, wide, high = paths.union(*JOINED).bounds()
    whole = lambda *_: (0, 0, wide, high)
    finish = [paint.shadow(Shadow(3, 5, 6, color="#00000085")), mirrored(section="chisel", width=9, lean=0.9, crown=(0.08, 0.4), fold=0.14, soft=0.04, over=whole),
              paint.stroke("#17181a", align="outside")]
    return kit.well(box((box(position="absolute", inset=0, border_shape=lambda *_, one=one: one, paint=finish) for one in outlines),
                        width=wide, height=high, position="relative", flex_shrink=0), background=STONE, height=276, padding=0)


def castings(outline: Path) -> int:
    """How many pieces an outline falls into: its rings, less those that are holes."""
    way = outline.area() >= 0
    return sum((ring.area() >= 0) == way for ring in outline.subpaths())


NUMBERS = "No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"


def joined():
    apart, whole = len(JOINED), castings(paths.union(*JOINED))
    pieces = "One casting" if whole == 1 else f"{NUMBERS[whole]} castings"
    return kit.comparison(
        kit.figure(script(*JOINED), label=f"{NUMBERS[apart]} letters", code="for letter in letters",
                   caption=f"{NUMBERS[apart]} castings laid on one another: a wall and a shadow run through every join."),
        kit.figure(script(paths.union(*JOINED)), label=pieces, code="paths.union(*letters)",
                   caption="The joins are inside it, where there is no edge. The rim goes round the word."))


# Any size, and one that is another every two seconds.

SIZES = 20, 36, 56, 80, 112, 140
SECONDS = 8
DEEP = mix(NIGHT, RED, 0.35, space="srgb")


def height_at(time: float) -> int:
    return 36 if time % 4 < 2 else 80


def ground_at(time: float):
    return mix(DEEP, RED, 0.5 + 0.5 * float(np.sin(time)), space="srgb")


@lru_cache(maxsize=32)
def _made(finish, thick: float) -> tuple:
    return tuple(finish(thick))


def suited(finish):
    """A finish made for how thick its element has come to be, which is known only once it is laid out."""
    def step(graphics, placed):
        for each in _made(finish, 2 * deepest(placed.outline)):
            with graphics.state():
                each(graphics, placed)
    return step


def sizes(time):
    now = computed(lambda: height_at(time()))
    ground = computed(lambda: ground_at(time()))
    pills = kit.comparison((kit.figure(kit.well(box(width=112, height=size, border_shape=pill, flex_shrink=0, paint=suited(gel)), dark=True,
                                                height=232, padding=0), text(f"{size}", classes="edge_of")) for size in SIZES), gap=8)
    live = kit.figure(kit.well(box(width=112, height=now, border_shape=pill, flex_shrink=0, paint=suited(gel)), dark=True, background=ground,
                               height=136, padding=0),
                      text(computed(lambda: f"{now()} units, on {css(ground())[:7]}"), classes="edge_of", color=RED))

    def trace():
        since = time() - SECONDS
        turns = [since, *(2.0 * turn for turn in range(int(since // 2) + 1, int(time() // 2) + 1)), time()]
        return [(turn - time(), height_at(turn)) for turn in turns]
    return pills, live, kit.chart(computed(trace), curve="step-after", marked=True, x=(-SECONDS, 0), y=(20, 90), y_ticks=(36, 80),
                                  x_ticks={-SECONDS: "8 s ago", 0: "now"}, height=74)
