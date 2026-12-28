"""The shot: a woman at a window in the rain, with a lamp and its reflection, as eight strips laid one on another.

A strip is a layer of ``sigil.compositor``. What it is drawn with, how it meets what is beneath it, how strongly, from where it is
seen and what holds it out are all in that one value, and whoever tells of a strip on the sheet reads them there.
"""

from collections.abc import Callable, Collection
from functools import cache
from random import Random

from sigil import Gradient, Graphics, Image, Path, Transform
from sigil.compositor import Layer, Node, Stack, layer, shader, solid, stack
from sigil.fills import tile
from sigil.masks import Masked, mask

from .figure import SIZE as DRAWN, woman
from .look import still

WIDTH, HEIGHT = 1280, 600
TALL = 860                                      # how far down the things in the room are drawn, for a reflection that shows more of them
EYE = 560, 250                                  # where the camera looks straight through the glass
AWAY = 0.6                                      # how large a thing is in the glass: it stands as far behind the pane as it does before it
GIVEN_BACK = 0.32                               # plain glass gives back 8 parts in 100 of the light, which is this share of a colour's number
PANES = [(160 + column * 370, top, 350, high) for top, high in ((36, 276), (328, 206)) for column in range(3)]
SHE = 806, 44                                   # where the drawing of her begins
HEAD = 900, 190, 170, 170                       # about where her head is, and how wide and high
LAMP = 262                                      # how far across the lamp stands
CAR = 8.0                                       # seconds from one car to the next


def pen(width: float = WIDTH, height: float = HEIGHT) -> Graphics:
    drawing = Graphics(width, height)
    drawing.no_stroke()
    return drawing


# What is outside.

@cache
def towers() -> Image:
    """A wet street by night and out of focus: towers, windows, lamps, and the lamps again on the road."""
    chance, far, lamps = Random(4), pen(), pen()
    far.fill(Gradient.linear(0, 0, 0, HEIGHT, [("#1a2644", 0), ("#38456a", 0.52), ("#1a2036", 0.72), ("#151827", 1)]))
    far.rect(0, 0, WIDTH, HEIGHT)
    left = -20
    while left < WIDTH:
        wide, high = chance.randint(70, 150), chance.randint(170, 380)
        far.fill(chance.choice(["#0f1628", "#141d33", "#0c1220"]))
        far.rect(left, 430 - high, wide, high)
        for across in range(wide // 20):
            for down in range(high // 26):
                if chance.random() < 0.3:
                    far.fill(chance.choice(["#ffcf8a", "#ffe2b0", "#f0a850", "#9fc4ff"]))
                    far.rect(left + 8 + across * 20, 440 - high + down * 26, 10, 14)
        left += wide + chance.randint(0, 12)
    for _ in range(30):
        color = chance.choice(["#ff9b3d", "#ffb35c", "#ffd9a0", "#ff3b30", "#48d18a", "#8fb8ff"])
        x, y = chance.uniform(0, WIDTH), chance.uniform(320, 432)
        lamps.fill(color)
        lamps.circle(x, y, chance.uniform(6, 19))
        lamps.fill(Gradient.linear(0, 442, 0, 600, [(color, 0), ("transparent", 1)]))
        lamps.rect(x - 3, 442, 6, 150)
    return still(stack(layer(far, blur=5), layer(lamps, blur=1.6, opacity=0.5, blend_mode="plus-lighter"),
                       layer(lamps, blur=16, opacity=0.8, blend_mode="plus-lighter")), WIDTH, HEIGHT)


@cache
def car() -> Image:
    """The two lights of a car and what the road gives back of them."""
    lights = pen(300, 220)
    for x in (120, 172):
        lights.fill("#fff3d8")
        lights.circle(x, 62, 9)
        lights.fill(Gradient.linear(0, 76, 0, 210, [("#ffe2b0", 0), ("transparent", 1)]))
        lights.rect(x - 4, 76, 8, 130)
    return still(stack(layer(lights, blur=2.5), layer(lights, blur=16, blend_mode="plus-lighter")), 300, 220)


def street(time: float) -> Node:
    passing = pen()
    passing.image(car(), WIDTH + 300 - (time % CAR) * (WIDTH + 600) / 5, 356, 300, 220)
    return stack(towers(), layer(passing, blend_mode="plus-lighter"))


@cache
def rainfall(near: bool) -> Image:
    """One sheet of rain, 640 by 700, that goes on into itself at every side."""
    chance, sheet = Random(9 + near), Graphics(640, 700)
    sheet.no_fill()
    for _ in range(70 if near else 190):
        x, y = chance.uniform(0, 640), chance.uniform(0, 700)
        long = chance.uniform(64, 110) if near else chance.uniform(20, 46)
        sheet.stroke((0.78, 0.86, 1, chance.uniform(0.3, 0.55) if near else chance.uniform(0.12, 0.3)))
        sheet.stroke_width(1.7 if near else 0.8)
        for along in (0, -640):
            for down in (0, -700):
                sheet.line(x + along, y + down, x + along + long * 0.12, y + down + long)
    return still(sheet, 640, 700, fine=1.5)


def rain(time: float) -> Node:
    """Two sheets of it, each one tile laid over and over and let down by the clock: the near one falls faster."""
    fallen = ((False, 620), (True, 1350))
    return stack(*(tile(rainfall(near), size=(640, 700), position=(0.12 * speed * time % 640, speed * time % 700)) for near, speed in fallen))


DROPS = """
fn nearest(p: vec2<f32>, cell: f32, seed: f32, share: f32, thinned: f32) -> vec4<f32> {
    let here = floor(p / cell);
    var best = vec4<f32>(0.0);
    for (var down = -1; down <= 1; down++) { for (var across = -1; across <= 1; across++) {
        let square = here + vec2<f32>(f32(across), f32(down));
        let middle = (square + 0.2 + 0.6 * vec2<f32>(chance(square + seed + 31.0), chance(square + seed + 67.0))) * cell;
        // There are few about her head, so that nothing is seen before it is.
        let clear = smoothstep(0.75, 1.5, length((middle - params.head.xy) / params.head.zw));
        if (chance(square + seed + 9.0) > share * mix(1.0, 0.12 + 0.88 * clear, thinned)) { continue; }
        let size = chance(square + seed);
        let radius = cell * (0.10 + 0.24 * size * size);
        // Gravity draws a large one out, and its lower half is the fuller.
        let off = (p - middle) / vec2<f32>(radius * (1.0 - 0.07 * clamp((middle.y - p.y) / radius, -1.0, 1.0)), radius * (1.05 + 0.3 * size));
        let cover = 1.0 - smoothstep(1.0 - 1.5 / radius, 1.0, length(off));
        if (cover > best.z) { best = vec4<f32>(off, cover, radius); }
    } }
    return best;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    var drop = nearest(p, 21.0, 90.0, 0.36, 1.0);
    // Some run. One that does takes up the small ones in its way, and leaves a clear track with a few beads in it.
    for (var index = 0u; index < params.running_count; index++) {
        let run = params.running[index];
        let bend = run.x + 7.0 * sin(p.y / 41.0 + run.x) + 3.0 * sin(p.y / 13.0 + run.z);
        if (p.y < run.y && p.y > run.y - run.w) {
            if (abs(p.x - drop.x * drop.w - bend) < run.z + 4.0) { drop = vec4<f32>(0.0); }
            if (abs(p.x - bend) < run.z) { drop = nearest(vec2<f32>(p.x - bend, p.y) + 40.0, 13.0, run.x, 0.3, 0.0); }
        }
    }
    let large = nearest(p, 86.0, 3.0, 0.42, 1.0);
    if (large.z > drop.z) { drop = large; }
    for (var index = 0u; index < params.running_count; index++) {
        let run = params.running[index];
        let at = run.x + 7.0 * sin(run.y / 41.0 + run.x) + 3.0 * sin(run.y / 13.0 + run.z);
        let above = max(0.0, run.y - p.y) / run.z;
        let off = vec2<f32>((p.x - at) / (run.z * (1.0 - 0.28 * min(above, 1.6))), (p.y - run.y) / (run.z * select(1.05, 1.9, p.y < run.y)));
        let cover = 1.0 - smoothstep(1.0 - 1.5 / run.z, 1.0, length(off));
        if (cover > drop.z) { drop = vec4<f32>(off, cover, run.z); }
    }
    // A drop is a lens: it shows the street upside down, and bent the more the nearer its rim. A small one has room for less of it.
    let room = smoothstep(3.0, 24.0, drop.w);
    let bent = vec2<f32>(0.5, 0.60) + (uv - 0.5) * vec2<f32>(0.86, 0.3) - drop.xy * vec2<f32>(0.05, 0.27) * mix(0.3, 1.0, room) * (1.0 + dot(drop.xy, drop.xy));
    let far = length(drop.xy);
    let glint = smoothstep(0.26, 0.0, length(drop.xy - vec2<f32>(-0.36, 0.44))) + 0.5 * smoothstep(0.16, 0.0, length(drop.xy - vec2<f32>(0.1, -0.55)));
    let seen = sample(input0, clamp(bent, vec2<f32>(0.0), vec2<f32>(1.0))).rgb * 1.25 * (1.0 - 0.34 * smoothstep(0.7, 1.0, far));
    return vec4<f32>(min(seen + vec3<f32>(1.0, 0.8, 0.52) * glint * mix(0.3, 0.6, room), vec3<f32>(1.0)) * drop.z, drop.z);
}
"""


def running(time: float) -> list[tuple[float, float, float, float]]:
    """The drops that run: how far across each is, how far down, how wide, and how long a track is still clear behind it."""
    return [(x, (start + speed * time) % 900 - 60, wide, 420) for x, start, speed, wide in
            ((214, 260, 26, 7), (468, 120, 17, 6), (596, 470, 31, 8), (716, 300, 22, 6), (930, 180, 28, 7), (1166, 430, 19, 8), (1086, 90, 24, 6))]


def drops(time: float, behind: Node) -> Node:
    return shader(DROPS, behind, size=(WIDTH, HEIGHT), running=running(time), head=HEAD)


# What is in the room.

@cache
def panes() -> Graphics:
    drawing = pen(WIDTH, TALL)
    for pane in PANES:
        drawing.rect(*pane)
    return drawing


SHADE = "M -50 226 C -30 222 30 222 50 226 L 96 356 C 40 366 -40 366 -96 356 Z"
STEM = ("M -5 356 L 5 356 L 5 384 C 12 388 12 396 6 400 C 6 414 17 420 17 440 C 17 462 7 472 6 488 C 12 492 13 498 8 502 "
        "C 30 508 62 514 66 526 C 40 534 -40 534 -66 526 C -62 514 -30 508 -8 502 C -13 498 -12 492 -6 488 C -7 472 -17 462 -17 440 "
        "C -17 420 -6 414 -6 400 C -12 396 -12 388 -5 384 Z")


@cache
def lamp() -> Image:
    drawing = pen(WIDTH, TALL)
    drawing.translate(LAMP, 42)
    drawing.fill(Gradient.linear(-18, 0, 18, 0, [("#5c3414", 0), ("#f0b868", 0.3), ("#fff0c0", 0.42), ("#9a6224", 0.66), ("#2a1608", 1)]))
    drawing.path(Path.from_svg(STEM))
    with drawing.layer(clip=Path.from_svg(STEM)):
        drawing.fill(Gradient.linear(0, 356, 0, 412, [("#fff0c0", 0), ((1, 0.8, 0.5, 0), 1)]))
        drawing.rect(-70, 356, 140, 56)
        drawing.fill(Gradient.linear(-66, 0, 66, 0, [("#4a2a10", 0), ("#c88a44", 0.35), ("#ffe0a0", 0.5), ("#6a3f18", 0.7), ("#1c0e06", 1)]))
        drawing.rect(-70, 503, 140, 40)
    cloth = Path.from_svg(SHADE)
    with drawing.layer(clip=cloth):
        drawing.fill(Gradient.linear(0, 222, 0, 366, [("#f2b268", 0), ("#fff2d2", 0.62), ("#ffd691", 1)]))
        drawing.rect(-100, 220, 200, 150)
        # The pleats run from the small ring to the large one.
        for index in range(33):
            share = index / 16 - 1
            top, foot = 50 * share, 96 * share
            drawing.fill((0.55, 0.28, 0.08, 0.10 + 0.24 * abs(share) ** 2))
            drawing.quad(top, 220, top + 1.6, 220, foot + 3, 368, foot, 368)
        drawing.fill(Gradient.linear(-96, 0, 96, 0, [((0.5, 0.2, 0.05, 0.45), 0), ((1, 1, 1, 0), 0.3), ((1, 1, 1, 0), 0.7), ((0.5, 0.2, 0.05, 0.45), 1)]))
        drawing.rect(-100, 220, 200, 150)
    drawing.no_fill()
    drawing.stroke("#a86a30")
    drawing.stroke_width(2)
    drawing.path(Path.from_svg("M -50 226 C -30 222 30 222 50 226"))
    drawing.path(Path.from_svg("M -96 356 C -40 366 40 366 96 356"))
    return still(drawing, WIDTH, TALL, fine=2)


@cache
def glow() -> Image:
    """The light that the lamp gives to the air round it: the lamp, blurred near and far."""
    return still(stack(layer(lamp(), blur=22), layer(lamp(), blur=80, blend_mode="plus-lighter")), WIDTH, TALL)


def cup(drawing: Graphics) -> None:
    drawing.fill(Gradient.linear(452, 0, 512, 0, [("#ffe7c4", 0), ("#d8a272", 0.3), ("#4b3434", 0.75), ("#1f1a20", 1)]))
    drawing.path(Path.from_svg("M 452 544 L 512 544 C 511 570 502 588 494 590 L 470 590 C 462 588 453 570 452 544 Z"))
    drawing.fill("#3a2018")
    drawing.ellipse(482, 544, 30, 5)
    drawing.no_fill()
    drawing.stroke(Gradient.linear(510, 0, 530, 0, [("#5a4038", 0), ("#241c20", 1)]))
    drawing.stroke_width(4)
    drawing.path(Path.from_svg("M 510 552 C 528 548 530 574 503 576"))
    drawing.no_stroke()


def letter(drawing: Graphics) -> None:
    """It lies open, one half to the lamp and one away from it."""
    drawing.fill(Gradient.linear(590, 0, 770, 0, [("#f6cf9c", 0), ("#8a6450", 1)]))
    drawing.polygon([(596, 574), (676, 570), (684, 590), (592, 595)])
    drawing.fill(Gradient.linear(676, 0, 770, 0, [("#a87c5c", 0), ("#5a4038", 1)]))
    drawing.polygon([(676, 570), (752, 575), (768, 594), (684, 590)])


@cache
def wall() -> Image:
    """The room round the window, lit by the one lamp: a curtain, the bars with their edges toward it, the sill and what stands there."""
    drawing = pen()
    drawing.fill("#1b1311")
    drawing.rect(0, 0, WIDTH, HEIGHT)
    drawing.fill(Gradient.radial(LAMP, 356, 700, [((0.98, 0.6, 0.3, 0.72), 0), ((0.85, 0.42, 0.2, 0.32), 0.34), ((0.6, 0.25, 0.12, 0), 1)]))
    drawing.rect(0, 0, WIDTH, HEIGHT)

    # The frame of the window stands out from the wall, and the glass lies deep in it.
    outer = PANES[0][0] - 22, PANES[0][1] - 22, 370 * 3 + 24, 206 + 292 + 42
    shines = Gradient.radial(LAMP, 356, 1000, [("#b67a4a", 0), ("#6b432c", 0.3), ("#2b1d1a", 0.75), ("#191315", 1)])
    drawing.fill(shines)
    drawing.rect(*outer)
    for x, y, wide, high in PANES:
        for deep, dark in ((9, 0.42), (5, 0.62)):
            drawing.fill((0.03, 0.02, 0.03, dark))
            drawing.rect(x - deep, y - deep, wide + 2 * deep, high + 2 * deep)
        lit = max(0.12, 0.95 - abs(x + (0 if x > LAMP else wide) - LAMP) / 1000)
        drawing.fill((1, 0.76, 0.46, 0.62 * lit))
        drawing.rect(x - 9 if x > LAMP else x + wide + 7, y - 9, 2, high + 18)
        drawing.rect(x - 9, y + high + 7 if y < 300 else y - 9, wide + 18, 1.6)
    drawing.fill((1, 0.76, 0.46, 0.35))
    drawing.rect(outer[0], outer[1], outer[2] * 0.7, 1.5)

    # The curtain hangs in folds, each bright on the side that faces the lamp.
    chance, x = Random(3), -6.0
    while x < 126:
        wide = chance.uniform(13, 25)
        drawing.fill(Gradient.linear(x, 0, x + wide, 0, [("#2c1610", 0), ("#8a4a2c", 0.5), ("#e0925a", 0.86), ("#3a1c12", 1)]))
        drawing.polygon([(x, 0), (x + wide, 0), (x + wide * 1.05 - 3, HEIGHT), (x - 3, HEIGHT)])
        x += wide
    drawing.fill(Gradient.linear(0, 0, 0, HEIGHT, [((0.05, 0.02, 0.02, 0.72), 0), ((0.05, 0.02, 0.02, 0), 0.5), ((0.05, 0.02, 0.02, 0.5), 1)]))
    drawing.rect(-6, 0, 140, HEIGHT)

    # The sill, with the pool of the lamp on it.
    drawing.fill("#33211a")
    drawing.rect(110, 556, WIDTH, 60)
    drawing.fill(Gradient.radial(LAMP + 10, 560, 560, [((1, 0.72, 0.42, 0.75), 0), ((0.9, 0.5, 0.25, 0.3), 0.4), ((0.8, 0.4, 0.2, 0), 1)]))
    drawing.rect(110, 556, WIDTH, 60)
    drawing.fill(Gradient.linear(110, 0, 1100, 0, [((1, 0.82, 0.58, 0.9), 0), ((1, 0.7, 0.45, 0.15), 1)]))
    drawing.rect(110, 555, WIDTH, 1.6)
    with drawing.layer(blur=5):
        drawing.fill((0.03, 0.01, 0.01, 0.7))
        drawing.ellipse(LAMP + 8, 573, 84, 9)
        drawing.quad(470, 588, 540, 588, 700, 594, 560, 598)
        drawing.ellipse(700, 590, 90, 6)
    cup(drawing)
    letter(drawing)
    return still(drawing, WIDTH, HEIGHT, fine=2)


@cache
def her() -> Image:
    drawing = pen(WIDTH, TALL)
    drawing.image(woman(), *SHE, *DRAWN)
    return still(drawing, WIDTH, TALL, fine=2)


@cache
def framed(tall: Callable[[], Image]) -> Image:
    """What was drawn past the foot of the frame, cut at the frame."""
    drawing = pen()
    drawing.image(tall(), 0, 0, WIDTH, TALL)
    return still(drawing, WIDTH, HEIGHT, fine=2)


@cache
def shade() -> Graphics:
    drawing = pen()
    drawing.fill(Gradient.radial(560, 310, 900, [("#ffffff", 0), ("#dcdcec", 0.45), ("#3a3d66", 1)]))
    drawing.rect(0, 0, WIDTH, HEIGHT)
    return drawing


# The strips.

FROM_THE_GLASS = Transform.scale(AWAY, AWAY, origin=EYE)


@cache
def reflected() -> Node:
    """The figure and the lamp again, not turned left for right: a flat pane behind them shows the same two, smaller about the eye."""
    return stack(layer(stack(her(), lamp(), layer(glow(), blend_mode="plus-lighter", opacity=0.55)), transform=FROM_THE_GLASS))


@cache
def but_for_the_lamp() -> Node:
    """The panes less the lamp that stands before them: what the room is kept out of."""
    return stack(panes(), layer(framed(lamp), blend_mode="destination-out"))


@cache
def in_the_glass() -> Masked:
    return mask(reflected(), panes(), size=(WIDTH, TALL))


@cache
def room() -> Masked:
    return mask(stack(wall(), framed(lamp)), but_for_the_lamp(), invert=True, size=(WIDTH, HEIGHT))


#: What a matte is called on the sheet, by the drawing that is one.
MATTES = {panes: "the panes", but_for_the_lamp: "the panes less the lamp"}


def matte_of(strip: Layer) -> tuple[str, str, str] | None:
    """What holds a strip out: what it is called, how it is read and which side of it is kept. It is found in what the strip shows."""
    masked = getattr(strip.node, "maker", None)
    if not isinstance(masked, Masked):
        return None
    called = next(name for made, name in MATTES.items() if made() is masked.by)
    return called, {"alpha": "coverage", "luminance": "light"}[masked.mode], "removed" if masked.invert else "kept"


def place_of(strip: Layer) -> Transform:
    """Where a strip is put, or where what it shows is put within its matte, which stays where it is."""
    masked = getattr(strip.node, "maker", None)
    return masked.drawing.layers[0].transform if isinstance(masked, Masked) and isinstance(masked.drawing, Stack) else strip.transform


def strips(time: float) -> dict[str, Layer]:
    """The eight, from the bottom up."""
    outside = street(time)
    return {
        "street": layer(outside),
        "rain": layer(rain(time), blend_mode="plus-lighter", opacity=0.7),
        "drops": layer(drops(time, outside)),
        "glass": layer(in_the_glass(), blend_mode="plus-lighter", opacity=GIVEN_BACK),
        "room": layer(room()),
        "figure": layer(framed(her)),
        "light": layer(framed(glow), blend_mode="screen", opacity=0.75),
        "shade": layer(shade(), blend_mode="multiply", opacity=0.85),
    }


def shot(time: float, without: Collection[str] = ()) -> Node:
    """The strips over black, which is what a frame is before anything is laid on it. Pigment laid on nothing at all would show as itself."""
    return stack(solid("black"), *(strip for name, strip in strips(time).items() if name not in without))


# The same, done. What is shown small, cut up or read pixel by pixel is the shot at one moment.

MOMENT = 2.5


@cache
def moment(fine: float = 1) -> Image:
    return still(shot(MOMENT), WIDTH, HEIGHT, fine=fine)


@cache
def alone(name: str) -> Image:
    """One strip by itself on nothing, at its full strength and cut to its matte."""
    return still(stack(strips(MOMENT)[name].node), WIDTH, HEIGHT)


def of_her(left: float, top: float, width: float, height: float, fine: float = 1) -> Image:
    """A part of her as she stands in the frame, on nothing."""
    return cut(her(), left, top, width, height, fine, tall=TALL)


def cut(picture: Image, left: float, top: float, width: float, height: float, fine: float = 1, tall: float = HEIGHT) -> Image:
    """A part of a picture of the whole frame, so many units wide and high."""
    drawing = pen(width, height)
    drawing.image(picture, -left, -top, WIDTH, tall)
    return still(drawing, width, height, fine=fine)


@cache
def by_day() -> Image:
    """The same street at noon, for a ground that is bright."""
    chance, drawing = Random(4), pen()
    drawing.fill(Gradient.linear(0, 0, 0, HEIGHT, [("#9fc3dc", 0), ("#e6eef0", 0.66), ("#b9bdb8", 0.74), ("#8f948f", 1)]))
    drawing.rect(0, 0, WIDTH, HEIGHT)
    left = -20
    while left < WIDTH:
        wide, high = chance.randint(70, 150), chance.randint(170, 380)
        face = chance.choice(["#b98f72", "#c9b79a", "#8f9aa0"])
        drawing.fill(face)
        drawing.rect(left, 430 - high, wide, high)
        for across in range(wide // 20):
            for down in range(high // 26):
                # What is thrown here for a lit window is thrown and not used, so that the next house is as wide as it is at night.
                if chance.random() < 0.3:
                    chance.choice("abcd")
                drawing.fill("#5d6d78")
                drawing.rect(left + 8 + across * 20, 440 - high + down * 26, 10, 14)
        left += wide + chance.randint(0, 12)
    drawing.fill("#7d837f")
    drawing.rect(0, 430, WIDTH, 200)
    drawing.fill(Gradient.linear(0, 430, 0, 600, [((1, 1, 1, 0.35), 0), ((1, 1, 1, 0), 1)]))
    drawing.rect(0, 430, WIDTH, 170)
    return still(stack(layer(drawing, blur=2.5)), WIDTH, HEIGHT)
