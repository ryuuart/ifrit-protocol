"""One pear by every tool, on one uncut sheet of paper, with what a pass of each hides read beside it."""

from dataclasses import replace

import numpy as np

from sigil import Graphics, Image, Path, brush, kit, paths
from sigil.brush import Drive
from sigil.color import rgba
from sigil.elements import Element, box, canvas, image, text

from brushes import paper
from brushes.forms import STALK, Line, Still, bowed, curve, pear, table_at
from brushes.paper import CREAM, TONED, Sheet
from brushes.tools import CHALK, PETROL, SOOT, TOOLS, Tool, darker, drawn, lighter, named

ACROSS, WIDE, HIGH = 6, 1360, 954
CELL, TALL, SCALE = WIDE / ACROSS, HIGH / 3, 114
ONE = Still({"pear": pear(0, 0)}, table_at((-0.75, 0.72), (-0.9, 1.55)), SCALE, (0, 0), window=(-0.72, 0.02, 0.84))
STEPS = (0.62, 0.42, 0.22)                      # the lights below which each further wash is laid, over a first that is laid all over


def stalk(still: Still = ONE) -> Line:
    drawn_out = curve(STALK)
    at = still.seen(np.stack([bowed(np.array(1.24)) - 0.02 + drawn_out[:, 0], 0 * drawn_out[:, 0], drawn_out[:, 1]], 1))
    return Line(at, np.linspace(0.05, 0.3, len(at)))


FORM, SHADOW, UPRIGHT = ONE.rounds("pear", 44), ONE.lengths("table", 40), ONE.lengths("pear", 76)
OUTLINE = ONE.outline("pear")
EDGE = Line(np.array([OUTLINE.point_at_length(at)[:2] for at in np.linspace(0, OUTLINE.length(), 240)]), np.zeros(240))
EVERY = {gap: ONE.rounds("pear", round(SCALE * 1.5 / gap)) for gap in (3, 4.5, 6, 8)}


def eased(ends: np.ndarray, over: int = 7) -> np.ndarray:
    """A row of places with each drawn toward those about it, as a brush goes round a corner."""
    return np.stack([np.convolve(np.pad(part, over // 2, mode="edge"), np.full(over, 1 / over), "valid") for part in ends.T], 1)


def darker_than(level: float) -> Path:
    """The part of the pear that is darker than a level, as one region: its first and its last on every round, joined down one side and up the other."""
    ends = []
    for line in FORM:
        if parts := list(line.where(line.light < level, 3)):
            part = max(parts, key=lambda part: part.along[-1])
            # Where it runs to the edge of the pear it is carried over, and cut there below.
            beyond = [-8 * (part.at[0] == line.at[0]).all(), 8 * (part.at[-1] == line.at[-1]).all()]
            ends.append(part.at[[0, -1]] + np.stack([beyond, [0, 0]], 1))
    ends += [ends[-1] + (0, down) for down in (8, 16, 24, 32)]
    left, right = np.array(ends).transpose(1, 0, 2)
    return paths.intersect(Path.polygon(np.concatenate([eased(left), eased(right)[::-1]])), OUTLINE)


def lightest() -> Path:
    """The one light that is left bare: an oval on the shoulder that is turned to the window, bent as the pear is."""
    way = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    return Path.polygon(ONE.seen(ONE.things["pear"].place(0.50 + 0.09 * np.sin(way), -0.115 + 0.028 * np.cos(way))))


def cast(least: float = 0, most: float = 1) -> Path:
    """The shadow on the table as one region that goes in under the pear: every round of it, thrown along the light, taken together."""
    along, turn = np.meshgrid(np.linspace(least, most, 60), np.linspace(0, 1, 60, endpoint=False), indexing="ij")
    rounds = [Path.polygon(ONE.cast(row)) for row in ONE.things["pear"].place(along, turn)]
    return paths.subtract(paths.union(*rounds), OUTLINE)


#: The pear in washes, from the first to the last: all of it but for one light, then what is darker, and the shadow in two.
WASHES = [paths.subtract(OUTLINE, lightest()), cast(), *(darker_than(level) for level in STEPS), cast(0, 0.45)]


def hatching(gap: float, lean: float, name: str = "pear") -> list[Line]:
    """Lines laid slantwise side by side as a hand hatches: over the pear they bend with it, and on the table they lie flat."""
    if name == "table":
        turn, reach, broad = np.linspace(0, 1, 60), 0.5 * lean, 2.45 * SCALE
    else:
        turn, reach, broad = np.linspace(-0.27, 0.27, 170), lean, 1.55 * SCALE
    share = np.linspace(0, 1, len(turn))
    lines = []
    for start in np.arange(-max(reach, 0), 1 - min(reach, 0), gap / broad):
        along = start + reach * share
        within = (along > 0.005) & (along < 0.995)
        if within.sum() > 6:
            lines += ONE.line(name, along[within], turn[within])
    return lines


def lines_of_tone(pen: Graphics, tool: Tool, moved) -> None:
    """Tone by a tool that has no grey: lines that come in where it is darker, cross where it is darker still, and swell if they can."""
    gap = {"Technical pen": 4.5, "Nib": 8}.get(tool.name, 6)
    swells = bool(tool.brush.size_by)
    for lines, white, share in ((EVERY[gap], 0.60, 1), (SHADOW[::5], 0.42, 1), (UPRIGHT[::3], 0.27, 0.8), (EVERY[3], 0.15, 0.7)):
        press = (lambda light: np.clip((white - light) / white, 0, 1) ** 0.7 * share) if swells else lambda light: np.where(light < white, 1.0, 0)
        drawn(pen, [moved(line) for line in lines], tool.brush, press)


def pressed(sheet: Sheet, tool: Tool, ink: str, press, moved, box_of_it) -> None:
    """The pear by a broad dry stick that goes round it, harder and softer. With a light ink it is only its lights."""
    sheet.passage(tool.how, ink, tool.strength)
    apart = max(1, round(tool.brush.size / 9))
    if press is darker:
        sheet.lay(lambda pen: drawn(pen, [moved(line) for line in SHADOW[::apart]], tool.brush, darker, seed=500), box_of_it)
        sheet.lay(lambda pen: [brush.paint(pen, moved(line).path(), tool.brush, color="white", size=min(tool.brush.size, 5), pressure=hard)
                               for line, hard in ((stalk(), 1), (EDGE, 0.42))], box_of_it)
    sheet.lay(lambda pen: drawn(pen, [moved(line) for line in FORM[::apart]], tool.brush, press), box_of_it)


def hatched(sheet: Sheet, tool: Tool, moved, box_of_it) -> None:
    """The pear by a point: hatched, and hatched across that where it is darker, inside a line."""
    sheet.passage(tool.how, tool.ink, tool.strength)
    for number, (gap, lean, white) in enumerate(zip(tool.gaps, (-0.42, 0.34, -0.08), (0.70, 0.44, 0.30))):
        press = lambda light: darker(light, white, 0.8, 1)
        sheet.lay(lambda pen: drawn(pen, [moved(line) for line in hatching(gap, lean)], tool.brush, press, seed=300 * number), box_of_it)
        sheet.lay(lambda pen: drawn(pen, [moved(line) for line in hatching(1.6 * gap, -lean, "table")], tool.brush, lambda light: darker(light, white - 0.12, 0.7, 0.9), seed=900 + 300 * number), box_of_it)
    fine = min(tool.brush.size, 2.4)
    sheet.lay(lambda pen: [brush.paint(pen, moved(line).path(), tool.brush, color="white", size=size, pressure=hard) for line, size, hard in ((EDGE, fine, 0.62), (stalk(), 1.6 * fine, 1))], box_of_it)


def washed(sheet: Sheet, tool: Tool, x: float, y: float, scale: float = 1) -> None:
    """The pear in washes, each laid flat and left to dry before the next."""
    for region in WASHES:
        sheet.passage(tool.how, tool.ink, 0.8, multiply=True)
        edge = {"edge": 0.7} if tool.how == "wet" else {}
        sheet.lay(lambda pen: brush.fill(pen, region.transformed((scale, 0, 0, scale, x, y)), tool.brush, color="white", angle="12deg", **edge))


def drawn_pear(sheet: Sheet, tool: Tool, x: float, y: float) -> None:
    """The pear and its shadow at a place of the sheet, as this tool can say them."""
    moved = lambda line: line.moved(x, y)
    box_of_it = (x - 0.42 * CELL, y - 200, 1.12 * CELL, 250)
    if tool.way == "press":
        pressed(sheet, tool, tool.ink, darker, moved, box_of_it)
    elif tool.way == "hatch":
        hatched(sheet, tool, moved, box_of_it)
    elif tool.way == "lines":
        sheet.passage(tool.how, tool.ink, 1).lay(lambda pen: lines_of_tone(pen, tool, moved), box_of_it)
        sheet.lay(lambda pen: [brush.paint(pen, moved(line).path(), tool.brush, color="white", pressure=press, size=min(tool.brush.size, broad))
                               for line, press, broad in ((stalk(), 0.7, 9), (EDGE, 0.2, 1.6))], box_of_it)
    elif tool.way == "steps":
        washed(sheet, tool, x, y)
        sheet.passage(tool.how, tool.ink, 0.9, multiply=True)
        sheet.lay(lambda pen: brush.paint(pen, moved(stalk()).path(), tool.brush, color="white", size=5), box_of_it)
    else:
        sheet.passage(tool.how, tool.ink)
        for number, lines in enumerate((SHADOW[::5], FORM[::5])):
            sheet.lay(lambda pen: drawn(pen, [moved(line) for line in lines], replace(tool.brush, density_by=Drive("pressure", (0, 1))), darker, seed=9 * number), box_of_it)
        sheet.lay(lambda pen: brush.paint(pen, moved(stalk()).path(), tool.brush, color="white", size=9), box_of_it)


HANDS, PASSES = (0.25, 1.0), 6
PATCH = 130, 44


def hides(tool: Tool, pressure: float) -> list[float]:
    """How much of the middle of a stroke is hidden after each of six passes, read from the pixels."""
    line = Path.line(-20, PATCH[1] / 2, PATCH[0] + 20, PATCH[1] / 2)
    sheet = Sheet(*PATCH, x=40)
    half = max(1, round(0.25 * tool.brush.size * paper.FINE))
    middle = np.s_[PATCH[1] - half:PATCH[1] + half, 40:-40]
    left, shares = np.ones(sheet.land.shape), []
    for number in range(PASSES):
        sheet.passage(tool.how, "black", tool.strength).lay(lambda pen: brush.paint(pen, line, tool.brush, color="white", pressure=pressure, seed=number))
        left = left * (1 - sheet.share())
        shares.append(float(1 - left[middle].mean()))
    return shares


def bars(light: list[float], full: list[float]) -> Element:
    """Six bars for a light hand and six for a full one, the first pass of each in red."""
    def draw(pen: Graphics):
        pen.no_stroke()
        for side, shares in enumerate((light, full)):
            for number, share in enumerate(shares):
                pen.fill(kit.PALETTE.warm if number == 0 else kit.PALETTE.figure)
                pen.rect(side * 50 + number * 7, 26 - 24 * share, 5, 24 * share)
            pen.fill(kit.PALETTE.ash)
            pen.rect(side * 50, 26, 40, 0.75)
    return canvas(draw, width=92, height=27, flex_shrink=0)


def sheet_of_pears() -> Image:
    sheet = Sheet(WIDE, HIGH)
    band = np.zeros(sheet.land.shape, np.float32)
    band[round((2 * TALL) * paper.FINE):, round(4 * CELL) * paper.FINE:] = 1
    sheet.tone(band, TONED)
    for number, tool in enumerate(TOOLS):
        drawn_pear(sheet, tool, *stands(number))
    # The charcoal once more on the toned half: its white alone, and its black and its white.
    for number, inks in ((16, ((CHALK, lighter),)), (17, ((SOOT, darker), (CHALK, lighter)))):
        x, y = stands(number)
        for ink, press in inks:
            pressed(sheet, named("Charcoal"), ink, press, lambda line: line.moved(x, y), (x - 0.42 * CELL, y - 200, 1.12 * CELL, 250))
    return sheet.image()


def stands(number: int) -> tuple[float, float]:
    """Where the pear of a cell has its foot."""
    return CELL * (number % ACROSS + 0.37), TALL * (number // ACROSS) + 198


def apart(ink: str, ground: str) -> str:
    """How far an ink stands off a ground, as the contrast of the one with the other."""
    low, high = sorted(float(paper.luminance(rgba(color)[:3])) for color in (ink, ground))
    return f"{(high + 0.05) / (low + 0.05):.1f} to 1"


SHORT, LONG = (24, 124), (170, 640)             # from where to where two strokes of one dry brush go
HOLDS = {
    "In stock: a share of the stroke": lambda: replace(brush.dry_brush, density_by=Drive("progress", (1, 0.85, 0.5, 0.25))),
    "By the way it has gone": lambda: replace(brush.dry_brush, density_by=Drive("distance", (1, 0.85, 0.5, 0.25), over=(0, 470))),
}


def runs_out(call) -> tuple[Sheet, list[float]]:
    """A short stroke and a long one of one brush, and how much each hides in the last of it."""
    sheet, left = Sheet(668, 56, x=200), []
    for start, end in (SHORT, LONG):
        sheet.passage("bristle", PETROL).lay(lambda pen: brush.paint(pen, Path.line(start, 28, end, 28), call(), color="white", size=36, pressure=1, seed=3))
        left.append(float(sheet.share()[24:88, (end - 24) * paper.FINE:(end - 6) * paper.FINE].mean()))
    return sheet, left


def dry_brushes() -> Element:
    said = {"In stock: a share of the stroke": "Both strokes run dry. The brush is told to do it over its progress, and that is all of a stroke however short.",
            "By the way it has gone": "The short one is still wet where it ends, as a brush is that was loaded once."}
    figures = []
    for name, call in HOLDS.items():
        sheet, (short, long) = runs_out(call)
        figures.append(kit.figure(image(sheet.image(), width="100%", height=56), label=name, code=kit.source(call),
                                  caption=f"{said[name]} Where it ends the short one hides {short:.0%}, and the long one {long:.0%}."))
    return kit.comparison(figures, columns=2)


def part(_) -> Element:
    notes = []
    for tool in TOOLS:
        light, full = (hides(tool, pressure) for pressure in HANDS)
        said = [f"{shares[0]:.0%}" if shares[0] == shares[1] else f"{shares[0]:.0%} to {shares[1]:.0%}"
                for shares in ((round(light[place], 2), round(full[place], 2)) for place in (0, -1))]
        notes.append(box(
            box(text(tool.name, classes="label", flex_grow=1), bars(light, full), flex_direction="row", align_items="flex-end"),
            text(tool.code(), classes="code"),
            text(f"{said[0]} at one pass, {said[1]} at six. {tool.cannot}", classes="caption"),
            gap=3, height=TALL, padding=(222, 14, 0, 14)))
    for name, code, said in (
            ("The charcoal in white", '"dry"  brush.charcoal', f"The one tool again, on toned paper. White stands off this ground {apart(CHALK, TONED)}, and off the cream {apart(CHALK, CREAM)}."),
            ("In black and in white", '"dry"  brush.charcoal', f"Black stands off it {apart(SOOT, TONED)}, so the paper does for all that lies between the two.")):
        notes.append(box(text(name, classes="label"), text(code, classes="code"), text(said, classes="caption", color=kit.PALETTE.figure), gap=3, height=TALL, padding=(222, 14, 0, 14)))
    sheet = box(image(sheet_of_pears(), width=WIDE, height=HIGH, position="absolute", left=0, top=0),
                box(notes, display="grid", grid_template_columns=f"repeat({ACROSS}, minmax(0, 1fr))", width=WIDE), width=WIDE, height=HIGH, position="relative")
    return box(sheet, dry_brushes(), gap=26)
