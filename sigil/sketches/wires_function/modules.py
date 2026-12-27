"""The panels of the case: what is on each, how it is drawn, and the ports of its jacks. Places are in millimetres of the panel."""

from collections.abc import Callable
from math import cos, log, pi, sin
from typing import NamedTuple

from sigil import Gradient, Graphics, kit
from sigil.color import with_alpha
from sigil.elements import Element, box, canvas
from wires_function.cords import Port, port

UNIT = 2.66             # units of the page to a millimetre
WIDTH_STEP = 5.08       # millimetres, the step in which panels are wide
HEIGHT = 128.5
INK, PALE = "#1b1916", "#f1eee6"


class Jack(NamedTuple):
    x: float
    y: float
    carries: str = ""   # what comes out of it, or nothing for one that takes


class Knob(NamedTuple):
    x: float
    y: float
    radius: float
    label: str
    turn: float         # from 0 to 1


class Module(NamedTuple):
    steps: int
    jacks: dict[str, Jack]
    knobs: tuple[Knob, ...] = ()
    printed: Callable[[Graphics], None] | None = None
    dark: bool = False

    @property
    def wide(self) -> float:
        """A hairline narrower than its room, so that two side by side do not jam."""
        return self.steps * WIDTH_STEP - 0.35


def curve(points: list[tuple[float, float]], width: float = 0.45) -> Callable[[Graphics], None]:
    def print_it(pen: Graphics):
        pen.no_fill()
        pen.stroke_width(width)
        pen.polygon(points, closed=False)

    return print_it


def falling(pen: Graphics):
    curve([(8 + 35 * t / 40, 86 - 14 * max(0, 1 + 0.29 * log(1 - t / 41))) for t in range(41)])(pen)
    curve([(8, 86), (43, 86)], 0.2)(pen)


def forked(pen: Graphics):
    """One that comes in and four that go out."""
    curve([(15, 29), (15, 36)], 0.3)(pen)
    curve([(6, 43), (6, 36), (24, 36), (24, 43)], 0.3)(pen)
    for x in (12, 18):
        curve([(x, 36), (x, 43)], 0.3)(pen)


def turning(pen: Graphics):
    """Each half from what goes in to what comes out of it."""
    curve([(8.5, 72), (8.5, 68), (22.5, 68), (22.5, 69)], 0.3)(pen)
    curve([(15.5, 102), (15.5, 95.5), (29.5, 95.5), (29.5, 98)], 0.3)(pen)


def peak(pen: Graphics):
    curve([(26 + 0.4 * x, 90 - 13 / (1 + ((x - 60) / 9) ** 2) - 2.2 * (x < 60) * x / 60) for x in range(0, 101, 2)])(pen)
    curve([(26, 90), (66, 90)], 0.2)(pen)


def waves(pen: Graphics):
    """Rings round the knob, open below where its word stands, and none so wide that it reaches the name."""
    pen.no_fill()
    pen.stroke_width(0.3)
    for ring in range(5):
        radius = 12.6 + 2.1 * ring
        pen.arc(35.5, 42, radius, radius, 0.78 * pi, 2.22 * pi)


def ticks_down(pen: Graphics):
    curve([(8 + 55 * (1 - 0.819 ** n), 80) for n in (0, 18)], 0.2)(pen)
    for n in range(18):
        x = 8 + 55 * (1 - 0.819 ** n)
        curve([(x, 80), (x, 74)], 0.35)(pen)


#: Where two jacks stand one over another they are as far aside as a cord is wide, so that what hangs from the upper leaves
#: the lower to be seen.
MODULES: dict[str, Module] = {
    "Hand": Module(6, {"gate": Jack(8.2, 113, "gate"), "gate 2": Jack(22.2, 113, "gate")}),
    "Fall": Module(10, {"trigger": Jack(12, 113), "out": Jack(38.5, 113, "slow")}, (Knob(25.2, 40, 11, "time", 0.62),), falling),
    "Copy": Module(6, {"in": Jack(8.2, 113), "1": Jack(15.2, 62, "slow"), "2": Jack(22.2, 87.5, "slow"), "3": Jack(22.2, 113, "slow"),
                       "4": Jack(8.2, 87.5, "slow")}, (), forked),
    "Noise": Module(6, {"slow": Jack(15.2, 84, "slow"), "white": Jack(22.2, 113, "sound"), "white 2": Jack(8.2, 113, "sound")},
                    (Knob(15, 40, 7, "colour", 0.5),), dark=True),
    "Turn over": Module(8, {"A": Jack(8.5, 84), "A out": Jack(22.5, 84, "pitch"), "B": Jack(15.5, 113), "B out": Jack(29.5, 113, "pitch")},
                        (Knob(11, 30, 4.4, "A add", 1.0), Knob(29.5, 30, 4.4, "A times", 0.0),
                         Knob(11, 51, 4.4, "B add", 0.0), Knob(29.5, 51, 4.4, "B times", 0.496)), turning),
    "Clock": Module(14, {"1V/oct": Jack(12, 113), "reset": Jack(26.5, 113), "pulse": Jack(44.5, 113, "gate"), "pulse 2": Jack(59, 113, "gate")},
                    (Knob(35.5, 40, 13, "rate", 0.18),), ticks_down),
    "Scope": Module(24, {"1": Jack(12, 113), "2": Jack(26.5, 113)},
                    (Knob(60, 110, 6, "volts", 0.4), Knob(82, 110, 6, "volts", 0.6), Knob(104, 110, 6, "time", 0.7)), dark=True),
    "Walk": Module(10, {"trigger": Jack(8, 113), "in": Jack(19, 113), "out": Jack(30.5, 113, "slow"), "out 2": Jack(43, 113, "slow")},
                   (Knob(25.2, 40, 9, "steps", 0.5),),
                   curve([(8, 78), (14, 78), (14, 71), (20, 71), (20, 82), (27, 82), (27, 74), (33, 74), (33, 68), (43, 68)])),
    "Strike": Module(12, {"trigger": Jack(12, 113), "out": Jack(34, 113, "slow"), "out 2": Jack(48.5, 113, "slow")},
                     (Knob(18, 38, 7.5, "rise", 0.0), Knob(43, 38, 7.5, "decay", 0.16)),
                     curve([(8, 84), (12, 84), (12.6, 66), *[(12.6 + t, 84 - 18 * 0.86 ** t) for t in range(1, 41)]])),
    "Level": Module(10, {"A": Jack(7.5, 84), "A level": Jack(19, 84), "A out": Jack(31, 84, "slow"), "A out 2": Jack(43, 84, "slow"),
                         "B": Jack(13.2, 113), "B level": Jack(25, 113), "B out": Jack(37, 113, "sound")},
                    (Knob(12, 40, 6, "A", 0.75), Knob(38.5, 40, 6, "B", 0.28)), dark=True),
    "Filter": Module(18, {"in": Jack(12, 113), "1V/oct": Jack(26.5, 113), "band": Jack(64.5, 113, "sound"), "band 2": Jack(79, 113, "sound")},
                     (Knob(45.5, 40, 15, "pitch", 0.46), Knob(14, 66, 6, "ring", 0.93), Knob(77, 66, 6, "drive", 0.3)), peak),
    "Mix": Module(10, {"1": Jack(8, 113), "2": Jack(18.5, 113), "3": Jack(29, 113), "out": Jack(42, 113, "sound")},
                  (Knob(12, 36, 5, "1", 0.8), Knob(38.5, 36, 5, "2", 0.45), Knob(12, 60, 5, "3", 0.0), Knob(38.5, 60, 5, "all", 0.7))),
    "Room": Module(14, {"in": Jack(12, 113), "left": Jack(42.5, 113, "sound"), "right": Jack(58, 113, "sound")},
                   (Knob(35.5, 42, 8, "size", 0.3), Knob(15, 82, 5, "dark", 0.4), Knob(55, 82, 5, "wet", 0.35)), waves),
    "Out": Module(10, {"left": Jack(12, 113), "right": Jack(26.5, 113)}, (Knob(25.2, 40, 9, "level", 0.6),)),
}
LAMP = 11.4             # how far over a jack its lamp is, within the field of the jack
ROWS = [["Hand", "Fall", "Copy", "Noise", "Turn over", "Clock", "Scope", "Walk"],
        [4, "Strike", "Level", "Filter", "Mix", "Room", "Out", 6]]     # a number is a blank panel of so many steps


def places() -> tuple[dict[str, tuple[int, int]], list[tuple[int, int, int]]]:
    """In which row each module is and how many steps from its left end, and the same of the blanks, with how wide they are."""
    found, blanks = {}, []
    for row, names in enumerate(ROWS):
        along = 0
        for name in names:
            if isinstance(name, int):
                blanks.append((row, along, name))
                along += name
            else:
                found[name] = row, along
                along += MODULES[name].steps
    return found, blanks


# How they are drawn, with the pen at the scale of a millimetre.


def plate(pen: Graphics, wide: float, dark: bool = False, high: float = HEIGHT) -> None:
    """Two millimetres of aluminium, brushed across and lit from high on the left."""
    ground = [("#34312b", 0), ("#24221e", 0.5), ("#1c1a17", 1)] if dark else [("#eeece6", 0), ("#dedbd3", 0.55), ("#cfccc3", 1)]
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0.35 * wide, high, ground))
    pen.rect(0, 0, wide, high, 0.5)
    pen.no_fill()
    pen.stroke_width(0.12)
    for line in range(1, int(high / 0.75)):
        strength = 0.5 + 0.5 * sin(line * 12.9898) * cos(line * 4.1)
        pen.stroke(with_alpha("#ffffff" if line % 2 else "#000000", (0.03 if dark else 0.05) * strength + 0.01))
        pen.line(0.2, line * 0.75, wide - 0.2, line * 0.75)
    pen.stroke_width(0.35)
    pen.stroke(with_alpha("#ffffff", 0.22 if dark else 0.85))
    pen.polygon([(0.2, high - 0.4), (0.2, 0.2), (wide - 0.4, 0.2)], closed=False)
    pen.stroke(with_alpha("#000000", 0.5 if dark else 0.25))
    pen.polygon([(wide - 0.2, 0.4), (wide - 0.2, high - 0.2), (0.4, high - 0.2)], closed=False)
    for x in ((7.5, wide - 7.5) if wide > 48 else (min(7.5, wide / 2),)):
        for y in (3.4, high - 3.4):
            screw(pen, x, y)


def screw(pen: Graphics, x: float, y: float) -> None:
    pen.no_stroke()
    pen.fill("#0e0d0b")
    pen.rect(x - 2.9, y - 1.75, 5.8, 3.5, 1.75)
    pen.fill(Gradient.linear(x - 2, y - 2, x + 2, y + 2, [("#f7f5f0", 0), ("#a7a398", 1)]))
    pen.circle(x, y, 2.5)
    pen.fill("#35322c")
    with pen.state():
        pen.translate(x, y)
        pen.rotate(x * 1.7 + y)
        pen.rect(-1.5, -0.32, 3, 0.64)
        pen.rect(-0.32, -1.5, 0.64, 3)


def socket(pen: Graphics, x: float, y: float) -> None:
    """A jack: its nut, the bush within it, and the hole."""
    pen.no_stroke()
    pen.fill(with_alpha("#000000", 0.3))
    pen.circle(x + 0.35, y + 0.7, 4.2)
    pen.fill(Gradient.conic(x, y, -2.4, -2.4 + 2 * pi, [("#fbfaf6", 0), ("#a8a49a", 0.14), ("#e6e3db", 0.3), ("#7d796f", 0.52),
                                                       ("#d9d6cd", 0.7), ("#97938a", 0.84), ("#fbfaf6", 1)]))
    pen.circle(x, y, 4.0)
    pen.fill("#6f6b62")
    pen.circle(x, y, 2.75)
    pen.fill("#c5c1b7")
    pen.circle(x, y, 2.45)
    pen.fill("#0b0a09")
    pen.circle(x, y, 1.8)


def cap(pen: Graphics, knob: Knob, dark: bool) -> None:
    """A knob in its ring of eleven ticks, from the lower left round to the lower right."""
    x, y, radius = knob.x, knob.y, knob.radius
    pen.no_fill()
    pen.stroke(PALE if dark else INK)
    pen.stroke_width(0.3)
    for tick in range(11):
        angle = pi * (0.75 + 1.5 * tick / 10)
        pen.line(x + (radius + 1.2) * cos(angle), y + (radius + 1.2) * sin(angle), x + (radius + 2.5) * cos(angle), y + (radius + 2.5) * sin(angle))
    pen.no_stroke()
    for out, share in ((1.8, 0.10), (1.0, 0.14), (0.2, 0.22)):
        pen.fill(with_alpha("#000000", share))
        pen.circle(x + 0.16 * radius, y + 0.28 * radius, radius + out * radius / 10)
    pen.fill(Gradient.linear(x - radius, y - radius, x + radius, y + radius, [("#55514a", 0), ("#1a1815", 0.6), ("#0e0d0b", 1)]))
    pen.circle(x, y, radius)
    pen.fill(Gradient.linear(x - radius, y - radius, x + radius, y + radius, [("#3d3a34", 0), ("#232119", 1)]))
    pen.circle(x, y, 0.8 * radius)
    pen.stroke(PALE)
    pen.stroke_width(max(0.5, radius * 0.075))
    pen.stroke_linecap("round")
    angle = pi * (0.75 + 1.5 * knob.turn)
    pen.line(x + 0.3 * radius * cos(angle), y + 0.3 * radius * sin(angle), x + 0.92 * radius * cos(angle), y + 0.92 * radius * sin(angle))
    pen.stroke_linecap("butt")


def words(pen: Graphics, said: str, x: float, y: float, size: float = 3.5, weight: int = 500) -> None:
    pen.text_style(kit.SANS, size, font_weight=weight)
    pen.text_align("center")
    pen.text(said, x, y)


def face(name: str) -> Callable[[Graphics], None]:
    """The whole front of a module but what is alive on it."""
    module = MODULES[name]
    ink = PALE if module.dark else INK

    def draw(pen: Graphics):
        pen.scale(UNIT)
        plate(pen, module.wide, module.dark)
        pen.no_stroke()
        pen.fill(ink)
        words(pen, name, module.wide / 2 if module.steps < 24 else 16, 14.6, 4.4 if module.steps > 4 else 4, 700)
        if module.printed:
            pen.no_fill()
            pen.stroke(ink)
            module.printed(pen)
        # What a jack gives is on a field, and what takes is on the bare panel, so that a hand in a hurry knows them apart.
        for x, to_x, y in fields([jack for jack in module.jacks.values() if jack.carries]):
            pen.no_stroke()
            pen.fill(PALE if module.dark else INK)
            pen.rect(x - 6.4, y - LAMP - 2.8, to_x - x + 12.8, LAMP + 8.2, 1.2)
        for label, jack in module.jacks.items():
            pen.no_stroke()
            pen.fill((INK if module.dark else PALE) if jack.carries else ink)
            words(pen, label, jack.x, jack.y - 5.4, 3.1)
            socket(pen, jack.x, jack.y)
        for knob in module.knobs:
            cap(pen, knob, module.dark)
            pen.no_stroke()
            pen.fill(ink)
            words(pen, knob.label, knob.x, knob.y + 1.2 * knob.radius + 5.2, 3.3)

    return draw


def fields(jacks: list[Jack]) -> list[tuple[float, float, float]]:
    """From which jack to which each field goes, and how far down: jacks side by side share one."""
    found: list[tuple[float, float, float]] = []
    for jack in sorted(jacks, key=lambda jack: (jack.y, jack.x)):
        if found and found[-1][2] == jack.y and jack.x - found[-1][1] < 16:
            found[-1] = found[-1][0], jack.x, jack.y
        else:
            found.append((jack.x, jack.x, jack.y))
    return found


def panel(name: str, *alive: Element, **declared) -> tuple[Element, dict[str, Port]]:
    """A module, and the port of each of its jacks by name."""
    module, ports, marks = MODULES[name], {}, []
    for label, jack in module.jacks.items():
        made, ports[label] = port(jack.x * UNIT, jack.y * UNIT)
        marks += made
    front = canvas(face(name), position="absolute", inset=0, pointer_events="none")
    return box(front, *alive, *marks, position="absolute", width=module.wide * UNIT, height=HEIGHT * UNIT, **declared), ports
