"""The large picture: a harbour cut through, all of it in one wind, and what the wind did there in the last eight seconds.

The cut face of the quay is a record. Across is the quay, down is the time
gone by, and the darker it is the faster the air went. A line runs down from
each thing, as far to the side as the thing leans.
"""

from collections import deque

import numpy as np

from sigil import Frame, Gradient, Graphics, Image, Path, kit, physics, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed, signal

from .air import FAR, METRE, blown, breeze
from .pen import INK, RED, WHITE, arrow, filled, stroked, through, words
from .roofs import Roofs
from .sea import LEVEL, WALL, Spray, swell
from .washing import HOLD, ROPE_HOLD, SHEETS, STONE, Rope, Washing

WIDE, HIGH = 1360, 800
AHEAD = 9.0                                     # the seconds that are run before the first picture, so that the sheets have come to hang
KEPT = 8.0                                      # the seconds the quay keeps
TOP, FOOT = STONE + 26, HIGH - 14               # where now is on the cut face, and where the oldest is
REACH, PRESS = 150.0, 2600.0                    # how far the hand reaches, and how hard it draws or pushes
SCRIPT = [(1.2, 2.6, (742, 470)), (4.6, 5.8, (1108, 150)), (7.6, 9.0, (906, 388))]     # from when until when the hand of nobody pushes, and where
NOTED = 1 / 30
NAMES = ["the sheet", "the towel", "the large sheet", "the rope", "the starlings"]


class Harbour:
    """All that is blown, moved on together, and a note of how each of them leans."""

    def __init__(self):
        self.washing, self.rope, self.spray, self.roofs = Washing(), Rope(), Spray(), Roofs()
        self.time = 0.0
        self.notes: deque[tuple] = deque(maxlen=round(14 / NOTED))
        self.hand, self.pushed = None, -9.0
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
        if pushed:
            self.pushed = self.time
        self.notes.append((self.time, *(self.washing.lean(place) for place in range(len(SHEETS))), self.rope.lean(), self.roofs.lean(), self.time - self.pushed > 1.5))

    def late(self, column: int) -> tuple[float, float]:
        """How many seconds a thing is behind the wind at its own place, and how like the two are when it is moved back by that.

        The two are laid over each other at every delay up to a second and a half, and the one at which they agree best is it.
        What was just pushed by a hand is left out.
        """
        times = np.array([note[0] for note in self.notes])
        leans = np.array([note[column + 1] for note in self.notes])
        blows, still = breeze(leans[:, 0] / METRE, times), np.array([note[-1] for note in self.notes]) & (times > 2)
        step, best = float(np.median(np.diff(times))), (0.0, -1.0)
        for late in range(round(1.5 / step)):
            which = still[late:]
            agree = float(np.corrcoef(blows[:len(blows) - late][which], leans[late:, 1][which])[0, 1])
            if agree > best[1]:
                best = late * step, agree
        return best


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
            position="relative", width=WIDE, height=HIGH, overflow="hidden", background="#c9c3b5")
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
        filled(pen, Gradient.linear(0, 0, 0, STONE, [("#aaa496", 0), ("#c3bdaf", 0.55), ("#dad5c8", 1)]))
        pen.rect(0, 0, WIDE, HIGH)
        harbour.roofs.draw_town(pen)
        harbour.roofs.draw_air(pen, time)
        self.sea(pen, time)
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

    def sea(self, pen: Graphics, time: float) -> None:
        across = np.arange(0, WALL[1] + 4, 4.0)
        high = swell(across, time)
        filled(pen, "#2b2a26")
        pen.polygon(np.concatenate([np.column_stack([across, high]), [(WALL[1], HIGH), (0, HIGH)]]))
        # Lines of the same water lower down, where it moves less.
        for deep in range(1, 9):
            stroked(pen, "#6e6a5f", 1.1 - 0.07 * deep)
            calm = np.exp(-deep / 3.2)
            through(pen, np.column_stack([across, LEVEL + 21 * deep + (high - LEVEL) * calm]))
        crest = np.column_stack([across, high])
        stroked(pen, WHITE, 2.2, cap="round")
        through(pen, crest[across > 110] if high.min() < LEVEL - 26 else crest[across > 180])

    def quay(self, pen: Graphics, time: float) -> None:
        face = Path.polygon([(WALL[0] - 5, STONE + 9), (WIDE, STONE + 9), (WIDE, HIGH), (WALL[0] - 34, HIGH)])
        filled(pen, "#e4dfd3")
        pen.path(face)
        with pen.layer(clip=face):
            self.record(pen, time)
        filled(pen, "#8d8778")
        pen.polygon([(WALL[0] - 8, STONE), (WIDE, STONE), (WIDE, STONE + 9), (WALL[0] - 8, STONE + 9)])
        stroked(pen, INK, 2)
        pen.line(WALL[0] - 8, STONE, WIDE, STONE)
        stroked(pen, INK, 1.4)
        through(pen, [(WALL[0] - 34, HIGH), (WALL[0] - 5, STONE + 9), (WALL[0] - 8, STONE + 9), (WALL[0] - 8, STONE)])
        # A bollard, for the size of things.
        filled(pen, INK)
        pen.path(Path.polygon([(405, STONE), (407, STONE - 24), (402, STONE - 30), (402, STONE - 36), (426, STONE - 36), (426, STONE - 30), (421, STONE - 24), (423, STONE)]))

    def record(self, pen: Graphics, time: float) -> None:
        """The wind along the quay, now at the top and older downward, and the lean of each thing as it was."""
        left = WALL[0] - 40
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
        blows = float(breeze(np.array([WALL[0] / METRE]), self.harbour.time)[0])
        words(pen, f"{blows:.1f}", 60, 128, 34, INK, 700)
        words(pen, "m/s at the wall", 116, 128, 11, INK)
        arrow(pen, (60, 144), (blows * METRE / 4, 0), INK, 2, 9)
        for ago in (0, 2, 4, 6, 8):
            y = TOP + ago / KEPT * (FOOT - TOP)
            stroked(pen, WHITE if ago else INK, 1)
            pen.line(154, y, 164, y)
            words(pen, "now" if not ago else f"-{ago} s", 148, y + 4, 11, WHITE if ago else INK, 500, "right")
        for x, y, long, said, beside in ((60, 64, METRE, "1 m, on the quay", (60, 54)), (WIDE - 16 - 10 * FAR, TOP - 8, 10 * FAR, "roofs, 10 m", (WIDE - 88 - 10 * FAR, TOP - 4))):
            stroked(pen, INK, 1.4)
            pen.line(x, y, x + long, y)
            pen.line(x, y - 4, x, y + 4)
            pen.line(x + long, y - 4, x + long, y + 4)
            words(pen, said, *beside, 11, INK)
        words(pen, "The cut face keeps the wind of the last eight seconds along the quay. The darker, the faster the air. Each line leans as the thing over it leaned.", WALL[0] - 20, HIGH - 4, 10.5, INK)


def readings(stage: Stage) -> Element:
    """What is read off the picture twice a second: how late each thing is, and how it is made."""
    harbour, read = stage.harbour, signal(0)
    use_frame(lambda frame: read.set(read.peek() + 1), time_step=0.5)
    things = {"the large sheet": (2, harbour.washing.body, HOLD), "the towel": (1, None, HOLD), "the rope": (3, harbour.rope.body, ROPE_HOLD),
              "the starlings": (None, harbour.roofs.birds, None), "the spray": (None, harbour.spray.body, None), "the smoke": (None, harbour.roofs.smoke, 6)}

    @computed
    def rows() -> list[tuple]:
        read()
        found = []
        for name, (column, body, hold) in things.items():
            late, agree = harbour.late(column) if column is not None else (None, None)
            grid = harbour.washing.sheets[column] if column in (1, 2) else None
            points = grid.size if grid is not None else len(body)
            found.append((name, points, f"{hold}" if hold else "by size" if name == "the spray" else "it flies",
                          f"{late:.2f}" if column is not None else "", f"{agree:.2f}" if column is not None else ""))
        return found

    return kit.columns(
        kit.numeral(computed(lambda: rows()[0][3]), "s", caption="is how far the hem of the large sheet is behind the wind at its own place. "
                    "The red line on the quay and the bands beside it, moved over each other until they agree best."),
        kit.table(rows, heads=("", "points now", "held by the air", "late by, s", "agree"), marked=0),
        kit.figure(kit.listing("body.step(delta, gravity(),", "    drag(hold),", "    hold * air(places, body.time))", marked="hold"), caption="One wind for all of them, and one number for how fast it takes a thing along. A drop has its own, by its size, "
                   "and a bird flies in it: it steers by its speed less that of the air, and goes round of itself, so no one delay can be read off it."),
        spans=(4, 4, 4))
