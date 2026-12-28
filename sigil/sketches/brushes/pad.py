"""A sheet to draw on. What is drawn stays on it, and a hand that the clock moves draws until yours does."""

from dataclasses import replace

import numpy as np

from sigil import Frame, Graphics, brush, kit, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed, signal

from brushes.forms import Line
from brushes.paper import TONED, Sheet
from brushes.pears import EDGE, FORM, SHADOW, UPRIGHT, stalk
from brushes.tools import CHALK, PETROL, SANGUINE, SOOT, STICK, VERMILION

BROAD, TALL = 899, 400
QUICK = 1200                                    # units a second at which a hand no longer presses at all
STEP = 12                                       # units from one place that the clock tells to the next
KEPT = 90                                       # how many of the last places are drawn in the chart

TOOLS = {
    "Charcoal": ("dry", replace(STICK, size=9)), "Pastel": ("powder", replace(brush.pastel, size=28, hardness=1)),
    "Crayon": ("wax", replace(brush.crayon, size=12)), "Ink": ("ink", replace(brush.ink, size=9)), "Marker": ("ink", replace(brush.marker, size=20)),
    "Eraser": ("lifted", replace(STICK, size=22)),
}
INKS = {"Soot": SOOT, "Chalk": CHALK, "Red chalk": SANGUINE, "Vermilion": VERMILION, "Petrol": PETROL}


def few() -> list[tuple[str, str, Line, float]]:
    """A pear in as few strokes as it can be known by: each with its tool, its ink, its line and how hard it is pressed."""
    move = dict(x=BROAD * 0.42, y=TALL * 0.89, scale=1.95)

    def darkest(line: Line, white: float = 0.5) -> Line:
        return max(line.where(line.light < white), key=lambda part: part.along[-1])

    def lightest(line: Line) -> Line:
        return max(line.where(line.light > 0.62), key=lambda part: part.along[-1])
    pale = sorted((line for line in UPRIGHT if (line.light > 0.62).sum() > 0.35 * len(line.light)), key=lambda line: line.at[:, 0].min())
    cast = [line for line in SHADOW if (line.light < 0.35).sum() > 20]
    # Round the form from its neck to its foot where it is dark, down it where it is light, and along the table behind it.
    dark = [darkest(line, 0.46) for line in FORM if (line.light < 0.46).sum() > 6]
    dark.sort(key=lambda line: line.at[:, 1].mean())
    made = [("Charcoal", "Soot", EDGE, 0.40), ("Charcoal", "Soot", stalk(), 0.95)]
    made += [("Pastel", "Soot", dark[at], press) for at, press in zip(np.linspace(1, len(dark) - 2, 10).astype(int), (0.65, 0.6, 0.55, 0.5, 0.5, 0.55, 0.6, 0.7, 0.75, 0.8))]
    made += [("Pastel", "Chalk", lightest(pale[at]), 0.75) for at in (len(pale) // 5, len(pale) // 2)]
    made += [("Pastel", "Soot", darkest(line, 0.35), 0.7) for line in (cast[len(cast) // 3], cast[2 * len(cast) // 3])]
    return [(tool, ink, line.moved(**move), press) for tool, ink, line, press in made]


def paced(line: Line, press: float) -> np.ndarray:
    """When the hand of the clock is at every step of a stroke: as slow as it has to be to press as hard as is wanted, by the rule in Hand.move."""
    at = np.append(np.arange(STEP, line.along[-1], STEP), line.along[-1])
    wanted = press * np.sin(np.pi * np.clip(at / line.along[-1], 0.08, 0.92)) ** 0.5
    return np.cumsum(np.diff(at, prepend=0) / (QUICK * (1 - wanted)))


class Hand:
    """What is on the sheet, and the stroke that is being made."""

    def __init__(self):
        self.sheet, self.places, self.strokes = Sheet(BROAD, TALL, TONED, x=60, y=40), [], 0

    def clear(self):
        self.sheet.pixels[:] = self.sheet.bare
        self.sheet.passage("ink", SOOT).show(np.s_[:, :])
        self.places, self.strokes = [], 0

    def down(self, tool: str, ink: str, x: float, y: float, seconds: float):
        how, self.brush = TOOLS[tool]
        self.sheet.passage(how, INKS[ink], multiply=self.brush.blend_mode == "multiply", flat=how == "ink")
        self.places, self.strokes = [(x, y, seconds, 0.0, 0.0)], self.strokes + 1

    def move(self, x: float, y: float, seconds: float):
        """On to a place. A pointer tells no pressure, so a hand that goes slowly is taken to press."""
        before = self.places[-1]
        gone = float(np.hypot(x - before[0], y - before[1]))
        if gone < 2:
            return
        speed = 0.6 * before[3] + 0.4 * gone / max(seconds - before[2], 1 / 240)
        press = 0.5 * before[4] + 0.5 * max(0.12, 1 - speed / QUICK)
        self.places.append((x, y, seconds, speed, press))
        reach = 3 * self.brush.size
        room = min(x, before[0]) - reach, min(y, before[1]) - reach, abs(x - before[0]) + 2 * reach, abs(y - before[1]) + 2 * reach
        piece = Line(np.array([before[:2], (x, y)]), np.zeros(2)).path()
        self.sheet.lay(lambda pen: brush.paint(pen, piece, self.brush, color="white", pressure=(before[4], press), tilt=0.35, seed=len(self.places)), room)


def part(time) -> Element:
    hand, script = Hand(), few()
    tool, ink, yours, changed = signal("Charcoal"), signal("Soot"), signal(False), signal(0)
    begun = signal(0.0)
    clocks = [paced(line, press) for *_, line, press in script]
    starts = np.concatenate([[0], np.cumsum([clock[-1] + 0.4 for clock in clocks])])
    at = {"stroke": -1, "told": 0}              # the stroke of the script that is being made, and how many places of it are told
    sheet = {}

    def again():
        hand.clear()
        at.update(stroke=-1, told=0)
        begun.set(time())
        changed.set(changed() + 1)

    @use_frame
    def draw_by_itself(_: Frame):
        if yours():
            return
        now = time() - begun()
        if now > starts[-1] + 5 or now < 0:
            again()
            return
        while at["stroke"] + 1 < len(script) and now >= starts[at["stroke"] + 1]:
            finish(at["stroke"], np.inf)
            at.update(stroke=at["stroke"] + 1, told=0)
            name, color, line, _ = script[at["stroke"]]
            tool.set(name)
            ink.set(color)
            hand.down(name, color, *line.at[0], 0)
        finish(at["stroke"], now - starts[max(at["stroke"], 0)])

    def finish(stroke: int, seconds: float):
        """Moves the hand along a stroke of the script to where it is so many seconds into it, a step at a time, as a pointer would tell of it."""
        if stroke < 0:
            return
        line, clock = script[stroke][2], clocks[stroke]
        while at["told"] < len(clock) and clock[at["told"]] <= seconds:
            gone = min((at["told"] + 1) * STEP, line.along[-1])
            hand.move(*(float(np.interp(gone, line.along, line.at[:, each])) for each in (0, 1)), float(clock[at["told"]]))
            at["told"] += 1
        changed.set(changed() + 1)

    def begin(whose: str):
        yours.set(whose == "A clean sheet")
        again()

    def down(event):
        if not yours():
            hand.clear()
            yours.set(True)
        event.set_pointer_capture()
        hand.down(tool(), ink(), *sheet["pad"].to_local(event.x, event.y), time())
        changed.set(changed() + 1)

    def move(event):
        if event.pressed and yours():
            hand.move(*sheet["pad"].to_local(event.x, event.y), time())
            changed.set(changed() + 1)

    def picture(pen: Graphics):
        changed()
        pen.image(hand.sheet.image(), 0, 0, BROAD, TALL)
        if hand.places and not yours():
            pen.no_fill()
            pen.stroke(kit.PALETTE.warm)
            pen.stroke_width(1.5)
            pen.circle(*hand.places[-1][:2], 9)

    def lately(which: int, most: float):
        changed()
        last = hand.places[-KEPT:]
        return [(number, min(place[which] / most, 1)) for number, place in enumerate(last)] if len(last) > 1 else [(0, 0), (1, 0)]

    def last(which: int) -> float:
        changed()
        return hand.places[-1][which] if hand.places else 0.0

    def chips(names, press, chosen=lambda: None):
        def one(name: str) -> Element:
            return text(name, classes="label", padding=(5, 10), on_click=lambda: press(name),
                        color=computed(lambda: "white" if chosen() == name else kit.PALETTE.figure),
                        background=computed(lambda: kit.PALETTE.figure if chosen() == name else kit.PALETTE.cell))
        return box([one(name) for name in names], flex_direction="row", flex_wrap="wrap", gap=6)

    sheet["pad"] = canvas(picture, width=BROAD, height=TALL, on_pointer_down=down, on_pointer_move=move)
    side = box(
        kit.figure(chips(TOOLS, tool.set, tool), label="With"), kit.figure(chips(INKS, ink.set, ink), label="In"),
        kit.figure(chips(["A clean sheet", "Show me again"], begin), label="On"),
        kit.meter(computed(lambda: min(last(3) / QUICK, 1)), "speed", computed(lambda: f"{last(3):,.0f} a second")),
        kit.meter(computed(lambda: last(4)), "pressure, from the speed", computed(lambda: f"{last(4):.2f}")),
        text(computed(lambda: (changed(), f"{hand.strokes} stroke{'s' * (hand.strokes != 1)} on the sheet, and {len(hand.places)} places told of the last")[1]), classes="caption"),
        kit.figure(kit.chart(computed(lambda: lately(4, 1)), marked=True, height=48, y=(0, 1), y_ticks=(0, 1), x_ticks={}),
                   caption=f"The pressure at the last {KEPT} places. A pointer tells where it is and not how hard it is held, so here a slow hand presses. The hand of the clock keeps to that rule: it slows down to press."),
        gap=16)
    return kit.columns(kit.well(sheet["pad"], padding=0, height=TALL), side, spans=(8, 4))
