"""Which way is up: one line three times, with its up carried, upright and banked, and how far each is rolled all the way round."""

import numpy as np

from sigil import Graphics, kit
from sigil.elements import canvas
from sigil.world import camera

from along_a_curve.hero import LIT_FROM, ground, lit
from along_a_curve.look import PALETTE, pen, shown, triads, words
from along_a_curve.ride import AHEAD, AT, COUNT, ENDS, LENGTH, RUNS, STARTS, STEP, felt, lean, reading, rolled, turned_past
from along_a_curve.track import columns, track

EYE = {"position": (-31, 15, 54), "target": (-12.4, 7.8, 2), "fov": "31deg"}
STATIONS = np.linspace(66, 172, 14)
SAID = {
    "Carried": ("curves.curve(points, closed=True)", "It turns about the line only as the line bends. It never flips, and it remembers each bend it has been through: "
                "the first turn has left it on its side, and there it goes into the loop."),
    "Upright": ("curves.curve(points, closed=True, upright=True)", "It is the vertical, made square to the line. Where the line is vertical there is none, and the track wrings itself half round to the other side, twice."),
    "Banked": ("Run(points, ups)", "It is the way a rider is pushed. No word of a curve says it, so this sketch brings an up for each point, and makes the rails of tubes beside the line."),
}


def view(name):
    run = RUNS[name]
    return shown(lit(*track(run), *columns(run), *ground(), triads([run.place(at) for at in STATIONS]), camera(**EYE), turned=LIT_FROM), 400)


def pictures():
    return kit.comparison(kit.figure(view(name), label=name, code=code, caption=said) for name, (code, said) in SAID.items())


ROW, GRAPH = 34, 250                    # how high a row of the comb is, and the graph under it
LEFT = 74
STEEP = np.abs(AHEAD[:, 1]) > .97       # where the line is within 14 degrees of the vertical
LINES = {"Carried": (PALETTE.sky, 2.0), "Upright": (PALETTE.foreground, 1.4), "Banked": (PALETTE.warm, 2.6)}
TURNED = {name: turned_past(name) for name in LINES}
MOST, LEAST = 30, -420                  # the degrees the graph is drawn between


def turning_over():
    """Where the upright line turns half round: the middle of each stretch over which it rolls faster than 30 degrees a metre."""
    fast = np.flatnonzero(np.abs(np.diff(TURNED["Upright"])) / STEP > 30)
    return [float(AT[part].mean()) for part in np.split(fast, np.flatnonzero(np.diff(fast) > 5) + 1)]


def rolling(graphics: Graphics):
    """How far each is rolled past the carried one, against how far it is along the line, under a comb of 64 ticks that stand as the track does."""
    wide = graphics.width - LEFT
    across = lambda at: LEFT + at / LENGTH * wide
    top = 3 * ROW + 30
    down = lambda angle: top + (MOST - angle) / (MOST - LEAST) * GRAPH
    for name in STARTS:
        x = across(STARTS[name])
        pen(graphics, PALETTE.rule)
        graphics.line(x, 0, x, top + GRAPH)
        words(graphics, name, x + 5, top - 12, weight=600)
    # Where the line stands on end.
    graphics.no_stroke()
    graphics.fill(PALETTE.rose)
    for at in np.flatnonzero(STEEP):
        graphics.rect(across(AT[at]), 0, STEP / LENGTH * wide + .5, top + GRAPH)
    for angle in range(-360, 1, 90):
        pen(graphics, PALETTE.foreground if angle == 0 else PALETTE.rule)
        graphics.line(LEFT, down(angle), graphics.width, down(angle))
        words(graphics, f"{angle}°".replace("-", "−"), LEFT - 8, down(angle) + 4, color=PALETTE.ash, align="right")
    for row, (name, run) in enumerate(RUNS.items()):
        leans, (color, width) = lean(run.ups), LINES[name]
        middle = ROW * (row + .5)
        words(graphics, name, 0, middle + 4, color=color if name == "Banked" else PALETTE.foreground, weight=600)
        pen(graphics, color, 2)
        for at in np.linspace(0, COUNT, 64, endpoint=False).astype(int):
            x, turn = across(AT[at] + .5 * LENGTH / 64), np.radians(leans[at])
            right, up = np.sin(turn), np.cos(turn)
            graphics.line(x - 11 * right, middle + 11 * up, x + 11 * right, middle - 11 * up)
            graphics.push()
            graphics.no_stroke()
            graphics.fill(color)
            graphics.circle(x + 11 * right, middle - 11 * up, 2.4)
            graphics.pop()
        pen(graphics, color, width)
        graphics.begin_shape()
        for at, angle in zip(AT, TURNED[name]):
            graphics.vertex(across(at), down(angle))
        graphics.end_shape()
    # A name at the end of each line, over it, and the half turns of the upright one.
    for name, at in (("Carried", 248), ("Upright", 300), ("Banked", 262)):
        words(graphics, name, across(at), down(reading(TURNED[name], at)) - 9, color=LINES[name][0], weight=600)
    for at in turning_over():
        x = across(at)
        graphics.no_stroke()
        graphics.fill(PALETTE.warm)
        graphics.triangle(x - 6, ROW - 1, x + 6, ROW - 1, x, ROW + 7)
        words(graphics, "half round", x + 10, down(reading(TURNED["Upright"], at)) + 4, color=PALETTE.warm, weight=600)
    for at in range(0, int(LENGTH), 50):
        words(graphics, f"{at} m", across(at) + 5, top + GRAPH + 15, color=PALETTE.ash)


def chart():
    return canvas(rolling, height=3 * ROW + 30 + GRAPH + 22)


def measured():
    """What each does to whoever rides it."""
    rows = []
    for name, run in RUNS.items():
        side = np.abs(felt(run.ups)[1])
        rows.append((name, f"{side.max():.1f} g", f"{(side > 1).sum() * STEP:.0f} m", f"{np.abs(rolled(run.ups)).max():.1f}°"))
    return kit.table(rows, heads=("", "worst push to a side", "with more than 1 g to a side", "most roll in a metre"), marked=2)


def pushed():
    """What pushes to a side, for each, all the way round."""
    many = [*range(0, len(AT), 4), len(AT) - 1]
    sides = {name: np.abs(felt(run.ups)[1]) for name, run in RUNS.items()}
    return kit.chart({name: [(float(AT[at]), float(side[at])) for at in many] for name, side in ((name, sides[name]) for name in ("Upright", "Carried", "Banked"))}, marked="Banked", names_at={"Carried": 135, "Upright": 280},
                     x_ticks={0: "0", 100: "100", 200: "200", 300: "300 m"}, y_ticks=(0, 2, 4), height=165)


def in_the_round(name="Upright") -> float:
    """The worst push to a side in the helix, in g."""
    within = (AT > STARTS["Helix"]) & (AT < ENDS["Helix"])
    return float(np.abs(felt(RUNS[name].ups)[1])[within].max())
