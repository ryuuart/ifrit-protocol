"""Filters that an element declares: over itself, and before what lies beneath it."""

from functools import partial

from sigil import Frame, Transform, filters, kit, use_frame
from sigil.compositor import layer, previous, shader, stack
from sigil.elements import box, row, rule, text
from sigil.events import PointerEvent
from sigil.filters import color_matrix, glow

from filters.showing import framed
from filters.street import LONG_TAKE

GEL = [1.06, 0.10, 0, 0, 0.02,
       0.04, 0.86, 0, 0, 0,
       0, 0.05, 0.42, 0, 0,
       0, 0, 0, 1, 0]
warm, mist = partial(filters.color_matrix, values=GEL), partial(filters.bloom, radius=46, threshold=0.5, strength=0.9)

GLASSES = [                                     # what is written on each, what it does, and where it stands
    ("Half", "brightness(50%)", 60, 84), ("Straw", warm, 208, 150), ("Ground glass", "blur(7px)", 356, 70),
    ("Mist", mist, 560, 170), ("Day for night", ["saturate(0.35) brightness(0.8)", partial(filters.hue_rotate, angle="180deg")], 716, 50),
]

RULES = [
    rule(".glass", position="absolute", width=196, height=196, border=(1, "solid", "#ffffff88"), color="#ffffff", font_size=11, font_weight=600, padding=8),
    rule(".slate", background="#111214", color="#f4f2ed", width=210, height=112, padding=(10, 12), gap=3, border_radius=3, font_size=11),
    rule(".slate_field", height=132, background="#0c0d10", align_items="center", justify_content="center"),
]


def glass(name: str, does, left: float, top: float):
    """A square of glass that takes in what is under it, and can be moved about."""
    def drag(event: PointerEvent) -> None:
        if event.has_pointer_capture():
            it.translate_x += event.movement_x
            it.translate_y += event.movement_y

    it = box(text(name), classes="glass", left=left, top=top, backdrop_filter=does,
             on_pointer_down=lambda event: event.set_pointer_capture(), on_pointer_move=drag)
    return it


def matte_box(width: float, height: float):
    window = (330, 20, 1030, 1030 * height / width)
    return framed(LONG_TAKE, width, *(glass(*each) for each in GLASSES), window=window)


WARPED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let line = floor(uv.y * 26.0);
    let shift = (chance(vec2<f32>(line, 3.0)) - 0.5) * 0.07 * step(0.62, chance(vec2<f32>(line, 8.0)));
    return sample(input0, uv + vec2<f32>(shift, 0.0));
}
"""


def torn(drawing):
    """A function of the sketch's own: some lines of a bad signal slip aside."""
    return shader(WARPED, drawing)


SLATES = [
    ("CSS's text", lambda: "sepia() contrast(1.3)"),
    ("One of the library's, with its settings", lambda: partial(glow, radius=18, color="#ff9b3d")),
    ("The sketch's own", lambda: torn),
    ("A list: tinted, lit, and torn with its light", lambda: [partial(color_matrix, values=GEL), partial(glow, radius=18, color="#ff9b3d"), torn]),
    ("Torn first, and lit when it is torn", lambda: [torn, partial(color_matrix, values=GEL), partial(glow, radius=18, color="#ff9b3d")]),
]


def slates():
    return [(name, f"filter={kit.source(way)}", box(slate(way()), classes="slate_field")) for name, way in SLATES]


def slate(does=None):
    return box(row(text("NIGHT TRAMS", font_weight=700), text("23:47"), justify_content="space-between"),
               row(*(box(text(head, font_size=9, color="#a19d92"), text(number, font_size=30, font_weight=700, line_height=1), flex_grow=1) for head, number in (("scene", "41"), ("take", "3"), ("roll", "12"))),
                   border_top=(1, "solid", "#55524a"), border_bottom=(1, "solid", "#55524a"), padding=(6, 0)),
               text("lens 50, one stop under, half and straw", font_size=9.5, color="#c9c4b8"), classes="slate", filter=does)


def aside(drawing):
    """A copy of what is drawn, thrown forty units to the right."""
    return stack(drawing, layer(drawing, transform=Transform.translate(40, 0), opacity=0.6))


def lingering(drawing):
    """What is drawn, over what is left of the frame before."""
    return stack(previous().faded(0.05), drawing)


def passing(word: str, **declared):
    """A lamp that goes to and fro in a box, under a filter that keeps the frame before."""
    lamp = box(position="absolute", left=0, top=31, width=12, height=12, border_radius=6, background="#ff5236")
    over = dict(position="absolute", inset=0) | declared

    @use_frame
    def go(frame: Frame) -> None:
        lamp.left = 12 + 174 * abs((frame.time / 1.6 + 0.6) % 2 - 1)

    held = box(lamp, filter=lingering, **over) if word == "filter" else [lamp, box(backdrop_filter=lingering, **over)]
    return box(held, height=74, position="relative", overflow="hidden", background="#101114")
