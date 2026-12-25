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

from math import dist
from typing import NamedTuple

from sigil import Path, kit, route, sketch
from sigil.elements import Tree, box, rule, text

SOURCE, TARGET = (49, 40, 0, 0), (279, 150, 0, 0)
GAP = 4
BEND = -0.26
RADIUS = 12
CHAMFER = 14

HALF_WIDTH, HALF_HEIGHT = 33, 14  # of a box
WIDE, TOP = 328, 6  # the units a field is across, and the first it shows from above
LARGE, SMALL = 900 / WIDE, 440 / WIDE  # px to a unit in the large field, eight columns wide, and in one of three

INK, RED, FAINT, HAIR, PAPER = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.sky, kit.PALETTE.rule, kit.PALETTE.background
(LEFT, HIGH, *_), (RIGHT, LOW, *_) = SOURCE, TARGET
CENTER = (LEFT + RIGHT) / 2, (HIGH + LOW) / 2


def bent(chamfer):
    """The points of a run down first and then across, the corner cut."""
    return [(LEFT, HIGH + GAP), (LEFT, LOW - chamfer), (LEFT + chamfer, LOW), (RIGHT - GAP, LOW)]


def threaded(*between):
    """Two stops, each a gap in from the middle of its box and to a tenth of a unit, and any others between them."""
    left, top, width, height = route.wire(SOURCE, TARGET, kind="straight", gap=GAP).bounds()
    return [(round(left, 1), round(top, 1)), *between, (round(left + width, 1), round(top + height, 1))]


def octilinear(stops):
    """A run through some stops at 45 degrees and straight on."""
    return route.through(stops, kind="octilinear", corner_radius=8)


class Way(NamedTuple):
    """One route: its name, the call that makes it with the words that matter there, and what is drawn beside it."""

    label: str
    caption: str
    line: Path
    code: str
    marked: str
    #: The lines of its measure, its numbers, each with where it stands and how it is ranged there, and the
    #: lengths in it, each with the two points it runs between.
    measure: tuple[list[Path], list[tuple], list[tuple]]
    #: Three others: what differs, as code or in words, the line it makes, and the stops it has more.
    others: list[tuple]


def said(settings):
    """Settings as they are written in a call."""
    return ", ".join(f'{name}="{value}"' if isinstance(value, str) else f"{name}={value}" for name, value in settings.items())


def wired(label, caption, marked, measure, others, **settings):
    """A way made by one call of route.wire, and others that differ from it by a setting."""
    return Way(label, caption, route.wire(SOURCE, TARGET, **settings), f"route.wire(source, target, {said(settings)})", marked,
               measure, [({"code": said(other)}, route.wire(SOURCE, TARGET, **{**settings, **other}), ()) for other in others])


def from_the_middle():
    """The square a wire begins outside of, round the middle of each box."""
    return ([Path.rect(x - GAP, y - GAP, 2 * GAP, 2 * GAP) for x, y, *_ in (SOURCE, TARGET)]
            + [Path.line(LEFT, HIGH + GAP, LEFT, HIGH + 24), Path.line(RIGHT, LOW - GAP, RIGHT, LOW - 24)],
            [(f"{GAP}", LEFT, HIGH + 32, "center"), (f"{GAP}", RIGHT, LOW - 32, "center")], [])


def halves():
    """How far it runs across before its turn and after."""
    turn, y = CENTER
    return [], [], [(f"{end - start:g}", (start, y), (end, y)) for start, end in ((LEFT + GAP, turn), (turn, RIGHT - GAP))]


def bow():
    """The chord, and how far from its middle the arc passes."""
    x, y = CENTER
    far = x + BEND * (LOW - HIGH), y - BEND * (RIGHT - LEFT)
    return [Path.line(LEFT, HIGH, RIGHT, LOW)], [], [(f"{dist(CENTER, far):.0f}", CENTER, far)]


def round_corner():
    """The circle the turn is a part of, and its radius."""
    x, y, reach = RIGHT - RADIUS, HIGH + RADIUS, RADIUS * 0.5 ** 0.5
    return [Path.circle(x, y, RADIUS), Path.line(x, y, x + reach, y - reach)], [(f"{RADIUS}", x - RADIUS - 6, y + 4, "right")], []


def cut_corner():
    """What the cut takes of each run."""
    return [Path.polygon([(LEFT, LOW - CHAMFER), (LEFT, LOW), (LEFT + CHAMFER, LOW)], closed=False)], [
        (f"{CHAMFER}", LEFT - 6, LOW - CHAMFER / 2, "right"), (f"{CHAMFER}", LEFT + CHAMFER / 2, LOW + 10, "center")], []


def level_leg(line):
    """As far across as down, until it is level with the next stop."""
    left, top, _, height = line.bounds()
    return [Path.polygon([(left, top), (left + height, top), (left + height, top + height)], closed=False)], [
        (f"{height:.0f}", left + height / 2 + 12, top - 8, "center"), (f"{height:.0f}", left + height + 6, top + height / 2, "left")], []


THIRD, FOURTH = (CENTER[0], HIGH + 20), (RIGHT - 40, LOW - 20)
CROSSINGS = [
    wired("Direct", f"A chord from middle to middle, cut by a gap of {GAP} units round each.", "gap",
          from_the_middle(), [{"gap": 0}, {"gap": 33}, {"gap": 60}], kind="straight", gap=GAP),
    wired("Orthogonal", f"The {RIGHT - LEFT - 2 * GAP} units across are split in half by a vertical run.", '"elbow"',
          halves(), [{"source_side": "bottom"}, {"source_side": "left"}, {"target_side": "right"}], kind="elbow", gap=GAP),
    wired("Curved", f"Bowed by {abs(BEND):.0%} of the {dist((LEFT, HIGH), (RIGHT, LOW)):.0f} units from middle to middle.", "bend",
          bow(), [{"bend": -0.1}, {"bend": 0.1}, {"bend": 0.26}], kind="arc", bend=BEND, gap=GAP),
]
TURNS = [
    wired("Round an L", "Across first, and the corner rounded at the target's column.", "corner_radius",
          round_corner(), [{"corner_radius": radius} for radius in (0, 40, 100)],
          source_side="right", target_side="top", corner_radius=RADIUS, gap=GAP),
    Way("Chamfer an L", f"Down first, and the corner cut at 45°, {CHAMFER} units off each run.", route.through(bent(CHAMFER)),
        f"points = bent(chamfer={CHAMFER})\nroute.through(points)", "chamfer",
        cut_corner(), [({"code": f"chamfer={cut}"}, route.through(bent(cut)), ()) for cut in (0, 40, 100)]),
    Way("Follow an anchor run", "A leg at 45° until it is level with the next stop, and straight on from there.",
        octilinear(threaded()), f"stops = [{', '.join(f'({x:g}, {y:g})' for x, y in threaded())}]\n"
        'route.through(stops, kind="octilinear", corner_radius=8)', '"octilinear"', level_leg(octilinear(threaded())),
        [({"code": "stops[::-1]"}, octilinear(threaded()[::-1]), ()),
         ({"caption": "Through ({:g}, {:g})".format(*THIRD)}, octilinear(threaded(THIRD)), (THIRD,)),
         ({"caption": "And ({:g}, {:g}) too".format(*FOURTH)}, octilinear(threaded(THIRD, FOURTH)), (THIRD, FOURTH))]),
]
WAYS = [*CROSSINGS, *TURNS]
CHORD = WAYS[0].line.length()
TAGGED = (0.72, 0.4, 0.55, 0.75, 0.2, 0.3)  # how far along each its number stands, over the others
SHARED = [("2  4", 120, HIGH), ("2  5  6", 210, LOW - 1)]  # where several run in one line, or too close to tell apart


def boxes(graphics, unit, named=False):
    """Turns the graphics to the units of the wires, and draws the two boxes, by name where there is room."""
    graphics.scale(unit)
    graphics.translate(0, -TOP)
    graphics.no_stroke()
    size, in_from, down_from = (10, 7, 8) if unit < 2 else (12, 8, 13)
    graphics.text_style(font_family=kit.SANS, font_size=size / unit)
    for name, (x, y, *_), side in (("source", SOURCE, -1), ("target", TARGET, 1)):
        graphics.fill(PAPER)
        graphics.rect(x - HALF_WIDTH, y - HALF_HEIGHT, 2 * HALF_WIDTH, 2 * HALF_HEIGHT)
        if named:
            graphics.fill(INK)
            graphics.text_align("left" if side < 0 else "right", "middle")
            graphics.text(name, x + side * (HALF_WIDTH - in_from / unit), y + side * (HALF_HEIGHT - down_from / unit))
    graphics.no_fill()


def drawn(line, width, measure=((), (), ()), stops=(), named=False):
    """The two boxes and a wire over them, with what of its measure is no length in red."""
    lines, words, _ = measure

    def draw(graphics):
        unit = graphics.width / WIDE
        boxes(graphics, unit, named)
        graphics.stroke(INK)
        graphics.stroke_width(width / unit)
        graphics.path(line)
        graphics.stroke(RED)
        graphics.stroke_width(1.5 / unit)
        for each in lines:
            graphics.path(each)
        graphics.no_stroke()
        graphics.fill(RED)
        for x, y in stops:
            graphics.circle(x, y, 3.5 / unit)
        graphics.text_style(font_size=13 / unit, font_weight=700)
        for number, x, y, side in words:
            graphics.text_align(side, "middle")
            graphics.text(number, x, y)
    return draw


def placed(x, y, unit):
    """Where a place in the units of the wires is in a field, in px."""
    return x * unit, (y - TOP) * unit


def specimen(index, way):
    """A way with its measure, the call that made it, and three others that differ from it by a setting."""
    *_, lengths = way.measure
    marks = [kit.dimension(words, start=placed(*start, SMALL), end=placed(*end, SMALL), color=RED, font_size=13, font_weight=700)
             for words, start, end in lengths]
    return box(
        kit.figure(kit.well(drawn(way.line, 3, way.measure, named=True), marks, height=230, position="relative"),
                   kit.listing(way.code, marked=way.marked, classes="call"), index=index, label=way.label, caption=way.caption),
        kit.comparison((kit.figure(kit.well(drawn(line, 2, stops=stops), height=70), **differs)
                        for differs, line, stops in way.others), gap=14),
        gap=12, min_width=0)


def together():
    """The six over one another, on the units they are given in, the chord in red."""
    def draw(graphics):
        foot = TOP + graphics.height / LARGE
        with graphics.state():
            graphics.scale(LARGE)
            graphics.translate(0, -TOP)
            graphics.stroke_width(1 / LARGE)
            for at in range(10, WIDE, 10):
                # A line that has a number ends at it.
                numbered = at % 50 == 0
                graphics.stroke(FAINT if numbered else HAIR)
                graphics.line(at, TOP, at, foot - 9 if numbered else foot)
                if at < foot:
                    graphics.line(13 if numbered else 0, at, WIDE, at)
        boxes(graphics, LARGE, named=True)
        for way in reversed(WAYS):
            graphics.stroke(RED if way is WAYS[0] else INK)
            graphics.stroke_width((6 if way is WAYS[0] else 2.5) / LARGE)
            graphics.path(way.line)

    def over(words, x, y, classes):
        """Words with their middle over a place."""
        left, top = placed(x, y, LARGE)
        return text(words, classes=classes, position="absolute", left=left, top=top)

    return kit.well(
        draw,
        (over(f"{at}", at, 172, "caption at") for at in range(50, WIDE, 50)),
        (over(f"{at}", 6.5, at, "caption at") for at in range(50, 151, 50)),
        (over(f"{index}", *way.line.point_at_length(share * way.line.length())[:2], "index on")
         for index, (way, share) in enumerate(zip(WAYS, TAGGED), 1)),
        (over(numbers, x, y, "index on") for numbers, x, y in SHARED),
        height=468, position="relative")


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
            kit.STYLESHEET,
            rule(".call", font_size=11, line_height=1.3, white_space="pre-wrap"),
            rule(".at", translate_x="-50%", translate_y="-50%", background=kit.PALETTE.cell, padding=(0, 3)),
            rule(".on", translate_x="-50%", translate_y="-50%", white_space="pre"),
        ])

    def draw(self):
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
        return self.tree
