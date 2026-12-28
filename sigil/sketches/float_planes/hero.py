"""The picture at the head: developed as it is looked at, out of halves, with a meter that says what each place of it holds."""

from math import log2, pi, sin

import numpy as np

from sigil import Frame, Graphics, kit, use_frame
from sigil.compositor import shader
from sigil.elements import Element, box, canvas, text
from sigil.io import image
from sigil.signals import computed, signal

from float_planes.drawing import CREAM, filled, line, picture, signed, stroked
from float_planes.light import developed
from float_planes.planes import Planes, together
from float_planes.taken import HIGH, WIDE

EXPOSURE, WINDOW = 1.85, -7.8           # stops: how the church is developed, and how much darker than that its window is
BREATH, PERIOD = 0.7, 16                # how far the exposure goes to either side, and the seconds of a round

# An image holds bytes, so the halves go in as two of them, their low bytes and their high ones, and are put together here.
HALVES = """
fn halves(low: texture_2d<f32>, high: texture_2d<f32>, uv: vec2<f32>) -> vec3<f32> {
    let size = vec2<f32>(textureDimensions(low));
    let at = vec2<i32>(clamp(uv * size, vec2<f32>(0.0), size - 1.0));
    let bits = vec3<u32>(round(textureLoad(low, at, 0).rgb * 255.0)) | (vec3<u32>(round(textureLoad(high, at, 0).rgb * 255.0)) << vec3<u32>(8u));
    return vec3<f32>(unpack2x16float(bits.r).x, unpack2x16float(bits.g).x, unpack2x16float(bits.b).x);
}
"""
# The curve of light.developed, for light that is on the graphics device.
SHOWN = """
fn shown(light: vec3<f32>) -> vec4<f32> {
    let top = max(max(light.r, light.g), max(light.b, 1e-9));
    let level = light / top * clamp(top * (2.51 * top + 0.03) / (top * (2.43 * top + 0.59) + 0.14), 0.0, 1.0);
    return vec4<f32>(select(1.055 * pow(level, vec3<f32>(1.0 / 2.4)) - 0.055, 12.92 * level, level <= vec3<f32>(0.0031308)), 1.0);
}
"""
DEVELOP = HALVES + SHOWN + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return shown(params.church * halves(input0, input1, uv) + params.window * halves(input2, input3, uv));
}
"""

#: Where the meter rests, what is there, and where its words stand.
RESTS = (((636, 308), "The window", (838, 84)), ((948, 764), "A flame", (1112, 676)), ((1010, 610), "Stone by the candles", (1112, 560)),
         ((604, 866), "The sun on the floor", (232, 892)), ((330, 218), "Stone in the vault", (24, 66)))


def in_bytes(halves: np.ndarray) -> list:
    """The low byte of each half as one image, and the high byte as another."""
    pairs = np.ascontiguousarray(halves.astype("<f2")).view(np.uint8).reshape(*halves.shape, 2)
    return [image(pairs[..., part]) for part in (0, 1)]


def metered(light: np.ndarray) -> str:
    """An amount of light, as many times white and in stops from it."""
    much = float(light.max())
    return f"{much:,.0f} × white" if much >= 10 else f"{much:.2g} × white"


def in_stops(light: np.ndarray) -> str:
    return f"{signed(log2(max(float(light.max()), 1e-6)), 1)} stops"


def hero(planes: Planes, time) -> Element:
    inputs = [each for passed in ("Combined", "Environment") for each in in_bytes(together(planes.read, passed))]
    breath = computed(lambda: BREATH * sin(2 * pi * time() / PERIOD))
    film = computed(lambda: shader(DEVELOP, *inputs, church=2 ** (EXPOSURE + breath()), window=2 ** (EXPOSURE + WINDOW + breath())))
    place = signal(None)
    space = box(background=film, position="absolute", inset=0)

    @use_frame
    def point(frame: Frame) -> None:
        x, y = space.to_local(frame.pointer.x, frame.pointer.y)
        place.set((int(x), int(y)) if frame.pointer.inside and 0 <= x < WIDE and 0 <= y < HIGH else None)

    def leads(pen: Graphics) -> None:
        for (x, y), _, (left, top) in RESTS:
            stroked(pen, CREAM, 1)
            start = (left - 6, top + 9) if x < left else (left + 150, top + 9)
            line(pen, [start, (start[0] + (-22 if x < left else 22), start[1]), (x, y)])
            filled(pen, CREAM)
            pen.circle(x, y, 2.5)
        if place():
            x, y = place()
            stroked(pen, CREAM, 1.2)
            pen.circle(x, y, 9)

    def told() -> str:
        x, y = place()
        red, green, blue = planes.light[y, x]
        right, up, near = planes.facing[y, x]
        where = ("a pane: the file has\nno depth or direction here" if planes.glass[y, x] > 0.5 else
                 f"{planes.depth[y, x]:.2f} m off\nfaces {signed(right, 2)}, {signed(up, 2)}, {signed(near, 2)}")
        return f"R {red:.3g}   G {green:.3g}   B {blue:.3g}\n{in_stops(planes.light[y, x])} from white\n{where}"

    meter = box(text(computed(lambda: told() if place() else ""), white_space="pre"), classes="in_picture plate", opacity=computed(lambda: 1 if place() else 0),
                left=computed(lambda: min(place()[0] + 18, WIDE - 190) if place() else 0), top=computed(lambda: min(place()[1] + 18, HIGH - 90) if place() else 0))
    labels = [box(text(name, font_weight=700), text(f"{metered(planes.light[y, x])}, {in_stops(planes.light[y, x])}"), classes="in_picture plate" if x < 700 and y > 700 else "in_picture", left=left, top=top)
              for (x, y), name, (left, top) in RESTS]
    dial = box(text(computed(lambda: f"Stone at {signed(EXPOSURE + breath(), 1)} stops, window at {signed(EXPOSURE + WINDOW + breath(), 1)}")), classes="in_picture plate", right=16, bottom=16)
    return box(space, canvas(leads, position="absolute", inset=0), *labels, dial, meter, position="relative", height=HIGH, overflow="hidden", flex_shrink=0)


def printed(planes: Planes) -> Element:
    """What one exposure makes of the same light, at either end, and how the picture at the head comes by both."""
    stone, glass = EXPOSURE, EXPOSURE + WINDOW
    straight = [kit.figure(picture(developed(planes.light * 2.0**stop), 204), label=f"One print, at {signed(stop, 1)} stops", code=f"developed(light * 2 ** {stop:.2f})", caption=said)
                for stop, said in ((stone, "Right for the stone. The panes are at their brightest and their leads awash."), (glass, "Right for the glass. The room is gone."))]
    round_it = planes.light[140:480, 460:820].max(axis=2)
    more = np.median(round_it[planes.glass[140:480, 460:820] > 0.99]) / np.median(round_it[planes.glass[140:480, 460:820] < 0.01])
    words = (f"One exposure and one curve do not give the picture above. An ordinary pane is {round(more, -2):,.0f} times as bright as the stone it is set in, "
             "and a screen has hardly more than that between its white and its black. So the window is held back, as a printer holds back a sky with a card under the enlarger. It is a plane of its own "
             "in the file, and it is added after it has been brought down.")
    return kit.columns(*straight, kit.section("Two prints on one sheet", text(words, classes="told"),
                                              kit.table([("the stone, the candles and the air", f"{signed(stone, 1)} stops"), ("the window", f"{signed(glass, 1)} stops"), ("held back by", f"{-WINDOW:g} stops")]), minor=True), spans=(4, 4, 4))
