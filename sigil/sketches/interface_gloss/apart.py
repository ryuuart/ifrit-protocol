"""The workbench under the windows: three chromes taken apart into their layers, and what a machine could lay down in which year.

Each lies on a tray of its own stuff: the gel on the ribbed sheet, the metal
in wells of a steel plate, the glass over open water with a bar of smoked
glass under it, and the four corners in a moulded window with holes in it.
The parts are not drawings of the controls above. They are the same programs,
told to stop after so many layers, or to leave one of them out.
"""

from collections.abc import Callable
from math import sin
from typing import NamedTuple

from sigil import motion
from sigil.elements import Shadow, box, row, text
from sigil.signals import computed, signal

from interface_gloss import gel, glass, metal, plastic
from interface_gloss.controls import Dress, Hand, hears, part
from interface_gloss.desk import HEIGHT
from interface_gloss.files import tray as filed
from interface_gloss.lights import PIXEL, laid
from interface_gloss.water import water

ROUND, SETTLES, EACH = 15.0, 0.45, 0.6           # seconds in a round, how long a layer takes, and how long after the one before
LEFT, WIDE = 44, 1352                            # where every tray begins, and how wide it is


class Layer(NamedTuple):
    name: str
    cause: str
    reads: str                                   # what the thing reads as so far
    lacks: str                                   # and as what without this layer
    left_out: str = ""                           # what is done to it in its place, where it is not simply left out


GEL = [
    Layer("Tint", "one blue, all over", "paint", "nothing"),
    Layer("Depth", "darkest where the resin is thickest", "a shaded card", "enamel"),
    Layer("Foot light", "bent by the round, it gathers here", "jelly", "a dark pill"),
    Layer("Lamp", "a panel overhead, its edge unsharp", "soap", "jelly"),
    Layer("Horizon", "the panel ends, so its image does", "wet candy", "soap"),
    Layer("Rim", "here one looks along the resin", "a solid", "a print of candy"),
    Layer("Shadow", "what light comes out is blue", "lying on the page", "afloat"),
    Layer("Word", "black, and not glossy", "a button", "a sweet"),
]
METAL = [
    Layer("Grey", "steel in even light", "paint", "nothing"),
    Layer("Grain", "scratches, all one way", "wood", "satin plastic"),
    Layer("Lamp", "small and round: the scratches draw it out", "metal", "a photograph: the band goes where the plate goes", "Lamp nailed down"),
    Layer("Bevel", "its edge has the ceiling, then the floor", "a plate", "foil"),
    Layer("Well", "cut in: dark above, light below", "a machined plate", "a cap glued on"),
    Layer("Cap", "the same steel, domed. Slid, its band stays", "a control", "an empty hole"),
]
GLASS = [
    Layer("Hole", "what is behind fights the word", "nothing", "nothing"),
    Layer("Blur", "by three pixels, no more", "fog", "a tinted hole"),
    Layer("Tint", "and more where it is bright behind", "a lit film", "fog with a shine"),
    Layer("Reflection", "the room's windows, on the screen", "a smooth film", "a film"),
    Layer("Dark line", "the cut edge, from without", "a card of film", "a stain"),
    Layer("Light line", "light that ran along the sheet", "a sheet", "a stain"),
    Layer("Haze", "white, behind the black word", "a window", "a word lost on dark ground"),
]


def settled(time, index: int):
    """How many layers the part at a place of the row has: each part waits for its last layer, and they come one after another."""
    return computed(lambda: index - 1 + motion.smoothstep(0.0, SETTLES, time() % ROUND - EACH * index))


def tray(layers: list, made: Callable, time, wide: float, high: float, left_out: float, warns: str) -> list:
    """A row of one part, a layer more on each, with at its end the whole of it with one layer left out; and the row of what each is.

    A press on a part or on its name says which layer that is.
    """
    chosen = signal(left_out)
    bench = Dress(finishes={})
    named = dict(font_size=13, font_weight=700)

    def choosing(index, *children, **declared):
        return hears(box(*children, width=wide, **declared), Hand(press=lambda x, y: chosen.set(index)), bench)

    def said(place):
        layer = layers[int(chosen()) - 1]
        if chosen() % 1:                         # halfway between two layers leaves out the both of them
            return "without  both lines" if place == "name" else layer.lacks
        return layer.lacks if place == "lacks" else layer.left_out or f"without  {layer.name}"

    held = dict(height=high, align_items="center", justify_content="center")
    parts = [choosing(index, made(settled(time, index), -1.0, index), **held) for index, _ in enumerate(layers, 1)]
    words = [choosing(index, text(f"{index}  {layer.name}", **named), text(layer.cause, width=wide - 14, height=32),
                      text(f"“{layer.reads}”", width=wide - 14), gap=1)
             for index, layer in enumerate(layers, 1)]
    return [row(*parts, box(made(9.0, chosen, len(layers) + 1), width=wide, **held)),
            row(*words, box(text(computed(lambda: said("name")), **named, color=warns), text("“", computed(lambda: said("lacks")), "”", width=wide - 10), width=wide, gap=1))]


def follows(value):
    """A number for a program from a plain one or a live one, asked in every picture."""
    return (lambda placed: float(value())) if callable(value) else float(value)


def asked(value) -> float:
    return value() if callable(value) else value


# The gel, on the sheet.


def drop(poured, without, index: int):
    """A drop of blue gel, as far as it has been poured."""
    word = computed(lambda: 0.0 if asked(without) == 8 else min(max(asked(poured) - 7, 0.0), 1.0))
    return part(Dress(finishes={"drop": [gel.poured(clear=gel.BLUE, margin=20, poured=follows(poured), without=follows(without))]}), "drop",
                text("Set", font_size=23, color="#0b0b0c", opacity=word), width=118, height=46)


def sheet_of_gel(time, top: float):
    ribbed = Dress(finishes={"window": [laid(gel.SHEETED, margin=60, corners=(9.0, 9.0, 0.0, 0.0), sheet=gel.SHEET, rib=gel.RIB, bar=27.0, awake=0.6)]})
    parts, words = tray(GEL, drop, time, 147, 72, 5, "#c22f05")
    return part(ribbed, "window",
                box(text("Gel, a layer at a time. Press one to have it left out of the last.", font_size=13.5, font_weight=700), parts, words,
                    gap=6, position="absolute", left=14, top=5),
                position="absolute", left=LEFT, top=top, width=WIDE, height=194, font_family=gel.TYPE["font_family"], font_size=12.5, line_height=1.25)


# The metal, in wells of a plate.


BAY, WELL, PLATE, SLIDES = 188.0, (176, 96), (142, 80), 13.0      # how far apart the wells are, how large, the plates in them, and how far one slides
FIRST = LEFT + 18                                                 # where the first bay begins


def plated(time, top: float):
    """The steel tray. A small round lamp hangs close over each bay and never moves; the last two plates are slid to and fro under theirs."""
    middle = top + 14 + WELL[1] / 2
    lamp = FIRST + BAY / 2, middle
    row_of = dict(lamp=lamp, apart=BAY, band=24.0, ragged=56.0, reach=62.0)

    def bay(worked, without, index: int):
        count, missing = (lambda: asked(worked)), (lambda: asked(without))
        slid = computed(lambda: SLIDES * sin(1.15 * time()) if index >= len(METAL) else 0.0)
        there = lambda placed: (FIRST + BAY * (index - 0.5) - PLATE[0] / 2 + slid(), middle - PLATE[1] / 2)
        capped_at = lambda placed: (there(placed)[0] + 23, there(placed)[1] + 23)
        # Nailed, the lamp is wherever it was over the plate when that lay in the middle.
        nailed = dict(nailed=lambda placed: float(missing() == 3), slid=lambda placed: slid())
        dress = Dress(finishes={
            "bay": [metal.cut("#1b1d20", 7, 9.0)],
            "plate": [metal.plate(there, corners=7.0, margin=14, casts=0.9, awake=0.2, worked=lambda placed: count(),
                                  without=lambda placed: -1.0 if missing() == 3 else missing(), **nailed, **row_of)],
            "well": [metal.cut("#101214", 5, 6.0)],
            "cap": [metal.capped(capped_at, corners=6.0, gap=2.6, **nailed, **row_of)],
        })
        shown = lambda layer: computed(lambda: 0.0 if missing() == layer else min(max(count() - layer + 1, 0.0), 1.0))
        within = dict(position="absolute", left=23, top=23, width=96, height=34)
        return part(dress, "bay",
                    part(dress, "plate", part(dress, "well", **within, opacity=shown(5)),
                         part(dress, "cap", text("Set", font_size=15, color="#15171a"), **within, opacity=shown(6)),
                         width=PLATE[0], height=PLATE[1], position="absolute", left=computed(lambda: (WELL[0] - PLATE[0]) / 2 + slid()), top=8),
                    width=WELL[0], height=WELL[1])

    dress = Dress(finishes={"tray": [metal.plate((LEFT, top), corners=9.0, margin=50, **row_of)]})
    parts, words = tray(METAL, bay, time, BAY, WELL[1], 3, "#8a1c00")
    return part(dress, "tray",
                box(parts, box(text("Brushed metal, a cut at a time", font_size=13.5, font_weight=700), words, gap=5, padding=(0, 0, 0, 8)), gap=9,
                    position="absolute", left=FIRST - LEFT, top=14),
                position="absolute", left=LEFT, top=top, width=WIDE, height=228, font_family=metal.TYPE["font_family"], font_size=12.5, line_height=1.25,
                color="#050608", text_shadow=Shadow(0, 1, color="#ffffffa0"))


# The glass, over the water.


def panes(time, top: float):
    """The panes stand over open water. What they are is said on a bar of the smoked glass that lay along the foot of those screens."""
    apart, size = 166, (148, 98)

    def pane(laid_, without, index: int):
        x, y = LEFT + 12 + apart * (index - 1) + (apart - size[0]) / 2, top
        count, missing = (lambda: asked(laid_)), (lambda: asked(without))
        dress = Dress(finishes={"pane": [glass.edged((8.0,) * 4, layers=lambda placed: count(), without=lambda placed: missing(), margin=26, awake=0.2)]})
        haze = computed(lambda: 0.0 if missing() == 7 else min(max(count() - 6, 0.0), 1.0))
        word = dict(font_family=glass.TYPE["font_family"], font_size=18, font_weight=600, color="#050a0f", position="absolute", left=30, top=36)
        return part(dress, "pane", text("Low water", **word, text_shadow=glass.HAZE, opacity=haze), text("Low water", **word, text_shadow=[]),
                    width=size[0], height=size[1], border_radius=8,
                    backdrop_filter=computed(lambda: glass.through((x, y), size, laid=count(), without=missing())))

    parts, words = tray(GLASS, pane, time, apart, size[1], 5.5, "#ffd36b")
    dress, high = Dress(finishes={"bar": [glass.edged((6.0,) * 4, margin=40)]}), 106
    bar = part(dress, "bar", box(text("Glass, a layer at a time", font_size=13.5, font_weight=700), words, gap=4, position="absolute", left=20, top=8),
               position="absolute", left=LEFT, top=top + size[1] + 10, width=WIDE, height=high, border_radius=6, color="white",
               backdrop_filter=glass.through((LEFT, top + size[1] + 10), (WIDE, high), tint=glass.SMOKE, balance=glass.SMOKED),
               font_family=glass.TYPE["font_family"], font_size=13, line_height=1.2, font_weight=500)
    return [box(parts, position="absolute", left=LEFT + 12, top=top), bar]


# The upper left corner of a window at so many times its size that each of its pixels is a square of sixteen units.
AFFORDED = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let cell = 16.0;
    let at = (floor(p / cell) + 0.5) * cell;
    let from_ = vec2(64.0, 48.0);
    let window = vec4(96.0, 0.0, 0.0, 0.0);
    let size = vec2(2000.0, 1400.0);
    if (params.way == 0.0) {
        // In the window or out of it. The colours are few as well.
        let away = boxed(at - from_, size, window).away;
        let title = step(at.y, from_.y + 3.0 * cell);
        let lit = step(away, cell);
        let color = mix(mix(vec3(0.83, 0.82, 0.78), vec3(0.0, 0.14, 0.42), title), vec3(1.0), lit * 0.92);
        return ink(color, step(0.0, away));
    }
    if (params.way == 1.0) {
        // Each pixel says how much of it is there, and so a shadow may be told as well as an edge.
        let away = boxed(at - from_, size, window).away;
        let low = boxed(at - from_ - vec2(0.0, 16.0), size, window).away;
        return over(ink(vec3(0.98), clamp(away / cell + 0.5, 0.0, 1.0)), ink(vec3(0.0), 0.62 * shaded(low + 40.0, 80.0)));
    }
    if (params.way == 2.0) {
        // A pixel of the picture to a square, and where the picture was cut. What the picture has is whole or is not there.
        let there = (floor((p - from_) / cell) + 0.5) / params.cells;
        let color = sample(input0, there) * step(from_.x, p.x) * step(from_.y, p.y);
        let q = p - from_;
        let dashes = step(0.5, fract((p.x + p.y) / 14.0));
        let line = within(1.4 - abs(q.x - params.kept)) * dashes;
        return over(ink(vec3(1.0, 0.92, 0.2), line), color);
    }
    // What is behind the pane has no pixels of its own to keep to, but its two hairlines have.
    let covers = clamp(vec2(boxed(at - from_, size, window).away) / cell + vec2(1.5, 0.5), vec2(0.0), vec2(1.0));
    let within_ = clamp(boxed(at - from_, size, window).away / cell - 0.5, 0.0, 1.0);
    let line = covers.x - covers.y;
    let light = covers.y - within_;
    return over(ink(vec3(1.0), 0.72 * light), ink(vec3(0.02, 0.05, 0.10), 0.80 * line));
}
"""

AFFORD = [
    ("1998", "One bit a pixel", "In or out: a window is a region cut from the screen, and has no shadow."),
    ("2000", "Eight bits more", "A pixel may be there in part: smooth edges and soft shadows, laid by the processor."),
    ("2001", "A picture in nine", "Corners kept, sides drawn out. The outline is one bit still: stairs, and no shadow."),
    ("2006", "A program a pixel", "The window is a texture, so what is behind it can be read, blurred and lit."),
]

# What answers a hand and what goes by itself, said where the sheet has room.
ANSWERS = ("A window is held by its bar; the metal and the shell anywhere. Buttons, ticks, choices, tabs, sliders and wheels do what "
           "they say, and a field takes what is typed: Tab goes on, Return is the default. The marks in the bars light but shut nothing, and the "
           "scroll bars of the metal, the shell, the page and the players' list have nothing to scroll. The rows of states are held still.")


def afforded(desk, top: float):
    """The four ways, each over a hole in the sheet of a moulded window: the water in it is what lies under the window there."""
    wide, high, apart, left = 318, 118, 328, 24

    def tile(way, year, name, reach):
        x, y = LEFT + left + way * apart, top + 54
        dress = Dress(finishes={"tile": [laid(AFFORDED, plastic.frame(), way=float(way), corners=0.0, cells=float(plastic.CELLS), kept=16 * plastic.CUTS[0] / PIXEL)]})
        behind = None
        if way == 3:
            behind = box(position="absolute", left=64, top=48, width=wide - 64, height=high - 48, border_radius=(96, 0, 0, 0),
                         backdrop_filter=glass.through((x + 64, y + 48), (wide - 64, high - 48), blur=24))
        hole = box(behind, part(dress, "tile", position="absolute", inset=0), position="relative", overflow="hidden", width=wide, height=high,
                   background=computed(lambda: water(wide, high, at=(x, y), whole=HEIGHT, bed=desk.bed())), outline="1.5px solid #7f9db9")
        return box(hole, text(f"{year}  {name}", font_size=13.5, font_weight=700, margin_top=7), text(reach, width=wide - 6), width=apart)

    dress = plastic.dress()
    return part(dress, "window",
                text("What a machine could lay down: the corner of a window, a square to a pixel", **plastic.TITLE, position="absolute", left=14, top=9),
                box(row(*(tile(way, *said) for way, said in enumerate(AFFORD))), text(ANSWERS, width=1304, color="#4c4a3c", line_height=1.3), gap=8,
                    position="absolute", left=left, top=54),
                position="absolute", left=LEFT, top=top, width=WIDE, height=282, font_family=plastic.TYPE["font_family"], font_size=12.5, line_height=1.25,
                color="#0a0a0a")


def bench(desk, time, player) -> list:
    """The five trays, each where it stands."""
    return [filed(player, time, LEFT, 1884, WIDE), sheet_of_gel(time, 2652), plated(time, 2876), *panes(time, 3134), afforded(desk, 3378)]
