"""Where a program is asked: one line said by three rulers, and one stone seen through four windows."""


from sigil import Graphics, io, kit, use_bounds
from sigil.compositor import shader
from sigil.elements import Element, box, canvas, image, row
from sigil.signals import computed

from shaders.dial import PATCH, dial, taken

INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash
ROOM = 80, 44          # of the picture as it is, in units
SHOWN = 325 / 80              # how much larger it is shown than it is

# A piece of an engraver's ring. All of it grows with the box but the width of the red line, which the line {ruler} says.
RULED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(80.0, 44.0);
    let out = distance(at, vec2(26.0, -52.0));
    let turned = atan2(at.x - 26.0, at.y + 52.0) * 57.3;
    var ink = params.brass.rgb;
    if (out > 66.0 && out < 72.0 && abs(fract(turned / 5.0) - 0.5) > 0.44) { ink = params.ink.rgb; }
    let off = abs(out - 78.0) / 44.0;       // in shares of the height
    if (RULER) { ink = params.red.rgb; }
    return vec4(ink, 1.0);
}
"""
RULERS = [
    ("A share of the box", "off < 0.0455", "off < 0.0455", "It grows with the picture, and is as many units wide however dense that is."),
    ("Units", "off * size.y < 2.0", "off * frame.resolution.y / frame.pixel_ratio < 2.0",
     "Four units wide wherever it is shown. With fewer pixels to a unit it is made of fewer."),
    ("Pixels", "off * frame.resolution.y < 2.0", "off * frame.resolution.y < 2.0",
     "Four pixels, whatever they are the pixels of. On a denser screen it is a hairline."),
]
FRAMES = [("As it is", 1, 1), ("Twice as dense", 2, 1), ("Half as dense", 0.5, 1), ("Twice as large", 1, 2)]


def _cell(ruler: str, ratio: float, times: int) -> tuple[Element, str]:
    """A picture made at a ratio and a size, enlarged with its pixels kept, and how wide its line came out."""
    wide, high = ROOM[0] * times, ROOM[1] * times
    made = taken(shader(RULED.replace("RULER", ruler), brass="#cfc8b6", ink=INK, red=RED), wide, high, ratio)
    pixels = io.to_array(made).astype(int)
    column = pixels[:, round(26 * times * ratio)]
    count = int((column[:, 0] - column[:, 1] > 150).sum())
    shown = box(image(made, width=wide * SHOWN, height=high * SHOWN, image_rendering="pixelated", flex_shrink=0,
                      margin_left=-(wide - ROOM[0]) * SHOWN * 0.2, margin_top=-(high - ROOM[1]) * SHOWN * 0.62),
                width=ROOM[0] * SHOWN, height=ROOM[1] * SHOWN, overflow="hidden")
    return shown, f"{count} pixels, {count / ratio:g} units"


def crossing() -> list[Element]:
    rows = []
    for name, short, ruler, caption in RULERS:
        figures = []
        for label, ratio, times in FRAMES:
            shown, width = _cell(ruler, ratio, times)
            figures.append(kit.figure(shown, label=f"{label}: {width}"))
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
                   caption="uv is 0 to 1 over the box, so four boxes are four times the same corner of the stone."),
        kit.figure(box(canvas(painted, height=SIDE)), label="It goes on from one to the next", code="pen.fill(stone)",
                   caption="As a pen’s paint uv is over the whole drawing, and each shape is a window onto one stone."),
        kit.figure(_windows(told_where), label="It is told where it lies", code="origin=use_bounds(window)",
                   caption="No word of the frame says where on the page a box is. So it is a number like another, and is given."))


def section() -> list[Element]:
    return [*crossing(), kit.section("One stone behind four "
                                     "windows", places(), minor=True, note="Where uv begins is a matter of what the program is given to.")]
