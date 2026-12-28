"""Where a program is asked: one line said by three rulers, and one stone seen through four windows."""

from sigil import Graphics, io, kit, use_bounds
from sigil.compositor import shader
from sigil.elements import Element, box, canvas, image, row, span
from sigil.signals import computed

from shaders.dial import PATCH, dial, taken

INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
ROOM = 80, 24          # of the picture as it is, in units
SHOWN = 325 / 80              # how much larger it is shown than it is
WIDTH = 4              # of the line in the picture as it is, in units

# A piece of an engraver's ring. All of it grows with the box but the width of the red line, which the line {ruler} says.
RULED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(80.0, 24.0);
    let out = distance(at, vec2(26.0, -84.0));
    let turned = atan2(at.x - 26.0, at.y + 84.0) * 180.0 / 3.14159;
    // How much of a pixel a tick covers.
    let away = abs(fract(turned / 3.0 + 0.5) - 0.5) * 3.0 / 180.0 * 3.14159 * out;
    let tick = clamp((0.4 - away) * frame.resolution.x / 80.0 + 0.5, 0.0, 1.0) * step(90.0, out) * step(out, 98.0);
    var ink = mix(params.brass.rgb, params.ink.rgb, tick);
    let off = abs(out - 104.0) / 24.0;       // in shares of the height
    if (RULER) { ink = params.red.rgb; }
    return vec4(ink, 1.0);
}
"""
RULERS = [
    ("A share of the box", "off < 0.0833", "It grows with the picture. How dense the picture is makes no difference to it."),
    ("Units", "off * frame.resolution.y / frame.pixel_ratio < 2.0",
     "The one that is four units wide in every cell. In a picture of fewer pixels it is made of fewer."),
    ("Pixels", "off * frame.resolution.y < 2.0", "Always four pixels, so on a denser screen it is thinner and on a coarser one thicker."),
]
FRAMES = [("As it is", 1, 1), ("Twice as dense", 2, 1), ("Half as dense", 0.5, 1), ("Twice as large", 1, 2)]


def _cell(ruler: str, ratio: float, times: int) -> tuple[Element, int]:
    """A picture made at a ratio and a size, enlarged with its pixels kept, and how many of them its line came out wide."""
    wide, high = ROOM[0] * times, ROOM[1] * times
    made = taken(shader(RULED.replace("RULER", ruler), brass="#cfc8b6", ink=INK, red=RED), wide, high, ratio)
    pixels = io.to_array(made).astype(int)
    column = pixels[:, round(26 * times * ratio)]
    count = int((column[:, 0] - column[:, 1] > 150).sum())
    # Of the larger one a part as large as the others is shown, with the line in it.
    shown = box(image(made, width=wide * SHOWN, height=high * SHOWN, image_rendering="pixelated", flex_shrink=0,
                      margin_left=-(wide - ROOM[0]) * SHOWN * 0.3, margin_top=-(high - ROOM[1]) * SHOWN * 0.9),
                width=ROOM[0] * SHOWN, height=ROOM[1] * SHOWN, overflow="hidden")
    return shown, count


def crossing() -> list[Element]:
    rows = []
    for name, ruler, caption in RULERS:
        figures = []
        for label, ratio, times in FRAMES:
            shown, count = _cell(ruler, ratio, times)
            units = count / ratio
            figures.append(kit.figure(shown, label=[f"{label}: {count} pixels, ",
                                                    span(f"{units:g} units", color=INK if units == WIDTH else RED)]))
        rows.append(kit.section(name, kit.comparison(*figures), minor=True, code=f"if ({ruler}) {{ red }}", note=caption))
    return rows


SIDE = 96


def _windows(ground) -> Element:
    """Four plaques in a row, each a box of its own with a background."""
    return row(*(ground(place) for place in range(4)), gap=12)


def places() -> Element:
    stone = dial(PATCH, is_brass=0, origin=(0, 0), exposure=0.8)

    def own(place: int) -> Element:
        return box(background=stone, width=SIDE, height=SIDE, border_radius=SIDE / 2)

    def painted(pen: Graphics):
        pen.no_stroke()
        pen.fill(stone)
        for place in range(4):
            pen.circle(SIDE / 2 + place * (SIDE + 12), SIDE / 2, SIDE / 2)

    def told_where(place: int) -> Element:
        window = box(width=SIDE, height=SIDE, border_radius=SIDE / 2)
        seen = use_bounds(window)
        window.background = computed(lambda: dial(PATCH, is_brass=0, origin=(seen().x, seen().y), exposure=0.8))
        return window

    return kit.comparison(
        kit.figure(_windows(own), label="It begins anew in each", code="background=stone",
                   caption="uv runs from 0 to 1 over each box, so all four boxes show the same corner of the stone."),
        kit.figure(box(canvas(painted, height=SIDE)), label="It goes on from one to the next", code="pen.fill(stone)",
                   caption="As the paint of a pen, uv runs over the whole drawing, so the four circles show four parts of one stone."),
        kit.figure(_windows(told_where), label="It is told where it lies", code="origin=use_bounds(window)",
                   caption="The program cannot find out where its box lies on the page. Here the sketch measures that and gives it as a number."))


def section() -> list[Element]:
    return [*crossing(), kit.section("One stone behind four windows", places(), minor=True,
                                     note="Where uv begins depends on what the program is painting: a box, or a whole drawing.")]
