"""The shot with its street taken away: what the frame then carries, and what becomes of it over pictures that another program made."""

from functools import cache
from random import Random

from sigil import Gradient, Graphics, Image, Path, kit
from sigil.compositor import Node, layer, shader, solid, stack
from sigil.elements import Element, image
from sigil.signals import computed
from sigil.surface import amount

from .look import reduced, still
from .shot import GIVEN_BACK, HEIGHT, MOMENT, WIDTH, drops, framed, glow, her, in_the_glass, pen, rain, room, shade, street, strips

GLOWS = 0.35                                    # how strongly the glow is laid, as light or as a covering
SIZE = 413, 194

# Colour that covers nothing: whatever it is laid over is seen whole, and brighter by this much.
AS_LIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4<f32>(sample(input0, uv).rgb * params.strength, 0.0);
}
"""
# A multiply asks for what is beneath, and that is elsewhere. Here it darkens the strips that are left, and nothing else.
DARKENED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    return vec4<f32>(seen.rgb * mix(vec3<f32>(1.0), sample(input1, uv).rgb, params.strength), seen.a);
}
"""


def as_light(strip, strength: float) -> Node:
    return shader(AS_LIGHT, strip, size=(WIDTH, HEIGHT), strength=strength)


def frame(time: float, light: bool = True) -> Node:
    """The shot less its street, over nothing. The glow is carried as light, or as a covering of the same strength."""
    held = strips(time)
    shining = as_light(framed(glow), GLOWS) if light else layer(framed(glow), opacity=GLOWS)
    left = stack(as_light(rain(time), held["rain"].opacity), drops(time, street(time)), as_light(in_the_glass(), GIVEN_BACK), room(), framed(her), shining)
    return shader(DARKENED, left, shade(), size=(WIDTH, HEIGHT), strength=held["shade"].opacity)


@cache
def covering() -> Image:
    """What of the frame covers, as pixels that a program could be handed: the room, her and the drops."""
    return still(stack(drops(MOMENT, street(MOMENT)), room(), framed(her)), WIDTH, HEIGHT)


@cache
def harbour() -> Image:
    """A bright picture that is none of this sketch's shot: a harbour, in the place of one that another program sends."""
    chance, drawing = Random(7), pen()
    # Turned left for right, so that the dark hull lies in the panes beside the lamp.
    drawing.translate(WIDTH, 0)
    drawing.scale(-1, 1)
    drawing.fill(Gradient.linear(0, 0, 0, 330, [("#5fa3d0", 0), ("#d5e8ee", 1)]))
    drawing.rect(0, 0, WIDTH, 330)
    with drawing.layer(blur=14, opacity=0.9):
        drawing.fill("#ffffff")
        for x, y, wide in ((180, 90, 120), (300, 110, 90), (880, 60, 150), (1010, 84, 110), (620, 150, 90)):
            drawing.ellipse(x, y, wide, 20)
    drawing.fill("#7f9aa6")
    drawing.polygon([(0, 330), (0, 292), (180, 262), (360, 300), (560, 280), (760, 306), (980, 270), (1280, 300), (1280, 330)])
    drawing.fill(Gradient.linear(0, 330, 0, 600, [("#7fb4c0", 0), ("#2f6d80", 1)]))
    drawing.rect(0, 330, WIDTH, 270)
    for _ in range(420):
        y = 334 + 266 * chance.random() ** 1.6
        drawing.fill((1, 1, 1, chance.uniform(0.1, 0.5)))
        drawing.rect(chance.uniform(0, WIDTH), y, (y - 320) * chance.uniform(0.05, 0.25), 1 + (y - 330) / 90)
    # A quay with two cranes, and a ship at it.
    drawing.fill("#a8a294")
    drawing.rect(0, 352, 860, 22)
    drawing.fill("#6f6a60")
    drawing.rect(0, 374, 860, 12)
    drawing.stroke("#c2502c")
    drawing.no_fill()
    drawing.stroke_width(7)
    for x in (470, 700):
        for ends in ((x, 352, x + 26, 190), (x + 62, 352, x + 36, 190), (x - 70, 190, x + 190, 160), (x + 31, 190, x + 31, 130), (x + 31, 130, x + 170, 162), (x + 31, 130, x - 62, 190), (x + 8, 300, x + 54, 300)):
            drawing.line(*ends)
    drawing.no_stroke()
    drawing.fill("#f4f1ea")
    drawing.rect(700, 268, 150, 60)
    drawing.rect(724, 236, 90, 34)
    drawing.fill("#24303a")
    for x in range(710, 840, 18):
        drawing.rect(x, 284, 9, 9)
    drawing.fill("#c2502c")
    drawing.rect(752, 204, 26, 34)
    drawing.fill("#1f3b4d")
    drawing.path(Path.from_svg("M 596 322 L 1180 322 L 1204 300 L 1236 300 C 1230 350 1212 400 1192 430 L 640 430 C 616 404 602 364 596 322 Z"))
    drawing.fill("#b4432a")
    drawing.path(Path.from_svg("M 624 410 L 1202 410 C 1200 416 1196 424 1192 430 L 640 430 C 634 424 628 418 624 410 Z"))
    for place in range(14):
        drawing.fill(("#c2502c", "#3f7f8e", "#d9a441", "#e4e0d6")[place * 7 % 4])
        drawing.rect(866 + place % 7 * 44, 278 - 22 * (place // 7) + 22, 42, 20)
    return still(drawing, WIDTH, HEIGHT)


@cache
def bars() -> Image:
    drawing = pen()
    for place, color in enumerate(("#c0c0c0", "#c0c000", "#00c0c0", "#00c000", "#c000c0", "#c00000", "#0000c0")):
        drawing.fill(color)
        drawing.rect(place * WIDTH / 7, 0, WIDTH / 7 + 1, 470)
    for place in range(12):
        drawing.fill((place / 11,) * 3)
        drawing.rect(place * WIDTH / 12, 470, WIDTH / 12 + 1, 130)
    return still(drawing, WIDTH, HEIGHT)


def carried(time) -> Element:
    def seen(make) -> Element:
        return reduced(computed(lambda: make(time())), SIZE[0], (WIDTH, HEIGHT))

    return kit.comparison(
        kit.figure(seen(frame), label="The frame", code="stack(rain, drops, glass, room, her, glow)", caption="Nothing lies beneath, and this page is seen through the panes. The shade is multiplied into the six."),
        kit.figure(seen(lambda at: amount(frame(at))), label="Its coverage", code="surface.amount(frame)",
                   caption="White covers and black does not. No rain, no glow and nobody in the glass: they are light, and cover nothing."),
        kit.figure(seen(lambda at: stack(solid("black"), frame(at))), label="Its colour, as it is carried", code='stack(solid("black"), frame)',
                   caption="Here they are. Colour is carried already multiplied by the coverage, so an edge that half covers is half as bright."))


def over_others(time) -> Element:
    def over(picture: Image) -> Element:
        return reduced(computed(lambda: stack(picture, frame(time()))), SIZE[0], (WIDTH, HEIGHT))

    leaves = kit.listing("$ python -m sigil render window.py -o window.png", "$ python -m sigil watch window.py --syphon", marked=("render", "--syphon"), font_size=11.5)
    table = kit.table([("a still, as a PNG", "yes", "lost when laid", "no"), ("Syphon, the texture itself", "yes", "yes, by the guide", "no")],
                      heads=("what carries it", "coverage", "light", "blend"), left=[1, 2, 3])
    return kit.comparison(
        kit.figure(over(harbour()), label="Over a harbour at noon", caption="Another view. But the drops still hold the street: they were made over it."),
        kit.figure(over(bars()), label="Over bars", caption="The same frame. Both grounds are drawn in this sketch, and stand for what other programs show."),
        kit.figure(leaves, table, label="How it leaves", caption="The PNG keeps the numbers of the light, but whoever lays it down multiplies them by a coverage of 0. No blend leaves: the glow was screened "
                   "and is added here, and the shade darkens the strips and not the view. Syphon was not tried here."))


# What goes wrong on the way.

AGAIN = "fn shade(uv: vec2<f32>) -> vec4<f32> { let seen = sample(input0, uv); return vec4<f32>(seen.rgb * seen.a, seen.a); }"
NEVER = "fn shade(uv: vec2<f32>) -> vec4<f32> { let seen = sample(input0, uv); return vec4<f32>(seen.rgb / max(seen.a, 0.02), seen.a); }"
TIMES = 4


def part(of: Node, left: float, top: float, width: float, height: float) -> Image:
    """A part of a frame as the pixels it has at one to a unit."""
    drawing = Graphics(width, height)
    drawing.image(still(of, WIDTH, HEIGHT), -left, -top, WIDTH, HEIGHT)
    return still(drawing, width, height)


def wrong() -> Element:
    size = 236, 136
    ground, whole = harbour(), covering()
    nose, beside_the_lamp = (810, 158), (286, 236)

    def near(made: Node, at: tuple[int, int], times: float = TIMES) -> Element:
        return image(part(made, *at, size[0] / times, size[1] / times), width=size[0], height=size[1], image_rendering="pixelated")

    return kit.comparison(
        kit.figure(near(stack(ground, whole), nose), label="Read as it is", caption="Colour that is multiplied by its coverage, once."),
        kit.figure(near(stack(ground, shader(AGAIN, whole)), nose), label="Multiplied again", caption="Half of a half: a dark line round everything."),
        kit.figure(near(stack(ground, shader(NEVER, whole)), nose), label="Taken as never multiplied", caption="Laid in full where it covers half: ragged and too bright."),
        kit.figure(near(stack(ground, frame(MOMENT)), beside_the_lamp, 1), label="The glow, as light", caption="Added, and it covers nothing: white stays white beside the lamp."),
        kit.figure(near(stack(ground, frame(MOMENT, light=False)), beside_the_lamp, 1), label="The glow, as a covering", caption="As strong, and laid over. It is a veil: white goes yellow, and the shade is dulled."),
        grid_auto_columns=f"{size[0]}px", justify_content="space-between", gap=None)
