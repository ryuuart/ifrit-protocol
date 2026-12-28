"""One pear by every tool, on one uncut sheet of paper, with what a pass of each hides read beside it."""

from dataclasses import replace

import numpy as np

from sigil import Graphics, Image, Path, brush, kit
from sigil.elements import Element, box, canvas, image, text

from brushes import paper
from brushes.forms import STALK, Line, Still, bowed, curve, pear, table_at
from brushes.paper import TONED, Sheet
from brushes.tools import CHALK, TOOLS, Tool, darker, drawn, lighter

ACROSS, WIDE, HIGH = 6, 1360, 954
CELL, TALL, SCALE = WIDE / ACROSS, HIGH / 3, 114
ONE = Still({"pear": pear(0, 0)}, table_at((-0.75, 0.72), (-0.9, 1.55)), SCALE, (0, 0), window=(-0.72, 0.02, 0.84))
STEPS = (0.86, 0.60, 0.40, 0.22)                # the lights below which each further wash is laid


def stalk() -> Line:
    drawn_out = curve(STALK)
    at = ONE.seen(np.stack([bowed(np.array(1.24)) - 0.02 + drawn_out[:, 0], 0 * drawn_out[:, 0], drawn_out[:, 1]], 1))
    return Line(at, np.linspace(0.05, 0.3, len(at)))


def darkest_below(lines: list[Line], level: float) -> Path:
    """What is darker than a level, as one region: the first and the last of it on every line, joined down one side and up the other."""
    ends = [max(parts, key=lambda part: part.along[-1]).at[[0, -1]] for line in lines if (parts := list(line.where(line.light < level, 3)))]
    return Path.polygon(np.concatenate([[end[0] for end in ends], [end[1] for end in ends[::-1]]])) if len(ends) > 2 else Path()


FORM, SHADOW, UPRIGHT = ONE.rounds("pear", 44), ONE.lengths("table", 40), ONE.lengths("pear", 76)
EDGE = Line(np.array([ONE.outline("pear").point_at_length(at)[:2] for at in np.linspace(0, ONE.outline("pear").length(), 240)]), np.zeros(240))
EVERY = {gap: ONE.rounds("pear", round(SCALE * 1.5 / gap)) for gap in (3, 4.5, 6, 8)}


def lines_of_tone(pen: Graphics, tool: Tool, moved) -> None:
    """Tone by a tool that has no grey: lines that come in where it is darker, cross where it is darker still, and swell if they can."""
    gap = {"Technical pen": 4.5, "Nib": 8}.get(tool.name, 6)
    swells = bool(tool.brush.size_by)
    for lines, white, share in ((EVERY[gap], 0.60, 1), (SHADOW[::5], 0.42, 1), (UPRIGHT[::3], 0.27, 0.8), (EVERY[3], 0.15, 0.7)):
        press = (lambda light: np.clip((white - light) / white, 0, 1) ** 0.7 * share) if swells else lambda light: np.where(light < white, 1.0, 0)
        drawn(pen, [moved(line) for line in lines], tool.brush, press)


def drawn_pear(sheet: Sheet, tool: Tool, x: float, y: float) -> None:
    """The pear and its shadow at a place of the sheet, as this tool can say them."""
    moved = lambda line: line.moved(x, y)
    box_of_it = (x - 0.42 * CELL, y - 200, 1.12 * CELL, 250)
    size = tool.brush.size
    if tool.way == "press":
        inks = [(tool.ink, lighter if tool.ink == CHALK else darker)] + ([(CHALK, lighter)] if tool.name == "Black and white" else [])
        for ink, press in inks:
            sheet.passage("dry", ink)
            apart = max(1, round(size / 9))
            if press is darker:
                sheet.lay(lambda pen: drawn(pen, [moved(line) for line in SHADOW[::apart]], tool.brush, darker, seed=500), box_of_it)
                sheet.lay(lambda pen: [brush.paint(pen, moved(line).path(), tool.brush, color="white", size=min(size, 5), pressure=press)
                                       for line, press in ((stalk(), 1), (EDGE, 0.34))], box_of_it)
            elif tool.name == "White charcoal":
                sheet.lay(lambda pen: [brush.paint(pen, moved(line).path(), tool.brush, color="white", size=4, pressure=0.7) for line in (stalk(), EDGE)], box_of_it)
            sheet.lay(lambda pen: drawn(pen, [moved(line) for line in FORM[::apart]], tool.brush, press), box_of_it)
    elif tool.way == "lines":
        sheet.passage("ink", tool.ink, 1).lay(lambda pen: lines_of_tone(pen, tool, moved), box_of_it)
        sheet.lay(lambda pen: [brush.paint(pen, moved(line).path(), tool.brush, color="white", pressure=press, size=min(tool.brush.size, broad))
                               for line, press, broad in ((stalk(), 0.7, 9), (EDGE, 0.2, 1.6))], box_of_it)
    elif tool.way == "steps":
        for level in STEPS:
            for lines in (FORM, SHADOW):
                region = darkest_below(lines, level if lines is FORM else level * 0.7).transformed((1, 0, 0, 1, x, y))
                if region.length():
                    sheet.passage(tool.how, tool.ink, 0.8, multiply=True)
                    edge = {"edge": 0.7} if tool.how == "wet" else {}
                    sheet.lay(lambda pen: brush.fill(pen, region, tool.brush, color="white", angle="12deg", **edge), box_of_it)
        sheet.passage(tool.how, tool.ink, 0.9, multiply=True)
        sheet.lay(lambda pen: brush.paint(pen, moved(stalk()).path(), tool.brush, color="white", size=5), box_of_it)
    else:
        sheet.passage("ink", tool.ink)
        for number, lines in enumerate((SHADOW[::5], FORM[::5])):
            sheet.lay(lambda pen: drawn(pen, [moved(line) for line in lines], replace(tool.brush, density_by=brush.Drive("pressure", (0, 1))), darker, seed=9 * number), box_of_it)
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
        sheet.passage(tool.how, "black", 1).lay(lambda pen: brush.paint(pen, line, tool.brush, color="white", pressure=pressure, seed=number))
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
        drawn_pear(sheet, tool, CELL * (number % ACROSS + 0.37), TALL * (number // ACROSS) + 198)
    return sheet.image()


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
    return box(image(sheet_of_pears(), width=WIDE, height=HIGH, position="absolute", left=0, top=0),
               box(notes, display="grid", grid_template_columns=f"repeat({ACROSS}, minmax(0, 1fr))", width=WIDE), width=WIDE, height=HIGH, position="relative")
