"""One value that two hands move, played through the ears of the sketch: every figure is what `hear` and its rule did with real messages.

The fader was left where the value stood. An encoder then turns the value
down, and the hand comes back to the fader, goes up, down past where it began,
and up again. What differs is where that fader stands by then, and who knows:

- a plain fader stands where it was left;
- a motor has brought it to the value, but the rule still goes by what the hand said last;
- a motor has brought it, and the rule is told so by `brought`;
- an encoder with no end stands nowhere.

EDIT THESE FIRST
  STOOD, TURNED_TO: where the fader was left, and where the encoder brings the value. HAND: where the hand goes, and when.
"""

from typing import NamedTuple

import numpy as np

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, text
from sigil.motion import clamp, remap
from control_surfaces.devices import MOTOR, RATE
from control_surfaces.lanes import ASH, GREY, HAIR, INK, PALE, RED
from control_surfaces.taking import Ears, TAKEN, fader, hear, turned
from control_surfaces.wires import Said

FRAMES, SPAN = 60, 7
STOOD, TURNED_TO, TURNED = 0.7, 0.4, (0.4, 1.5)             # the encoder's part, and from when to when it is turned
DOWN, UP = 2.2, 6.3                                         # when the finger comes down on the fader, and lifts
HAND = [(2.4, None), (3.3, 0.8), (4.7, 0.15), (5.9, 0.6)]   # it sets out from where the fader stands
KINDS = {"A fader": "It stands where it was left.", "A motor, and the rule is not told": "It stands at the value. The rule goes by what the hand said last.",
         "A motor, and the rule is told": "Whoever tells the motor its place says it to the rule too.",
         "An endless encoder": "It has no place that could be wrong."}
PLAIN, UNTOLD, TOLD, ENDLESS = KINDS
RULES = {"jump": "The value goes to the hand.", "pickup": "The hand has no hold until it has been where the value stands.",
         "scaled": "Each goes as much of the way as it has left."}


class Played(NamedTuple):
    rows: np.ndarray                # for each frame its moment, the value, where the control stands, and whether the hand moved in vain
    brought: list[float]            # when the rule was told
    steps: list[tuple[float, float]]
    leap: float                     # the most the value went at one message of the hand
    dead: float                     # the seconds in which the hand moved and the value did not


def on_the_way(points: list[tuple[float, float]], at: float) -> float:
    for (before, start), (after, end) in zip(points, points[1:]):
        if at < after:
            return remap(clamp(at, before, after), before, after, start, end)
    return points[-1][1]


def two_hands(taken: str, kind: str) -> Played:
    """The same two hands on one value, a frame at a time."""
    ears, value = Ears(), STOOD

    def take(share: float, said: Said):
        nonlocal value
        value = share

    hear(ears, (fader(1), turned(16), turned(17)), take, lambda: value, taken)
    stands, played, brought, steps, leap, hand = STOOD, [], [], [], 0.0, None
    ears.tell(Said("/1/fader1", (STOOD,), "desk"))

    def turn_to(place: float, number: int, share: float) -> int:
        """As many steps as it takes to have turned so far, and how far that is by now."""
        while abs(share - place / 100) > 0.0051:
            step = 1 if share > place / 100 else -1
            place += step
            ears.tell(Said(f"/control/{number}", (step % 128,), "pads"))
            if number == 17:
                steps.append((at, value))
        return place

    first, second = 100 * STOOD, 100 * TURNED_TO
    for frame in range(SPAN * FRAMES):
        at, before, vain = frame / FRAMES, value, False
        if at < TURNED[1] + 0.1:
            first = turn_to(first, 16, on_the_way([(TURNED[0], STOOD), (TURNED[1], TURNED_TO)], at))
        elif HAND[0][0] <= at < UP and frame % (FRAMES // RATE) == 0:
            hand = hand or [(HAND[0][0], TURNED_TO if kind == ENDLESS else stands), *HAND[1:]]
            place = on_the_way(hand, at)
            if kind == ENDLESS:
                came = second
                second = turn_to(second, 17, place)
                moved = second != came
            elif moved := place != stands:
                stands = place
                ears.tell(Said("/1/fader1", (round(place, 4),), "desk"))
            vain = moved and value == before
            leap = max(leap, abs(value - before))
        if kind in (UNTOLD, TOLD) and not DOWN <= at < UP and stands != value:
            stands += clamp(value - stands, -MOTOR / FRAMES, MOTOR / FRAMES)
            if kind == TOLD:
                ears.brought("/1/fader1", "desk", stands)
                brought.append(at)
        played.append((at, value, stands, vain))
    rows = np.array(played, dtype=float)
    return Played(rows, brought, steps, leap, rows[:, 3].sum() / RATE)


def plot(pen: Graphics, ways: list[Played], kind: str, foot: float) -> None:
    """The value in black, dashed where the control stands, and rose for as long as the hand moves in vain."""
    def at(times, shares):
        return np.stack([pen.width * times / SPAN, 4 + (pen.height - foot - 4) * (1 - shares)], 1)

    pen.no_stroke()
    pen.fill(PALE)
    for time, *_, vain in ways[0].rows:
        if vain:
            pen.rect(pen.width * time / SPAN, 0, pen.width / SPAN / RATE + 0.5, pen.height - foot)
    pen.fill(HAIR)
    pen.rect(0, pen.height - foot, pen.width, 0.5)
    pen.no_fill()
    for made in ways:
        rows = made.rows
        if kind != ENDLESS:
            pen.stroke(GREY)
            pen.stroke_width(1.25)
            pen.stroke_dasharray([3, 3])
            pen.polygon(at(rows[:, 0], rows[:, 2]), closed=False)
            pen.stroke_dasharray([])
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.polygon(at(rows[:, 0], rows[:, 1]), closed=False)
    pen.no_stroke()


def figures(ways: list[Played]) -> Element:
    return kit.output({"greatest step": f"{100 * max(made.leap for made in ways):.0f} in 100",
                       "moved in vain": f"{max(made.dead for made in ways):.2f} s"})


def hands(taken: str, kind: str) -> Element:
    made = [two_hands(taken, kind)]
    return box(canvas(lambda pen: plot(pen, made, kind, 4), height=78), figures(made), gap=6)


def all_rules(kind: str, height: float) -> Element:
    """The three rules on one plot, where they come to one line, with what the control was told under it."""
    made = [two_hands(taken, kind) for taken in TAKEN]
    foot = 58 if kind == TOLD else 22

    def draw(pen: Graphics):
        plot(pen, made, kind, foot)
        pen.text_style(kit.SANS, 10)
        for second in range(1, SPAN):
            pen.fill(HAIR)
            pen.rect(pen.width * second / SPAN, 0, 1, pen.height)
            pen.fill(ASH)
            pen.text(f"{second} s", pen.width * second / SPAN + 4, pen.height - 2)
        pen.fill(INK)
        pen.text("all three rules, in one line", 4, 12)
        if kind == ENDLESS:
            pen.fill(GREY)
            for at, share in made[0].steps:
                pen.circle(pen.width * at / SPAN, 4 + (pen.height - foot - 4) * (1 - share), 1.8)
            return
        line, down = pen.height - foot, pen.width * DOWN / SPAN
        pen.fill(INK)
        pen.rect(down, line + 10, pen.width * (UP - DOWN) / SPAN, 4)
        pen.text("a finger is on it", down, line + 26)
        pen.fill(RED)
        for at in made[0].brought:
            pen.rect(pen.width * at / SPAN, line + 5, 1, 13)
        pen.text("told", pen.width * TURNED[0] / SPAN, line + 30)

    return box(canvas(draw, height=height), figures(made), gap=6)


def crossing() -> list[Element]:
    """The cells after the heads: a rule to a row and a control to a column. A control for which every rule comes to one line has one cell."""
    cells = []
    for place, (rule, said) in enumerate(RULES.items()):
        cells += [box(text(f'taken="{rule}"', classes="code", color=kit.PALETTE.foreground), text(said, classes="caption"), gap=4),
                  hands(rule, PLAIN), hands(rule, UNTOLD)]
        if not place:
            cells += [box(all_rules(kind, 356), grid_row="span 3") for kind in (TOLD, ENDLESS)]
    return cells
