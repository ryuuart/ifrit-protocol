"""Routes between two anchors: one pair of boxes, and six ways to run a wire between them.

The boxes stand at the same two places in every field, so the route is all
that differs. The large field lays the six over one another on the units
they are given in, and beside it stands how long each is and how many
times the chord that is. The first row then takes them one by one: straight,
by a run down the middle and by an arc. The second turns once, its corner
rounded or cut at 45 degrees, and last follows a run of stops along a leg
at 45 degrees. In red is the setting a route is there for, drawn to its
measure, and under each stand three others of the same. Every wire runs
from the middle of one box to the middle of the other, over both. Nothing
moves.

EDIT THESE FIRST
  SOURCE, TARGET — the middles of the two boxes, as rectangles of no size.
  GAP — how far from those middles a wire begins and ends.
  BEND — how far the arc is bowed, as a share of its length.
  RADIUS — the corner radius of the rounded turn.
  CHAMFER — how much of each run the cut corner takes.
"""

from math import dist, sqrt
from typing import NamedTuple

from sigil import Path, kit, route, sketch
from sigil.elements import Tree, box, rule
from sigil.plot import Layer, axis, dimension, dots, label, path, plot, rules

SOURCE, TARGET = (49, 40, 0, 0), (279, 150, 0, 0)
GAP = 4
BEND = -0.26
RADIUS = 12
CHAMFER = 14

(LEFT, HIGH, *_), (RIGHT, LOW, *_) = SOURCE, TARGET


# The routes.


def wire(**settings):
    """A wire from one box to the other, as its settings have it go."""
    return route.wire(SOURCE, TARGET, **settings)


def bent(chamfer):
    """A run down first and then across, the corner cut."""
    return route.through([(LEFT, HIGH + GAP), (LEFT, LOW - chamfer), (LEFT + chamfer, LOW), (RIGHT - GAP, LOW)])


def octilinear(stops):
    """A run through some stops at 45 degrees and straight on."""
    return route.through(stops, kind="octilinear", corner_radius=8)


def threaded(*between):
    """Two stops, each a gap in from the middle of its box and to a tenth of a unit, and any others between them."""
    left, top, width, height = wire(kind="straight", gap=GAP).bounds()
    return [(round(left, 1), round(top, 1)), *between, (round(left + width, 1), round(top + height, 1))]


# What stands beside each: its setting in red, drawn to its measure, and three others of the same.

INK, RED, PAPER = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.background
SAID = dict(color=RED, font_size=13, font_weight=700)
MIDDLE = x, y = (LEFT + RIGHT) / 2, (HIGH + LOW) / 2
FAR = x + BEND * (LOW - HIGH), y - BEND * (RIGHT - LEFT)  # the middle of the arc
STOPS, THIRD, FOURTH = threaded(), (x, HIGH + 20), (RIGHT - 40, LOW - 20)
LEG = octilinear(STOPS).bounds()[3]


class Way(NamedTuple):
    """One route, the call that made it with the word that matters there, its measure, and others with what is said of each."""

    label: str
    caption: str
    line: Path
    code: str
    marked: str
    measure: list[Layer]
    others: list[tuple[dict, Path, tuple]]


def written(settings):
    """Settings as they stand in a call."""
    return ", ".join(f'{name}="{value}"' if isinstance(value, str) else f"{name}={value}" for name, value in settings.items())


def wired(label, caption, marked, measure, others, **settings):
    """A way made by one call of route.wire, and others that differ from it by a setting."""
    return Way(label, caption, wire(**settings), f"route.wire(source, target, {written(settings)})", marked, measure,
               [({"code": written(other)}, wire(**{**settings, **other}), ()) for other in others])


def squared(length, start, corner, end, *said):
    """The two sides that a slant is the long side of, in one line, and how long each is where it is said."""
    return [path(Path.polygon([start, corner, end], closed=False), stroke=RED, stroke_width=2, shape_rendering="crisp-edges"),
            [label(f"{length:.0f}", x, y, **placed, **SAID) for x, y, placed in said]]


CROSSINGS = [
    wired("Direct", f"A chord from middle to middle, cut by a gap of {GAP} units round each.", "gap",
          [[path(Path.rect(x - GAP, y - GAP, 2 * GAP, 2 * GAP), stroke=RED),
            path(Path.line(x, y + way * GAP, x, y + way * 24), stroke=RED), label(GAP, x, y + way * 32, **SAID)]
           for x, y, way in ((LEFT, HIGH, 1), (RIGHT, LOW, -1))],
          [{"gap": 0}, {"gap": 33}, {"gap": 60}], kind="straight", gap=GAP),
    wired("Orthogonal", f"The {RIGHT - LEFT - 2 * GAP} units across are split in half by a vertical run.", '"elbow"',
          [dimension(f"{end - start:g}", (start, y), (end, y), **SAID) for start, end in ((LEFT + GAP, x), (x, RIGHT - GAP))],
          [{"source_side": "bottom"}, {"source_side": "left"}, {"target_side": "right"}], kind="elbow", gap=GAP),
    wired("Curved", f"Bowed by {abs(BEND):.0%} of the {dist((LEFT, HIGH), (RIGHT, LOW)):.0f} units from middle to middle.", "bend",
          [path(Path.line(LEFT, HIGH, RIGHT, LOW), stroke=RED), dimension(f"{dist(MIDDLE, FAR):.0f}", MIDDLE, FAR, **SAID)],
          [{"bend": -0.1}, {"bend": 0.1}, {"bend": 0.26}], kind="arc", bend=BEND, gap=GAP),
]
TURNS = [
    wired("Round an L", "Across first, and the corner rounded at the target's column.", "corner_radius",
          [path(Path.circle(RIGHT - RADIUS, HIGH + RADIUS, RADIUS), stroke=RED),
           path(Path.line(RIGHT - RADIUS, HIGH + RADIUS, RIGHT - RADIUS * (1 - sqrt(0.5)), HIGH + RADIUS * (1 - sqrt(0.5))), stroke=RED),
           label(RADIUS, RIGHT - 2 * RADIUS, HIGH + RADIUS, text_align="right", offset=(-8, 6), **SAID)],
          [{"corner_radius": radius} for radius in (0, 40, 100)],
          source_side="right", target_side="top", corner_radius=RADIUS, gap=GAP),
    Way("Chamfer an L", f"Down first, and the corner cut at 45°, {CHAMFER} units off each run.", bent(CHAMFER),
        f"points = bent(chamfer={CHAMFER})\nroute.through(points)", "chamfer",
        squared(CHAMFER, (LEFT, LOW - CHAMFER), (LEFT, LOW), (LEFT + CHAMFER, LOW),
                (LEFT, LOW - CHAMFER / 2, dict(text_align="right", offset=(-8, 0))),
                (LEFT + CHAMFER / 2, LOW, dict(text_baseline="top", offset=(0, 7)))),
        [({"code": f"chamfer={cut}"}, bent(cut), ()) for cut in (0, 40, 100)]),
    Way("Follow an anchor run", "A leg at 45° until it is level with the next stop, and straight on from there.", octilinear(STOPS),
        f"stops = {STOPS}\n".replace(".0,", ",") + 'route.through(stops, kind="octilinear", corner_radius=8)', '"octilinear"',
        squared(LEG, STOPS[0], (STOPS[0][0] + LEG, STOPS[0][1]), (STOPS[0][0] + LEG, STOPS[1][1]),
                (STOPS[0][0] + LEG * 0.6, STOPS[0][1], dict(text_baseline="bottom", offset=(0, -3))),
                (STOPS[0][0] + LEG, STOPS[0][1] + LEG / 2, dict(text_align="left", offset=(8, 0)))),
        [({"code": "stops[::-1]"}, octilinear(STOPS[::-1]), ()),
         ({"caption": "Through ({:g}, {:g})".format(*THIRD)}, octilinear(threaded(THIRD)), (THIRD,)),
         ({"caption": "And ({:g}, {:g}) too".format(*FOURTH)}, octilinear(threaded(THIRD, FOURTH)), (THIRD, FOURTH))]),
]
WAYS = [*CROSSINGS, *TURNS]
CHORD = WAYS[0].line.length()
TAGGED = (0.72, 0.4, 0.55, 0.75, 0.2, 0.3)  # how far along each its number stands, over the others
SHARED = [("2  4", 120, HIGH), ("2  5  6", 210, LOW - 1)]  # where several run in one line, or too close to tell apart


# The sheet.


def field(*layers, named=True, under=(), font_size=10, **declared):
    """The two boxes, by name where there is room, with layers over them, on the units the wires are given in."""
    half, tall = 33, 14
    boxes = [(path(Path.rect(x - half, y - tall, 2 * half, 2 * tall), fill=PAPER),
              named and label(name, x + side * half, y + side * tall, text_align="left" if side < 0 else "right",
                              text_baseline="top" if side < 0 else "bottom", offset=(-7 * side, -4 * side), font_size=font_size))
             for name, (x, y, *_), side in (("source", SOURCE, -1), ("target", TARGET, 1))]
    return kit.well(plot(under, boxes, *layers, view_box=(0, 6, 328, 170)), place="stretch", font_size=11, **declared)


def specimen(index, way):
    """A way with its measure, the call that made it, and three others that differ from it by a setting."""
    return box(
        kit.figure(field(path(way.line, stroke_width=3), way.measure, height=230),
                   kit.listing(way.code, marked=way.marked, classes="call"), index=index, label=way.label, caption=way.caption),
        kit.comparison((kit.figure(field(path(line, stroke_width=2), dots(stops, radius=3.5, fill=RED), named=False, height=70), **differs)
                        for differs, line, stops in way.others), gap=14),
        gap=12, min_width=0)


def together():
    """The six over one another, on the units they are given in, the chord in red."""
    ground, tens = kit.PALETTE.cell, dict(line=False, tick_size=0, tick_padding=0, background=kit.PALETTE.cell, padding=(0, 16))
    tag = dict(background=INK, color=PAPER, padding=(2, 5), font_size=10.5, font_weight=700)
    return field(
        [path(way.line, stroke=RED if way is WAYS[0] else INK, stroke_width=6 if way is WAYS[0] else 2.5) for way in reversed(WAYS)],
        [label(index, *way.line.point_at_length(share * way.line.length())[:2], **tag)
         for index, (way, share) in enumerate(zip(WAYS, TAGGED), 1)],
        [label(numbers, x, y, **tag) for numbers, x, y in SHARED],
        under=[rules(x=range(10, 328, 10), y=range(10, 176, 10), stroke=kit.PALETTE.rule),
               rules(x=range(50, 328, 50), y=range(50, 176, 50), stroke=kit.PALETTE.sky),
               rules(y=176, stroke=ground, stroke_width=18),
               axis("x", at=169, ticks=range(50, 328, 50), **tens), axis("y", at=13.5, ticks=range(50, 176, 50), **tens)],
        height=468, font_size=12)


def lengths():
    """What each way is made of and how long it is, with a bar of that."""
    longest = max(way.line.length() for way in WAYS)
    rows = []
    for index, way in enumerate(WAYS, 1):
        length, made = way.line.length(), [name for name, _ in way.line.segments()]
        bar = kit.meter(length / longest, bar=RED if index == 1 else INK, track=False)
        rows.append((box(kit.tag(index, way.label), bar, gap=7), made.count("L"), len(made) - 1 - made.count("L"),
                     f"{length:.0f}", f"{length / CHORD:.2f}"))
    return kit.table(rows, heads=("All six", "straight", "curved", "units", "× chord"), marked=0)


@sketch(size=(1440, 1636))
class RoutersStraight:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=[
            kit.STYLESHEET, rule(".call", font_size=11, line_height=1.3, white_space="pre-wrap")])
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Six wires, one pair of boxes", together(), note="On the units they are given in, the chord in red.",
                            code=f"source, target = {SOURCE}, {TARGET}"),
                kit.section("How long the chord is", kit.numeral(
                                f"{CHORD:.0f}", "units", font_size=196,
                                caption="the shortest of the six, by which the others are measured"),
                            lengths(), code="line.length()"),
                spans=(8, 4)),
            kit.section("A connector between two rectangles", kit.comparison(specimen(*each) for each in enumerate(CROSSINGS, 1)),
                        note="Identical endpoints, three ways to cross the gap."),
            kit.section("Control the turn", kit.comparison(specimen(*each) for each in enumerate(TURNS, 4)),
                        note="A corner belongs to the route, not the node."),
            title="Routes between two anchors",
            subtitle="Hold the endpoints still and change the path between them. In red, what each route goes by.",
            footer="A wire between two nodes consumes their two endpoint rectangles. "
                   "A wire along a run consumes every stop in it.",
        ))

    def draw(self):
        return self.tree
