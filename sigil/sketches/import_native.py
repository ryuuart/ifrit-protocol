"""Ten makers of pictures, each handed as itself to the one slot a surface has for its colour.

A tree of elements, a page of HTML, a pen, a scene, a program, a stack of
layers, an array, another sketch, a film and another program on this machine
have nothing in common but that each comes to a picture. The two large screens
and the ten small ones are made by one function, which is told what to wear and
never who made it, and every body of the crossing wears them by the same word.
What is red in a picture is what its maker moves by the clock, so three of them
have none.

By which road each came is set out under them: what is drawn on the graphics
device stays there, what is an array is sent over once. A texture that another
engine already holds on the device has no way in from Python yet, and the last
road says so.

Another program's picture comes in the shape that program gave it, and not in
the square the others are laid out in. The last two parts fit a picture whole by
its own width and height, and wait for guests asked for in four ways, each said
by name once it is there.

EDIT THESE FIRST: each is one word, or one line, and everything else follows.
  MAKERS      who makes the pictures: change, add or leave out a line. The sheet and the crossing make room for it.
  PAIR        the two that stand in the large scene: another name, or one name twice.
  SLOT        where every screen takes its picture: a name in SLOTS, such as "Its light" or "Its height".
  BODY        what every screen is: a name in BODIES, such as "Cuboid" or "Sphere", each turned so that its picture is upright.
  SLOTS       a surface for each slot, a call each. Leave out `unlit` and the lamp of the scene is on it.
  BODIES      what else a picture is put on, a call each. A line more is a row more.
  WORN        which of them the slots, the sizes and the see-through ones are shown with.
  DENSITIES   how many pixels a unit of a picture has; for one maker it is texture(..., density=0.1) round its call.
  TILT, APART, EYE: how the pair stands, and from where it is seen.
  GUEST       the publication that is waited for: run `python -m sigil watch sketches/forces.py --syphon Sigil`
              and this sketch beside it.
  PROGRAM     the program that a guest is taken from, where one is asked for by its program: `python -m sigil info`
              says what is published now, and by which.
"""

import hashlib
import tempfile
from collections.abc import Callable
from dataclasses import replace
from math import ceil, cos, pi, radians, sin, tau
from pathlib import Path as File
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Session, io, kit, render_cpu, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import layer, shader, solid, stack
from sigil.elements import Tree, box, canvas, column, row, rule, text
from sigil.guest import Guest
from sigil.page import Page
from sigil.signals import computed, signal
from sigil.video import Video, save
from sigil.world import (camera, cuboid, curved_plane, directional_light, environment, group, lathe, material, model, plane, scene,
                         sphere, texture, torus)

SIZE = 512                                  # units a side, which all ten are laid out in
RATIO = 2                                   # pixels a unit of the sheet
GUEST, PROGRAM = "Sigil", "TouchDesigner"
WIDE = 200                                  # units of a scene that a screen is wide
TILT, APART, EYE = 17, 250, (0, 90, 470)
CELL = 88                                   # how large each body of the crossing is shown, where there is room
STEP = 1.6                                  # seconds that one body wears each maker for
DENSITIES = (1 / 16, 1 / 8, 1 / 4)
PAPER, INK, GREY, RED = "#f4f2ed", "#141411", "#c9c4b8", "#e4002b"
NAME = {"font_family": kit.SANS, "font_size": 108, "font_weight": 700, "letter_spacing": -5}
SAID = {"font_size": 21, "line_height": 1.25}


# What each of them draws: its own name, and under it what it is good at.

def named(pen: Graphics, name: str) -> Graphics:
    """A pen's sheet of paper with a name at its head."""
    pen.clear(PAPER)
    pen.fill(INK)
    pen.no_stroke()
    pen.text_style(**NAME)
    pen.text(name, 32, 112)
    return pen


def bars(tree: Tree) -> Tree:
    """Eighteen boxes along the foot of a row, as high as a wave that runs through them. The highest is red."""
    time = use_time()
    heights = [computed(lambda at=at: 0.5 + 0.5 * sin(8.4 * at / 17 - 1.6 * time())) for at in range(18)]
    crest = computed(lambda: max(range(18), key=lambda at: heights[at]()))
    tree.render(box(
        text("Tree", line_height=1, **NAME),
        text("A tree of elements, painting into a surface of its own. It is the tree that the slot holds.", **SAID),
        row(*(box(flex_grow=1, height=computed(lambda at=at: f"{8 + 92 * heights[at]():.2f}%"),
                  background=computed(lambda at=at: RED if at == crest() else INK)) for at in range(18)),
            flex_grow=1, gap=8, align_items="flex-end"),
        width=SIZE, height=SIZE, padding=(26, 34, 34, 34), gap=14, background=PAPER, color=INK,
        font_family=kit.SANS))
    return tree


HTML = """<!doctype html><style>
  body { margin: 0; padding: 26px 34px; background: #f4f2ed; color: #141411; font-family: Helvetica Neue, sans-serif }
  h1   { margin: 0 0 14px; font-size: 108px; line-height: 1; letter-spacing: -5px }
  p    { margin: 0 0 16px; font-size: 21px; line-height: 1.25 }
  main { display: grid; grid-template-columns: repeat(4, 1fr); grid-auto-rows: 78px; gap: 12px }
  i    { background: #141411; animation: turn 6s infinite; animation-timing-function: step-end }
  i:nth-child(1) { grid-column: span 2; grid-row: span 2 }
  i:nth-child(4) { grid-column: span 2 }
  i:nth-child(6) { grid-column: span 3 }
  @keyframes turn { 0% { background: #e4002b } 16.67% { background: #141411 } }
</style><h1>Page</h1><p>A page of HTML, laid out by the engine of a browser. It is the page that the slot holds.</p><main>""" + "".join(f'<i style="animation-delay: {at - 6}s"></i>' for at in range(6)) + "</main>"


def chords(pen: Graphics) -> Graphics:
    """A hundred and twenty points of a circle, each joined to the one at twice its angle, and one chord followed round."""
    def end(at: float) -> tuple[float, float]:
        return SIZE / 2 + 166 * cos(at - pi / 2), 312 + 166 * sin(at - pi / 2)

    @use_frame
    def draw(frame):
        named(pen, "Graphics")
        pen.stroke(INK)
        pen.stroke_width(1.6)
        pen.lines([(*end(tau * at / 120), *end(2 * tau * at / 120)) for at in range(120)])
        pen.stroke(RED)
        pen.stroke_width(9)
        pen.line(*end(0.5 * frame.time), *end(frame.time))
    return pen


def ring(tree: Tree) -> Tree:
    """A lit ring, and a ball that goes round it through the hole."""
    time = use_time()
    around = computed(lambda: (1 + 0.62 * cos(1.4 * time() - 3.5), 0.62 * sin(1.4 * time() - 3.5), 0))
    tube = [(1 + 0.3 * cos(tau * at / 40), 0.3 * sin(tau * at / 40)) for at in range(41)]
    tree.render(box(
        text("Scene", position="absolute", left=34, top=26, line_height=1, **NAME),
        scene(group(lathe(tube, segments=120, material=material("#34342f", roughness=0.4)),
                    sphere(0.22, position=around, material=material(RED, roughness=0.6)), rotation=(1.1, 0.25, 0.3)),
              directional_light((-0.6, -1, -1), intensity=2.6), camera((0, 0.42, 5.9), (0, 0.42, 0), fov=0.62),
              ambient_intensity=0.4, exposure=998, tonemap="none"),
        width=SIZE, height=SIZE, background=PAPER, color=INK))
    return tree


RINGS = """fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * 512.0;
    let centre = vec2<f32>(290.0 + 90.0 * cos(frame.time), 316.0 + 70.0 * sin(0.8 * frame.time));
    let still = sin(distance(p, vec2<f32>(200.0, 330.0)) / 3.4);
    let moved = sin(distance(p, centre) / 3.4);
    let ink = smoothstep(-0.12, 0.12, still * moved);
    let color = mix(params.ink, params.paper, ink);
    let at_centre = 1.0 - smoothstep(17.5, 19.0, distance(p, centre));
    let below = step(150.0, p.y) * step(p.y, 478.0) * step(34.0, p.x) * step(p.x, 478.0);
    let word = sample(input0, uv);
    return mix(word, mix(color, params.red, at_centre), below);
}"""


def rings(name: Graphics):
    """Two sets of rings laid over each other by a program, the centre of one going about."""
    return shader(RINGS, named(name, "Shader"), ink=INK, paper=PAPER, red=RED)


def knocked_out(word: Graphics, disc: Graphics):
    """A word and a disc on two sheets, laid so that where both are neither is."""
    word.no_stroke()
    word.fill(INK)
    word.text_style(**NAME)
    for line in range(4):
        word.text("Stack", 32, 112 + 121 * line, font_size=108)

    @use_frame
    def draw(frame):
        disc.clear()
        disc.no_stroke()
        disc.fill(RED)
        disc.circle(256 + 120 * sin(0.9 * frame.time), 290 + 90 * cos(0.7 * frame.time), 150)
    return stack(solid(PAPER), stack(word, layer(disc, blend_mode="xor")))


def table() -> np.ndarray:
    """A row and a column for every number under 256, and where they meet the two put together bit by bit."""
    pixels = io.to_array(render_cpu(named(Graphics(SIZE, SIZE), "Image").finish(), SIZE, SIZE)).copy()
    across, down = np.meshgrid(np.arange(444), np.arange(332))
    level = (across * 256 // 444) ^ (down * 256 // 444)
    pixels[146:478, 34:478, :3] = level[..., None] * np.array([224, 222, 217]) // 255 + 20
    return pixels


@sketch(size=(SIZE, SIZE), pixel_ratio=1)
def another():
    """A sketch by itself, of which one frame is taken: seeds, each turned from the last by the golden angle."""
    def seeds(pen):
        named(pen, "Frame")
        for at in range(1, 420):
            turned, reach = at * pi * (3 - 5 ** 0.5), 8.1 * at ** 0.5
            pen.circle(256 + reach * cos(turned), 312 + reach * sin(turned), 1.4 + 0.25 * at ** 0.5)
    return canvas(seeds, width=SIZE, height=SIZE)


def film() -> File:
    """Four seconds of a leader: a hand that goes round once for each number, written once for each edit of this file."""
    def frame(at: int):
        pen = named(Graphics(SIZE, SIZE), "Video")
        x, y, share = 256, 312, at % 30 / 30
        pen.fill(RED)
        pen.arc(x, y, 166, 166, -pi / 2, -pi / 2 + tau * max(share, 0.004), mode="pie")
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(5)
        pen.lines([(34, y, 478, y), (x, 146, x, 478)])
        pen.circle(x, y, 166)
        pen.circle(x, y, 138)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_style(font_size=210)
        pen.text_align("center")
        pen.text(str(4 - at // 30), x - 6, y + 74)
        return render_cpu(pen.finish(), SIZE, SIZE)

    name = hashlib.sha256(File(__file__).read_bytes()).hexdigest()[:16]
    path = File(tempfile.gettempdir(), "sigil", f"import-native-{name}.mp4")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        save((frame(at) for at in range(120)), path, fps=30)
    return path


def card(tree: Tree) -> Tree:
    """What is seen until a program publishes: the frame that a layout leaves for a picture to come."""
    def crossed(pen):
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(5)
        pen.rect(2.5, 2.5, pen.width - 5, pen.height - 5)
        pen.lines([(0, 0, pen.width, pen.height), (0, pen.height, pen.width, 0)])

    tree.render(box(text("Guest", line_height=1, **NAME), canvas(crossed, flex_grow=1),
                    text(f"Nothing is published as “{GUEST}”.", font_size=26),
                    width=SIZE, height=SIZE, padding=(26, 34, 30, 34), gap=20, background=PAPER, color=INK,
                    font_family=kit.SANS))
    return tree


# Who makes the pictures, and by which road each comes to the device.

DRAWN, HELD, SENT, READ_BACK = "Drawn on the device", "Held on the device", "Sent over once", "Read back and sent"


class Maker(NamedTuple):
    name: str
    make: Callable
    road: str
    remark: str


MAKERS = [
    Maker("Tree", lambda: bars(Tree(SIZE, SIZE)), DRAWN, "Elements laid out by flexbox."),
    Maker("Page", lambda: Page.from_html(HTML, SIZE, SIZE), DRAWN, "HTML and CSS: a grid, animated."),
    Maker("Graphics", lambda: chords(Graphics(SIZE, SIZE)), DRAWN, "A pen, drawn anew each frame."),
    Maker("Scene", lambda: ring(Tree(SIZE, SIZE)), DRAWN, "A lit scene inside a tree."),
    Maker("Shader", lambda: rings(Graphics(SIZE, SIZE)), DRAWN, "A program asked at every pixel."),
    Maker("Stack", lambda: knocked_out(Graphics(SIZE, SIZE), Graphics(SIZE, SIZE)), DRAWN, "Two pens, composited by xor."),
    Maker("Image", lambda: io.image(table()), SENT, "A NumPy array, column ^ row."),
    Maker("Frame", lambda: Session(another).frame(0).draw("device").image(), READ_BACK, "Another sketch, at one moment."),
    Maker("Video", lambda: Video(film(), loop=True), HELD, "A file, at the sketch's time."),
    Maker("Guest", lambda: stack(card(Tree(SIZE, SIZE)), Guest(GUEST)), HELD, "Another program, over a card."),
]
PAIR = "Tree", "Page"
WORN = "Tree"
SLOT, BODY = "Its colour", "Plane"

VASE = solids.lathe(shapes.curve([(0, -1), (0.42, -0.98), (0.34, -0.66), (0.88, 0), (0.52, 0.94), (0, 1)]))
# A picture goes round each as the body has it. The back of a cuboid has it upright and its front does not, so it is turned.
BODIES = {
    "Plane": lambda worn: plane(0.84, 0.84, material=worn),
    "Curved plane": lambda worn: curved_plane(0.84, 0.84, "150deg", material=worn),
    "Sphere": lambda worn: sphere(0.42, rotation=(-pi / 2, 0, 0), material=worn),
    "Cuboid": lambda worn: cuboid(0.64, 0.64, 0.64, radius=0.05, rotation=(0, pi, 0), material=worn),
    "Torus": lambda worn: torus(0.29, 0.13, rotation=(1.1, 0, 0), material=worn),
    "Any mesh": lambda worn: model(VASE, scale=0.43, material=worn),
}

SLOTS = {
    "Its colour": lambda worn: material(color_texture=worn, unlit=True),
    "Its light": lambda worn: material("black", emissive_texture=worn),
    "Its roughness": lambda worn: material(metallic=1, roughness_texture=worn),
    "Its metal": lambda worn: material(roughness=0.3, metallic_texture=worn),
    "Its height": lambda worn: material(relief=worn, relief_depth=9, relief_shoulder=5),
    "Its sheen": lambda worn: material("#1b1b18", roughness=1, sheen_color_texture=worn),
    "What it lets through": lambda worn: material(roughness=0.05, transmission_texture=worn),
}


def screen(source, turn=0, **placed):
    worn = SLOTS[SLOT](source)
    return group(BODIES[BODY](worn), scale=WIDE / 0.84, rotation=(0, radians(turn), 0), **placed)


# How they are shown.

def written(call: Callable, marked: str) -> object:
    """The lines a function is written in. One too long for its column goes on under its own margin and a little in."""
    lines, letter = kit.source(call).splitlines(), 0.602       # ems, as wide as every letter of the face
    margins = [len(line) - len(line.lstrip()) + 4 for line in lines]
    return column(kit.listing(line.lstrip(), marked=marked, font_size=10.5, white_space="pre-wrap",
                              padding_left=f"{margin * letter}em", text_indent=f"{-4 * letter}em") for line, margin in zip(lines, margins))


def dark_well(space, height: float):
    return kit.well(space, dark=True, height=height, padding=0, place="stretch")


def room():
    """What is round every screen, for a surface that is lit or that mirrors: dark, with one tall window."""
    pen = Graphics(512, 256)
    pen.clear("#2b2b2b")
    pen.no_stroke()
    pen.fill("white")
    pen.rect(330, 40, 70, 130)
    return environment(pen, intensity=900)


def lit(*things, **stated):
    """A scene with one lamp and a room round it. A screen that is unlit looks as it would without them."""
    return scene(*things, directional_light((-0.5, -0.6, -1), intensity=2300),
                 **{"environment": room(), "tonemap": "none"} | stated)


def pair_of(sources) -> object:
    """However many screens there are, turned in toward whoever stands before the middle of them."""
    middle, far = (len(sources) - 1) / 2, max(1, (len(sources) + 0.6) / 2.6)
    return lit(
        *(screen(source, turn=TILT * (middle - at) / max(middle, 1 / 2), position=(APART * (at - middle), 10, 0))
          for at, source in enumerate(sources)),
        plane(900 * far, 700 * far, position=(0, -118, 0), rotation=(-pi / 2, 0, 0), material=material("#4c4a44", roughness=1)),
        camera([far * part for part in EYE], (0, 0, 0), fov="40deg"))


def crossing(sources, bodies, wide: float, high: float):
    """Every source on every body: a column is one material, and a row is one shape.

    A row is a unit high, and a column as wide as there is room for, up to that.
    """
    time = use_time()
    worn = [replace(SLOTS[SLOT](source), unlit=False) for source in sources]
    across, down, cell = (len(sources) - 1) / 2, (len(bodies) - 1) / 2, min(1, wide / CELL / (len(sources) + 0.3))
    sway = computed(lambda: 0.7 * sin(0.8 * time()))
    return lit(
        *(group(make(each), position=((at - across) * cell, down - low, 0), rotation=(0.2, sway, 0), scale=cell)
          for low, make in enumerate(bodies) for at, each in enumerate(worn)),
        camera((0, 0, 10), orthographic=high / CELL))


def slab(made, sway):
    """A tile of a material in the light of the house, tipped a little to and fro so that what it mirrors goes over it."""
    tile = cuboid(2, 2, 0.2, radius=0.07, material=made)
    tile.rotation.x, tile.rotation.y = computed(lambda: 0.25 + 0.2 * sway()), computed(lambda: pi + sway())
    return kit.studio(tile, camera((0, 0, 6.4), fov=0.4), reach=1.5, floor=-1.3)


def close(source, density: float):
    """A screen that fills what is seen, at so many pixels a unit."""
    return lit(screen(texture(source, density=density)), camera((0, 0, 300), orthographic=212))


CLEAR = """fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input0, uv);
    let paper = (1.0 - params.left) * smoothstep(0.1, params.paper.g, drawn.g);
    return vec4<f32>(max(drawn.rgb - paper * params.paper.rgb, vec3<f32>(0.0)), 1.0 - paper);
}"""


def before_a_ball(source, alpha_mode: str):
    """A screen of whose paper a third is left, as its alpha is read, and a ball behind it."""
    thin = shader(CLEAR, source, paper=PAPER, left=0.35)
    return scene(
        plane(200, 200, rotation=(0, radians(-TILT), 0),
              material=material(color_texture=thin, unlit=True, alpha_mode=alpha_mode)),
        sphere(66, position=(16, -20, -90), material=material(GREY, roughness=1)),
        directional_light((-0.5, -0.8, -0.6), intensity=2.6), camera((0, 0, 620), fov=0.37), ambient_intensity=0.2,
        exposure=998, tonemap="none")


def whole(pen, source):
    """All of a picture in the middle of a field, in its own shape and as large as the field allows."""
    wide, high = source.width, source.height
    pen.translate(pen.width / 2, pen.height / 2)
    pen.scale(min(pen.width / wide, pen.height / high))
    pen.image(source, -wide / 2, -high / 2)


def chart(pen: Graphics) -> Graphics:
    """A test card of squares, nine of them along its shorter side, with a circle that a dot goes round."""
    square = min(pen.width, pen.height) / 9
    x, y = pen.width / 2, pen.height / 2

    @use_frame
    def draw(frame):
        pen.clear(PAPER)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(square / 14)
        pen.lines([(at * square, 0, at * square, pen.height) for at in range(1, round(pen.width / square))]
                  + [(0, at * square, pen.width, at * square) for at in range(1, round(pen.height / square))])
        pen.fill(PAPER)
        pen.stroke_width(square / 3)
        pen.circle(x, y, 3.5 * square)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_style(font_family=kit.SANS, font_size=2.5 * square, font_weight=700, letter_spacing=-square / 9)
        pen.text_align("center")
        pen.text(f"{round(pen.width / square)}:{round(pen.height / square)}", x, y + 0.88 * square)
        pen.fill(RED)
        pen.circle(x + 3.5 * square * cos(frame.time), y + 3.5 * square * sin(frame.time), 0.62 * square)
    return pen


def heard(guest: Guest):
    """What a guest answers in each frame: whether it has a picture, from which publication, and of what size."""
    answered = signal((False, None, 1, 1))

    @use_frame
    def ask(frame):
        answered.set((guest.publishing, guest.publication, guest.width, guest.height))
    return answered


def monitor(guest: Guest, answered, **said):
    """A field that shows a guest whole and is captioned with its name. Until one arrives it has what is waited for."""
    def shown(pen):
        if answered()[1]:
            whole(pen, guest)
            return
        pen.no_stroke()
        pen.text_style(font_family=kit.SANS, font_size=12)
        for line, (what, asked) in enumerate((("Name", guest.name), ("Program", guest.application))):
            pen.fill(kit.DARK.ash)
            pen.text(what, 12, 24 + 19 * line)
            pen.fill(kit.DARK.foreground if asked else kit.DARK.ash)
            pen.text(asked or "any", 68, 24 + 19 * line, font_weight=700 if asked else 400)
        left, top, right, foot = 12.5, 58.5, pen.width - 12.5, pen.height - 12.5
        pen.no_fill()
        pen.stroke(kit.DARK.foreground)
        pen.rect(left, top, right - left, foot - top)
        pen.lines([(left, top, right, foot), (left, foot, right, top)])

    def remark() -> str:
        _, offered, width, height = answered()
        if not offered:
            return "Nothing has arrived."
        named = f"“{offered.name}” from {offered.application}" if offered.name else offered.application
        return f"{named}, {width} by {height}."

    return kit.figure(kit.well(shown, dark=True, height=170, padding=0), caption=computed(remark), **said)


def roads():
    """From left to right where a picture is: hairlines carry a description, and heavy lines the pixels themselves."""
    host, outside, device, slot = 380, 520, 660, 786
    lines = [
        (DRAWN, [(host, device, 1), (device, slot, 7)], "A description is sent, and the pixels are made there."),
        (HELD, [(outside, device, 7), (device, slot, 7)], "On a Mac a decoder and Syphon leave them there."),
        (SENT, [(host, device, 7), (device, slot, 7)], f"{SIZE * SIZE * 4:,} bytes, and no more while it is worn."),
        (READ_BACK, [(device, host, 7), (host, device, 7), (device, slot, 7)],
         f"{SIZE * SIZE * 4:,} bytes out, and as many in again."),
        ("No way in from Python yet", [(outside, device - 58, 7)], "Another engine's, which no word brings in."),
    ]
    high = 50

    def draw(pen):
        pen.no_stroke()
        pen.fill(kit.PALETTE.cell)
        pen.rect(host - 62, 0, 124, pen.height)
        pen.rect(device - 62, 0, 124, pen.height)
        pen.text_style(font_family=kit.SANS, font_size=12)
        pen.fill(kit.PALETTE.ash)
        pen.text_align("center")
        for x, name in (host, "Host memory"), (outside, "Elsewhere"), (device, "Graphics device"), (slot, "The slot"):
            pen.text(name, x, 20)
        pen.text_align("left")
        for at, (road, legs, remark) in enumerate(lines):
            y, names = 32 + high * (at + 0.5), [maker.name for maker in MAKERS if maker.road == road]
            ink = kit.PALETTE.warm if at == len(lines) - 1 else kit.PALETTE.figure
            pen.no_stroke()
            pen.fill(ink)
            pen.text(road, 0, y - 3, font_size=13, font_weight=700)
            pen.text(remark, 836, y + 4)
            pen.fill(kit.PALETTE.ash)
            if len(names) > 7:
                names[6:] = [f"and {len(names) - 6} more"]
            pen.text(", ".join(names) if at < len(lines) - 1 else "A texture that a game or a capture holds", 0, y + 13)
            for start, end, weight in legs:
                level = y if len(legs) < 3 else y - 9 if end < start else y + 9
                way = 1 if end > start else -1
                pen.no_fill()
                pen.stroke(ink)
                pen.stroke_width(weight)
                pen.line(start, level, end - 20 * way, level)
                pen.no_stroke()
                pen.fill(ink)
                pen.triangle(end - 21 * way, level - 8, end - 21 * way, level + 8, end - 8 * way, level)
                pen.circle(start, level, 6)
                if end in (host, device, slot):
                    pen.circle(end, level, 6)
                else:
                    pen.rect(end - 6, level - 14, 4, 28)
    return canvas(draw, height=32 + high * len(lines))


SHEET = [kit.STYLESHEET, rule(".content", gap=30), rule(".well", border_radius=0),
         rule(".code", font_size=10.5, overflow_wrap="anywhere"),
         rule(".body", height=CELL, justify_content="center", gap=5)]
SHAPES = {name: make for name, make in BODIES.items() if name != BODY}
OTHERS = {name: make for name, make in SLOTS.items() if name != SLOT}
IN_A_ROW = 5
CROSSED = CELL * (len(SHAPES) + 0.3)
CHARTS = [
    ("Wider than its field", lambda: chart(Graphics(960, 540)), "Letterboxed: bars over and under."),
    ("Higher than its field", lambda: chart(Graphics(540, 960)), "Pillarboxed: bars at the sides."),
]
ASKED = {
    "Any at all": lambda: Guest(),
    "One by its name": lambda: Guest(GUEST),
    "One by its program": lambda: Guest(application=PROGRAM),
    "One by both": lambda: Guest(GUEST, PROGRAM),
}
HEIGHT = round(2256 + 285 * ceil(len(MAKERS) / IN_A_ROW) + CROSSED)


@sketch(size=(1200, HEIGHT), pixel_ratio=RATIO, capture_at=3.4)
def import_native():
    time = use_time()
    made = {maker.name: maker.make() for maker in MAKERS}
    pictures = list(made.values())
    turn = computed(lambda: int(time() / STEP) % len(MAKERS))
    sway = computed(lambda: 0.45 * sin(0.8 * time()))
    worn = made[WORN]
    guests = {label: make() for label, make in ASKED.items()}
    answers = {label: heard(guest) for label, guest in guests.items()}
    first, *_ = answers

    pair = column(
        dark_well(pair_of([made[name] for name in PAIR]), 404),
        kit.comparison(kit.figure(label=maker.name, code=kit.source(maker.make), caption=maker.remark)
                       for name in PAIR for maker in MAKERS if maker.name == name), gap=12)
    by_turns = kit.figure(
        dark_well(lit(screen(computed(lambda: pictures[turn()]), turn=-TILT), camera((0, 0, 560), fov=0.4)), 322),
        code=computed(lambda: f"screen({MAKERS[turn()].name.lower()})"),
        caption="One body and one material. Only what is handed over changes.")

    return kit.stage(
        kit.columns(
            kit.section("Makers side by side", pair, index=1, note="They wear one material, and it knows none of them."),
            kit.section("One surface, any maker", by_turns,
                        written(screen, marked="source"),
                        kit.table([("SLOT", SLOT, text(kit.source(SLOTS[SLOT]), classes="code")),
                                   ("BODY", BODY, text(kit.source(BODIES[BODY]), classes="code"))],
                                  left=(1, 2), grid_template_columns="auto auto 1fr"), index=2),
            spans=(8, 4)),
        kit.section("Each maker by itself", kit.comparison(
            (kit.figure(dark_well(lit(screen(source, turn=(-1) ** at * TILT), camera((0, 0, 560), fov=0.4)), 200),
                        label=maker.name, code=kit.source(maker.make), caption=maker.remark)
             for at, (maker, source) in enumerate(zip(MAKERS, pictures))), columns=IN_A_ROW), index=3,
            note="Each is handed over as itself. What it moves by the clock is red."),
        kit.section("By which road", roads(), index=4, note="Where the pixels are made, and what has to be carried."),
        kit.section("Every maker on every other body", row(
            column(*(column(text(name, classes="label"), text(kit.source(make), classes="code"), classes="body")
                     for name, make in SHAPES.items()), width=198, justify_content="center"),
            box(dark_well(crossing(pictures, SHAPES.values(), 908, CROSSED), CROSSED), flex_grow=1), gap=14), index=5,
            note="A column is one material, lit here. A row is one word changed."),
        kit.section("Every other slot", kit.comparison(
            kit.figure(kit.well(slab(make(worn), sway), height=170, padding=0, place="stretch"),
                       label=label, code=kit.source(make))
            for label, make in OTHERS.items()), index=6,
            note=f"The {WORN.lower()} is handed over as before. In each slot white is all of it, and black is none."),
        kit.columns(
            kit.section("How many pixels", kit.comparison(
                kit.figure(dark_well(close(worn, density), 170), code=f"density={density:g}",
                           caption="{0:.0f} by {0:.0f} pixels".format(SIZE * density * RATIO)) for density in DENSITIES), index=7,
                note="A maker is asked for as many as are wanted."),
            kit.section("How clear", kit.comparison(
                kit.figure(kit.well(before_a_ball(worn, mode), height=170, padding=0, place="stretch"),
                           code=f'alpha_mode="{mode}"', caption=caption)
                for mode, caption in (("opaque", "Alpha is not read: all is there."),
                                      ("mask", "What is under a half is cut away."),
                                      ("blend", "What is behind shows through."))), index=8,
                note="Two thirds of the paper are taken out.")),
        kit.columns(
            kit.section("What shape", kit.comparison(
                kit.figure(kit.well(lambda pen, card=make(): whole(pen, card), dark=True, height=170, padding=0),
                           label=label, code=kit.source(make), caption=caption)
                for label, make, caption in CHARTS), written(whole, marked=("source.width", "source.height")), index=9,
                note="Fitted by its own width and height."),
            kit.section("Whose picture", kit.comparison(
                monitor(guest, answers[label], label=label, code=kit.source(ASKED[label])) for label, guest in guests.items()),
                kit.table([
                    (text("publishing", classes="code"), "Whether a picture is arriving.",
                     computed(lambda: str(answers[first]()[0]))),
                    (text("publication", classes="code"), "The name it is offered under, and the program that offers it.",
                     computed(lambda: " from ".join(filter(None, answers[first]()[1] or ())) or "None")),
                    (text("width, height", classes="code"), "Its size in pixels, which is one by one while nothing arrives.",
                     computed(lambda: "{2}, {3}".format(*answers[first]())))],
                    heads=("What a guest is asked", "What it answers", f"{first}, now"), left=(1,),
                    grid_template_columns="1fr 2fr 1fr"), index=10,
                note="A guest is asked for by a name, by a program, by both or by neither."),
            spans=(4, 8)),
        title="One slot, any picture",
        subtitle="A surface asks what its colour is, and never who made it.",
        footer="What another program publishes arrives only while the sketch is shown live. A still has the card of the guest.",
        stylesheet=SHEET)
