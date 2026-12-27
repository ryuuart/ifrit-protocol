"""Where a finish breaks: an edge wider than the stroke, a picture too faint to have one, letters that join, and size."""

from functools import lru_cache, partial

import numpy as np

from sigil import Path, glyphs, io, kit, paths, render_cpu, solids
from sigil.color import css, mix
from sigil.elements import Shadow, box, image, paint, text
from sigil.filters import bevel as raised
from sigil.signals import computed
from sigil.text import layout
from sigil.world import camera, material, model

from finish_on_outline.coats import mirrored
from finish_on_outline.crossing import SCRIPT
from finish_on_outline.edges import deepest, fitted, lettered, moved, pill, silhouette
from finish_on_outline.emblem import FACE
from finish_on_outline.finishes import INK, NIGHT, RED, SILVER, STONE, gel
from finish_on_outline.kingfisher import SIZE as DRAWN, kingfisher
from finish_on_outline.room import CEILING, FAR_WALL, FLOOR, ROOM

# An edge wider than the stroke.

EDGES = 2, 6, 12, 20, 32
THICK_AND_THIN = fitted(lettered("R", size=200, font_family="Didot", font_weight=700), 150, 132)
STEM = deepest(THICK_AND_THIN)
CUT_BY = {
    "paint.bevel": lambda edge: dict(paint=[paint.fill(SILVER), paint.bevel(depth=edge / 2, size=edge)]),
    "filters.bevel": lambda edge: dict(background=SILVER, filter=partial(raised, size=edge, depth=edge)),
    "by distance": lambda edge: dict(paint=mirrored(section="chisel", width=edge, lean=0.8, crown=(0.05, 0.12))),
}
SAID = {
    "paint.bevel": "Two shadows cast in from the outline. Wider, they cross, and wash the letter out.",
    "filters.bevel": "The letter blurred, and lit as a hill. Wider, the hill is lower than the blur is wide.",
    "by distance": "A cut goes no deeper than the middle of the stroke. Past it there is a ridge, and nothing changes.",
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


def edged(opacity: float):
    """A drawn thing with a red line and a shade along its edge, or along its box where it has none."""
    width, height = DRAWN
    drawing = kingfisher(opacity)
    edge = silhouette(drawing, width, height)
    outline = edge or Path.rect(0, 0, width, height)
    return box(image(drawing, width=width, height=height), width=width, height=height, flex_shrink=0, border_shape=lambda *_: outline, scale=1.3,
               paint=[paint.shadow(Shadow(2, 4, 5, color="#00000066")), paint.children, paint.stroke(RED, 1.4, align="outside")]), edge is not None


def faint():
    shown = []
    for opacity in FAINT:
        what, found = edged(opacity)
        shown.append(kit.figure(kit.well(what, height=188, padding=0), label=f"{opacity:.0%} opaque",
                                caption="Its edge is found." if found else "No place on it is half there, so it wears its box."))
    return kit.comparison(shown)


def covers():
    """How opaque each is along a line through its middle, against the one half an edge is looked for at."""
    width, height = DRAWN
    lines = {}
    for opacity in FAINT[::3]:
        pixels = io.to_array(render_cpu(kingfisher(opacity).finish(), width, height, pixel_ratio=1))
        lines[f"{opacity:.0%}"] = [(x, float(share)) for x, share in enumerate(pixels[26, :, 3] / 255)]
    return kit.chart({**lines, "one half": [(0, 0.5), (width - 1, 0.5)]}, marked="one half", names_at={"70%": 72, "30%": 72, "one half": 112},
                     x_ticks={0: "its left", 48: "the eye", width - 1: "its right"}, y_ticks=(0, 0.5, 1), y=(0, 1), height=200)


# Letters that join.


def by_letter() -> list[Path]:
    """Each letter of the word by itself, where it stands in it."""
    set_ = layout("Comet", font_size=260, **SCRIPT)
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
    finish = [paint.shadow(Shadow(3, 5, 6, color="#00000085")), mirrored(section="chisel", width=9, lean=0.9, crown=(0.08, 0.4), fold=0.14, over=whole),
              paint.stroke("#17181a", align="outside")]
    return kit.well(box((box(position="absolute", inset=0, border_shape=lambda *_, one=one: one, paint=finish) for one in outlines),
                        width=wide, height=high, position="relative", flex_shrink=0), background=STONE, height=236, padding=0)


def joined():
    return kit.comparison(
        kit.figure(script(*JOINED), label="Each letter by itself", code="for letter in letters",
                   caption="Five castings laid on one another: a wall and a shadow run through every join."),
        kit.figure(script(paths.union(*JOINED)), label="One casting", code="paths.union(*letters)",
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
def _made(finish, height: float) -> tuple:
    return tuple(finish(height))


def suited(finish):
    """A finish made for the height its element has come to, which is known only once it is laid out."""
    def step(graphics, placed):
        for each in _made(finish, placed.place.height):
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


# Against a body.


def against_a_body():
    """The first letter painted, and the same outline cut from a block and stood in the same room."""
    outline = lettered("S", size=300, **FACE)
    _, _, wide, high = outline.bounds()
    scale = 2 / high
    flat = outline.transformed((scale, 0, 0, scale, -wide * scale / 2, -high * scale / 2))
    block = solids.extrude(flat, 0.34, bevel_size=0.13, bevel_segments=1)
    steel = material("#f2f2f4", metallic=1, roughness=0.02)
    around = dict(panels=ROOM, reach=1.0, environment=kit.studio_surroundings(ROOM, ground=FLOOR, ceiling=CEILING, wall=FAR_WALL), background=STONE)

    def stood(turn, *others):
        return kit.well(kit.studio(model(block, rotation=(0, turn, 0), material=steel), *others, camera((0, 0, 9), fov="16.5deg"), width="100%", height=258, **around), padding=0, height=258)

    painted = box(width=wide * 200 / high, height=200, flex_shrink=0, border_shape=fitted(outline, 999, 200),
                  paint=mirrored(section="chisel", width=13, lean=1, crown=(0.02, 0.02)))
    return [
        kit.figure(kit.well(painted, background=STONE, height=258), label="Painted", code='mirrored(section="chisel")',
                   caption="It has no thickness, and no neighbour is in it. It takes any outline, and moves with the page."),
        kit.figure(stood(0), label="A body, from in front", code="solids.extrude(S, 0.34, bevel_size=0.13)",
                   caption="Each facet mirrors what it does in the painted one. The studio's room is brighter, and has no dark under its horizon."),
        kit.figure(stood(-0.5), label="And turned", code="rotation=(0, -0.5, 0)", caption="What no paint has: a side."),
    ]
