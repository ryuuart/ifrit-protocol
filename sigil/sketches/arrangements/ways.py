"""A line from one box to another by every way there is to run it, and each setting of a way at four values, with what it costs in length."""

import math
from collections.abc import Callable, Sequence
from typing import NamedTuple

from sigil import Graphics, Path, kit, route
from sigil.arrange import Rectangle
from sigil.elements import Element, box, canvas, row, text

from arrangements.pen import ASH, INK, PAPER, WARM, Map, filled, stroked, tagged, words

SOURCE, TARGET = Rectangle(24, 22, 62, 30), Rectangle(244, 116, 58, 28)
(LEFT, HIGH, _), (RIGHT, LOW, _) = SOURCE.center, TARGET.center
CHORD = math.dist((LEFT, HIGH), (RIGHT, LOW))
YARDSTICK = 1.5                                 # how many times the chord a way is taken to be where the layout is not known
#: What the ways "round a centre" go about: as far from one box as from the other.
MIDDLE = ((LEFT + RIGHT) / 2 - 60 * (LOW - HIGH) / CHORD, (HIGH + LOW) / 2 + 60 * (RIGHT - LEFT) / CHORD)
STOPS = ((LEFT, HIGH), (150, 60), (212, 104), (RIGHT, LOW))

Measure = Callable[[Graphics, Map], None]


def wire(**settings: object) -> Path:
    return route.wire(SOURCE, TARGET, **settings)


def cut(chamfer: float) -> Path:
    """One turn, its corner cut at 45 degrees. ``corner_radius`` only rounds one, so the two ends of the cut are stops."""
    return route.through([(86, HIGH), (RIGHT - chamfer, HIGH), (RIGHT, HIGH + chamfer), (RIGHT, TARGET.y)])


def round_the_middle(out: float, around: tuple[float, float] | None = MIDDLE) -> Path:
    """Two stops, the second farther from the middle than the first by a share of it."""
    x, y = MIDDLE
    return route.through([(LEFT, HIGH), (x + (RIGHT - x) * (1 + out), y + (LOW - y) * (1 + out))], around=around)


WAYS: list[tuple[str, Path, float]] = [         # its name, the line and how far along it its number stands
    ("Straight", wire(kind="straight"), 0.62),
    ("Elbow", wire(), 0.42),
    ("Curve", wire(kind="curve"), 0.27),
    ("Arc", wire(kind="arc", bend=-0.26), 0.5),
    ("One turn", wire(source_side="right", target_side="top", corner_radius=24), 0.45),
    ("One turn, cut", cut(24), 0.8),
    ("At 45° through stops", route.through(STOPS, kind="octilinear", corner_radius=8), 0.43),
    ("Round a centre", round_the_middle(0), 0.5),
]


def _boxes(pen: Graphics, on: Map, source: Rectangle = SOURCE, target: Rectangle = TARGET, named: float = 0) -> None:
    for name, (x, y, width, height) in (("box 7", source), ("door 5", target)):
        filled(pen, PAPER)
        pen.rect(*on.at(x, y), width * on.scale, height * on.scale)
        if named:
            words(pen, name, *on.at(x + width / 2, y + height / 2), named, INK, 600, "center", "middle")


def together() -> Element:
    def draw(pen: Graphics) -> None:
        on = Map(0, 0, pen.width / 328)
        for step in range(0, 328, 10):
            stroked(pen, "#cdc7b8" if step % 50 else "#a9a394", 1)
            pen.line(*on.at(step, 0), *on.at(step, 170))
            if step < 170:
                pen.line(*on.at(0, step), *on.at(328, step))
        for number, (_, line, _) in reversed([*enumerate(WAYS, 1)]):
            stroked(pen, WARM if number == 1 else INK, 6 if number == 1 else 2.2)
            pen.path(on.path(line))
        _boxes(pen, on, named=13)
        for number, (_, line, share) in enumerate(WAYS, 1):
            x, y, _ = line.point_at_length(share * line.length())
            tagged(pen, number, *on.at(x, y), WARM if number == 1 else INK, 11)
        for step in (50, 100, 150, 200, 250, 300):
            words(pen, step, on.at(step, 0)[0] + 4, pen.height - 6, 10, ASH)

    return kit.well(draw, height=462)


def lengths() -> Element:
    def bar(share: float, color: str) -> Element:
        def draw(pen: Graphics) -> None:
            filled(pen, color)
            pen.rect(0, 1, pen.width * share / 1.7, 5)
            filled(pen, ASH)
            pen.rect(pen.width * YARDSTICK / 1.7, -2, 1, 11)

        return canvas(draw, height=8)

    rows = []
    for number, (name, line, _) in enumerate(WAYS, 1):
        length, made = line.length(), [verb for verb, _ in line.segments()]
        rows.append((box(kit.tag(number, name), bar(length / CHORD, WARM if number == 1 else INK), gap=6), made.count("L"), len(made) - 1 - made.count("L"), f"{length:.0f}", f"{length / CHORD:.2f}"))
    return box(kit.table(rows, heads=("", "straight", "curved", "units", "× middle to middle"), marked=0, grid_template_columns="1fr 50px 48px 42px 66px"),
               text(f"The tick stands at {YARDSTICK}, a usual guess where a room is not yet laid out. The first five are cut at the walls of the boxes, and the last three run from what they are given: "
                    "from wall to wall, or from middle to middle.", classes="caption"), gap=12)


class Setting(NamedTuple):
    """One way, the call that makes it with its word marked, what is said of it, its lines by their settings, and its measure."""

    name: str
    code: str
    marked: str
    said: str
    lines: Sequence[tuple[str, Path]]
    measure: Measure
    ends: tuple[Rectangle, Rectangle] = (SOURCE, TARGET)
    over: bool = False                          # whether the boxes lie over the ends of the line
    dots: Sequence[Sequence[tuple[float, float]]] = ()


def _number(pen: Graphics, on: Map, said: str, x: float, y: float, align: str = "center") -> None:
    words(pen, said, *on.at(x, y), 12, WARM, 700, align, "middle")


def _gap(pen: Graphics, on: Map) -> None:
    stroked(pen, WARM, 1)
    for x, y, width, height in (SOURCE, TARGET):
        pen.rect(*on.at(x - 12, y - 12), (width + 24) * on.scale, (height + 24) * on.scale)
    _number(pen, on, "12", 24, 75)


def _halves(pen: Graphics, on: Map) -> None:
    start, end = SOURCE.x + SOURCE.width, TARGET.x
    for a, b in ((start, (start + end) / 2), ((start + end) / 2, end)):
        stroked(pen, WARM, 1)
        pen.line(*on.at(a, 84), *on.at(b, 84))
        for x in (a, b):
            pen.line(*on.at(x, 79), *on.at(x, 89))
        _number(pen, on, f"{b - a:g}", (a + b) / 2, 74)


BACK = Rectangle(76, 34, 62, 30), Rectangle(196, 100, 58, 28)


def _clear(pen: Graphics, on: Map) -> None:
    stroked(pen, WARM, 3)
    pen.line(*on.at(76, 49), *on.at(56, 49))
    pen.line(*on.at(254, 114), *on.at(274, 114))
    _number(pen, on, "20", 66, 38)
    _number(pen, on, "20", 264, 103)


def _square(pen: Graphics, on: Map) -> None:
    stroked(pen, WARM, 1)
    pen.line(*on.at(86, HIGH), *on.at(165, HIGH))
    pen.line(*on.at(244, LOW), *on.at(165, LOW))
    for x, y in ((165, HIGH), (165, LOW)):
        filled(pen, WARM)
        pen.circle(*on.at(x, y), 3)
    _number(pen, on, "79", 126, HIGH - 11)
    _number(pen, on, "79", 205, LOW + 13)


def _sagitta(pen: Graphics, on: Map) -> None:
    x, y = (LEFT + RIGHT) / 2, (HIGH + LOW) / 2
    top = x + 0.26 * (LOW - HIGH), y - 0.26 * (RIGHT - LEFT)
    stroked(pen, WARM, 1)
    pen.line(*on.at(LEFT, HIGH), *on.at(RIGHT, LOW))
    stroked(pen, WARM, 2)
    pen.line(*on.at(x, y), *on.at(*top))
    _number(pen, on, f"{math.dist((x, y), top):.0f}", x + 26, y - 26, "left")


def _circle(pen: Graphics, on: Map) -> None:
    stroked(pen, WARM, 1)
    x, y = RIGHT - 24, HIGH + 24
    pen.circle(*on.at(x, y), 24 * on.scale)
    pen.line(*on.at(x, y), *on.at(x + 24 * math.sqrt(0.5), y - 24 * math.sqrt(0.5)))
    _number(pen, on, "24", x - 32, y + 4, "right")


def _chamfer(pen: Graphics, on: Map) -> None:
    stroked(pen, WARM, 1.5)
    pen.polygon([on.at(RIGHT - 24, HIGH), on.at(RIGHT, HIGH), on.at(RIGHT, HIGH + 24)], closed=False)
    _number(pen, on, "24", RIGHT - 12, HIGH - 10)
    _number(pen, on, "24", RIGHT + 7, HIGH + 12, "left")


def _level(pen: Graphics, on: Map) -> None:
    down = LOW - HIGH
    stroked(pen, WARM, 1.5)
    pen.polygon([on.at(LEFT, HIGH), on.at(LEFT + down, HIGH), on.at(LEFT + down, LOW)], closed=False)
    _number(pen, on, f"{down:g}", LEFT + down * 0.68, HIGH - 10)
    _number(pen, on, f"{down:g}", LEFT + down + 7, HIGH + down * 0.45, "left")


def _spokes(pen: Graphics, on: Map) -> None:
    stroked(pen, WARM, 1)
    for x, y in ((LEFT, HIGH), (RIGHT, LOW)):
        pen.line(*on.at(*MIDDLE), *on.at(x, y))
    filled(pen, WARM)
    pen.circle(*on.at(*MIDDLE), 3)
    _number(pen, on, f"{math.dist(MIDDLE, (LEFT, HIGH)):.0f}", MIDDLE[0] - 40, MIDDLE[1] - 22)


def _stops(*between: tuple[float, float]) -> list[tuple[float, float]]:
    return [(LEFT, HIGH), *between, (RIGHT, LOW)]


SETTINGS = [
    Setting("Straight", 'route.wire(box, door, kind="straight", gap=12)', "gap", "From middle to middle, and cut a gap away from each box.",
            [(f"gap={gap}", wire(kind="straight", gap=gap)) for gap in (12, 0, 33, 60)], _gap),
    Setting("Elbow", "route.wire(box, door)", "", "It leaves by the sides that face, and turns half way, unless a side is said.",
            [("", wire()), *((f'{side}="{at}"', wire(**{side: at})) for side, at in (("source_side", "bottom"), ("source_side", "left"), ("target_side", "right")))], _halves),
    Setting("Elbow, the long way", 'route.wire(box, door, source_side="left", target_side="right", clearance=20)', "clearance", "Out by the backs, it has to go round both, so far away from them.",
            [(f"clearance={clear}", route.wire(*BACK, source_side="left", target_side="right", clearance=clear)) for clear in (20, 8, 32, 44)], _clear, BACK),
    Setting("Curve", 'route.wire(box, door, kind="curve")', '"curve"', "Square out of one side and square into the other, with half of what lies between for a handle.",
            [("", wire(kind="curve")), *((f'{side}="{at}"', wire(kind="curve", **{side: at})) for side, at in (("source_side", "bottom"), ("source_side", "top"), ("target_side", "right")))], _square),
    Setting("Arc", 'route.wire(box, door, kind="arc", bend=0.26)', "bend", "The straight one bowed by a share of its length, to one side or the other.",
            [(f"bend={bend}", wire(kind="arc", bend=bend)) for bend in (0.26, 0.1, -0.1, -0.26)], _sagitta),
    Setting("One turn", 'route.wire(box, door, source_side="right", target_side="top", corner_radius=24)', "corner_radius", "Asked for 100, it has the 79 that the shorter run allows.",
            [(f"corner_radius={radius}", wire(source_side="right", target_side="top", corner_radius=radius)) for radius in (24, 0, 48, 100)], _circle),
    Setting("One turn, cut", "route.through([start, before, after, end])", "before, after", "No word cuts a corner, so the ends of the cut are two stops.",
            [(f"cut={size}", cut(size)) for size in (24, 0, 48, 79)], _chamfer),
    Setting("At 45° through stops", 'route.through(stops, kind="octilinear", corner_radius=8)', '"octilinear"', "At 45° until it is level with the next stop, and straight on. The other way about is another line.",
            [("two stops", route.through(_stops(), kind="octilinear", corner_radius=8)), ("three", route.through(_stops(STOPS[1]), kind="octilinear", corner_radius=8)),
             ("four", route.through(STOPS, kind="octilinear", corner_radius=8)), ("two, reversed", route.through(_stops()[::-1], kind="octilinear", corner_radius=8))], _level, over=True,
            dots=((), STOPS[1:2], STOPS[1:3], ())),
    Setting("Round a centre", "route.through([box, door], around=middle)", "around", "Two stops as far from the middle as each other are joined by the circle. Over 5% out, it gives that up and says nothing.",
            [(said, round_the_middle(out)) for said, out in (("as far", 0.0), ("3% farther", 0.03), ("5% farther", 0.05), ("6% farther", 0.06))], _spokes, over=True),
]


def _cell(setting: Setting, index: int) -> Element:
    said, line = setting.lines[index]

    def draw(pen: Graphics) -> None:
        on = Map((pen.width - 330 * 0.66) / 2, 3, 0.66)
        if not setting.over:
            _boxes(pen, on, *setting.ends)
        stroked(pen, INK, 2)
        pen.path(on.path(line))
        if setting.over:
            _boxes(pen, on, *setting.ends)
        if index == 0:
            setting.measure(pen, on)
        filled(pen, WARM)
        for x, y in setting.dots[index] if setting.dots else ():
            pen.circle(*on.at(x, y), 3.5)

    chord = math.dist(setting.ends[0].center[:2], setting.ends[1].center[:2])
    cost = f"× {line.length() / chord:.2f}"
    under = row(text(said or "as it is", classes="code"), text(cost, classes="caption", color=INK, font_weight=700), justify_content="space-between")
    return box(kit.well(draw, height=110), under, gap=5, min_width=0)


def crossing() -> list[Element]:
    return [kit.columns(
        box(text(setting.name, font_weight=700, font_size=14), kit.listing(setting.code, marked=setting.marked or (), classes="call"), text(setting.said, classes="caption"), gap=7, padding=(0, 12, 0, 0)),
        kit.comparison(*(_cell(setting, index) for index in range(4)), gap=14), spans=(3, 9)) for setting in SETTINGS]
