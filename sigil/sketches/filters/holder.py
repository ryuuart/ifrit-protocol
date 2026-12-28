"""Filters that an element declares: over itself, and before what lies beneath it."""

from functools import partial

from sigil import Transform, filters
from sigil.compositor import layer, shader, stack
from sigil.elements import box, row, rule, text
from sigil.events import PointerEvent

from filters.showing import framed
from filters.street import LONG_TAKE

GEL = [1.06, 0.10, 0, 0, 0.02,
       0.04, 0.86, 0, 0, 0,
       0, 0.05, 0.42, 0, 0,
       0, 0, 0, 1, 0]
warm, mist = partial(filters.color_matrix, values=GEL), partial(filters.bloom, radius=46, threshold=0.5, strength=0.9)

GLASSES = [                                     # what is written on each, what it does, and where it stands
    ("Half", "brightness(50%)", 60, 74), ("Straw", warm, 208, 128), ("Ground glass", "blur(7px)", 356, 60),
    ("Mist", mist, 560, 150), ("Day for night", ["saturate(0.35) brightness(0.8)", partial(filters.hue_rotate, angle="180deg")], 716, 40),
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


def matte_box(width: float):
    window = (330, 30, 1030, 1030 * 372 / width)
    return framed(LONG_TAKE, width, *(glass(*each) for each in GLASSES), window=window)


WARPED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let line = floor(uv.y * 26.0);
    let shift = (chance(vec2<f32>(line, 3.0)) - 0.5) * 0.06 * step(0.62, chance(vec2<f32>(line, 8.0)));
    return sample(input0, uv + vec2<f32>(shift, 0.0));
}
"""


def torn(drawing):
    """A function of the sketch's own: some lines of a bad signal slip aside."""
    return shader(WARPED, drawing)


SLATES = [
    ("CSS's text", 'filter="sepia() contrast(1.3)"', "sepia() contrast(1.3)"),
    ("One of the library's, with its settings", "filter=partial(glow, radius=18, color=…)", partial(filters.glow, radius=18, color="#ff9b3d")),
    ("The sketch's own", "filter=torn", torn),
    ("A list, the first runs first", 'filter=["blur(1px)", partial(bevel, …), torn]', ["blur(1px)", partial(filters.bevel, size=5, depth=5), torn]),
]


def slate(does=None):
    return box(row(text("NIGHT TRAMS", font_weight=700), text("23:47"), justify_content="space-between"),
               row(*(box(text(head, font_size=9, color="#a19d92"), text(number, font_size=30, font_weight=700, line_height=1), flex_grow=1) for head, number in (("scene", "41"), ("take", "3"), ("roll", "12"))),
                   border_top=(1, "solid", "#55524a"), border_bottom=(1, "solid", "#55524a"), padding=(6, 0)),
               text("lens 50, one stop under, half and straw", font_size=9.5, color="#c9c4b8"), classes="slate", filter=does)


def aside(drawing):
    """A copy of what is drawn, thrown forty units to the right."""
    return stack(drawing, layer(drawing, transform=Transform.translate(40, 0), opacity=0.6))
