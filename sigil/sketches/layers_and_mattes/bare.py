"""The shot with its ground taken away: what the frame then carries, and what becomes of it over pictures that another program made."""

from functools import cache
from math import tau
from random import Random

from sigil import Gradient, Graphics, Image, Path, kit
from sigil.compositor import Node, layer, shader, solid, stack
from sigil.elements import Element, image
from sigil.signals import computed
from sigil.surface import amount

from .look import reduced, still
from .shot import HEIGHT, MOMENT, WIDTH, framed, glow, her, lamp, pen, reflected

MARK = "#ee7f1d"
TICKS, TURN = 24, 6.0                           # marks round the ring, and seconds for one turn of it
SIZE = 413, 194
HARBOUR = "a harbour at noon"


def mark(time: float) -> Graphics:
    """The name of the picture, with a ring of ticks that turns."""
    drawing = pen()
    drawing.fill(MARK)
    drawing.text("NIGHT", 152, 100, font_family=kit.SANS, font_size=62, font_weight=800, letter_spacing=-2)
    drawing.text("RAIN", 152, 154, font_family=kit.SANS, font_size=62, font_weight=800, letter_spacing=-2)
    drawing.rect(156, 172, 170, 4)
    drawing.translate(84, 108)
    drawing.circle(0, 0, 8)
    drawing.no_fill()
    drawing.stroke(MARK)
    drawing.stroke_width(3)
    drawing.rotate(time / TURN * tau)
    for tick in range(TICKS):
        # A long one every sixth, so that the turn is seen.
        drawing.line(36 if tick % 6 == 0 else 44, 0, 54, 0)
        drawing.rotate(tau / TICKS)
    return drawing


@cache
def unlit() -> Image:
    """What covers: the lamp and her, with the two of them in the glass."""
    return still(stack(layer(reflected(), opacity=0.4), framed(lamp), framed(her)), WIDTH, HEIGHT, fine=1.5)


AS_LIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let glow = sample(input0, uv);
    return vec4<f32>(glow.rgb * params.strength, 0.0);
}
"""


def frame(time: float, light: bool = True) -> Node:
    """The strips with nothing beneath them. The glow is carried as light, whose colour covers nothing, or as a covering."""
    shining = shader(AS_LIGHT, framed(glow), strength=0.4) if light else layer(framed(glow), opacity=0.75)
    return stack(unlit(), shining, mark(time))


@cache
def harbour() -> Image:
    """A bright picture that is none of this sketch's shot: a harbour, for one that another program sends."""
    chance, drawing = Random(7), pen()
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
    drawing.path(Path.from_svg("M 596 322 L 1180 322 L 1204 300 L 1236 300 C 1226 340 1206 376 1190 384 L 640 384 C 616 370 602 350 596 322 Z"))
    drawing.fill("#b4432a")
    drawing.path(Path.from_svg("M 620 366 L 1200 366 C 1196 376 1194 380 1190 384 L 640 384 C 632 380 626 374 620 366 Z"))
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
    def seen(make, ground=None) -> Element:
        return reduced(computed(lambda: make(time())), SIZE[0], (WIDTH, HEIGHT), **({} if ground is None else {"ground": ground}))

    return kit.comparison(
        kit.figure(seen(frame), label="The frame", code="stack(her, glow, mark)", caption="Nothing lies beneath. The sheet is seen where nothing covers it."),
        kit.figure(seen(lambda at: amount(frame(at))), label="Its coverage", code="surface.amount(frame)", caption="White covers, and black does not. The glow is not here: it covers nothing."),
        kit.figure(seen(lambda at: stack(solid("black"), frame(at))), label="Its colour, as it is carried", code='stack(solid("black"), frame)', caption="Already multiplied by the coverage, so what is half covered is half as bright. The glow is here."))


def over_others(time) -> Element:
    def over(picture: Image) -> Element:
        return reduced(computed(lambda: stack(picture, frame(time()))), SIZE[0], (WIDTH, HEIGHT))

    leaves = kit.listing("$ python -m sigil render mark.py -o mark.png", "$ python -m sigil watch mark.py --syphon", marked=("render", "--syphon"), font_size=11.5)
    table = kit.table([("a still, as a PNG", "yes", "lost", "no"), ("Syphon, the texture itself", "yes", "yes, by the guide", "no")], heads=("what carries it", "coverage", "light", "blend"), left=[1, 2, 3])
    return kit.comparison(
        kit.figure(over(harbour()), label=f"Over {HARBOUR}", caption="Both pictures are drawn in this sketch, and stand for what other programs show."),
        kit.figure(over(bars()), label="Over bars", caption="One frame for both. Whoever lays it down needs to know nothing of it."),
        kit.figure(leaves, table, label="How it leaves", caption="A PNG has no light without coverage: the colour is let go where the coverage is 0. No blend leaves, since what a strip was to do to "
                   "the ground was said to a stack, and the ground is elsewhere. Syphon was not tried here."))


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
    size = 236, 148
    whole = still(frame(MOMENT, light=False), WIDTH, HEIGHT)
    ground = harbour()
    ring, lit = (102, 60), (262, 240)

    def near(made: Node, at: tuple[int, int], times: float = TIMES) -> Element:
        return image(part(made, *at, size[0] / times, size[1] / times), width=size[0], height=size[1], image_rendering="pixelated")

    return kit.comparison(
        kit.figure(near(stack(ground, whole), ring), label="Read as it is", caption="Colour that is multiplied by its coverage, once."),
        kit.figure(near(stack(ground, shader(AGAIN, whole)), ring), label="Multiplied again", caption="Half of a half: a dark line round everything."),
        kit.figure(near(stack(ground, shader(NEVER, whole)), ring), label="Taken as never multiplied", caption="Laid in full where it covers half: ragged and too bright."),
        kit.figure(near(stack(ground, frame(MOMENT)), lit, 1), label="The glow, as light", caption="Its colour is added and it covers nothing: the harbour is lit."),
        kit.figure(near(stack(ground, frame(MOMENT, light=False)), lit, 1), label="The glow, as a covering", caption="The same glow lies on the harbour like a fog."),
        grid_auto_columns=f"{size[0]}px", justify_content="space-between", gap=None)

