"""The shot with its night taken away: what the frame then carries, and what becomes of it over pictures that another program made."""

from functools import cache
from random import Random

from sigil import Gradient, Graphics, Image, kit
from sigil.compositor import Node, layer, shader, solid, stack
from sigil.elements import Element, image
from sigil.signals import computed
from sigil.surface import amount

from .form import shown as as_picture
from .look import reduced, still
from .shot import HEIGHT, MOMENT, SIZE as FRAME, WIDTH, glow, growth, net_thrown, pen, spray, strips

GLOWS = 0.8                                     # how strongly the glow is laid, as light or as a covering
SIZE = 413, 194

# Colour that covers nothing: whatever it is laid over is seen whole, and brighter by this much.
AS_LIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4<f32>(sample(input0, uv).rgb * params.strength, 0.0);
}
"""
# The same light as a covering: it hides as much of what is beneath as it is bright.
AS_COVERING = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = sample(input0, uv).rgb * params.strength;
    return vec4<f32>(light, max(light.r, max(light.g, light.b)));
}
"""
# A multiply asks for what is beneath. The shadow of the net falls on the spray and on nothing else, so it is multiplied into that before it leaves.
DARKENED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    return vec4<f32>(seen.rgb * mix(vec3<f32>(1.0), sample(input1, uv).rgb, params.strength), seen.a);
}
"""


def as_light(strip, strength: float) -> Node:
    return shader(AS_LIGHT, strip, size=(WIDTH, HEIGHT), strength=strength)


@cache
def in_its_shadow() -> Node:
    """The spray with the shadow of the net on it."""
    return shader(DARKENED, spray(), net_thrown(), size=FRAME, strength=1.0)


def frame(time: float, light: bool = True) -> Node:
    """The shot less its night, over nothing. The glow is carried as light, or as a covering of the same strength."""
    held = strips(time)
    shining = shader(AS_LIGHT if light else AS_COVERING, glow(), size=FRAME, strength=GLOWS)
    return stack(as_light(held["water"].node, 1), in_its_shadow(), held["dew"], held["lantern"], as_light(held["sparks"].node, 1), shining)


@cache
def snow() -> Image:
    """A bright picture that is none of this sketch's shot: a wood under snow at noon, in the place of one that another program sends."""
    chance, drawing, trunks = Random(5), pen(), pen()
    drawing.fill(Gradient.linear(0, 0, 0, HEIGHT, [("#cfe0ea", 0), ("#eef3f5", 0.52), ("#ffffff", 0.60), ("#eaf1f6", 1)]))
    drawing.rect(0, 0, WIDTH, HEIGHT)
    # The farther a trunk the paler and the higher its foot, for the ground goes up to them.
    for depth, (color, many, wide, foot) in enumerate((("#c3d0d8", 46, 7, 322), ("#93a1aa", 24, 13, 356), ("#4b4f52", 11, 25, 432), ("#2a2624", 5, 52, 528))):
        for place in range(many):
            x, broad = WIDTH * (place + chance.uniform(0.15, 0.85)) / many, wide * chance.uniform(0.7, 1.3)
            down = foot + chance.uniform(-8, 14)
            # A long blue shadow, and the snow that lies against the foot.
            trunks.fill((0.52, 0.66, 0.82, 0.16 + 0.07 * depth))
            trunks.polygon([(x - broad / 2, down), (x + broad / 2, down), (x + broad / 2 + 90 + 60 * depth, down + 26 + 26 * depth), (x - broad / 2 + 100 + 66 * depth, down + 30 + 26 * depth)])
            trunks.fill(Gradient.linear(x - broad / 2, 0, x + broad / 2, 0, [(color, 0), (color, 0.55), ("#f4f7f9", 0.9 if depth > 1 else 1.0), ("#ffffff", 1)]))
            trunks.polygon([(x - broad * 0.42, -10), (x + broad * 0.38, -10), (x + broad / 2, down), (x - broad / 2, down)])
            trunks.fill("#ffffff")
            trunks.ellipse(x, down + 2, broad * 1.1, broad * 0.22)
    return still(stack(drawing, layer(trunks, blur=1.6)), WIDTH, HEIGHT)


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
        kit.figure(seen(frame), label="The frame", code="stack(water, spray, dew, lantern, sparks, glow)", caption="Nothing lies beneath, and this page is seen between the leaves and through the net. The shadow of the net is in the spray already."),
        kit.figure(seen(lambda at: amount(frame(at))), label="Its coverage", code="surface.amount(frame)",
                   caption="White covers and black does not. No sparks, no glow and nothing in the water: they are light, and cover nothing."),
        kit.figure(seen(lambda at: stack(solid("black"), frame(at))), label="Its colour, as it is carried", code='stack(solid("black"), frame)',
                   caption="Here they are. Colour is carried already multiplied by the coverage, so an edge that half covers is half as bright."))


def over_others(time) -> Element:
    def over(picture: Image) -> Element:
        return reduced(computed(lambda: stack(picture, frame(time()))), SIZE[0], (WIDTH, HEIGHT))

    leaves = kit.listing("$ python -m sigil render cherry.py -o cherry.png", "$ python -m sigil watch cherry.py --syphon", marked=("render", "--syphon"), font_size=11.5)
    table = kit.table([("a still, as a PNG", "yes", "lost when laid", "no"), ("Syphon, the texture itself", "yes", "yes, by the guide", "no")],
                      heads=("what carries it", "coverage", "light", "blend"), left=[1, 2, 3])
    return kit.comparison(
        kit.figure(over(snow()), label="Over snow at noon", caption="Another hour. White takes no more light, so the glow is seen on the trunks. The drops still hold the night: they were made over it."),
        kit.figure(over(bars()), label="Over bars", caption="The same frame. Both grounds are drawn in this sketch, and stand for what other programs show."),
        kit.figure(leaves, table, label="How it leaves", caption="The PNG keeps the numbers of the light, but whoever lays it down multiplies them by a coverage of 0. No blend leaves: the glow was screened "
                   "and is added here, and a multiply that would darken the view has nothing to ask. Syphon was not tried here."))


# What goes wrong on the way.

AGAIN = "fn shade(uv: vec2<f32>) -> vec4<f32> { let seen = sample(input0, uv); return vec4<f32>(seen.rgb * seen.a, seen.a); }"
NEVER = "fn shade(uv: vec2<f32>) -> vec4<f32> { let seen = sample(input0, uv); return vec4<f32>(seen.rgb / max(seen.a, 0.02), seen.a); }"
TIMES = 8


def part(of: Node, left: float, top: float, width: float, height: float) -> Image:
    """A part of a frame as the pixels it has at one to a unit."""
    drawing = Graphics(width, height)
    drawing.image(still(of, WIDTH, HEIGHT), -left, -top, WIDTH, HEIGHT)
    return still(drawing, width, height)


def wrong() -> Element:
    size = 236, 136
    # One leaf cut by its own coverage, on white: no key has touched its edge, so what is seen there is what was done to it on the way.
    ground, white, leaf = snow(), solid("#ffffff"), as_picture(growth()["lit"])
    teeth, beside_the_berry = (523, 206), (700, 226)

    def near(made: Node, at: tuple[int, int], times: float = TIMES) -> Element:
        return image(part(made, *at, size[0] / times, size[1] / times), width=size[0], height=size[1], image_rendering="pixelated")

    return kit.comparison(
        kit.figure(near(stack(white, leaf), teeth), label="Read as it is", caption="Colour that is multiplied by its coverage, once: the edge goes from leaf to snow and is nothing else."),
        kit.figure(near(stack(white, shader(AGAIN, leaf)), teeth), label="Multiplied again", caption="Half of a half: a dark line round everything."),
        kit.figure(near(stack(white, shader(NEVER, leaf)), teeth), label="Taken as never multiplied", caption="Laid in full where it covers half: ragged and too bright."),
        kit.figure(near(stack(ground, frame(MOMENT)), beside_the_berry, 1), label="The glow, as light", caption="Added, and it covers nothing: white stays white, and a trunk goes warm."),
        kit.figure(near(stack(ground, frame(MOMENT, light=False)), beside_the_berry, 1), label="The glow, as a covering", caption="As strong, and laid over. It is a veil: white goes brown, and a trunk is dulled."),
        grid_auto_columns=f"{size[0]}px", justify_content="space-between", gap=None)
