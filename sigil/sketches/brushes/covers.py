"""A jug has a hole in its handle: any tool against any way of covering a region, and how much each hides."""

from collections.abc import Callable
from dataclasses import replace
from math import cos, hypot, pi, sin

import numpy as np

from sigil import Graphics, Path, brush, kit, paths
from sigil.elements import Element, box, image, text
from sigil.motion import noise

from brushes import paper
from brushes.forms import Line, silhouette
from brushes.head import STILL
from brushes.paper import CREAM, Sheet
from brushes.tools import SOOT, STOCK, VERMILION, VIOLET, Tool, darker, drawn

RULE = "evenodd"
WIDE, HIGH, FIRST = 119, 102, 170


def fitted(path: Path, width: float, height: float, margin: float) -> tuple[Path, tuple]:
    """A path as large as a room lets it be, and the move that made it so."""
    left, top, wide, high = path.bounds()
    scale = min((width - 2 * margin) / wide, (height - 2 * margin) / high)
    move = (scale, 0, 0, scale, width / 2 - scale * (left + wide / 2), height / 2 - scale * (top + high / 2))
    return path.transformed(move), move


JUG, MOVE = fitted(silhouette(STILL), WIDE, HIGH - 10, 4)
BIG, BIG_MOVE = fitted(silhouette(STILL), 320, 280, 14)


def held_in(region: Path, places: np.ndarray, least: int = 3) -> list[np.ndarray]:
    """The stretches of a line that lie in a region."""
    within = np.array([region.contains(*place, RULE) for place in places])
    ends = np.flatnonzero(np.diff(np.concatenate([[False], within, [False]]))).reshape(-1, 2)
    return [places[start:end] for start, end in ends if end - start >= least]


def elbow_of(region: Path, turn: float, reach: float) -> tuple[float, float, float]:
    """Where an arm swings from, and how far that is from the middle of a region."""
    x, y, width, height = region.bounds()
    away = hypot(width, height) * (0.5 + reach)
    return x + width / 2 + away * cos(turn), y + height / 2 + away * sin(turn), away


def swung(region: Path, gaps: tuple[float, float], turn: float, reach: float = 1.0) -> Path:
    """Strokes across a region as an arm swings them from beyond it, where ``brush.hatch`` rules them straight.

    The gap from one to the next goes from the first of ``gaps`` to the second.
    """
    chance = np.random.default_rng(5)
    size = hypot(*region.bounds()[2:])
    *elbow, away = elbow_of(region, turn, reach)
    made, radius = Path(), away - size / 2
    while radius < away + size / 2:
        angles = np.linspace(turn + pi - 0.9, turn + pi + 0.9, 240)
        wobble = radius + 0.006 * size * np.sin(angles * 9 + chance.uniform(0, 6))
        for part in held_in(region, np.stack([elbow[0] + wobble * np.cos(angles), elbow[1] + wobble * np.sin(angles)], 1)):
            made.extend(Path.polygon(part, closed=False))
        radius += (gaps[0] + (gaps[1] - gaps[0]) * (radius - away + size / 2) / size) * chance.uniform(0.75, 1.25)
    return made


def joined(lines: Path) -> Path:
    """The straight lines of a hatch laid without lifting the pen: along one and back along the next, on over any hole."""
    pieces = np.array([[line.point_at_length(at)[:2] for at in (0, line.length())] for line in lines.subpaths()])
    way = pieces[0, 1] - pieces[0, 0]
    way /= hypot(*way)
    aside = (pieces.mean(1) @ (-way[1], way[0])).round(1)
    laid = []
    for number, line in enumerate(np.unique(aside)):
        ends = pieces[aside == line].reshape(-1, 2)
        ends = ends[np.argsort(ends @ way)]
        laid.append(ends[::-1] if number % 2 else ends)
    return Path.polygon(np.concatenate(laid), closed=False)


def spread(region: Path, reach: float, copy: int) -> Path:
    """A region that has run out past its own edge, farther where the paper is wet."""
    def run(x, y):
        return (x + noise((x, y, copy), -reach, reach, frequency=0.06, seed=1), y + noise((x, y, copy), -reach, reach, frequency=0.06, seed=2))
    return paths.offset(region, 0.5 * reach, fill_rule=RULE).transformed(run)


def round_the_form(move: tuple, count: int) -> list[Line]:
    return [Line(line.at * move[0] + move[4:], line.light) for name in ("jug", "handle", "neck")
            for line in STILL.rounds(name, {"jug": count, "handle": count, "neck": 4}[name])]


SWUNG, LINE = swung(JUG, (9, 9), 2.8), joined(brush.hatch(JUG, (7, 7), angle="35deg", fill_rule=RULE))
ROUNDS, COPIES = round_the_form(MOVE, 15), [spread(JUG, 1.5 * copy, copy) for copy in range(1, 6)]

WAYS: dict[str, Callable] = {
    "Its outline": lambda pen, tool: brush.paint(pen, JUG, tool, color="white"),
    "Ruled": lambda pen, tool: brush.paint(pen, brush.hatch(JUG, 10, angle="-35deg", fill_rule=RULE), tool, color="white"),
    "Crowding to the shade": lambda pen, tool: brush.paint(pen, brush.hatch(JUG, (16, 3), angle="-68deg", fill_rule=RULE), tool, color="white"),
    "Swung from an elbow": lambda pen, tool: brush.paint(pen, SWUNG, tool, color="white"),
    "Round the form": lambda pen, tool: drawn(pen, ROUNDS, tool, darker),
    "One line, back and forth": lambda pen, tool: brush.paint(pen, LINE, tool, color="white"),
    "Rubbed all over": lambda pen, tool: brush.fill(pen, JUG, tool, color="white", fill_rule=RULE),
    "Washed, dried at its edge": lambda pen, tool: brush.fill(pen, JUG, replace(tool, opacity=0.5 * tool.opacity), color="white", edge=1, fill_rule=RULE),
    "Flooded, past its edge": lambda pen, tool: [brush.fill(pen, wet, replace(tool, opacity=0.3 * tool.opacity), color="white", fill_rule=RULE) for wet in COPIES],
}


def smaller(tool: Tool) -> "brush.Brush":
    """The tool at the size of a jug as small as this one."""
    return replace(tool.brush, size={"Pencil": 2.6, "Ink": 3, "Nib": 4, "Marker": 6, "Spray": 12, "Dry brush": 9, "Watercolour": 11}.get(tool.name, 7))


def crossing() -> Element:
    whole = paper.inside(JUG, WIDE, HIGH, RULE)
    sides, notes, sheets = [], [], []
    for row, (name, way) in enumerate(WAYS.items()):
        called = kit.source(way).replace(', color="white"', "").replace("fill_rule=RULE", "RULE")
        sides.append(box(text(name, classes="label"), text(called, classes="code", font_size=9), gap=2, height=HIGH, width=FIRST, padding=(2, 10, 0, 0)))
        sheets.append([])
        for column, tool in enumerate(STOCK):
            # As much as the tool can hide, so that a figure is of the tool and of the way it is laid and of nothing else.
            sheet = Sheet(WIDE, HIGH, x=column * WIDE, y=row * HIGH).passage(tool.how, tool.ink, tool.strength, multiply=tool.multiply)
            made = smaller(tool)
            share = sheet.lay(lambda pen: way(pen, made)).share()
            hidden, past = (part.sum() / whole.sum() for part in (np.minimum(share, whole), np.maximum(share - whole, 0)))
            notes.append(text(f"{hidden:.0%}\n{past:.0%}", classes="caption", white_space="pre", line_height=1.15, padding=(HIGH - 32, 0, 0, 6), height=HIGH, opacity=0.85))
            sheets[-1].append(sheet)
    heads = [box(text(tool.name, classes="label"), padding=(0, 0, 6, 4)) for tool in STOCK]
    return box(
        box(box(text("hidden, and past the edge", classes="caption")), *heads, display="grid", grid_template_columns=f"{FIRST}px repeat({len(STOCK)}, {WIDE}px)"),
        box(box(sides, width=FIRST),
            box(image(paper.uncut(sheets), width=WIDE * len(STOCK), height=HIGH * len(WAYS), position="absolute", left=0, top=0),
                box(notes, display="grid", grid_template_columns=f"repeat({len(STOCK)}, {WIDE}px)"), position="relative"), flex_direction="row"))


# The jug, larger: a mass and a hatch over it, the elbows it is swung from, a hatch that breathes, and one call against two.

SWINGS = ((3.35, 0.3), (4.5, 0.3))
MASS = [swung(BIG, (9, 22), *swing) for swing in SWINGS]


def massed() -> Element:
    """Strokes that swing and are pressed by the light, no two alike, and one line laid back and forth over them."""
    crayon, ink = next(tool for tool in STOCK if tool.name == "Crayon").brush, brush.ink
    sheet, chance = Sheet(326, 280), np.random.default_rng(3)
    sheet.passage("wax", VERMILION)
    for swing in MASS:
        for number, stroke in enumerate(swing.subpaths()):
            sheet.lay(lambda pen: brush.paint(pen, stroke, crayon, color="white", size=13, pressure=chance.uniform(0.02, 0.9), seed=number), stroke_box(stroke))
    sheet.lay(lambda pen: brush.paint(pen, BIG, crayon, color="white", size=7))
    line = joined(brush.hatch(BIG, (26, 9, 4), angle="-68deg", fill_rule=RULE))
    sheet.passage("ink", VIOLET, 1).lay(lambda pen: brush.paint(pen, line, ink, color="white", size=1.8, pressure=1))
    return kit.figure(kit.well(image(sheet.image(), width=326, height=280), padding=0, height=280), label="A mass, and a hatch over it",
                      code="joined(brush.hatch(JUG, (26, 9, 4)))", caption="Two swings, no stroke of them pressed like another. Then one line, which goes on over whatever parts it.")


def stroke_box(stroke: Path) -> tuple[float, float, float, float]:
    left, top, wide, high = stroke.bounds()
    return left - 24, top - 24, wide + 48, high + 48


def elbows() -> Element:
    def draw(pen: Graphics):
        places = [elbow_of(BIG, *swing) for swing in SWINGS]
        x, y, width, height = BIG.bounds()
        left, top = np.min([*(place[:2] for place in places), (x, y)], 0) - 20
        right, foot = np.max([*(place[:2] for place in places), (x + width, y + height)], 0) + 20
        scale = min(pen.width / (right - left), pen.height / (foot - top))
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(scale)
        pen.translate(-(left + right) / 2, -(top + foot) / 2)
        for swing, (across, down, _), color in zip(MASS, places, (kit.PALETTE.warm, kit.PALETTE.figure)):
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(1 / scale)
            pen.path(swing)
            pen.stroke_dasharray((5 / scale, 4 / scale))
            for end in (swing.subpaths()[0], swing.subpaths()[-1]):
                pen.line(across, down, *end.point_at_length(end.length() / 2)[:2])
            pen.stroke_dasharray(None)
            pen.no_stroke()
            pen.fill(color)
            pen.circle(across, down, 5 / scale)
    return kit.figure(kit.well(draw, padding=0, height=280), label="From two elbows", code="swung(JUG, (9, 22), turn, reach)",
                      caption=" and ".join(str(len(swing.subpaths())) for swing in MASS) + " strokes. An arm turns about its elbow, so what it lays is an arc.")


def breathing(time) -> Element:
    def draw(pen: Graphics):
        open_by = 0.5 - 0.5 * cos(time() * tau_of(7))
        lines = brush.hatch(BIG, (7 + 18 * open_by, 7, 7 + 18 * (1 - open_by)), angle=-0.6 + 0.5 * sin(time() * tau_of(11)), fill_rule=RULE)
        brush.paint(pen, lines, brush.ink, color=SOOT, size=4.2, pressure=(0.2, 1, 0.3))
    return kit.figure(kit.well(draw, padding=0, height=280, background=CREAM), label="A hatch that breathes", code="brush.hatch(JUG, (near, 7, far), angle=turn)",
                      caption="Moving. Three gaps, and the lines stand between them as they change. The hole is cut in each.")


def tau_of(seconds: float) -> float:
    return 2 * pi / seconds


def once_or_twice() -> Element:
    """One region hatched both ways in a marker: as one stroke of many lines, and as two."""
    region, _ = fitted(silhouette(STILL), 320, 140, 5)
    ways = [brush.hatch(region, 15, angle=way, fill_rule=RULE) for way in ("40deg", "-50deg")]
    both = Path()
    for way in ways:
        both.extend(way)

    def draw(pen: Graphics):
        tool = replace(brush.marker, size=8)
        brush.paint(pen, both.transformed((1, 0, 0, 1, -62, 0)), tool, color="#8d9a93")
        for way in ways:
            brush.paint(pen, way.transformed((1, 0, 0, 1, 62, 140)), tool, color="#8d9a93")
        pen.no_stroke()
        pen.fill(kit.PALETTE.figure)
        pen.text_style(kit.SANS, 12)
        pen.text("one call", 200, 76)
        pen.text("two calls", 52, 216)
    return kit.figure(kit.well(draw, padding=0, height=280, background=CREAM), label="Laid as one, or as two", code="brush.paint(pen, both, brush.marker)",
                      caption="A marker darkens where two calls cross. What one call lays is one stroke to it, however many lines that has.")


def part(time) -> Element:
    return box(kit.comparison(massed(), elbows(), breathing(time), once_or_twice()), crossing(), gap=26)
