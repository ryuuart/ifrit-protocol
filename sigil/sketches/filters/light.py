"""Light that spreads: what counts as bright, how far it goes, and what it is laid over."""

from functools import partial
from math import asin, tan

import numpy as np

from sigil import Graphics, Path, kit, motion
from sigil.compositor import Drawing, layer, shader, solid, stack
from sigil.elements import box, image, rule, text
from sigil.filters import blur, bloom, bright_pass, drop_shadow, glow, saturate
from sigil.plot import dimension, label, path, plot

from filters.lens import CODES
from filters.showing import cutout, piece, plate, read
from filters.street import BILL_AT, GLOBE, GLOBE_LEFT, GLOBE_RIGHT, NEON, OPEN_AT, SHORT, Part, clock_drawing, decoded, encoded, open_drawing, tubes

INK, RED, ASH = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash

# What is bright.

CORNER = Part(842, 84, 352, 340, room=70)       # the globe, the sign, the clock, the bill and the café's board
corner, short = CORNER.taken(), CORNER.taken(-SHORT)
THRESHOLDS, KNEES = (0.3, 0.6, 0.9), (0.0, 0.2, 0.4)


def gates():
    """Every threshold by every knee: what is taken for light, and beside it what a bloom adds, with how much that is on the whole."""
    cells = [dict(threshold=threshold, knee=knee) for threshold in THRESHOLDS for knee in KNEES]
    size = round(CORNER.width + 2 * CORNER.room), round(CORNER.height + 2 * CORNER.room)
    plain, *lit = read([corner, *(bloom(corner, radius=70, **gate) for gate in cells)], *size)
    room = round(CORNER.room)
    added = [float((each - plain)[room:-room, room:-room].mean()) for each in lit]
    return kit.comparison(*(plate(
        box(piece(bright_pass(corner, **gate), CORNER, 218), piece(blur(bright_pass(corner, **gate), 35), CORNER, 218), flex_direction="row", gap=4),
        code=f"bright_pass(street, threshold={gate['threshold']}, knee={gate['knee']})", caption=f"It adds {more:.0f} of 255, taken over the whole.") for gate, more in zip(cells, added)), columns=3)


def gate_chart():
    def gate(knee):
        return lambda bright: motion.smoothstep(0.6, 0.6 + knee, bright) if knee else float(bright >= 0.6)
    return kit.chart({f"knee {knee}": gate(knee) for knee in KNEES}, x=(0, 1), y=(0, 1), y_ticks=(0, 0.5, 1), x_ticks=(0, 0.3, 0.6, 1),
                     names_at={"knee 0.0": 0.3, "knee 0.2": 0.66, "knee 0.4": 0.93}, height=112)


# Light from the picture, and light from the lamps.

LAMPS = dict(threshold=0.19, knee=0.1)          # in the short take paper is under this, and only what gives light is over it

# One direction of a Gaussian over light, not over the numbers for it, whose sum is written as a number again.
ACROSS = CODES + """
fn spread(uv: vec2<f32>, toward: vec2<f32>) -> vec3<f32> {
    let deviation = params.radius * 0.5 * frame.pixel_ratio;
    let stride = max(deviation * 3.0 / 64.0, 1.0);
    var total = vec3<f32>(0.0);
    var weight = 0.0;
    for (var reading = -64; reading <= 64; reading++) {
        let away = f32(reading) * stride;
        let share = exp(-0.5 * away * away / (deviation * deviation));
        total += linear(sample(input0, uv + toward * away / frame.resolution).rgb) * share;
        weight += share;
    }
    return total / weight;
}
"""
SPREAD_ACROSS = ACROSS + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(coded(spread(uv, vec2<f32>(1.0, 0.0))), 1.0); }"
# The other direction, and the light added to the picture as light. A grain finer than one number keeps the far slope from steps.
SPREAD_DOWN = ACROSS + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = linear(sample(input1, uv).rgb) + spread(uv, vec2<f32>(0.0, 1.0)) * params.times * params.strength;
    return vec4<f32>(coded(light) + (chance(uv * frame.resolution) - 0.5) / 255.0, 1.0);
}
"""


def scattered(drawing: Drawing, short: Drawing, *, radius: float, strength: float, threshold: float = LAMPS["threshold"], knee: float = LAMPS["knee"]):
    """A drawing under a share of the light of its lamps, thrown about as far as ``radius``.

    ``bloom`` takes its light from the picture it falls on, where a lamp and paper are one white. Here the light is that of a take
    so much shorter that the lamps are told from the paper, and each counts for as much as it gives. ``strength`` is the share of it.
    """
    light = shader(SPREAD_ACROSS, bright_pass(short, threshold=threshold, knee=knee), radius=radius)
    return shader(SPREAD_DOWN, light, drawing, radius=radius, times=2.0 ** SHORT, strength=strength)


def bill_and_lamp():
    street = corner
    calls = [lambda: bloom(street, radius=64, threshold=0.8), lambda: scattered(street, short, radius=64, strength=0.09)]
    size = round(CORNER.width + 140), round(CORNER.height + 140)
    plain, picture, lamps = read([corner, *(call() for call in calls)], *size).max(-1)
    x, y = CORNER.of_a_place(GLOBE_RIGHT)
    across, down = CORNER.of_a_place(BILL_AT)
    board, high = CORNER.of_a_place(OPEN_AT)
    places = {"beside the globe": (x - 34, y), "over the café's board": (board, high - 34), "over the bill": (across, down - 84), "beside the bill": (across - 62, down)}

    def risen(shown, place):
        near = slice(place[1] - 3, place[1] + 4), slice(place[0] - 3, place[0] + 4)
        return f"{shown[near].mean() - plain[near].mean():+.0f}"

    return [(kit.source(call), piece(call(), CORNER, 440)) for call in calls], [(name, risen(picture, place), risen(lamps, place)) for name, place in places.items()]


# Near and broad apart.

CELL = 256, 132
FINE = dict(near=2, near_opacity=0.8, broad=12, broad_opacity=0.9)
BROAD = dict(near=4, near_opacity=0.5, broad=16, broad_opacity=0.6)


def spread(drawing: Drawing, *, near: float, near_opacity: float, broad: float, broad_opacity: float):
    light = bright_pass(drawing, threshold=0.4, knee=0.2)
    return stack(drawing, layer(blur(light, near), opacity=near_opacity, blend_mode="screen"), layer(blur(light, broad), opacity=broad_opacity, blend_mode="screen"))


def in_a_well(drawing: Graphics) -> Graphics:
    """A drawing in the middle of a dark cell, which is part of the picture, so that light falls on something."""
    pen = Graphics(*CELL)
    pen.no_stroke()
    pen.fill("#0d0f13")
    pen.rect(0, 0, *CELL)
    pen.image(drawing, (CELL[0] - drawing.width) / 2, (CELL[1] - drawing.height) / 2, drawing.width, drawing.height)
    return pen


def halves():
    """Fine type and a broad lamp, by the near light, the broad one, both, and both too strong."""
    cases = {
        "Plain": lambda base: None,
        "The near alone": lambda base: base | dict(broad_opacity=0.0),
        "The broad alone": lambda base: base | dict(near_opacity=0.0),
        "Both": lambda base: base,
        "Both too strong": lambda base: base | dict(near_opacity=1.0, broad_opacity=1.0, broad=base["broad"] * 1.5),
    }
    subjects = {"fine": (in_a_well(clock_drawing(digits_only=True, width=176, height=66)), FINE), "broad": (in_a_well(open_drawing(light=True, width=150, height=58)), BROAD)}
    figures, before = [], {}
    for name, case in cases.items():
        pictures, rows = [], []
        for subject, (drawing, base) in subjects.items():
            said = case(base)
            pictures.append(cutout(drawing if said is None else spread(drawing, **said), CELL, *CELL, ground="#0d0f13"))
            for word in ("near", "broad"):
                value = "" if said is None else f"{said[word]:g} at {said[word + '_opacity']:.0%}"
                new = said is not None and before[subject, word] != value
                rows.append((f"{subject}, {word}", text(value or "none", color=RED if new else INK, font_weight=700 if new else 400)))
                before[subject, word] = value
        figures.append(kit.figure(box(*pictures, gap=4), kit.table(rows), label=name))
    return kit.comparison(*figures)


# A light that is declared is laid as paint is.

def stained():
    """A lit thing on a blue wall: its bloom declared, and the same bloom called on the wall and the thing together."""
    size, wall, lit = (200, 110), "#2f5fc4", "#ff8a1e"
    glows = partial(bloom, radius=44, threshold=0.85, knee=0.1)
    declared = lambda: box(box(width=52, height=34, background=lit, border_radius=6, filter=glows), width=200, height=110, background=wall, align_items="center", justify_content="center")
    pen = Graphics(*size)
    pen.no_stroke()
    pen.fill(wall)
    pen.rect(0, 0, *size)
    pen.fill(lit)
    pen.rect(74, 38, 52, 34, 6)
    called = lambda: image(glows(pen), width=200, height=110)
    beside = [tuple(int(part) for part in read(made, *size)[55, 130]) for made in (called, declared)]
    return called(), declared(), beside, tuple(int(wall[at:at + 2], 16) for at in (1, 3, 5))


# How far a number reaches.

def reaches():
    """One white edge under four calls that say 12, read off their pictures: units past the edge, and how bright it is there."""
    pen = Graphics(200, 24)
    pen.no_stroke()
    pen.fill("#ffffff")
    pen.rect(0, 0, 100, 24)
    black = Graphics(200, 24)
    black.no_stroke()
    black.fill("#000000")
    black.rect(0, 0, 200, 24)
    calls = {
        "blur 12": blur(pen, 12), "drop_shadow 12": drop_shadow(pen, std_deviation=12, color="#ffffff"),
        "glow 12": glow(pen, radius=12), "bloom 12": bloom(stack(black, pen), radius=12),
    }
    rows = read([stack(black, node) for node in calls.values()], 200, 24)[:, 12, 100:148, 0]
    return dict(zip(calls, rows))


def reach_chart(found: dict):
    pairs = {"std_deviation=12": found["blur 12"], "radius=12": found["glow 12"]}
    return kit.chart({name: [(at + 0.5, int(level)) for at, level in enumerate(row)] for name, row in pairs.items()}, x=(0, 48), y=(0, 160), x_ticks=(0, 12, 24, 36, 48),
                     y_ticks=(0, 50, 100, 150), marked="radius=12", names_at={"std_deviation=12": 20, "radius=12": 14}, height=216)


WORDS = [                                       # the eleven settings of a bloom written whole, and what says each here
    ("threshold, knee", "bright_pass(threshold=, knee=)"), ("dilation", 'morphology(light, "dilate")'), ("sigma, strength", "layer(light, blur=, opacity=)"),
    ("spread, tail", "a second such layer"), ("softness", "a blur of what is lit"), ("whitening", "screen, over the core"), ("deepening", "saturate(light, 2)"),
    ("maximum_opacity", "the opacity of both"),
]


# Neon: the pale core and the colour round it.

def neon():
    """The word three ways: in the colour of its light, in the colour a burnt-out tube has, and with the light apart from both."""
    red, pale = (tubes("HOTEL", 58, 14, color=color, width=5, room=34, down=False) for color in (NEON, "#ffe3d6"))
    near = saturate(blur(tubes("HOTEL", 58, 14, color="#ff2412", width=9, room=34, down=False), 7), 1.6)
    broad = blur(tubes("HOTEL", 58, 14, color="#ff1a08", width=9, room=34, down=False), 20)
    ways = {
        "A red letter in a red fog": lambda: glow(red, radius=26),
        "A pale tube, a red light": lambda: glow(pale, radius=26, color="#ff2412"),
        "Two lights, and the tube last": lambda: stack(broad, layer(near, blend_mode="plus-lighter"), pale),
    }
    return (red.width, red.height), [(name, kit.source(way), way()) for name, way in ways.items()]


# Under the letters, or over them.

WORD, CORE, HALO, SPREAD, HANG, PITCH = "23:47", "#3d8a9b", "#1f6a7c", 9, 24, 5
FACE = dict(font_family=kit.SANS, font_size=78, font_weight=500, letter_spacing=1, line_height=1)

TUBE_RULES = [
    rule(".monitor", position="relative", background="#05080d", align_items="center", justify_content="center", overflow="hidden"),
    rule(".tube", position="absolute", inset=0, background=[
        "radial-gradient(closest-side, transparent 60%, #000000a0 150%)",
        f"repeating-linear-gradient(#00000066 0 {PITCH / 2}px, transparent 0 {PITCH}px)",
    ]),
]


def laid(way: str):
    """The word with its light under it, or added."""
    core = dict(FACE, color=CORE)
    if way == "none":
        return text(WORD, **core)
    if way == "shadow":
        return text(WORD, **core, filter=f"drop-shadow(0 0 {SPREAD}px {HALO})")
    if way == "glow":
        return text(WORD, **core, filter=partial(glow, radius=2 * SPREAD, color=HALO))
    light = text(WORD, **FACE, color=HALO, filter=f"blur({SPREAD}px)", mix_blend_mode="plus-lighter", position="absolute", inset=0, translate_y=HANG if way == "hang" else 0)
    return box(text(WORD, **core), light, position="relative")


def monitor(way: str, *, tube: bool, width: float = 256, height: float = 132, scale: float = 1, x: float = 0, y: float = 0):
    return box(box(laid(way), scale=scale, translate_x=x, translate_y=y), tube and box(classes="tube"), classes="monitor", width=width, height=height)


def inside(way: str) -> int:
    """How bright the middle of a stroke of the word is, from 0 to 255: the middle one of all that the letters cover whole."""
    pixels = read(lambda: box(monitor(way, tube=False), background="#000000"), 256, 132, stylesheet=TUBE_RULES).max(-1)
    mask = read(lambda: box(box(text(WORD, **FACE, color="#ffffff"), width=256, height=132, align_items="center", justify_content="center"), background="#000000"), 256, 132).min(-1)
    return int(np.median(pixels[mask == 255]))


# Halation: light that goes through the film and comes back.

BASE = 9.0                                      # how thick the film's base is, in units of the picture
OFF = 2 * tan(asin(1 / 1.5))                    # how many times that the light lands off: what meets the far face at less of a slant leaves the film
FILM = Part(GLOBE_LEFT.seen[0] - 75, GLOBE_LEFT.seen[1] - 75, 150, 150, room=90)
HOLE = Part(0, 0, 90, 90, room=90)
FILM_SPEED = (1.0, 0.16, 0.03)                  # what each layer has of the light that comes back: the red one lies lowest

# Every point of light comes back over a flat ring: nothing nearer than ``inner``, and past it less by the fourth power. The places read
# stand as thick as the light there is strong, so each of them counts for as much as any other.
THROWN_BACK = CODES + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var total = 0.0;
    for (var index = 0; index < 2400; index++) {
        let away = params.inner / sqrt(1.0 - 0.97 * (f32(index) + 0.5) / 2400.0);
        let angle = f32(index) * 2.399963;
        let there = linear(sample(input0, uv + away * vec2<f32>(cos(angle), sin(angle)) * frame.pixel_ratio / frame.resolution).rgb);
        total += max(there.r, max(there.g, there.b));
    }
    let light = linear(sample(input1, uv).rgb) + params.layers * total / 2400.0 * params.times * params.strength;
    return vec4<f32>(coded(light), 1.0);
}
"""


def thrown_back(drawing: Drawing, short: Drawing, *, base: float = BASE, strength: float):
    """A drawing with a share of the light of its lamps thrown back by a film whose base is so thick."""
    lamps = blur(bright_pass(short, **LAMPS), 1.6)
    return shader(THROWN_BACK, lamps, drawing, inner=OFF * base, times=2.0 ** SHORT, strength=strength, layers=FILM_SPEED)


def pinhole(light: float) -> Graphics:
    """A black card with a hole in it, four units in radius, before a lamp that is so many times as bright as white."""
    pen = Graphics(HOLE.width + 2 * HOLE.room, HOLE.height + 2 * HOLE.room)
    pen.no_stroke()
    pen.fill("#000000")
    pen.rect(0, 0, pen.width, pen.height)
    level = round(255 * float(encoded(np.array(min(light, 1.0)))))
    pen.fill(f"rgb({level},{level},{level})")
    pen.circle(pen.width / 2, pen.height / 2, 4)
    return pen


def on_film():
    """What is put before the film: a pinhole and the near globe, each as it is taken and by the shorter take."""
    return [(HOLE, pinhole(GLOBE), pinhole(GLOBE * 2.0 ** -SHORT)), (FILM, FILM.taken(), FILM.taken(-SHORT))]


def halation():
    """A point of light and a globe, each as it fell, spread by the lens, thrown back by the film, and with both."""
    ways = {
        "As it fell on the film": lambda street, short: street,
        "Spread in the lens": lambda street, short: scattered(street, short, radius=26, strength=0.05),
        "Thrown back by the base": lambda street, short: thrown_back(street, short, base=9, strength=0.16),
        "Both, as film has it": lambda street, short: thrown_back(scattered(street, short, radius=26, strength=0.05), short, base=9, strength=0.16),
    }
    parts = on_film()
    return [(name, kit.source(way), [piece(way(street, short), part, 210) for part, street, short in parts]) for name, way in ways.items()]


def rings():
    """The red light that comes back so far from the middle of a point and of the globe, as a share of the most of it.

    It is read off a picture of that light alone, taken so weak that none of it is at white.
    """
    found = {}
    for name, strength, (part, _, short) in zip(("a point", "the globe"), (0.4, 0.05), on_film()):
        size = round(part.width + 2 * part.room), round(part.height + 2 * part.room)
        [lit] = read([thrown_back(solid("#000000"), short, strength=strength)], *size)
        x, y = size[0] // 2, size[1] // 2
        # Down from the middle, where the globe has no arm.
        red = [(away, float(decoded(lit[y + away - 1:y + away + 2, x - 2:x + 3, 0] / 255).mean())) for away in range(0, 71, 2)]
        most = max(amount for _, amount in red)
        found[name] = [(away, amount / most) for away, amount in red]
    return found


def ring_chart(found: dict):
    return kit.chart(found, x=(0, 70), y=(0, 1), x_ticks=(0, round(OFF * BASE), 24, 48, 64), y_ticks=(0, 0.5, 1), marked="the globe", names_at={"a point": 21, "the globe": 40}, height=170)


def section_of_film(width: float = 440, height: float = 196):
    """A cut through film under one ray: where it goes in, where it is thrown back, and how far off it lands."""
    unit = 5.0
    emulsion, base = 3.2, 15.0
    down = emulsion + base
    ray = lambda *points: Path.polygon(points, closed=False)
    lands = OFF / 2 * base
    line = lambda drawn, **said: path(drawn, **{"stroke": INK, "stroke_width": 1.2} | said)
    return plot(
        path(Path.rect(-34, 0, 68, emulsion), fill="#b9b1a0"), path(Path.rect(-34, emulsion, 68, base), fill=kit.PALETTE.cell),
        path(Path.rect(-34, down, 68, 0.9), fill=INK),
        path(Path.circle(0, emulsion / 2, 1.5), fill=INK),
        line(ray((0, -9), (0, emulsion / 2)), stroke_width=2.4),
        *(line(ray((0, emulsion), (side * lands, down), (side * 2 * lands, emulsion / 2)), stroke=RED, stroke_width=1.6) for side in (-1, 1)),
        *(line(ray((0, emulsion), (side * slant, down)), stroke=ASH, stroke_width=0.8) for side in (-1, 1) for slant in (3, 7)),
        *(path(Path.circle(side * 2 * lands, emulsion / 2, 1.3), fill=RED) for side in (-1, 1)),
        dimension("so far off, or farther", (0, -4), (2 * lands, -4), offset=2, color=RED, font_weight=700),
        dimension("base", (-36, emulsion), (-36, down), anchor="left", offset=4),
        label("emulsion", -36, emulsion / 2, text_align="right", offset=(-8, 4)),
        label("a back painted black takes it here", 0, down + 1, offset=(0, 18)),
        origin=(width / 2 + 24, 66), unit=unit, width=width, height=height, font_size=11, color=INK)


# Out of the frame.

PAST = Part(398, 66, 180, 94, room=70)          # the nearest globe stands just past its left edge


def cropped():
    """A bloom of a part, and a part of a bloom, each with how bright it is along the edge that the lamp stands behind."""
    alone = Part(PAST.x, PAST.y, PAST.width, PAST.height, room=0)
    part, street = alone.taken(), PAST.taken()
    ways = [("Cut, then lit", alone, lambda: bloom(part, radius=64, threshold=0.8)), ("Lit, then cut", PAST, lambda: bloom(street, radius=64, threshold=0.8))]
    edge = []
    for _, taken, way in ways:
        room = round(taken.room)
        [lit] = read([way()], round(taken.width + 2 * room), round(taken.height + 2 * room))
        edge.append(int(lit[room:room + round(PAST.height), room:room + 4].max(-1).mean()))
    return [(name, kit.source(way), piece(way(), taken, 210), number) for (name, taken, way), number in zip(ways, edge)]
