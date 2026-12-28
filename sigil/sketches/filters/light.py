"""Light that spreads: what counts as bright, how far it goes, and what it is laid over."""

from functools import partial
from math import asin, tan

import numpy as np

from sigil import Graphics, Path, kit, motion
from sigil.compositor import Drawing, layer, stack
from sigil.elements import box, image, rule, text
from sigil.filters import blur, bloom, bright_pass, color_matrix, drop_shadow, glow, outline, saturate
from sigil.plot import dimension, label, path, plot

from filters.showing import cutout, piece, plate, read
from filters.street import NEON, Part, clock_drawing, open_drawing, tubes

INK, RED, ASH = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash

# What is bright.

CORNER = Part(842, 84, 352, 340, room=70)       # the globe, the sign, the clock, the bill and the café's board
corner, short = CORNER.taken(), CORNER.taken(-4)
THRESHOLDS, KNEES = (0.3, 0.6, 0.9), (0.0, 0.2, 0.4)


def gates():
    """Every threshold by every knee: what is taken for light, and beside it the picture under that light."""
    wide = 143
    cells = []
    for threshold in THRESHOLDS:
        for knee in KNEES:
            gate = dict(threshold=threshold, knee=knee)
            cells.append(plate(
                box(piece(bright_pass(corner, **gate), CORNER, wide), piece(bloom(corner, radius=70, **gate), CORNER, wide), flex_direction="row", gap=4),
                code=f"threshold={threshold}, knee={knee}"))
    return kit.comparison(*cells, columns=3)


def gate_chart():
    def gate(knee):
        return lambda bright: motion.smoothstep(0.6, 0.6 + knee, bright) if knee else float(bright >= 0.6)
    return kit.chart({f"knee {knee}": gate(knee) for knee in KNEES}, x=(0, 1), y=(0, 1), y_ticks=(0, 0.5, 1), x_ticks=(0, 0.3, 0.6, 1),
                     names_at={"knee 0.0": 0.3, "knee 0.2": 0.77, "knee 0.4": 0.93}, height=112)


# Light from the picture, and light from the lamps.

LAMPS = dict(threshold=0.36, knee=0.14)         # in the short take white is a quarter, and only what gives light is over this


def from_the_lamps(long: Drawing, short: Drawing, near: float = 6, broad: float = 32, strength: float = 1.0):
    """A bloom whose light comes from another picture than the one it falls on, which ``bloom`` has no word for."""
    light = bright_pass(short, **LAMPS)
    return stack(long, layer(blur(light, broad), opacity=0.7 * strength, blend_mode="screen"), layer(blur(light, near), opacity=0.5 * strength, blend_mode="screen"))


def bill_and_lamp():
    both = [bloom(corner, radius=64, threshold=0.8, knee=0.1), from_the_lamps(corner, short)]
    size = round(CORNER.width + 140), round(CORNER.height + 140)
    plain, picture, lamps = read([corner, *both], *size).max(-1)
    places = {"beside the globe": (876 - 34, 199), "over the bill": (1039, 284 - 22), "beside the bill": (1039 - 62, 350)}

    def risen(shown, place):
        x, y = round(place[0] - CORNER.x + 70), round(place[1] - CORNER.y + 70)
        near = slice(y - 3, y + 4), slice(x - 3, x + 4)
        return f"{shown[near].mean() - plain[near].mean():+.0f}"

    return both, [(name, risen(picture, place), risen(lamps, place)) for name, place in places.items()]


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
                new = said is not None and before.get((subject, word)) not in (None, value)
                rows.append((f"{subject}, {word}", text(value or "none", color=RED if new else INK, font_weight=700 if new else 400)))
                if said is not None:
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
    size = red.width, red.height
    light = saturate(blur(tubes("HOTEL", 58, 14, color="#ff2412", width=9, room=34, down=False), 7), 1.6)
    broad = blur(tubes("HOTEL", 58, 14, color="#ff1a08", width=9, room=34, down=False), 20)
    return size, [
        ("A red letter in a red fog", "glow(red, radius=26)", glow(red, radius=26)),
        ("A pale tube, a red light", "glow(pale, radius=26, color=RED)", glow(pale, radius=26, color="#ff2412")),
        ("Two lights, and the tube last", "stack(broad, near, pale)", stack(layer(broad, blend_mode="plus-lighter"), layer(light, blend_mode="plus-lighter"), pale)),
    ]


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
OFF = 2 * tan(asin(1 / 1.5))                    # how many times that the ring stands off: light that meets the far face at less of a slant leaves the film
FILM = Part(292, 38, 150, 150, room=70)
film, film_short = FILM.taken(-2), FILM.taken(-4)
RED_ONLY = [0, 0, 0, 1.0, 0,
            0, 0, 0, 0.20, 0,
            0, 0, 0, 0.05, 0,
            0, 0, 0, 1, 0]


def ring(short: Drawing, base: float = BASE):
    """The light that was thrown back: none until as far out as the base is thick, and from there on less and less.

    It is what the light covers when it is swollen that far and blurred, with the swollen light itself cut out of it.
    """
    light = bright_pass(short, **LAMPS)
    swollen = outline(light, "#ffffff", width=OFF * base)
    back = stack(blur(outline(light, "#ffffff", width=OFF * base + 7), base * 0.7), layer(blur(swollen, 1.2), blend_mode="destination-out"))
    return color_matrix(back, RED_ONLY)


def halation():
    halo = layer(blur(bright_pass(film_short, **LAMPS), 14), opacity=0.55, blend_mode="screen")
    back = layer(ring(film_short), opacity=0.95, blend_mode="screen")
    return [
        ("As it fell on the film", "the street, two stops under", film), ("Spread in the lens", "layer(blur(light, 14))", stack(film, halo)),
        ("Thrown back by the base", f"layer(ring(short, base={BASE:g}))", stack(film, back)), ("Both, as film has it", "stack(street, halo, back)", stack(film, halo, back)),
    ]


def section_of_film(width: float = 440, height: float = 232):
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
        dimension("the ring", (0, -4), (2 * lands, -4), offset=2, color=RED, font_weight=700),
        dimension("base", (-36, emulsion), (-36, down), anchor="left", offset=4),
        label("emulsion", -36, emulsion / 2, text_align="right", offset=(-8, 4)),
        label("a back painted black takes it here", 0, down + 1, offset=(0, 18)),
        origin=(width / 2 + 24, 74), unit=unit, width=width, height=height, font_size=11, color=INK)


# Out of the frame.

PAST = Part(398, 66, 180, 94, room=70)          # the nearest globe stands just past its left edge


def cropped():
    """A bloom of a crop, and a crop of a bloom, with how bright the wall is at the edge that the lamp stands behind."""
    whole = bloom(PAST.taken(), radius=64, threshold=0.8)
    alone = Part(PAST.x, PAST.y, PAST.width, PAST.height, room=0)
    part = bloom(alone.taken(), radius=64, threshold=0.8)
    return alone, part, whole
