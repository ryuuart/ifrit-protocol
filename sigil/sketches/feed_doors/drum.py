"""A drum has one way round: one unit of the board taken out, what a change costs by where its letters are, and a step that is missed."""

from math import ceil, cos, floor, pi, sin

import numpy as np

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas
from sigil.kit import LightPanel
from sigil.signals import computed, signal
from sigil.world import camera, cuboid, cylinder, group, instances, material, model, texture

from feed_doors.board import CARD, DRUM, FLAPS, SHEET, flaps_between, half, line, printed, sheet
from feed_doors.drawing import ASH, INK, PAPER, RED, filled, pictured, stroked, words

COUNT = len(DRUM)
STEP = 2 * pi / COUNT                   # from one hinge to the next, round the wheel
WHEEL = 0.16                            # how far from the middle the hinges are
SLIPS = 0.35                            # how far through its step a card is as its top comes out from under the stop
SLOWER = 10                             # how many times slower than on the board the one that is opened turns
WAIT = 13.2                             # seconds from one letter told to the next
TOLD = "87654321"                       # the minutes that a drum is told, one after the other
MARGIN = 0.012                          # from the middle of a letter to where either half of it is cut
STOP = 0.0, WHEEL * sin(STEP / 2) + 0.48 - MARGIN - WHEEL * STEP * SLIPS, WHEEL + 0.01        # the lower end of the stop
TELLER = -0.60                          # how far along the axle the magnet goes round
PANELS = {
    "Window": LightPanel("-48deg", "32deg", 5, 2.2, 2.6, "#fff1dc", 5200, shadows=True),
    "Over": LightPanel("20deg", "70deg", 5, 5, 1.4, "#eef2ff", 1300),
    "Side": LightPanel("72deg", "16deg", 5, 1.0, 4, "#dfe8ff", 1500),
}


def hung(turn: float) -> tuple[np.ndarray, np.ndarray]:
    """Where round the wheel the hinge of each card is, from the front and up, and how far the card leans from straight up toward the
    front, for a wheel that has gone so many cards round.

    The hinges are as far apart as each other and go round with the wheel. A card stands on its hinge at the front, held up by the
    stop, until its top has come down from under that; then it falls and hangs. It hangs all the way round below, is laid over the
    wheel on the way up behind, and comes to stand again at the front.
    """
    ahead = (np.arange(COUNT) - turn) % COUNT                # steps that the hinge has to go until its card stands at the front
    ahead = np.where(ahead > COUNT - 1 - 1e-9, ahead - COUNT, ahead)
    leans = -np.minimum(STEP * ahead, pi)
    fallen = np.clip((-ahead - SLIPS) / (1 - SLIPS), 0, 1) ** 2
    return STEP * (ahead + 0.5), np.where(ahead < 0, pi * fallen, leans)


def unit(turned) -> list:
    """The drum: forty cards round a wheel, the stop, what turns it, and what tells when it is once round."""
    worn = material(color_texture=texture(sheet(), density=1.5), roughness=0.5)
    steel, black, brass = material("#c4c7cc", metallic=1, roughness=0.3), material("#26272a", roughness=0.45), material("#d8a85a", metallic=1, roughness=0.32)
    turning = computed(lambda: (STEP * turned(), 0, 0))
    hanging = computed(lambda: hung(turned()))
    across = (0, 0, pi / 2)
    things = []
    for place in range(COUNT):
        # The front of a card has the upper half of its letter, and the back the lower half of the one after: it is seen once the card has fallen.
        for upper, letter in ((True, place), (False, (place + 1) % COUNT)):
            def held(place=place, upper=upper):
                way, leans = (each[place] for each in hanging())
                around = leans if upper else leans - pi
                off = -MARGIN if upper else MARGIN          # so that the card, and not the middle of the letter, is at the hinge
                return (np.array([(0, WHEEL * sin(way) + off * cos(around) - 0.001 * sin(around), WHEEL * cos(way) + off * sin(around) + 0.001 * cos(around))]),
                        np.array([(around, 0, 0)]))
            things.append(instances(model(half(letter, upper), material=worn), computed(lambda held=held: held()[0]), rotation=computed(lambda held=held: held()[1])))
    ways = np.linspace(0, 2 * pi, COUNT, endpoint=False) + STEP / 2
    for side in (-1, 1):
        things.append(group(cylinder(WHEEL + 0.03, 0.022, rotation=across, material=black),
                            instances(cylinder(0.0075, 0.03, material=steel), np.array([(0, WHEEL * sin(way), WHEEL * cos(way)) for way in ways]), rotation=np.array([across] * COUNT)),
                            position=(side * (CARD[0] / 2 + 0.018), 0, 0), rotation=turning))
    things += [
        cylinder(0.022, 2.0, position=(0.16, 0, 0), rotation=across, material=steel),
        # The stop, on an arm from the plate that carries the motor.
        cuboid(1.06, 0.035, 0.035, position=(0.51, STOP[1] + 0.13, STOP[2] + 0.012), radius=0.004, material=brass),
        cuboid(0.035, 0.13, 0.010, position=(0, STOP[1] + 0.065, STOP[2]), radius=0.004, material=brass),
        # The wheel with the teeth, and the motor under it.
        group(cylinder(0.30, 0.05, rotation=across, material=brass),
              *(cuboid(0.05, 0.035, 0.03, position=(0, 0.31 * cos(way), 0.31 * sin(way)), rotation=(way, 0, 0), material=brass) for way in ways),
              position=(0.66, 0, 0), rotation=turning),
        group(cylinder(0.085, 0.05, rotation=across, material=steel), position=(0.66, -0.385, 0), rotation=computed(lambda: (-STEP * turned() * 40 / 11, 0, 0))),
        cylinder(0.13, 0.26, position=(0.84, -0.385, 0), rotation=across, material=black), cylinder(0.134, 0.04, position=(0.92, -0.385, 0), rotation=across, material=steel),
        # The magnet, on a wheel of its own, and the sensor that it goes by at the blank.
        group(cylinder(0.105, 0.03, rotation=across, material=steel), cuboid(0.06, 0.075, 0.06, position=(0, -0.13, 0), radius=0.008, material=material("#e4002b", roughness=0.35)),
              position=(TELLER, 0, 0), rotation=turning),
        cuboid(0.15, 0.40, 0.014, position=(TELLER, -0.435, 0), radius=0.004, material=material("#2c8a5c", roughness=0.45)),
        cuboid(0.07, 0.045, 0.03, position=(TELLER, -0.262, 0.018), radius=0.004, material=black),
        cuboid(0.02, 1.36, 0.70, position=(1.05, 0.02, 0), radius=0.008, material=black),
        cuboid(2.0, 0.05, 0.80, position=(0.16, -0.68, 0), radius=0.01, material=black)]
    return things


def opened() -> Element:
    """One unit of the board, told one minute less every few seconds, as a board is while an aircraft comes nearer."""
    at, told, places = signal(float(DRUM.index(TOLD[0]))), signal(0), signal({})
    parts = {                           # what is named, where it is, and how far off its name stands
        "the stop": (lambda: STOP, (-34, -38)),
        "the hinge of the front card": (lambda: (-CARD[0] / 2, 0.0, WHEEL), (-100, -168)),
        "the magnet": (lambda: (TELLER - 0.03, -0.13 * cos(STEP * at()), -0.13 * sin(STEP * at())), (-46, -58)),
        "the sensor": (lambda: (TELLER - 0.06, -0.262, 0.02), (-52, 44))}

    @use_frame
    def turn(frame: Frame) -> None:
        letter = TOLD[int(frame.time / WAIT) % len(TOLD)]
        left = (DRUM.index(letter) - at()) % COUNT
        told.set(DRUM.index(letter))
        if left > 1e-6:
            by = min(left, FLAPS / SLOWER * frame.delta)
            at.set(float(round(at() + by)) % COUNT if by == left else (at() + by) % COUNT)
        places.set({name: (*space.to_local(*space.project(where())[:2]), *off) for name, (where, off) in parts.items()})

    def named(pen: Graphics) -> None:
        for name, (x, y, right, down) in places().items():
            stroked(pen, INK, 1)
            pen.line(x, y, x + right, y + down)
            filled(pen, INK)
            pen.circle(x, y, 2)
            words(pen, name, x + right, y + down + (11 if down > 0 else -4), 11, INK, 500, "center")

    space = kit.studio(*unit(at), camera((-1.5, 0.72, 3.7), (0.15, -0.05, 0), fov="26.5deg"), panels=PANELS, reach=1.0, floor=-0.705, ground="#cfc9bb")
    said = computed(lambda: f"told {DRUM[told()]}, shows {DRUM[floor(at() + 1e-6) % COUNT]!r}, {ceil((told() - at()) % COUNT - 1e-6)} cards to go")
    return kit.figure(
        kit.well(box(space, canvas(named, position="absolute", inset=0), position="relative", flex_grow=1, align_self="stretch"), height=470, padding=0, place="stretch"),
        label="One of the 288", code=said,
        caption=f"It turns {SLOWER} times slower here than on the board. Forty cards hang round a wheel, each by a hinge of its own, with the upper half of one letter on the face "
                "and the lower half of the next on the back. The stop holds the front one up until the wheel has carried it down past the stop, and it falls. The wheel turns one way only. "
                "The magnet passes the sensor once a round, at the blank. That is the only sign a unit has of which card is in front.")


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
                      caption="Cards that fall from the letter of a row to the letter of a column: the darker, the more. Just right of the diagonal one card falls. Just left of it 39 do, and one minute less is such a change.")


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
    before = [line("14:30", "NOV 511", "BERGEN", "9"), line("14:35", "LQA 812", "RIGA", "11", "20 MIN"), line("14:40", "BRV 044", "SEVILLE", "3"), line("14:45", "KTA 120", "TURIN", "15")]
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
        kit.figure(pair([("the others move up", "BERGEN", f"{up:,} cards for four rows", True), ("its row is left empty", "      ", f"{stay:,} cards", False)], 15),
                   label="A flight is struck out", caption="A list on a page closes up. On drums every letter below has to turn for it, so a hall leaves the gap until the next change."),
        kit.figure(pair([("one card was missed", late, "every letter is one behind", True), ("after the magnet", "LISBON", "right again within one round", False)], 15),
                   label="A step that is lost", caption="No unit can read its cards. It counts them, so after one that stuck it is wrong until the wheel is at the blank again."),
        gap=22)


def section() -> list[Element]:
    return [kit.columns(opened(), costs(), ways(), spans=(5, 4, 3))]
