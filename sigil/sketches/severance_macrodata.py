"""A desk of Macrodata Refinement, after the television series Severance: a tube of numbers, a keyboard and a ball.

THE LANGUAGE. A refiner is shown a file as a field of digits that goes on past the screen every way. The digits drift,
and now and then a few that stand together frighten whoever looks: they swell and shake. With the ball the refiner
puts a fence round them and files them in one of five bins. A bin holds the four tempers, Woe, Frolic, Dread and
Malice, and has to hold as much of each. No one is told what any of it is for. The makers built the desks as working
machines, after a terminal of 1977, the Dasher of Data General: a cream shell, a navy hood that sinks to the tube,
sculptured keys in two blues with their letters moulded through them. They gave it a blue tube and a ball, and took
the escape key away.

HOW IT IS MADE. The machine is a set of solids in one room. Shells, hood, keys and tube are lofted, each through a run
of rounded rectangles; the front and the deck are plates cut to an outline, their slots and openings with them. A
letter on a key is what a round cutter leaves that follows its middle line. The page is drawn in one ink, as the
current of the beam. The tube turns that into light: a spot on 284 lines, wider where the beam is stronger, on a
phosphor that goes from deep blue through cyan to white and is slow to forget. The page is flat, and bows because the
glass it is thrown on does. The glass mirrors the ceiling of the room, and lights the hood, the keys and the desk.

WHAT IS WORKED OUT. Each of the seven digits has a temper and a weight. Counted into bin 03 one by one they move its
four bars, a bin is as full as its tempers are on the average, and the file as its bins are: 59 becomes 64 and 67
becomes 68 by that alone. The second address goes on by each digit times its weight. The ball rolls as far as the
pointer goes.

In a round of 26 seconds the file is read, a row at a time, onto the crossings of the grid it is set out by, and is
let go. The pointer comes to the seven, fences them, and the key of the bin goes down. They fly to it, and it opens
and counts. New digits come to the empty cells, and the pointer goes to look further.

EDIT THESE FIRST
  FOUND: the cells that frighten, with the temper and the weight of each.
  BINS, TEMPERS: how full the bins are, and what bin 03 holds of each temper.
  POINTER: where the pointer is and when; the ball follows from it.
  PHOSPHOR: the light of the tube, from no current to all there is.
  CREAM, NAVY, ALPHA, BETA: the shell, its front, and the two blues of the keys.
"""

import json
from functools import partial
from itertools import pairwise
from math import atan, ceil, cos, hypot, pi, radians, sin, tau
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, motion, sketch, solids, use_time
from sigil.compositor import shader
from sigil.curves import curve, tube
from sigil.elements import Tree, box, canvas
from sigil.signals import computed
from sigil.world import (Mesh, camera, cuboid, environment, group, lathe, lumens, material, model, plane, quaternion,
                         rect_light, scene, sphere, texture, torus)

WIDTH, HEIGHT = 1800, 1280
LOOP = 26.0

# The file.
FILE = [
    "4414746392786830381594",
    "7096310083204360379354",
    "9762469160323673176521",
    "6960903162901403680639",
    "1875910257528551574822",
    "6928215720245018859381",
    "1637648447876564613489",
    "5730167958601710705793",
    "4538241020135181181500",
    "5824855903747042015216",
    "1868994588532294313008",
]
COLUMNS, ROWS = len(FILE[0]), len(FILE)
FOUND = {(8, 4): ("MA", 3), (9, 4): ("FC", 2), (10, 4): ("DR", 2), (8, 5): ("DR", 3), (9, 5): ("WO", 5),
         (10, 5): ("DR", 3), (9, 6): ("WO", 2)}
BINS = [77, 73, 59, 52, 75]
OPENED = 2  # the bin they go to, counted from 0
TEMPERS = {"WO": 59, "FC": 60, "DR": 65, "MA": 52}
CORNER, TALLY = 0x177056, 0x09832E

# When each thing begins and ends, in seconds.
READ, LET_GO = (0.0, 1.5), (1.4, 2.2)
SWELLS, FENCED, KEYED = (2.0, 3.6), (2.8, 4.2), (6.0, 6.35)
FLIES, OPENS, COUNTS = (6.4, 8.8), (8.3, 9.0), (9.4, 11.9)
SHUTS, REFILLS, DIMS = (13.3, 14.0), (15.4, 16.8), (24.8, 25.7)
# Where the pointer is on the page: a time, and x and y.
POINTER = [(0, 318, 289), (2.7, 402, 268), (2.8, 402, 268), (4.2, 550, 404), (17.2, 550, 404), (19.4, 868, 236),
           (21.6, 742, 498), (24.6, 318, 289), (LOOP, 318, 289)]

# The page, in its own units, and the light the tube makes of it.
ACROSS, DOWN = 1104, 710
FIELD, PITCH = (41, 122), (48.4, 43)  # the middle of the first digit, and how far from one to the next
INK, BRIGHT = 0.68, 1.0
FIGURES, WORDS = "Menlo", "Helvetica Neue"
PHOSPHOR = ["#042a47", "#0f6f94", "#6be1f8", "#e6fcff"]
LINES = 284

CREAM, NAVY, DECK = "#e8e4d6", "#12304a", "#10304a"
ALPHA, BETA, LETTER = "#1c5687", "#4a9fb9", "#e8f1ee"
WALL, DESK, FELT, CARPET = "#e6ebe4", "#f1efe6", "#b7c4b4", "#3f6b45"

ROWS_OF_KEYS = [("1234567890-+[]{}", 0), ("QWERTYUIOP=*()/", 10), ("ASDFGHJKL;:'?%", 24), ("ZXCVBNM,.<>!&", 40)]
# The middle line of each letter as SVG writes a path, on a body 10 high.
CUT = json.loads(File(__file__).with_suffix("").joinpath("letters.json").read_text(encoding="utf-8"))


def ramp(time, start, end, easing="cubic-in-out"):
    return motion.tween(time, 0, 1, end - start, delay=start, easing=easing)


# The file, and what is done to it.

CELLS = [(column, row) for row in range(ROWS) for column in range(COLUMNS)]
VALUES = np.array([int(digit) for line in FILE for digit in line])
SIZES = 18.5 + motion.random(np.arange(len(CELLS)), -1, 1, step=1, seed="size")
REPLACED = (VALUES + 3) % 10
HOMES = np.array([(FIELD[0] + column * PITCH[0], FIELD[1] + row * PITCH[1]) for column, row in CELLS])
TAKEN = np.array([CELLS.index(cell) for cell in FOUND])
MIDDLE = HOMES[TAKEN].mean(axis=0)
FENCE = POINTER[2][1:], POINTER[3][1:]


def counted(time):
    """How much of each of the seven has been counted into the bin: one after another, 0 to 1."""
    share = ramp(time, *COUNTS, "linear")
    return [motion.beat(share, place, len(FOUND), each=1, duration=0.7) for place in range(len(FOUND))]


def ledger(time):
    """What the bin holds of each temper, how full every bin is, how much of the file is done, and the tally."""
    tempers, tally = dict(TEMPERS), TALLY
    for (temper, weight), value, share in zip(FOUND.values(), VALUES[TAKEN], counted(time)):
        tempers[temper] += weight * share
        tally += round(int(value) * weight * share)
    bins = list(BINS)
    bins[OPENED] = sum(tempers.values()) / len(tempers)
    return tempers, bins, sum(bins) / len(bins), tally


def pointer(time):
    """Where the pointer is on the page."""
    for (start, *leaves), (end, *comes) in pairwise(POINTER):
        if time < end:
            return motion.lerp(leaves, comes, ramp(time, start, end))
    return POINTER[-1][1:]


def rolled(time, reach=70):
    """How the ball lies, after every stretch of the pointer's way: it turns about what is square to that, as it rolls."""
    turned = 0, 0, 0, 1
    for (start, *leaves), (end, *comes) in pairwise(POINTER):
        across, down = np.subtract(comes, leaves)
        far = hypot(across, down)
        if time <= start or not far:
            continue
        x, y, z, w = quaternion(axis=(down / far, across / far, 0), angle=far / reach * ramp(time, start, end))
        a, b, c, d = turned
        # The one turn after the other, as quaternions multiply.
        turned = (w * a + x * d + y * c - z * b, w * b - x * c + y * d + z * a, w * c + x * b - y * a + z * d,
                  w * d - x * a - y * b - z * c)
    return turned


# The page, drawn as the current of the beam: white is all of it.


def current(level, alpha=1.0):
    return level, level, level, alpha


def say(pen, words, x, y, size, level=INK, family=FIGURES, align="left", weight=600):
    pen.no_stroke()
    pen.fill(current(level))
    pen.text_style(family, size, font_weight=weight)
    pen.text_align(align, "middle")
    pen.text(words, x, y)


def frame_of(pen, x, y, width, height, weight=2.0, level=INK):
    pen.no_fill()
    pen.stroke(current(level))
    pen.stroke_width(weight)
    pen.rect(x, y, width, height)


def slab(pen, x, y, width, height, level=INK):
    pen.no_stroke()
    pen.fill(current(level))
    pen.rect(x, y, width, height)


def outlines():
    """The ten figures as paths about their middles, on a body of one unit."""
    pen = Graphics(100, 100)
    pen.text_style(FIGURES, 100, font_weight=600)
    for figure in "0123456789":
        path = pen.text_layout(figure).outline()
        x, y, width, height = path.bounds()
        yield path.transformed((0.01, 0, 0, 0.01, -0.01 * (x + width / 2), -0.01 * (y + height / 2)))


TYPE = list(outlines())


def digits(pen, values, places, sizes, levels):
    pen.no_stroke()
    shown = levels > 0.004
    for value in range(10):
        these = shown & (values == value)
        if these.any():
            strong = levels[these]
            pen.instances(TYPE[value], places[these], scale=sizes[these],
                          fill=np.stack([np.minimum(strong, 1)] * 3 + [np.ones(len(strong))], axis=1))


def rules() -> Graphics:
    """What of the page never changes."""
    pen = Graphics(ACROSS, DOWN)
    frame_of(pen, 35, 27, 877, 40)
    pen.lines([(23, y, 1081, y) for y in (91.25, 96.25, 591.25, 596.25)])
    pen.stroke_width(1.2)
    pen.lines([(x, 585, x, 591) for x in FIELD[0] + PITCH[0] / 2 * np.arange(COLUMNS * 2 - 1)])
    say(pen, "Cold Harbor", 48, 47.5, 24, BRIGHT, WORDS, weight=700)

    # A globe seen level: its circles through the poles are ovals as wide as the sine of how far they are turned.
    x, y, wide, tall = 1012, 47, 60, 34
    pen.no_fill()
    pen.stroke(current(INK))
    pen.stroke_width(1.5)
    for turn in (90, 48, 18):
        pen.ellipse(x, y, wide * sin(radians(turn)), tall)
    for up in (-0.6, 0, 0.6):
        pen.line(x - wide * (1 - up * up) ** 0.5, y + tall * up, x + wide * (1 - up * up) ** 0.5, y + tall * up)
    slab(pen, x - 45, y - 13, 90, 26, 0)
    say(pen, "LUMON", x, y + 1, 25, BRIGHT, WORDS, "center", 700)
    return pen


def draw_header(pen, time, done, tally):
    read = ramp(time, *READ, "linear")
    percent = done * min(1, read)
    pen.stroke_width(2.2)
    pen.stroke(current(INK))
    lit = round(percent)
    pen.lines([(236 + 4.7 * tick, 33, 236 + 4.7 * tick, 61) for tick in range(lit)] or [(0, -9, 1, -9)])
    pen.stroke(current(0.13))
    pen.lines([(236 + 4.7 * tick, 40, 236 + 4.7 * tick, 54) for tick in range(lit, 100)])
    say(pen, f"{int(percent)}% Complete", 898, 47.5, 23, BRIGHT, WORDS, "right", 700)
    say(pen, f"0x{round(CORNER * read):06X}  :  0x{round(tally * read):06X}", 552, 695, 17, align="center")


def draw_grid(pen, time):
    """The crossings the file is set out by, which go as its digits are let go."""
    left = 1 - ramp(time, *LET_GO)
    share = ramp(time, *READ, "linear")
    if left <= 0 or time > LOOP / 2:
        return
    pen.stroke_width(1.2)
    pen.stroke(current(0.36 * left))
    foot = 101 + share * 482
    pen.lines([(x, 101, x, foot) for x in HOMES[:COLUMNS, 0]] + [(27, y, 1077, y) for y in HOMES[::COLUMNS, 1] if y < foot])
    if share < 1:
        pen.stroke_width(2.5)
        pen.stroke(current(BRIGHT))
        pen.line(27, foot, 1077, foot)
        if share < 0.95:
            say(pen, f"{ceil(share * ROWS - 0.1) * COLUMNS:03d} OF {len(CELLS)}", 1077, foot + 18, 17, align="right")


def wander(time):
    """How far each digit has drifted from its crossing: a slow swell that neighbours share, and a little of its own."""
    loose = ramp(time, *LET_GO)
    column, row = np.array(CELLS, float).T
    at = column * 0.19, row * 0.23, np.full(len(CELLS), time * 0.22)
    swell = [motion.noise(at, -7, 7, seed=axis) for axis in (3, 8)]
    own = [2.2 * np.sin(tau * (time / (8.1 + column % 5) + row * 0.37 + column * 0.61)),
           2.2 * np.sin(tau * (time / (9.3 + row % 4) + row * 0.73 + column * 0.29))]
    return loose * np.stack([swell[0] + own[0], swell[1] + own[1]], axis=1)


def draw_field(pen, time):
    row = np.array(CELLS)[:, 1]
    levels = np.where(ramp(time, *READ, "linear") * ROWS > row + 0.1, INK, 0.0)
    if time < READ[1] + 0.4:
        since = time - (row + 0.1) / ROWS * READ[1]
        levels *= 1 + 0.7 * np.exp(-np.maximum(since, 0) / 0.12)
    places, sizes = HOMES + wander(time), SIZES.copy()

    # What is near the pointer swells as it goes by, and the seven far more, and they shake.
    seen = shown_pointer(time)
    away = np.hypot(*(places - pointer(time)).T)
    sizes *= 1 + 0.55 * seen * np.exp(-(away / 62) ** 2)
    fear = ramp(time, *SWELLS) if time < REFILLS[0] else 0
    sizes[TAKEN] = SIZES[TAKEN] * (1 + 1.2 * fear) + (sizes[TAKEN] - SIZES[TAKEN]) * (1 - fear)
    levels[TAKEN] = levels[TAKEN] + (BRIGHT - INK) * fear
    shake = np.array([[motion.noise(time, -1.7, 1.7, frequency=7, seed=f"{axis}{place}") for axis in "xy"]
                      for place in TAKEN])
    places[TAKEN] = HOMES[TAKEN] + (places[TAKEN] - HOMES[TAKEN]) * (1 - 0.6 * fear) + shake * fear

    here = np.ones(len(CELLS), bool)
    if FLIES[0] < time < REFILLS[1]:
        here[TAKEN] = False
        draw_flight(pen, time, places[TAKEN], sizes[TAKEN])
        come = np.array([motion.beat(ramp(time, *REFILLS, "linear"), place, len(TAKEN), each=1, duration=2.4)
                         for place in range(len(TAKEN))])
        digits(pen, REPLACED[TAKEN], places[TAKEN], SIZES[TAKEN] * (0.4 + 0.6 * come), INK * come)
    values = np.where(np.isin(np.arange(len(CELLS)), TAKEN) & (time > REFILLS[1]), REPLACED, VALUES)
    digits(pen, values[here], places[here], sizes[here], levels[here])


def draw_flight(pen, time, places, sizes):
    """The seven on their way to the bin, each with what the phosphor still has of where it was."""
    mouth = 68 + OPENED * 198 + 89, 617
    for age in range(24, -1, -1):
        then = time - age * 0.0085
        level = 1 if age == 0 else 0.26 * 0.89 ** age
        along = np.array([ramp(then, FLIES[0] + 0.09 * place, FLIES[1] - 0.09 * (len(TAKEN) - 1 - place))
                          for place in range(len(TAKEN))])
        back = 1 - along
        bend = ((back**3)[:, None] * MIDDLE + (3 * back**2 * along)[:, None] * (MIDDLE + (74, 51))
                + (3 * back * along**2)[:, None] * (mouth[0] + 58, 523) + (along**3)[:, None] * mouth)
        shrunk = 1 - 0.78 * along
        flying = along < 0.995 if age == 0 else (along > 0) & (along < 1)
        digits(pen, VALUES[TAKEN], bend + (places - MIDDLE) * shrunk[:, None], sizes * shrunk, level * flying)


def shown_pointer(time):
    return ramp(time, *LET_GO) - ramp(time, KEYED[1], KEYED[1] + 0.3) + ramp(time, *REFILLS)


def draw_pointer(pen, time):
    x, y = pointer(time)
    if FENCED[0] < time < FLIES[0] + 0.4:
        left, top = FENCE[0]
        level = BRIGHT * (1 - ramp(time, FLIES[0], FLIES[0] + 0.4))
        frame_of(pen, left, top, x - left, y - top, 1.6, level)
        ends = [(across, down) for across in (left, x) for down in (top, y)]
        pen.lines([(a - 5, b, a + 5, b) for a, b in ends] + [(a, b - 5, a, b + 5) for a, b in ends])
    seen = shown_pointer(time)
    if seen > 0.01:
        pen.fill(current(BRIGHT, seen))
        pen.stroke(current(0, seen))
        pen.stroke_width(1.2)
        pen.polygon([(x + a, y + b) for a, b in ((0, 0), (0, 23), (5.4, 18), (9.2, 26), (12.6, 24.4), (9, 16.6), (16, 16.2))])


def draw_bins(pen, time, tempers, bins):
    opened = ramp(time, OPENS[0] - 2.1, OPENS[0] - 1.5) * (1 - ramp(time, SHUTS[1] - 0.1, SHUTS[1] + 0.5))
    raised = ramp(time, *OPENS) * (1 - ramp(time, *SHUTS))
    for index, full in enumerate(bins):
        x = 68 + index * 198
        frame_of(pen, x, 606, 178, 39, level=BRIGHT if index == OPENED and opened > 0.02 else INK)
        say(pen, f"0{index + 1}", x + 89, 626.5, 24, align="center")
        frame_of(pen, x, 652, 178, 26)
        slab(pen, x + 3, 655, 172 * full / 100, 20)
        say(pen, f"{int(full + 0.02)}%", x + 10, 666, 17, 0, WORDS, weight=700)
    x = 68 + OPENED * 198
    if opened > 0.02:
        # The lid is two flaps hinged at the ends of the bin.
        slab(pen, x + 1, 604, 176, 4, 0)
        turn = 2.1 * opened
        pen.stroke(current(BRIGHT))
        pen.stroke_width(2)
        for hinge, way in ((x, 1), (x + 178, -1)):
            pen.line(hinge, 606, hinge + way * 89 * cos(turn), 606 - 30 * sin(turn))
    if raised > 0.01:
        draw_drawer(pen, x - 13, 598 - 196 * raised, tempers)


def draw_drawer(pen, x, y, tempers):
    """The four tempers of the bin, coming up out of it as far as it has risen."""
    with pen.layer(clip=Path.rect(x - 2, y - 2, 208, 600 - y)):
        slab(pen, x, y, 204, 196, 0)
        frame_of(pen, x, y, 204, 196)
        say(pen, f"0{OPENED + 1}", x + 102, y + 19, 23, align="center")
        slab(pen, x + 9, y + 35, 186, 2)
        for place, (name, holds) in enumerate(tempers.items()):
            at = y + 48 + place * 31
            say(pen, name, x + 11, at + 11, 16)
            frame_of(pen, x + 40, at, 122, 21, 1.4)
            slab(pen, x + 43, at + 3, 116 * holds / 100, 15, BRIGHT if holds % 1 > 0.01 else INK)
            say(pen, f"{int(holds + 0.02)}", x + 194, at + 11, 15, align="right")
        say(pen, "TEMPER BALANCE", x + 102, y + 183, 13, 0.4, align="center")


# From the current to the light. `input0` is the page.
TUBE = """
fn beam(at: vec2<f32>) -> f32 {
    if (any(at < vec2<f32>(0.0)) || any(at > vec2<f32>(1.0))) { return 0.0; }
    return sample(input0, at).r;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let steady = vec2<f32>(0.00011 * sin(frame.time * 17.13 + uv.y * 12.8), 0.0);
    let row = uv.y * params.lines;
    var level = 0.0;
    // The three lines nearest, each a spot with a soft edge that a strong beam makes wider.
    for (var step = -1.0; step <= 1.0; step += 1.0) {
        let line = floor(row) + step + 0.5;
        let drawn = beam(vec2<f32>(uv.x, line / params.lines) + steady);
        let wide = 0.46 + 0.16 * drawn;
        let off = (row - line) / wide;
        level += drawn * exp(-off * off) * 0.86;
    }
    // Between the lines it is the page itself, so that thin strokes that lie level are not lost.
    level = mix(level, beam(uv + steady), 0.42);
    return vec4<f32>(vec3<f32>(level), 1.0);
}
"""
LIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = uv - 0.5;
    let sharp = sample(input0, uv).r;
    let near = sample(input1, uv).r;
    let far = sample(input2, uv).r;
    let row = uv.y * params.lines;
    // The beam is never quite off, and what it draws scatters in the glass.
    let raster = 0.055 + 0.018 * cos(row * 6.2831853);
    let grain = (chance(floor(uv * frame.resolution / 2.0) + floor(frame.time * 24.0)) - 0.5) * 0.012;
    let sweep = 1.0 + 0.03 * exp(-pow((fract(uv.y - frame.time * 0.31) - 0.5) * 7.0, 2.0));
    var level = (sharp * 0.94 + near * 0.16 + far * 0.2 + raster + grain) * params.power * sweep;
    level *= 1.0 - 0.36 * dot(away, away);
    let inks = params.inks;
    var color = mix(inks[0].rgb, inks[1].rgb, smoothstep(0.0, 0.34, level));
    color = mix(color, inks[2].rgb, smoothstep(0.24, 0.66, level));
    color = mix(color, inks[3].rgb, smoothstep(0.66, 1.08, level));
    return vec4<f32>(color * (0.35 + 0.65 * smoothstep(-0.02, 0.12, level)), 1.0);
}
"""


# The machine. A unit is 100 of the page's.


def ring(width, height, radius, corner=16, side=14):
    """The corners of a rounded rectangle about the origin, anticlockwise from its right side."""
    radius = min(radius, width / 2, height / 2)
    across, up = width / 2 - radius, height / 2 - radius
    points = []
    for number, (x, y) in enumerate(((across, up), (-across, up), (-across, -up), (across, -up))):
        turns = np.linspace(number, number + 1, corner) * pi / 2
        points.append(np.stack([x + radius * np.cos(turns), y + radius * np.sin(turns)], axis=1))
    whole = []
    for number, arc in enumerate(points):
        after = points[(number + 1) % 4][0]
        whole += [arc, arc[-1] + (after - arc[-1]) * np.linspace(0, 1, side)[1:-1, None]]
    return np.concatenate(whole)


def loft(sections, across=1.0, up=1.0, at=(0.0, 0.0), corner=16, side=14):
    """A skin through rounded rectangles, each ``(width, height, radius, z)`` or with its middle after that.

    ``solids.extrude`` keeps one outline all along, and these change on the way. ``z`` is a number, or a function of the
    place. The texture is laid on from in front, over ``across`` by ``up``.
    """
    points = []
    for width, height, radius, z, *middle in sections:
        flat = ring(width, height, radius, corner, side) + (middle or [(0, 0)])[0]
        points.append(np.column_stack([flat, z(*flat.T) if callable(z) else np.full(len(flat), z)]))
    points = np.array(points)
    rings, count = points.shape[:2]
    here = np.arange(rings - 1)[:, None] * count + np.arange(count)
    beside = np.arange(rings - 1)[:, None] * count + (np.arange(count) + 1) % count
    corners = np.stack([here, beside, beside + count, here, beside + count, here + count], axis=-1)
    points = points.reshape(-1, 3)
    points[:, :2] += at
    return Mesh.triangles(points, corners.ravel().tolist(),
                          uvs=np.column_stack([points[:, 0] / across + 0.5, 0.5 - points[:, 1] / up]))


def on_front(x, y):
    """A place on the front of the machine, from where it is on the picture."""
    return (x - 903) / 100, (492 - y) / 100


SCREEN = on_front(792, 510)
FRONT = 15.12, 8.31
OPENING = 11.72, 7.72
SLOTS = [on_front(1518, 186 + 20 * slot) for slot in range(16)]


def grain(size, seed=0.0):
    """A coat of paint that has been sprayed to stand in small lumps, as a drawing of heights."""
    return shader("""
        fn shade(uv: vec2<f32>) -> vec4<f32> {
            let at = uv * params.size * 52.0 + params.seed;
            let lump = smoothstep(0.35, 0.75, 0.6 * noise(at) + 0.4 * noise(at * 2.3 + 9.0));
            return vec4<f32>(vec3<f32>(lump), 1.0);
        }""", size=size, seed=seed)


def painted(color, size, depth=0.8, **worn):
    """Navy or cream paint with its grain, on something so many units large."""
    return material(color, relief=texture(grain(size), size[0] * 100, size[1] * 100, density=1), relief_depth=depth,
                    relief_shoulder=0.5, **{"roughness": 0.5, **worn})


def printed(draw, width, height, z, at, **worn):
    """What is printed on a surface: a sheet over it that is seen through where nothing is."""
    pen = Graphics(width * 100, height * 100)
    draw(pen)
    return plane(width, height, position=(*at, z), cast_shadow=False,
                 material=material(color_texture=texture(pen, density=2), alpha_mode="blend", **{"roughness": 0.5, **worn}))


def draw_name(pen):
    pen.no_fill()
    pen.stroke("#aeb9b4")
    pen.stroke_width(1.6)
    pen.rect(3, 3, pen.width - 6, pen.height - 6, 6)
    pen.no_stroke()
    pen.fill("#c6cfc9")
    pen.text_align("center", "middle")
    pen.text_style(WORDS, 15.5, font_weight=700, letter_spacing=1.1)
    pen.text("LUMON INDUSTRIES", pen.width / 2, 15)
    pen.text_style(WORDS, 9.6, font_weight=600, letter_spacing=1.35)
    pen.text("MACRODATA REFINEMENT", pen.width / 2, 31)


def monitor(face):
    """The head: a cream shell round a navy front, whose hood goes in to the tube."""
    cream = material(CREAM, roughness=0.38)
    navy, dark = painted(NAVY, FRONT, 0.24, roughness=0.42), material("#04090e", roughness=0.7)
    shell = loft([(10.6, 5.6, 0.7, -6.6), (13.4, 7.6, 0.6, -5.4), (15.2, 8.7, 0.5, -1.9), (15.66, 8.94, 0.46, -0.5),
                  (15.7, 8.94, 0.44, 0.12), (15.66, 8.9, 0.42, 0.2), (15.54, 8.78, 0.38, 0.24), (15.34, 8.54, 0.36, 0.22),
                  (15.24, 8.42, 0.35, 0.12), (15.2, 8.38, 0.35, -0.2)], 16, 9)
    outline = Path.rounded_rect(-FRONT[0] / 2, -FRONT[1] / 2, *FRONT, 0.35)
    x, y = SCREEN
    outline.extend(Path.rounded_rect(x - OPENING[0] / 2, -y - OPENING[1] / 2, *OPENING, 0.84))
    for left, up in SLOTS:
        outline.extend(Path.rounded_rect(left - 0.36, -up - 0.035, 0.72, 0.07, 0.03))
    plate = solids.extrude(outline, 0.16, bevel_size=0.035, fill_rule="evenodd")
    wide, tall = ACROSS / 100, DOWN / 100

    def bulge(x, y):
        """The face of the tube, part of a wide ball."""
        return -0.94 - ((x / wide) ** 2 + (y / tall) ** 2) * 1.15

    def before(by):
        return lambda x, y: bulge(x, y) + by

    hood = loft([(OPENING[0] + 0.1, OPENING[1] + 0.1, 0.88, -0.02), (OPENING[0] - 0.02, OPENING[1] - 0.02, 0.83, -0.06),
                 (wide + 0.3, tall + 0.26, 0.7, before(0.34)), (wide + 0.1, tall + 0.08, 0.62, before(0.1)),
                 (wide + 0.02, tall + 0.01, 0.58, before(0.05)), (wide - 0.08, tall - 0.08, 0.54, before(-0.04))], *FRONT, at=SCREEN)

    glass = loft([(wide * share, tall * share, 0.54 * share, bulge) for share in np.linspace(1, 0.0001, 26)], wide, tall)
    fastener = lathe([(0, 0.1), (0.07, 0.1), (0.1, 0.07), (0.15, 0.07), (0.165, 0.05), (0.165, 0)], rotation=(pi / 2, 0, 0),
                     position=(*on_front(920, 100), 0.08), material=material("#0b1824", roughness=0.3))
    knob = lathe([(0, 0.24), (0.15, 0.24), (0.18, 0.21), (0.2, 0.02), (0.27, 0.0), (0.27, -0.02)], rotation=(pi / 2, 0, 0),
                 position=(*on_front(1567, 800), 0.09), material=material("#0b1824", roughness=0.28))
    mark = cuboid(0.024, 0.13, 0.02, position=(*on_front(1567, 792), 0.325), material=material(LETTER, roughness=0.6))
    screws = [group(lathe([(0, 0.035), (0.05, 0.035), (0.065, 0.015), (0.065, 0)], rotation=(pi / 2, 0, 0),
                          material=material("#7d8c93", metallic=1, roughness=0.35)),
                    cuboid(0.1, 0.014, 0.01, position=(0, 0, 0.034), material=dark), rotation=(0, 0, turn),
                    position=(*on_front(across, down), 0.08))
              for across, down, turn in ((172, 102, 0.3), (1634, 102, 1.1), (172, 882, 2.0), (1634, 882, 0.7))]
    handle = model(tube(curve([(7.7, 0.55, 0), (8.12, 0.52, 0), (8.2, 0.4, 0), (8.2, -0.36, 0), (8.12, -0.48, 0), (7.7, -0.5, 0)],
                              tension=0.55), 0.075), position=(0, 0, -0.45), material=material("#0b1824", roughness=0.35))
    return group(
        model(shell, material=cream), model(plate, material=navy), model(hood, material=material(NAVY, roughness=0.42)),
        cuboid(1.0, 3.6, 0.02, position=(SLOTS[0][0], SLOTS[8][1], -0.5), material=dark),
        model(glass, position=(*SCREEN, 0), material=face), fastener, knob, mark, *screws, handle,
        printed(draw_name, 1.9, 0.44, 0.09, on_front(1522, 862), metallic=0.4))


# The keyboard, seen in plan: x across, y away from who types, z up from its deck.

DECK_SIZE = 11.84, 3.5
KEY, GAP = 0.445, 0.49
BALL = (4.15, 0.24)


def caps():
    """Every key as its middle, its width, what is on it and its colour."""
    for row, (letters, inset) in enumerate(ROWS_OF_KEYS):
        for column, letter in enumerate(letters):
            yield (-5.27 + (inset + 49 * column) / 100, 1.08 - row * GAP, KEY, letter, ALPHA if letter.isalnum() else BETA)
    yield -2.2, 1.08 - 4 * GAP, 2.81, "", BETA


KEYS = list(caps())


def well(room=0.06):
    """The opening in the deck, which steps in and out with the rows of the keys."""
    left, right = [], []
    for row in range(5):
        y = 1.08 - row * GAP
        these = [(x - width / 2 - room, x + width / 2 + room) for x, up, width, *_ in KEYS if abs(up - y) < 0.1]
        top, foot = y + GAP / 2 + (0.04 if row == 0 else 0), y - GAP / 2 - (0.04 if row == 4 else 0)
        left += [(these[0][0], top), (these[0][0], foot)]
        right += [(these[-1][1], top), (these[-1][1], foot)]
    return left + right[::-1]


def cap(width, lean):
    """A sculptured key: tall, narrower at the top and set back there, its top a shallow dish."""
    def dish(x, y):
        return 0.36 + lean * y + 0.05 * np.minimum(1, (y / 0.15) ** 2 + (0 if width > 1 else (x / 0.15) ** 2)) - 0.05

    top = width - 0.15
    return [(width, KEY, 0.05, 0), (width - 0.01, KEY - 0.01, 0.05, 0.06), (width - 0.1, 0.36, 0.06, 0.25, (0, 0.012)),
            (top + 0.012, 0.302, 0.07, lambda x, y: dish(x, y) - 0.02, (0, 0.02)), (top - 0.02, 0.27, 0.06, dish, (0, 0.02)),
            *((top * share if width < 1 else top - 0.3 * (1 - share), 0.27 * share, 0.06 * share, dish, (0, 0.02))
              for share in (0.75, 0.5, 0.25, 1e-4))]


def draw_caps(pen: Graphics):
    """The blues and the letters of the keys, seen from above. It is laid down over all of them at once."""
    pen.no_stroke()
    for x, y, width, _, color in KEYS:
        pen.fill(color)
        pen.rect(*in_plan(x - width / 2 - 0.02, y + KEY / 2 + 0.02), width * 100 + 4, KEY * 100 + 4)
    pen.no_fill()
    pen.stroke(LETTER)
    pen.stroke_width(1.15)
    pen.stroke_linecap("round")
    pen.stroke_linejoin("round")
    for x, y, _, letter, _ in KEYS:
        if letter:
            engrave(pen, letter, *in_plan(x, y + 0.045), 10.5)


def in_plan(x, y):
    return (x + DECK_SIZE[0] / 2) * 100, (DECK_SIZE[1] / 2 - y) * 100


def engrave(pen, words, x, y, tall):
    """Letters cut along their middle lines, about a point."""
    paths = [Path.from_svg(CUT[letter]) if letter != " " else None for letter in words]
    widths = [path.bounds()[2] if path else 3 for path in paths]
    left = -(sum(widths) + 2.6 * (len(words) - 1)) / 2
    with pen.state():
        pen.translate(x, y)
        pen.scale(tall / 10)
        for path, width in zip(paths, widths):
            if path:
                pen.path(path.transformed((1, 0, 0, 1, left, -5)))
            left += width + 2.6


def draw_wear(pen: Graphics):
    """How rough the keys are: fingers have polished the tops of those that are used most."""
    pen.fill("#8c8c8c")
    pen.no_stroke()
    pen.rect(0, 0, pen.width, pen.height)
    for x, y, width, letter, _ in KEYS:
        if not letter:
            continue
        used = 0.75 if letter == "3" else 0.5 if letter.isdigit() else 0.2
        at = in_plan(x, y + 0.02)
        polished = 0.25, 0.25, 0.25
        pen.fill(Gradient.radial(*at, 15, [((*polished, used), 0), ((*polished, used), 0.6), ((*polished, 0), 1)]))
        pen.rect(at[0] - width * 50, at[1] - 20, width * 100, 40)


def keyboard(time):
    cream, navy = material(CREAM, roughness=0.38), painted(DECK, DECK_SIZE, 0.22, roughness=0.42)
    tray = loft([(12.3, 3.96, 0.24, -0.42), (12.42, 4.08, 0.3, -0.3), (12.4, 4.06, 0.29, 0.02), (12.32, 3.98, 0.26, 0.09),
                 (12.18, 3.84, 0.22, 0.1), (12.0, 3.66, 0.2, 0.05), (11.9, 3.56, 0.2, -0.1)], 12.4, 4)
    outline = Path.rounded_rect(-DECK_SIZE[0] / 2, -DECK_SIZE[1] / 2, *DECK_SIZE, 0.16)
    outline.extend(Path.polygon([(x, -y) for x, y in well()]))
    outline.extend(Path.circle(BALL[0], -BALL[1], 0.6))
    deck = solids.extrude(outline, 0.1, bevel_size=0.03, fill_rule="evenodd")

    blues, wear = Graphics(DECK_SIZE[0] * 100, DECK_SIZE[1] * 100), Graphics(DECK_SIZE[0] * 100, DECK_SIZE[1] * 100)
    draw_caps(blues)
    draw_wear(wear)
    plastic = material(color_texture=texture(blues, density=3), roughness_texture=texture(wear), roughness=1, specular=0.5)
    keys = []
    for x, y, width, letter, _ in KEYS:
        row = round((1.08 - y) / GAP)
        body = loft(cap(width, (0.34, 0.24, 0.12, 0, 0)[row]), *DECK_SIZE, at=(x, y), corner=5, side=6)
        down = computed(lambda: -0.05 - 0.17 * pressed(time())) if letter == str(OPENED + 1) else -0.05
        keys.append(model(body, position=(0, 0, down), material=plastic))

    socket = torus(0.63, 0.075, rotation=(pi / 2, 0, 0), position=(*BALL, 0.05), material=material(BETA, roughness=0.35))
    ball = sphere(0.535, position=(*BALL, 0.14), material=material(color_texture=marbled(), roughness=0.08, clearcoat=1,
                                                                   clearcoat_roughness=0.02))
    ball.quaternion = computed(lambda: rolled(time()))
    buttons = []
    for x, words, goes in ((BALL[0] - 0.68, "ENTER", COUNTS[1]), (BALL[0] + 0.68, "RETURN", None)):
        at = x, BALL[1] - 1.24
        high = 0.05 if goes is None else computed(
            lambda goes=goes: 0.05 - 0.06 * ramp(time(), goes - 0.12, goes) * (1 - ramp(time(), goes + 0.15, goes + 0.4)))
        buttons.append(group(
            model(loft([(1.06, 0.38, 0.06, 0), (1.04, 0.36, 0.06, 0.1), (0.98, 0.3, 0.05, 0.14), (0.8, 0.1, 0.03, 0.135),
                        (1e-4, 1e-4, 1e-5, 0.135)]), material=material(BETA, roughness=0.42)),
            printed(partial(draw_label, words=words), 0.9, 0.26, 0.142, (0, 0)), position=(*at, high)))
    return group(
        model(tray, material=cream), model(deck, material=navy),
        plane(11.8, 3.4, position=(0, 0, -0.1), material=material("#071019", roughness=0.6)),
        *keys, socket, ball, *buttons,
        rotation=(radians(-90 + 9), 0, 0), position=(0, 0.78, 5.1), scale=0.93)


def draw_label(pen, words):
    pen.no_fill()
    pen.stroke(LETTER)
    pen.stroke_width(1.2)
    pen.stroke_linecap("round")
    engrave(pen, words, pen.width / 2, pen.height / 2, 9.5)


def pressed(time):
    return ramp(time, KEYED[0], KEYED[0] + 0.12) * (1 - ramp(time, KEYED[1] - 0.05, KEYED[1] + 0.15))


def marbled():
    """The ball is cast of two resins that were not quite stirred, so that it can be seen to turn."""
    return texture(shader("""
        fn shade(uv: vec2<f32>) -> vec4<f32> {
            let at = vec2<f32>(sin(uv.x * 6.2831853), cos(uv.x * 6.2831853)) * sin(uv.y * 3.14159) * 3.0 + uv.y * 5.0;
            let bend = at + 1.6 * vec2<f32>(noise(at * 0.9), noise(at * 0.9 + 7.0));
            let vein = 1.0 - abs(2.0 * noise(bend * 1.1) - 1.0);
            return vec4<f32>(mix(vec3<f32>(0.004, 0.012, 0.024), vec3<f32>(0.05, 0.19, 0.27), pow(vein, 7.0)), 1.0);
        }"""), 1024, 512)


# The room.


# Points along the edge of one lit panel of the ceiling, whose sides are bent on the sheet.
PANEL = np.concatenate([np.linspace(corner, after, 8)[:-1] for corner, after in pairwise(
    [(-0.4, -0.44), (0.4, -0.44), (0.4, 0.44), (-0.4, 0.44), (-0.4, -0.44)])]).T


def room() -> Graphics:
    """What is round the desk: white walls, a ceiling that is all lit panels, a green carpet."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#8d918d", 0), ("#a9ada8", 0.4), ("#a3a8a2", 0.54), ("#6d746c", 0.58),
                                            ("#626b61", 1)]))
    pen.rect(0, 0, 1024, 512)
    # The panels lie in rows on a flat ceiling, so toward the walls they come closer together.
    pen.fill("white")
    for near in range(-7, 7):
        for side in range(-7, 7):
            x, z = 1.6 * (side + 0.5 + PANEL[0]), 1.6 * (near + 0.5 + PANEL[1])
            round_about = np.unwrap(np.arctan2(x, -z)) / tau + 0.5
            down = np.arctan2(np.hypot(x, z), 1.7) / pi
            for turn in (-1, 0, 1):  # what is straight behind lies on both edges of the sheet
                pen.polygon(np.column_stack([(round_about + turn) * 1024, down * 512]))
    return pen


TILT, PITCH_DOWN, FAR = radians(13), radians(19), 34


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=4.6, duration=LOOP,
        tags=("Studies/Television", "Interfaces/Television", "Typography/Monospace", "Materials/Plastic"))
def severance_macrodata():
    clock = use_time()
    time = computed(lambda: clock() % LOOP)
    still = rules()

    def draw_page(pen: Graphics):
        now = time()
        tempers, bins, done, tally = ledger(now)
        slab(pen, 0, 0, ACROSS, DOWN, 0)
        draw_grid(pen, now)
        draw_field(pen, now)
        slab(pen, 0, 584, ACROSS, 126, 0)
        pen.draw(still)
        draw_header(pen, now, done, tally)
        draw_bins(pen, now, tempers, bins)
        draw_pointer(pen, now)

    page = Tree(ACROSS, DOWN)
    page.render(canvas(draw_page, width=ACROSS, height=DOWN))
    beam = shader(TUBE, page, lines=LINES)
    power = computed(lambda: ramp(time(), -0.2, 0.3) - 0.5 * ramp(time(), *DIMS) - 0.5 * ramp(time(), LOOP - 0.25, LOOP))
    # The page stands inside the glass, whose corners are round, with a margin the beam does not reach.
    light = computed(lambda: shader(LIGHT, beam, beam.blurred(1.7), beam.blurred(9), lines=LINES, inks=PHOSPHOR,
                                    power=power()))
    lit = computed(lambda: texture(light(), ACROSS, DOWN, density=2))
    face = material("#02060a", roughness=0.05, specular=0.6, emissive="white", emissive_texture=lit, emissive_strength=1.1)

    head = group(monitor(face), position=(0.0, 5.02, 0), rotation=(-TILT, 0, 0))
    stand = material("#0f2130", roughness=0.45)
    base = [model(loft([(5.2, 3.0, 0.5, 0), (5.2, 3.0, 0.5, 0.1), (5.05, 2.85, 0.45, 0.17), (1e-4, 1e-4, 1e-5, 0.17)]),
                  material=stand, rotation=(-pi / 2, 0, 0), position=(0.2, 0, -1.6)),
            cuboid(2.6, 1.6, 1.8, radius=0.2, position=(0.2, 0.7, -1.7), material=stand)]
    around = environment(room(), intensity=1000)
    target = (0, 4.1, 2)
    glow = computed(lambda: lumens(2400, 1, width=10.5, height=6.5) * power())
    return box(scene(
        head, base, keyboard(time),
        cuboid(60, 0.7, 20, radius=0.16, position=(0, -0.35, -2.35), material=material(DESK, roughness=0.5)),
        plane(90, 40, rotation=(-pi / 2, 0, 0), position=(0, -9, 10), material=material(CARPET, roughness=1)),
        cuboid(60, 3.2, 0.5, radius=0.12, position=(0, 1.6, -9.2), material=material(FELT, roughness=0.95)),
        plane(120, 60, position=(0, 10, -40), material=material(WALL, roughness=0.9)),
        rect_light((0, 16, 1.5), (0, 0, 2.4), width=16, height=8, color="#fffdf4", shadows=True,
                   intensity=lumens(3000, 16, width=16, height=8)),
        group(rect_light((*SCREEN, -0.7), (*SCREEN, 5), width=10.4, height=6.4, color="#4fc6ea", intensity=glow),
              position=(0, 5.02, 0), rotation=(-TILT, 0, 0)),
        camera((0, target[1] + FAR * sin(PITCH_DOWN), target[2] + FAR * cos(PITCH_DOWN)), target, fov=2 * atan(6.4 / FAR)),
        environment=around, background="#dfe5dc", tonemap="neutral", samples=4, position="absolute", inset=0),
        background=WALL)
