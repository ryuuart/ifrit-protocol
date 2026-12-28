"""The large picture: a harbour cut through, all of it in one wind, and what the wind did there in the last eight seconds.

The cut face of the quay is a record. Across is the quay, down is the time
gone by, and the darker it is the faster the air went. A line runs down from
each thing, as far to the side as the thing leans. The town stands beyond
the water, nine times as far off as the washing.
"""

from collections import deque

import numpy as np

from sigil import Frame, Gradient, Graphics, Image, Path, kit, physics, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.motion import random
from sigil.signals import computed, signal

from .air import FAR, METRE, breeze
from .delays import WINDOW, behind, measured
from .pen import INK, RED, arrow, filled, stroked, through, words
from .roofs import SHORE, Roofs
from .sea import WALL, Spray
from .washing import HOLD, ROPE_HOLD, SHEETS, STONE, Rope, Washing

WIDE, HIGH = 1360, 800
AHEAD = 9.0                                     # the seconds that are run before the first picture, so that the sheets have come to hang
KEPT = 8.0                                      # the seconds the quay keeps
TOP, FOOT = STONE + 26, HIGH - 14               # where now is on the cut face, and where the oldest is
REACH, PRESS = 150.0, 2600.0                    # how far the hand reaches, and how hard it draws or pushes
HORIZON = 420.0                                 # as high as the eye is, a metre and a half over the stone
SCRIPT = [(1.2, 2.4, (1236, 76)), (4.4, 5.6, (1096, 72)), (7.6, 8.8, (1070, 100))]   # from when until when the hand of nobody pushes, and where: over the roofs, clear of the washing
NOTED, ALIKE = 1 / 30, 0.8                      # how often a lean is noted, and how like the wind it has to be for a delay to be said
NAMES = ["the sheet", "the towel", "the large sheet", "the rope", "the starlings"]


class Harbour:
    """All that is blown, moved on together, and a note of how each of them leans."""

    def __init__(self):
        self.washing, self.rope, self.spray, self.roofs = Washing(), Rope(), Spray(), Roofs()
        self.time = 0.0
        self.notes: deque[tuple] = deque(maxlen=round(WINDOW / NOTED))
        self.hand, self.touched = None, -9.0
        for _ in range(round(AHEAD / NOTED)):
            self.step(NOTED)

    def step(self, delta: float) -> None:
        pushed = []
        if self.hand is not None:
            x, y, draws = self.hand
            pushed = [physics.attract(x, y, PRESS if draws else -PRESS, radius=REACH)]
        for thing in (self.washing, self.rope, self.spray, self.roofs):
            thing.step(delta, *pushed)
        self.time += delta
        if pushed and min(np.hypot(*(thing.body.positions - (x, y)).T).min() for thing in (self.washing, self.rope)) < REACH:
            self.touched = self.time
        self.notes.append((self.time, *(self.washing.lean(place) for place in range(len(SHEETS))), self.rope.lean(), self.roofs.lean(), self.time - self.touched > 4))

    def late(self, column: int) -> tuple[float, float]:
        """How many seconds a thing is behind the wind of the last moments, and how like the two are. What a hand has just touched is left out."""
        times = np.array([note[0] for note in self.notes])
        places, leans = np.array([note[column + 1][:2] for note in self.notes]).T
        return behind(times, places, leans, np.array([note[-1] for note in self.notes]) & (times > 2))


class Stage:
    """The picture, and the hand in it."""

    def __init__(self):
        self.harbour = Harbour()
        self.alone, self.draws, self.told = signal(True), signal(True), signal(0)
        self.at = None
        self.under = canvas(self.paint, position="absolute", inset=0)
        self.element = box(
            self.under,
            text(computed(lambda: "Nobody is here, so a hand pushes by a script. Come over the picture and it is yours." if self.alone() else
                          "What is near the hand is drawn to it, and pushed away while it is held down."),
                 position="absolute", left=16, top=14, font_size=12, color=INK, pointer_events="none"),
            position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden", background="#c9c3b5")
        self.kept = np.zeros((1, 1))
        use_frame(self.go)

    def go(self, frame: Frame) -> None:
        x, y = self.under.to_local(frame.pointer.x, frame.pointer.y)
        here = frame.pointer.inside and 0 <= x <= WIDE and 0 <= y <= HIGH
        self.alone.set(not here)
        if here:
            self.at = x, y, not frame.pointer.pressed
        else:
            now = frame.time % 11
            self.at = next(((*place, False) for begins, ends, place in SCRIPT if begins <= now < ends), None)
        self.harbour.hand = self.at
        if frame.delta:
            self.harbour.step(frame.delta)
        self.told.set(self.told.peek() + 1)

    # The picture.

    def paint(self, pen: Graphics) -> None:
        self.told()
        harbour, time = self.harbour, self.harbour.time
        filled(pen, Gradient.linear(0, 0, 0, HORIZON, [("#a8a294", 0), ("#c6c0b2", 0.6), ("#dcd7ca", 1)]))
        pen.rect(0, 0, WIDE, HORIZON)
        self.beyond(pen, time)
        harbour.roofs.draw_town(pen)
        harbour.roofs.draw_air(pen, time)
        harbour.spray.draw_water(pen, time, HIGH)
        harbour.spray.draw(pen)
        self.quay(pen, time)
        harbour.spray.draw_wet(pen)
        harbour.rope.draw(pen)
        harbour.washing.draw(pen)
        self.scales(pen)
        if self.at is not None:
            x, y, draws = self.at
            stroked(pen, RED, 1.4, (5, 4))
            pen.circle(x, y, REACH)
            filled(pen, RED)
            pen.circle(x, y, 4)
            words(pen, "draws" if draws else "pushes", x + 9, y + 4, 12, RED, 700)

    def beyond(self, pen: Graphics, time: float) -> None:
        """The water out to the horizon, with lines of light on it that lie closer the farther off they are."""
        filled(pen, Gradient.linear(0, HORIZON, 0, HIGH - 170, [("#b7b1a2", 0), ("#9c9686", 0.35), ("#857f70", 1)]))
        pen.rect(0, HORIZON, WIDE, HIGH - 170 - HORIZON)
        count = np.arange(420)
        near = random(count, seed="near") ** 1.8
        x = (random(count, seed="light") * WIDE + (6 + 30 * near) * time) % (WIDE + 80) - 40
        long = (5 + 46 * near) * (0.5 + 0.5 * np.sin(count + (1.1 - 0.5 * near) * time))
        y = HORIZON + 3 + 190 * near
        for low, high, color in ((0, 0.3, "#c4beaf"), (0.3, 1, "#a8a292")):
            here = (near >= low) & (near < high)
            stroked(pen, color, 0.7 if low == 0 else 1.1)
            pen.lines(np.column_stack([x - long / 2, y, x + long / 2, y])[here])

    def quay(self, pen: Graphics, time: float) -> None:
        face = Path.polygon([(WALL[1] + 3, STONE + 9), (WIDE, STONE + 9), (WIDE, HIGH), (WALL[0], HIGH)])
        filled(pen, "#e4dfd3")
        pen.path(face)
        with pen.layer(clip=face):
            self.record(pen, time)
        filled(pen, "#8d8778")
        pen.polygon([(WALL[1], STONE), (WIDE, STONE), (WIDE, STONE + 9), (WALL[1], STONE + 9)])
        stroked(pen, INK, 2)
        pen.line(WALL[1], STONE, WIDE, STONE)
        stroked(pen, INK, 1.4)
        through(pen, [(WALL[0], HIGH), (WALL[1] + 3, STONE + 9), (WALL[1], STONE + 9), (WALL[1], STONE)])
        # A bollard, for the size of things.
        filled(pen, INK)
        pen.path(Path.polygon([(405, STONE), (407, STONE - 24), (402, STONE - 30), (402, STONE - 36), (426, STONE - 36), (426, STONE - 30), (421, STONE - 24), (423, STONE)]))

    def record(self, pen: Graphics, time: float) -> None:
        """The wind along the quay, now at the top and older downward, and the lean of each thing as it was."""
        left = WALL[0] - 6
        across, ago = np.linspace(left, WIDE, 200), np.linspace(0, KEPT, 90)
        blows = breeze(across[None] / METRE, time - ago[:, None])
        share = np.clip((blows - 1.4) / 7.4, 0, 1)[..., None]
        greys = np.array([(236, 232, 221)]) * (1 - share) + np.array([(140, 134, 120)]) * share
        pixels = np.concatenate([greys, np.full((*share.shape[:2], 1), 255)], axis=-1).astype(np.uint8)
        pen.image(Image.from_rgba8(200, 90, pixels.tobytes()), left, TOP, WIDE - left, FOOT - TOP)
        notes = [note for note in self.harbour.notes if note[0] > time - KEPT]
        down = np.array([TOP + (time - note[0]) / KEPT * (FOOT - TOP) for note in notes])
        for thing in range(len(SHEETS) + 2):
            leans = np.array([note[thing + 1] for note in notes])
            spoken_of = thing == len(SHEETS) - 1
            stroked(pen, "#a39d8e", 0.8)
            pen.line(leans[-1, 0], TOP, leans[-1, 0], FOOT)
            stroked(pen, RED if spoken_of else INK, 2.4 if spoken_of else 1.3)
            through(pen, np.column_stack([leans[-1, 0] + 0.55 * leans[:, 1], down]))
            words(pen, NAMES[thing], leans[-1, 0], TOP - 4, 11, RED if spoken_of else INK, 700 if spoken_of else 500, "center")

    def scales(self, pen: Graphics) -> None:
        blows = float(breeze(np.array([WALL[1] / METRE]), self.harbour.time)[0])
        words(pen, f"{blows:.1f}", 60, 128, 34, INK, 700)
        words(pen, "m/s at the wall", 116, 128, 11, INK)
        arrow(pen, (60, 144), (blows * METRE / 4, 0), INK, 2, 9)
        for ago in (0, 2, 4, 6, 8):
            y = TOP + ago / KEPT * (FOOT - TOP)
            stroked(pen, INK, 1)
            pen.line(WIDE - 10, y, WIDE, y)
            words(pen, "now" if not ago else f"-{ago} s", WIDE - 15, y + (4 if 0 < ago < KEPT else -4), 11, INK, 500, "right")
        for x, y, long, said, beside in ((60, 64, METRE, "1 m, on the quay", (60, 54)), (WIDE - 16 - 10 * FAR, SHORE + 20, 10 * FAR, "10 m, on the far shore", (WIDE - 134, SHORE + 36))):
            stroked(pen, INK, 1.4)
            pen.line(x, y, x + long, y)
            pen.line(x, y - 4, x, y + 4)
            pen.line(x + long, y - 4, x + long, y + 4)
            words(pen, said, *beside, 11, INK)
        words(pen, "The cut face keeps the wind of the last eight seconds along the quay. The darker, the faster the air. Each line leans as the sheet over it leaned; the rope's is how far its belly stood out, the starlings' where the middle of them was.", WALL[0] + 14, HIGH - 4, 10.5, INK)


def readings(stage: Stage) -> Element:
    """How late each thing is, over two minutes and now, and how it is made. What is now is read off twice a second."""
    harbour, read, long = stage.harbour, signal(0), measured()
    use_frame(lambda frame: read.set(read.peek() + 1), time_step=0.5)
    washing = harbour.washing
    things = {"the large sheet": (2, lambda: washing.sheets[2].size, HOLD), "the sheet": (0, lambda: washing.sheets[0].size, HOLD),
              "the towel": (1, lambda: washing.sheets[1].size, HOLD), "the rope": (3, lambda: len(harbour.rope.body), ROPE_HOLD),
              "the starlings": (None, lambda: len(harbour.roofs.birds), "it flies"), "the spray": (None, lambda: len(harbour.spray.body), "by size"),
              "the smoke": (None, lambda: len(harbour.roofs.smoke), 6)}

    def now(column: int) -> str:
        late, agree = harbour.late(column)
        return f"{late:.2f}" if agree >= ALIKE and harbour.time > 0.7 * WINDOW else ""

    @computed
    def rows() -> list[tuple]:
        read()
        return [(name, points(), f"{hold}", *((f"{long[name][0]:.2f}", f"{long[name][1]:.2f} to {long[name][2]:.2f}", now(column)) if column is not None else ("", "", "")))
                for name, (column, points, hold) in things.items()]

    late, least, most, agree = long["the large sheet"]
    return kit.columns(
        kit.numeral(f"{late:.2f}", "s", caption=f"is how far the hem of the large sheet is behind the wind at its own place, over two minutes with no hand near. In any twenty seconds of them it is from {least:.2f} to {most:.2f}. "
                    f"The red line and the bands beside it are moved over each other until they agree best, which is to {agree:.2f}."),
        kit.table(rows, heads=("", "points", "held by the air", "late by, s", "in any 20 s", "now"), marked=0),
        kit.figure(kit.listing("body.step(delta, gravity(),", "    drag(hold),", "    hold * air(places, body.time))", marked="hold", font_size=12), caption="One wind for all of them, and one number for how fast it takes a thing along. A drop has its own, by its size. "
                   "A bird flies in it and goes round of itself, so no one delay can be read off it. Under now are the last twenty seconds, and nothing where the two are less than 0.8 alike."),
        spans=(4, 5, 3))
