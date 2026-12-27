"""The workbench under the windows: three chromes taken apart into their layers, and what a machine could lay down in which year.

The parts on it are not drawings of the controls above. They are the same
programs, told to stop after so many layers, or to leave one of them out.
"""

from collections.abc import Callable
from math import sin

from sigil import motion
from sigil.elements import Shadow, box, row, text
from sigil.signals import computed, signal

from interface_gloss import gel, glass, metal, plastic
from interface_gloss.controls import Dress, Hand, hears, part
from interface_gloss.lights import LAMP_AT, laid

ROUND, SETTLES, EACH = 15.0, 0.45, 0.6           # seconds in a round, how long a layer takes, and how long after the one before

# A layer's name, its cause, what the thing reads as so far, and what it reads as without it.
GEL = [
    ("Tint", "one blue, all over", "paint", "nothing"),
    ("Depth", "darkest where the resin is thickest", "a shaded card", "enamel"),
    ("Foot light", "bent by the round, it gathers here", "jelly", "a dark pill"),
    ("Lamp", "a panel overhead, its edge unsharp", "soap", "jelly"),
    ("Horizon", "the panel ends, so its image does", "wet candy", "soap"),
    ("Rim", "here one looks along the resin", "a solid", "a print of candy"),
    ("Shadow", "what light comes out is blue", "lying on the page", "afloat"),
    ("Word", "black, and not glossy", "a button", "a sweet"),
]
METAL = [
    ("Grey", "steel in even light", "paint", "nothing"),
    ("Grain", "scratches, all one way", "wood", "satin plastic"),
    ("Lamp", "each scratch throws it up and down", "metal", "a photograph of metal: its lamp is nailed to it"),
    ("Bevel", "the edge has the ceiling, then the floor", "a plate", "foil"),
    ("Well", "cut in: dark above, light below", "a machined plate", "a cap glued on"),
    ("Cap", "the same steel, a little domed", "a control", "an empty hole"),
]
GLASS = [
    ("Hole", "what is behind fights the word", "nothing", "nothing"),
    ("Blur", "by three pixels, no more", "fog", "a tinted hole"),
    ("Tint", "and again by how bright it is behind", "a lit film", "fog with a shine"),
    ("Reflection", "the room's windows, on the screen", "a smooth film", "a film"),
    ("Dark line", "the cut edge, from without", "a card of film", "a stain"),
    ("Light line", "light that ran along the sheet", "a sheet", "a stain"),
    ("Haze", "white, behind the black word", "a window", "a word lost on dark ground"),
]

CAPTION = dict(font_family="Lucida Grande, Lucida Sans", font_size=11, line_height=1.28)
ON_WATER = dict(color="white", text_shadow=[Shadow(0, 1, 2, color="#00141cff"), Shadow(0, 1, 5, color="#00141cd0"), Shadow(0, 0, 12, color="#00141ca0")])


def settled(time, index: int):
    """How many layers the part at a place of the row has: each part waits for its last layer, and they come one after another."""
    return computed(lambda: index - 1 + motion.smoothstep(0.0, SETTLES, time() % ROUND - EACH * index))


def tray(title: str, layers: list, made: Callable, time, wide: float, high: float, left_out: float, chosen=None):
    """A row of one part, a layer more on each, and at its end the whole of it with one layer left out: a click on a name says which."""
    chosen = chosen or signal(left_out)
    bench = Dress(finishes={})

    def one(index, layer):
        name, cause, reads, _ = layer
        cell = box(box(made(settled(time, index), -1.0, index), height=high, align_items="center", justify_content="center"),
                   text(f"{index}  {name}", font_size=12.5, font_weight=700, margin_top=7), text(cause, width=wide - 16, height=28),
                   text(f"“{reads}”", opacity=0.85, width=wide - 16),
                   width=wide, gap=1)
        return hears(cell, Hand(press=lambda x, y: chosen.set(index)), bench)

    def named(place):
        # Halfway between two layers leaves out the both of them.
        return computed(lambda: "both lines" if place == 0 and chosen() % 1 else layers[int(chosen()) - 1][place])

    last = box(box(made(9.0, chosen, len(layers) + 1), height=high, align_items="center", justify_content="center"),
               text("without  ", named(0), font_size=12.5, font_weight=700, margin_top=7, color="#d4380d" if made is drop else "#ffd36b"),
               text("“", named(3), "”", width=wide - 12), width=wide, gap=1)
    return box(text(title, font_size=13.5, font_weight=700), row(*(one(index, layer) for index, layer in enumerate(layers, 1)), last), gap=7, **CAPTION)


def follows(value):
    """A number for a program from a plain one or a live one, asked in every picture."""
    return (lambda placed: float(value())) if callable(value) else float(value)


def drop(poured, without, index: int):
    """A drop of blue gel, as far as it has been poured."""
    word = computed(lambda: 0.0 if (without() if callable(without) else without) == 8 else min(max((poured() if callable(poured) else poured) - 7, 0.0), 1.0))
    return part(Dress(finishes={"drop": [gel.poured(clear=gel.BLUE, margin=20, poured=follows(poured), without=follows(without))]}), "drop",
                text("Set", font_size=23, color="#0b0b0c", opacity=word), width=118, height=46)


def steel(time):
    def made(worked, without, index: int):
        """A plate, a well and a cap in it. The lamp goes over each plate as it goes over the desk, and of the last it is nailed."""
        own = 1000.0 * index
        there = lambda placed: (LAMP_AT - 82.0, own)
        count = lambda: worked() if callable(worked) else worked
        missing = lambda: without() if callable(without) else without
        # Without its lamp a plate is only grey, so what is left out there is that the lamp stands still while the plate does not.
        nailed = lambda placed: LAMP_AT - 190 if missing() == 3 else -1e6
        finishes = {
            "plate": [laid(metal.PLATE, margin=22, corners=8.0, steel=metal.STEEL, place=there, awake=0.4,
                           lamp=lambda placed: LAMP_AT - 130 * sin(0.9 * time()),
                           worked=lambda placed: count(), without=lambda placed: -1.0 if missing() == 3 else missing(), fixed_to=nailed, casts=1.0)],
            "well": [metal.cut("#101214", 5, 6.0)],
            "cap": [metal.capped(there, time, corners=6.0, gap=2.6)],
        }
        dress = Dress(finishes=finishes)
        shown = lambda layer: computed(lambda: 0.0 if missing() == layer else min(max(count() - layer + 1, 0.0), 1.0))
        within = dict(position="absolute", left=34, top=26, width=96, height=34)
        cap = computed(lambda: 0.0 if missing() == 6 else min(max(count() - 5, 0.0), 1.0))
        return part(dress, "plate", part(dress, "well", **within, opacity=shown(5)),
                    part(dress, "cap", text("Set", font_size=15, color="#15171a"), **within, opacity=cap), width=164, height=88)
    return made


def sheet(place: Callable):
    """A pane over the water. ``place`` answers where on the screen the pane of a number stands."""
    def made(laid_, without, index: int):
        x, y = place(index)
        count = lambda: laid_() if callable(laid_) else laid_
        missing = lambda: without() if callable(without) else without
        size = 146, 92
        dress = Dress(finishes={"pane": [glass.edged((8.0,) * 4, layers=lambda placed: count(), without=lambda placed: missing(), margin=26, awake=0.35)]})
        haze = computed(lambda: 0.0 if missing() == 7 else min(max(count() - 6, 0.0), 1.0))
        word = dict(font_family=glass.TYPE["font_family"], font_size=16, font_weight=500, color="#0a1016")
        return part(dress, "pane", text("Low water", **word, text_shadow=glass.HAZE, opacity=haze, position="absolute", left=34, top=12),
                    text("Low water", **word, text_shadow=[], position="absolute", left=34, top=12), width=size[0], height=size[1], border_radius=8,
                    backdrop_filter=computed(lambda: glass.through((x, y), size, laid=count(), without=missing())))
    return made


# The upper left corner of a window at eight times its size, so that each of its pixels is a square of sixteen units.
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
        // A pixel of the picture to a square, and where the picture was cut.
        let there = (floor((p - from_) / cell) + 0.5) / 64.0;
        var color = sample(input0, there) * step(from_.x, p.x) * step(from_.y, p.y);
        let q = p - from_;
        let dashes = step(0.5, fract((p.x + p.y) / 14.0));
        let line = within(1.2 - abs(q.x - params.kept)) * dashes;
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
    ("1998", "One bit a pixel", "In or out. A shape is a region cut from the screen, and has no shadow."),
    ("2000", "Eight bits more", "A pixel may be part there: smooth edges and soft shadows, laid by the processor."),
    ("2001", "A picture in nine", "One picture for each part and each state, its corners kept and its sides drawn out."),
    ("2006", "A program a pixel", "The window is a texture, so what is behind it can be read, blurred and lit."),
]


def afforded(left: float, top: float):
    """The four ways, over the same moving water."""
    wide, high = 326, 134

    def tile(way, year, name, reach):
        dress = Dress(finishes={"tile": [laid(AFFORDED, plastic.frame(), way=float(way), corners=0.0, kept=plastic.CUTS[0] * 16.0)]})
        behind = None
        if way == 3:
            x = left + way * (wide + 16) + 64
            behind = box(position="absolute", left=64, top=48, width=wide - 64, height=high - 48, border_radius=(96, 0, 0, 0),
                         backdrop_filter=glass.through((x, top + 74), (wide - 64, high - 48), blur=24))
        return box(box(behind, part(dress, "tile", position="absolute", inset=0), position="relative", overflow="hidden", width=wide, height=high),
                   text(f"{year}  {name}", font_size=12.5, font_weight=700, margin_top=6), text(reach, width=wide - 14), gap=1, width=wide)

    says = ("A pointer works every control, moves the windows and chooses the layer left out; the water, the lamp, the stripes, the default's breath and the "
            "layers settling keep the clock. Not here: menus, sounds, windows that open and close, glass that bends what is behind it.")
    return box(row(text("What a machine could lay down: the corner of a window, eight times over", font_size=13.5, font_weight=700, width=560),
                   text(says, width=776), gap=16),
               row(*(tile(way, *said) for way, said in enumerate(AFFORD)), gap=16), gap=7, position="absolute", left=left, top=top, **CAPTION, **ON_WATER)


def bench(time) -> list:
    """The three trays and the strip under them, each where it stands."""
    sheet_ = Dress(finishes={"window": [laid(gel.SHEETED, margin=60, corners=(9.0, 9.0, 0.0, 0.0), sheet=gel.SHEET, rib=gel.RIB, bar=27.0, awake=0.6)]})
    first, second = (44, 1268), (52, 1500)
    third, fourth = (52, 1710), (44, 1926)
    pane_at = lambda index: (third[0] + 166 * (index - 1) + 10, third[1] + 25)
    return [
        part(sheet_, "window",
             box(tray("Gel, a layer at a time. Press the name of one to leave it out.", GEL, drop, time, 147, 72, 5), position="absolute", left=14, top=5),
             position="absolute", left=first[0], top=first[1], width=1352, height=196),
        box(tray("Brushed metal", METAL, steel(time), time, 191, 90, 3), position="absolute", left=second[0], top=second[1], **ON_WATER),
        box(tray("Glass", GLASS, sheet(pane_at), time, 166, 92, 5.5), position="absolute", left=third[0], top=third[1], **ON_WATER),
        afforded(*fourth),
    ]
