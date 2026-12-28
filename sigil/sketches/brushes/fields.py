"""Any line through any field: what a tool lays when the ground it goes over turns it at every step."""

from collections.abc import Callable
from dataclasses import replace
from math import pi, sin

import numpy as np

from sigil import Graphics, Path, brush, kit, shapes
from sigil.brush import Drive
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed

from brushes.covers import RULE, fitted
from brushes.forms import silhouette
from brushes.head import STILL, contours
from brushes.paper import CREAM, TONED, Sheet
from brushes.tools import CHALK, GREEN, PETROL, SOOT, STICK, VERMILION, darker, drawn, lighter

WIDE, HIGH, FIRST = 124, 104, 120
MIDDLE = WIDE / 2, HIGH / 2
LINES_A_SECOND = 12                             # how often the lines are bent again

#: What each field answers for a place, which it takes from its own middle, and for the time: by how much a step turns there.
FIELDS: dict[str, Callable] = {
    "none": lambda x, y, t: 0 * x,
    "hand": lambda x, y, t: 0.20 * np.sin(0.21 * x + 0.10 * y + t),
    "waves": lambda x, y, t: 0.62 * np.sin(0.085 * x + t),
    "seabed": lambda x, y, t: 0.34 * np.sin(0.05 * x + 0.03 * y + t) - 0.26,
    "current": lambda x, y, t: 0.75 * np.cos(0.12 * x - t) * np.cos(0.03 * y),
    "zigzag": lambda x, y, t: np.where(np.sin(0.30 * x + t) >= 0, 0.6, -0.6),
    "columns": lambda x, y, t: pi / 2 + 0.25 * np.sin(0.10 * y + t),
    "curved": lambda x, y, t: 1.2 * np.arctan2(y, x + 90) + 0.15 * np.sin(t),
    "spiral": lambda x, y, t: np.arctan2(y, x) + (0.42 + 0.06 * np.sin(t)) * pi,
    "orbit": lambda x, y, t: np.arctan2(y, x) + pi / 2 + 0.35 * np.sin(0.09 * np.hypot(x, y) - t),
}


class Bent:
    """A path taken apart into steps, which a field then turns one after another, each by what it answers where that sets out.

    An open line sets out from where it did, and the whole is then set back to where it stood. The closed ones are one
    piece: the way from the first to each of the others goes through the field too, so that a hole stays in what it is a
    hole of. What a ring misses by is shared out along it.
    """

    # workaround: ``sigil.paths.displace`` moves a line by the distance along it, and a field goes by the place.

    def __init__(self, path: Path, step: float = 5):
        self.runs = []                          # for each line: where it sets out, the steps on the way to it, and whether it is a ring
        steps, first = [], None
        for line in path.subpaths():
            places = np.array([line.point_at_length(at)[:2] for at in np.linspace(0, line.length(), max(2, round(line.length() / step) + 1))])
            before = 0
            if line.is_closed():
                first = places[0] if first is None else first
                before = 1 + int(np.hypot(*(places[0] - first)) / step)
                places = np.concatenate([np.linspace(first, places[0], before + 1)[:-1], places])
            self.runs.append((before, len(places), line.is_closed()))
            steps.append(places)
        longest = max(len(places) for places in steps)
        self.at = np.array([places[0] for places in steps])
        self.steps = np.array([np.concatenate([np.diff(places, axis=0), np.zeros((longest - len(places), 2))]) for places in steps])
        self.middle = np.concatenate([places[before:] for places, (before, *_) in zip(steps, self.runs)]).mean(0)

    def through(self, field: Callable, seconds: float, about: tuple[float, float] = MIDDLE, stay: bool = False) -> Path:
        """The path as a field turns it, set back to where it stood, or left where that took it if it is to ``stay`` at its start."""
        x, y = self.at.T
        walked = [(x, y)]
        for across, down in self.steps.transpose(1, 2, 0):
            turn = field(x - about[0], y - about[1], seconds)
            cosine, sine = np.cos(turn), np.sin(turn)
            x, y = x + across * cosine - down * sine, y + across * sine + down * cosine
            walked.append((x, y))
        found = np.array(walked).transpose(2, 0, 1)
        lines = [places[before:count] for places, (before, count, _) in zip(found, self.runs)]
        lines = [places - np.linspace(0, 1, len(places))[:, None] * (places[-1] - places[0]) if ring else places for places, (*_, ring) in zip(lines, self.runs)]
        aside = 0 if stay else self.middle - np.concatenate(lines).mean(0)
        made, rings = Path(), []
        for places, (*_, ring) in zip(lines, self.runs):
            if ring:
                rings.append(places[:-1] + aside)
            else:
                made.extend(Path.polygon(places + aside, closed=False))
        if rings:
            made.extend(Path.polygons(rings))
        return made


def hairs() -> Path:
    """Thirty short runs, dealt over the room so that none lies on another."""
    chance = np.random.default_rng(6)
    return Path.lines([(x, y, x + 24, y) for number in range(30) for x, y in [(8 + 19 * (number % 5) + chance.uniform(-5, 5), 10 + 15.5 * (number // 5) + chance.uniform(-4, 4))]])


# workaround: the device refuses a page as full as this one with many soft dabs in it, so the dry tools here have a hard edge.
DEALT = [replace(brush.charcoal, hardness=1, size=13), replace(brush.pencil, hardness=1, size=6), replace(brush.crayon, hardness=1), brush.ink, brush.nib,
         replace(brush.marker, size=15), replace(brush.watercolor, size=17), replace(brush.spray, size=20)]
RINGS = Path.circle(62, 52, 38)
RINGS.extend(Path.circle(62, 52, 21))
JUG, _ = fitted(silhouette(STILL), WIDE, HIGH, 9)
HATCHED = brush.hatch(JUG, 7, angle="-60deg", fill_rule=RULE)
FINE, PRESSED = replace(brush.ink, size=1.5, spacing="1px"), replace(brush.ink, size=9, spacing="1.2px")
LINES: dict[str, tuple[str, Path, Callable[[Graphics, Path], object]]] = {
    "Hairs": ("thirty short runs", hairs(), lambda pen, line: brush.paint(pen, line, FINE, color=SOOT, pressure=1)),
    "A stroke": ("one line, pressed in its middle", Path.line(6, 52, 118, 52), lambda pen, line: brush.paint(pen, line, PRESSED, color=VERMILION, pressure=(0, 1, 0.1))),
    "Rings": ("closed, and one about another", RINGS,
              lambda pen, line: brush.paint(pen, line, replace(brush.marker, size=8), color="#8d9a93")),
    "A jug": ("a region with a hole, filled", JUG, lambda pen, line: brush.fill(pen, line, replace(brush.watercolor, size=16), color=PETROL, edge=0.7, fill_rule=RULE)),
    "Its hatch": ("ruled first, and bent then", HATCHED, lambda pen, line: brush.paint(pen, line, FINE, color=GREEN, size=2, pressure=(0.4, 1, 0.4))),
}


def kept_in(path: Path, width: float = WIDE, height: float = HIGH, margin: float = 5) -> Path:
    """A path brought back into its room where a field has carried it out: made smaller if it must be, and moved in."""
    left, top, wide, high = path.bounds()
    scale = min(1, (width - 2 * margin) / max(wide, 1), (height - 2 * margin) / max(high, 1))
    x, y = (min(max(middle - scale * size / 2, margin), room - margin - scale * size)
            for middle, size, room in ((left + wide / 2, wide, width), (top + high / 2, high, height)))
    return path.transformed((scale, 0, 0, scale, x - scale * left, y - scale * top))


def turned_by(field: Callable, seconds: float) -> Path:
    """The field itself, asked at places all over a room."""
    x, y = (each.ravel() for each in np.meshgrid(np.linspace(-46, 46, 11), np.linspace(-20, 20, 5)))
    way = np.broadcast_to(field(x, 2 * y, seconds), x.shape)
    across, down = 3.6 * np.cos(way), 3.6 * np.sin(way)
    return Path.lines(np.stack([x - across, y - down, x + across, y + down], 1) + (62, 26, 62, 26))


def crossing(time) -> Element:
    ready = [(Bent(path), lay) for _, path, lay in LINES.values()]
    beat = computed(lambda: round(time() * LINES_A_SECOND) / LINES_A_SECOND)

    def draw(pen: Graphics):
        seconds = beat()
        for column, field in enumerate(FIELDS.values()):
            with pen.state():
                pen.translate(column * WIDE, 0)
                for bent, lay in ready:
                    lay(pen, kept_in(bent.through(field, seconds)))
                    pen.translate(0, HIGH)

    def fields(pen: Graphics):
        pen.no_fill()
        pen.stroke(kit.PALETTE.warm)
        pen.stroke_width(1)
        for field in FIELDS.values():
            pen.path(turned_by(field, beat()))
            pen.translate(WIDE, 0)

    names = [text(name, classes="label", width=WIDE) for name in FIELDS]
    sides = [box(text(name, classes="label"), text(said, classes="caption"), gap=3, height=HIGH, padding=(8, 12, 0, 0)) for name, (said, *_) in LINES.items()]
    wide = WIDE * len(FIELDS)
    return box(
        box(box(width=FIRST), box(names, flex_direction="row", padding=(0, 0, 0, 10)), flex_direction="row"),
        box(box(text("By how much it turns a step, asked at 55 places", classes="caption"), width=FIRST, padding=(4, 14, 0, 0)), canvas(fields, width=wide, height=52), flex_direction="row"),
        box(box(sides, width=FIRST), box(canvas(draw, width=wide, height=HIGH * len(LINES)), background=CREAM, overflow="hidden"), flex_direction="row"),
        text("What a field would carry out of its room is moved back into it, and drawn smaller where it has to be.", classes="caption", padding=(4, 0, 0, FIRST)), gap=4)


# Steam: straight lines set over the mouth of the jug, and the air.

BROAD, TALL = 670, 300
MOUTH, SCALE = (118, 135), 0.41               # where the jug has its mouth here, and how large it is


def air(x, y, t):
    """Still at the mouth. Higher up it blows along the table, away from a place a little behind the jug, and so apart; and it curls."""
    high, far = np.clip(-y / 60, 0, 1), np.clip(x / 400, 0, 1)
    curl = np.sin(0.016 * x + 0.020 * y - 0.9 * t) + 0.8 * np.sin(0.027 * x - 0.035 * y - 0.6 * t)
    return high * (pi / 2 + 0.15 + np.arctan2(y + 72, x + 45)) + (0.05 + 0.10 * high + 0.20 * far) * curl


def steaming(time) -> Element:
    sheet = Sheet(BROAD, TALL, TONED)
    lines = [line.moved(MOUTH[0] - 285 * SCALE, MOUTH[1] - 155 * SCALE, SCALE) for name, count in (("jug", 100), ("handle", 60), ("neck", 20), ("pear", 70)) for line in STILL.rounds(name, count)]
    table = [line.moved(MOUTH[0] - 285 * SCALE, MOUTH[1] - 155 * SCALE, SCALE) for line in STILL.lengths("table", 60)]
    sheet.passage("dry", SOOT).lay(lambda pen: drawn(pen, table + lines, replace(STICK, size=5), darker))
    sheet.passage("dry", CHALK).lay(lambda pen: drawn(pen, lines, replace(STICK, size=5), lighter))
    sheet.passage("ink", SOOT).lay(lambda pen: drawn(pen, [line.moved(MOUTH[0] - 285 * SCALE, MOUTH[1] - 155 * SCALE, SCALE) for line in contours()[:3]], brush.ink, lambda light: 1 - light, size=2.4))
    under, spread = sheet.image(), np.linspace(-1, 1, 9)
    rising = Bent(Path.lines([(MOUTH[0] + 28 * x, MOUTH[1] - 2 - 3 * x * x, MOUTH[0] + 300 * x, MOUTH[1] - 620) for x in spread]), step=9)
    beat = computed(lambda: round(time() * LINES_A_SECOND) / LINES_A_SECOND)
    # Each goes up thin and close, and spreads and thins out as it goes.
    # workaround: the device refuses a page as full as this one with soft dabs close together in it, so they stand well apart.
    wet = replace(brush.watercolor, blend_mode="normal", opacity=0.8, size_by=Drive("progress", (0.3, 0.5, 0.8, 1)), spacing=0.2, flow=0.38,
                  flow_by=Drive("progress", (0.5, 1, 0.55, 0.22, 0)))

    def draw(pen: Graphics):
        pen.image(under, 0, 0, BROAD, TALL)
        for number, line in enumerate(rising.through(air, beat(), MOUTH, stay=True).subpaths()):
            brush.paint(pen, line, wet, color=CHALK, size=8 + 3 * (number % 3), pressure=1, seed=number)
    return kit.figure(kit.well(draw, padding=0, height=TALL), label="Nine straight lines, set on the mouth of a jug", code="brush.paint(pen, bent(rising, air, time), wet)",
                      caption="The air is still at the mouth, and the farther it goes the more it leans and curls. A white wash goes along each line, and thins out as it goes.")


def shared(time) -> Element:
    """Six curves through one place that moves, pressed there alike, wherever along each of them that is."""
    def draw(pen: Graphics):
        phase = 0.5 * time()
        x, y = 162 + 66 * sin(phase), 150 + 46 * sin(0.83 * phase)
        press = 0.55 + 0.45 * sin(1.3 * phase)
        for number in range(6):
            points = [(16 + 26 * number, 14), (100 + 10 * number, 90), (x, y), (308 - 48 * number, 288)]
            curve = shapes.curve(points)
            brush.paint(pen, curve, replace(brush.ink, spacing="1.2px"), color=SOOT, size=13, pressure=(0.05, 0.25, press, 0.05), at=[curve.nearest(*point)[2] for point in points])
        pen.no_fill()
        pen.stroke(kit.PALETTE.warm)
        pen.stroke_width(1.5)
        pen.circle(x, y, 13)
    return kit.figure(kit.well(draw, padding=0, height=TALL, background=CREAM), label="Six curves, pressed at one place", code="pressure=(...), at=[curve.nearest(*place)[2] ...]",
                      caption="The place moves, and so does how hard it is pressed there. Each curve is asked how far along itself the place is.")


def wheel(time) -> Element:
    """Tools and inks dealt by chance, from one seed and so alike in every picture, to the spokes of a wheel that a field bends."""
    inks = PETROL, VERMILION, GREEN, "#e0a512", SOOT

    def draw(pen: Graphics):
        seconds = time()
        for ray in range(28):
            tool, ink = (np.random.default_rng((9, ray)).permutation(each)[0] for each in (range(len(DEALT)), range(len(inks))))
            way = 0.12 * seconds + 2 * pi * ray / 28
            spoke = Path.line(162 + 38 * np.cos(way), 150 + 38 * np.sin(way), 162 + 132 * np.cos(way), 150 + 132 * np.sin(way))
            bent = Bent(spoke).through(lambda x, y, t: 0.55 * np.sin(0.022 * np.hypot(x, y) + 0.5 * t) + 0.2, seconds, (162, 150), stay=True)
            brush.paint(pen, bent, DEALT[tool], color=inks[ink], seed=ray)
        brush.paint(pen, Path.circle(162, 150, 28), DEALT[int(seconds) % len(DEALT)], color=inks[int(seconds) % len(inks)])
    return kit.figure(kit.well(draw, padding=0, height=TALL, background=CREAM), label="Dealt by chance", code="np.random.default_rng((9, ray))",
                      caption="Twenty-eight spokes, and for each a tool and an ink. The seed is one, so a spoke keeps what it was dealt.")


def part(time) -> Element:
    return box(crossing(time), kit.columns(steaming(time), shared(time), wheel(time), spans=(6, 3, 3)), gap=26)
