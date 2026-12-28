"""A drum has one way round: one unit of the board taken out, what a change costs by where its letters are, and a step that is missed."""

from math import cos, floor, pi, sin

import numpy as np

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas
from sigil.kit import LightPanel
from sigil.signals import computed, signal
from sigil.world import camera, cuboid, cylinder, group, instances, material, model, texture

from feed_doors.board import CARD, DRUM, FLAPS, SHEET, flaps_between, half, line, printed, sheet
from feed_doors.drawing import ASH, INK, PAPER, RED, filled, pictured, stroked, words

COUNT = len(DRUM)
WHEEL = 0.16                            # how far from the middle the cards hang
WAIT = 2.5                              # seconds from one letter told to the next
TOLD = "87654321"                       # the minutes that a drum is told, one after the other
PANELS = {
    "Window": LightPanel("-48deg", "32deg", 5, 2.2, 2.6, "#fff1dc", 5200, shadows=True),
    "Over": LightPanel("20deg", "70deg", 5, 5, 1.4, "#eef2ff", 1300),
    "Side": LightPanel("72deg", "16deg", 5, 1.0, 4, "#dfe8ff", 1500),
}


def lying(turn: float) -> np.ndarray:
    """How far each card is turned from hanging straight up at the front, for a wheel that has gone so many cards round.

    The one that shows its upper half stands up, the last to have fallen hangs down, all the others are spread between them behind,
    and the one that is falling goes round by the front.
    """
    past = (np.arange(COUNT) - floor(turn)) % COUNT          # 0 for the card that stands up, the last for the one that fell last
    angles = -pi * past / (COUNT - 1)
    falling = turn % 1
    if falling > 0:
        angles = -pi * np.maximum(past - falling, 0) / (COUNT - 1)
        angles[past == 0] = pi * falling
    return angles


def unit(turned) -> list:
    """The drum: forty cards on two wheels, what turns them, and what tells when it is once round."""
    worn = material(color_texture=texture(sheet(), density=1.5), roughness=0.5)
    steel, black, brass = material("#c4c7cc", metallic=1, roughness=0.3), material("#26272a", roughness=0.45), material("#d8a85a", metallic=1, roughness=0.32)
    things = []
    for place in range(COUNT):
        # The front of a card has the upper half of its letter, and the back the lower half of the one after: it is seen once the card has fallen.
        for upper, letter in ((True, place), (False, (place + 1) % COUNT)):
            def held(place=place, upper=upper):
                angle = lying(turned())[place]
                around = angle if upper else angle - pi
                return np.array([(0, 0, 0)]) + (0, WHEEL * cos(angle), WHEEL * sin(angle)), np.array([(around, 0, 0)])
            things.append(instances(model(half(letter, upper), material=worn), computed(lambda held=held: held()[0]), rotation=computed(lambda held=held: held()[1])))
    for side in (-1, 1):
        x = side * (CARD[0] / 2 + 0.035)
        things.append(group(cylinder(WHEEL + 0.05, 0.03, rotation=(0, 0, pi / 2), material=black),
                            *(cylinder(0.012, 0.036, position=(0, 0.13 * cos(way), 0.13 * sin(way)), rotation=(0, 0, pi / 2), material=steel) for way in np.linspace(0, 2 * pi, 8, endpoint=False)),
                            position=(x, 0, 0), rotation=computed(lambda: (2 * pi * turned() / COUNT, 0, 0))))
    things += [cylinder(0.022, 1.9, position=(0.25, 0, 0), rotation=(0, 0, pi / 2), material=steel),
               group(cylinder(0.30, 0.05, rotation=(0, 0, pi / 2), material=brass), *(cuboid(0.05, 0.035, 0.03, position=(0, 0.31 * cos(way), 0.31 * sin(way)), rotation=(way, 0, 0), material=brass)
                     for way in np.linspace(0, 2 * pi, COUNT, endpoint=False)), cuboid(0.06, 0.05, 0.05, position=(0, 0.22, 0), radius=0.01, material=material("#e4002b", roughness=0.35)),
                     position=(0.62, 0, 0), rotation=computed(lambda: (2 * pi * turned() / COUNT, 0, 0))),
               group(cylinder(0.085, 0.05, rotation=(0, 0, pi / 2), material=steel), position=(0.62, -0.385, 0), rotation=computed(lambda: (-2 * pi * turned() / 11, 0, 0))),
               cylinder(0.13, 0.30, position=(0.82, -0.385, 0), rotation=(0, 0, pi / 2), material=black), cylinder(0.134, 0.04, position=(0.90, -0.385, 0), rotation=(0, 0, pi / 2), material=steel),
               cuboid(0.05, 0.10, 0.10, position=(0.73, 0.22, 0), radius=0.01, material=material("#2f7f5a", roughness=0.5)),
               cuboid(0.02, 1.30, 0.70, position=(1.04, 0.0, 0), radius=0.008, material=black),
               cuboid(1.95, 0.05, 0.80, position=(0.25, -0.68, 0), radius=0.01, material=black)]
    return things


def opened() -> Element:
    """One unit of the board, told one minute less every few seconds, as a board is while an aircraft comes nearer."""
    at, told = signal(float(DRUM.index(TOLD[0]))), signal(0)

    @use_frame
    def turn(frame: Frame) -> None:
        letter = TOLD[int(frame.time / WAIT) % len(TOLD)]
        left = (DRUM.index(letter) - at()) % COUNT
        told.set(DRUM.index(letter))
        if left > 1e-6:
            by = min(left, FLAPS * frame.delta)
            at.set(float(round(at() + by)) % COUNT if by == left else (at() + by) % COUNT)

    scene = kit.studio(*unit(at), camera((-1.75, 0.75, 2.9), (0.17, -0.03, 0), fov="30deg"), panels=PANELS, reach=1.0, floor=-0.705, ground="#cfc9bb")
    said = computed(lambda: f"told {DRUM[told()]}, shows {DRUM[floor(at() + 1e-6) % COUNT]!r}, {round((told() - at()) % COUNT)} cards to go")
    return kit.figure(kit.well(scene, height=430, padding=0), label="One of the 288", code=said,
                      caption="Each card has the upper half of one letter on its face and the lower half of the one after on its back. The wheel lets them fall over the front, one at "
                              "a time, and has no way back. The red magnet passes the green sensor once a round, at the blank, and by nothing else does it know where it is.")


def costs() -> Element:
    """Every change from one letter to another, dark as it is long."""
    worst = "2", "1"

    def draw(pen: Graphics) -> None:
        cell, left, top_ = (pen.width - 34) / COUNT, 26, 26
        for row in range(COUNT):
            for column in range(COUNT):
                share = (column - row) % COUNT / (COUNT - 1)
                filled(pen, tuple(np.array((0.955, 0.949, 0.929)) * (1 - share) + np.array((0.078, 0.078, 0.063)) * share))
                pen.rect(left + column * cell, top_ + row * cell, cell - 0.5, cell - 0.5)
        for place, letter in enumerate(DRUM):
            words(pen, "␣" if letter == " " else letter, left + (place + 0.5) * cell, 20, 8.5, INK, align="center", face=kit.MONO)
            words(pen, "␣" if letter == " " else letter, 16, top_ + (place + 0.75) * cell, 8.5, INK, align="center", face=kit.MONO)
        row, column = map(DRUM.index, worst)
        stroked(pen, RED, 1.8)
        pen.rect(left + column * cell - 1, top_ + row * cell - 1, cell + 1.5, cell + 1.5)
        words(pen, f"from 2 to 1: {flaps_between(*worst)} cards", left + column * cell - 6, top_ + (row + 0.8) * cell, 11, PAPER, 700, align="right")

    return kit.figure(pictured(draw, 430, background=PAPER), label="What a change costs", code="(DRUM.index(b) - DRUM.index(a)) % 40",
                      caption="From the letter of a row to the letter of a column. Along the edge of the dark is what a board does all day: one more is a single card, one less a whole round.")


def lettered(pen: Graphics, said: str, x: float, y: float, wide: float, *, marked: bool = False) -> None:
    """Letters as the board has them."""
    high = wide * SHEET[1] / SHEET[0]
    for place, letter in enumerate(said):
        left = x + place * (wide + 1.5)
        filled(pen, "#26272a")
        pen.rect(left, y, wide, high, 1)
        filled(pen, "#ff6b7f" if marked else "#f6efdc")
        printed(pen, letter, left, y, wide, high)
        filled(pen, "#0c0c0d")
        pen.rect(left, y + high / 2 - 0.4, wide, 0.8)


def ways() -> Element:
    """The same four things to say, each two ways: by a board that goes by what it knows and by one that does not."""
    backward = " " + DRUM[1:28] + "9876543210" + ":."
    before = [line("14:20", "BRV 230", "PORTO", "17", "9 MIN"), line("14:20", "LQA 551", "TALLINN", "12", "8 MIN"), line("14:25", "NOV 642", "TROMSØ", "21", "12 MIN"), line("14:25", "KTA 377", "ATHENS", "6", "10 MIN")]
    moved = [*before[1:], line()]
    left = [line(), *before[1:]]
    up, stay = (sum(flaps_between(a, b) for a, b in zip(before, after)) for after in (moved, left))
    late = "".join(DRUM[(DRUM.index(letter) - 1) % COUNT] for letter in "LISBON")

    def pair(rows: list[tuple[str, str, str, bool]], wide: float = 17) -> Element:
        def draw(pen: Graphics) -> None:
            y = 4
            for name, said, told, bad in rows:
                lettered(pen, said, 0, y, wide)
                across = len(said) * (wide + 1.5) + 14
                if bad:
                    filled(pen, RED)
                    pen.rect(across, y + 1, 44, 14)
                    words(pen, "Broken", across + 5, y + 12, 10.5, PAPER, 700)
                words(pen, name, across + (50 if bad else 0), y + 12, 11, INK, 700)
                words(pen, told, across, y + 26, 10.5, ASH)
                y += 40
        return canvas(draw, height=40 * len(rows) + 2, width="100%")

    return box(
        kit.figure(pair([("digits that count up", "12", f"12 to 11 is {flaps_between('12', '11')} cards, over a second", True), ("digits that count down", "11", f"12 to 11 is {flaps_between('12', '11', backward)} card", False)]),
                   label="One minute less", caption="A board of arrivals counts down. Its digits printed the other way round would turn one card for a minute."),
        kit.figure(pair([("the others move up", "PORTO", f"{up:,} cards for four rows", True), ("its row is left empty", "     ", f"{stay:,} cards", False)], 15),
                   label="A flight is struck out", caption="A list on a page closes up. On drums every letter below has to turn for it, so a hall leaves the gap until the next change."),
        kit.figure(pair([("one card was missed", late, "every letter is one behind", True), ("after the magnet", "LISBON", "once round, and it knows again", False)], 15),
                   label="A step that is lost", caption="Nothing in a unit reads a card. It counts, so one that sticks is wrong until the wheel is next at the blank."),
        gap=22)


def section() -> list[Element]:
    return [kit.columns(opened(), costs(), ways(), spans=(5, 4, 3))]
