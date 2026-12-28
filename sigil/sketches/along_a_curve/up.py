"""Which way is up: one line three times, with its up carried, upright and banked, and how far each leans all the way round."""

import numpy as np

from sigil import Graphics, kit
from sigil.elements import canvas
from sigil.world import camera

from along_a_curve.hero import ground, lit
from along_a_curve.look import PALETTE, pen, shown, triads, words
from along_a_curve.ride import AHEAD, AT, COUNT, ENDS, LENGTH, RUNS, STARTS, STEP, felt, lean, rolled
from along_a_curve.track import columns, track

EYE = {"position": (-25, 15, 54), "target": (-6.6, 7.8, 2), "fov": "31deg"}
STATIONS = np.linspace(70, 176, 14)
SAID = {
    "Carried": ("curves.curve(points, closed=True)", "It turns about the line only as the line bends. It never flips, and it remembers each bend it has been through: "
                "the first turn has left it on its side, and there it goes into the loop."),
    "Upright": ("curves.curve(points, closed=True, upright=True)", "It is the vertical, made square to the line. Where the line is vertical there is none, and the track wrings itself half round to the other side, twice."),
    "Banked": ("Run(points, ups)", "It is the way a rider is pushed. No word of a curve says it, so this sketch brings an up for each point, and makes the rails of tubes beside the line."),
}


def view(name):
    run = RUNS[name]
    return shown(lit(*track(run), *columns(run), *ground(), triads([run.place(at) for at in STATIONS]), camera(**EYE)), 400)


def pictures():
    return kit.comparison(kit.figure(view(name), label=name, code=code, caption=said) for name, (code, said) in SAID.items())


ROW, GRAPH = 34, 250                    # how high a row of the comb is, and the graph under it
LEFT = 74
STEEP = np.abs(AHEAD[:, 1]) > .97       # where the line is within 14 degrees of the vertical
LINES = {"Carried": (PALETTE.sky, 2.0), "Upright": (PALETTE.foreground, 1.4), "Banked": (PALETTE.warm, 2.6)}


def leaning(graphics: Graphics):
    """The lean of all three against how far it is along the line, under a comb of 64 ticks that stand as the track does."""
    wide = graphics.width - LEFT
    across = lambda at: LEFT + at / LENGTH * wide
    top = 3 * ROW + 30
    down = lambda angle: top + (180 - angle) / 360 * GRAPH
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
    for angle in (-180, -90, 0, 90, 180):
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
        # A lean of 180 degrees is one of -180, so the line is parted where it goes over that edge.
        parts = np.split(np.arange(COUNT), np.flatnonzero(np.abs(np.diff(leans)) > 180) + 1)
        for part in parts:
            graphics.begin_shape()
            graphics.no_fill()
            for at in part:
                graphics.vertex(across(AT[at]), down(leans[at]))
            graphics.end_shape()
    for at in range(0, int(LENGTH), 50):
        words(graphics, f"{at} m", across(at) + 5, top + GRAPH + 15, color=PALETTE.ash)


def chart():
    return canvas(leaning, height=3 * ROW + 30 + GRAPH + 22)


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
    return kit.chart({name: [(float(AT[at]), float(side[at])) for at in many] for name, side in ((name, sides[name]) for name in ("Upright", "Carried", "Banked"))}, marked="Banked", names_at={"Carried": 126, "Upright": 285},
                     x_ticks={0: "0", 100: "100", 200: "200", 300: "300 m"}, y_ticks=(0, 2, 4), height=165)


def in_the_round(name="Upright") -> float:
    """The worst push to a side in the helix, in g."""
    within = (AT > STARTS["Helix"]) & (AT < ENDS["Helix"])
    return float(np.abs(felt(RUNS[name].ups)[1])[within].max())
