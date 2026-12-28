"""One number made into a heading four ways, and each of them drawn five ways, with a count of where floats gather in it."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from math import cos, pi, sin, tau

import numpy as np

from sigil import Frame, Graphics, Path, color, io, kit, motion, use_frame
from sigil.compositor import layer, previous, solid, stack
from sigil.elements import Element, box, canvas, image, span, text
from sigil.signals import Readable, computed, signal

from .contour import contours, ways
from .field import Grid, far_from, held, number
from .pen import CELL, DART, DOT, INK, PAPER, RED, broken, filled, lines, pictured, stroked, words
from .streams import followed, streamlines

WIDE, HIGH, MARGIN = 325, 184, 360              # units: a picture, and how far round it the number is worked out, for what comes in from outside
SEED, LONG = 10, 230.0                          # which number, and the length of its longest swell
GRID = Grid(-MARGIN, -MARGIN, WIDE + 2 * MARGIN, HIGH + 2 * MARGIN, 4)
SPEED = 24.0                                    # units a second: the root of the mean square of every way
ROUND = 14.0                                    # seconds that the turning part takes to go round
PHASES = 14                                     # how many moments of a round have lines made for them beforehand
FLOATS = 4000                                   # let go in a picture, and as thick all round it
AFTER = 7.0                                     # seconds that they are carried
CELLS = (49, 28)                                # that they are counted in

PIGMENTS = ("#141410", "#2f5561", "#7a4a24", "#e4002b", "#6d675b")
RIBBONS, BRISTLES = 10, 9
PACE = 2.0                                      # how many times as fast as the other rows the pigment is laid
SHORTEST = 50.0                                 # units that a bundle goes before it may be lifted

VALUES = number(*GRID.places, octaves=2, seed=SEED, wave=LONG)
ISLAND = np.array([(168 + 36 * (1 + 0.16 * sin(3 * turn + 0.6) + 0.10 * sin(5 * turn)) * cos(turn), 112 + 30 * (1 + 0.14 * sin(2 * turn) + 0.09 * sin(5 * turn + 2)) * sin(turn))
                   for turn in np.linspace(0, tau, 96, endpoint=False)])


@dataclass(frozen=True)
class Way:
    """A heading: its name, the words that make it of the number, and the velocity at every crossing at a moment."""

    name: str
    code: str
    said: str
    at: Callable[[float], np.ndarray]
    moves: bool = False
    island: bool = False

    def __hash__(self) -> int:
        return hash(self.name)

    def velocity(self, places: np.ndarray, time: float) -> np.ndarray:
        return GRID.at(self.at(time), places)


def evened(way: np.ndarray) -> np.ndarray:
    """A velocity over the grid made as fast as every other, by the root of its mean square."""
    return way * SPEED / np.sqrt((way ** 2).sum(-1).mean())


@cache
def raw(_: float = 0.0) -> np.ndarray:
    turned = VALUES / VALUES.std() * 0.62 * pi
    return SPEED * np.stack([np.cos(turned), np.sin(turned)], axis=-1)


@cache
def curled(_: float = 0.0) -> np.ndarray:
    return evened(GRID.curl(VALUES))


@cache
def island() -> tuple[np.ndarray, np.ndarray]:
    x, y = GRID.places
    places = np.column_stack([x.ravel(), y.ravel()])
    land = Path.polygon(ISLAND)
    near = np.hypot(places[:, 0] - 168, places[:, 1] - 112) < 60
    inside = np.zeros(len(places), dtype=bool)
    inside[near] = [land.contains(*place) for place in places[near].tolist()]
    return inside.reshape(x.shape), far_from(places, ISLAND).reshape(x.shape)


@cache
def bent(_: float = 0.0) -> np.ndarray:
    round_it, _ = held(VALUES, [island()])
    way = GRID.curl(round_it)
    return way * SPEED / np.sqrt((GRID.curl(VALUES) ** 2).sum(-1).mean())


def turning(time: float) -> np.ndarray:
    turned = tau * time / ROUND
    return 0.8 * curled() + 0.95 * SPEED * np.array([cos(turned), sin(turned)])


@cache
def streets(_: float = 0.0) -> np.ndarray:
    """The curl of the library's noise as it comes: every octave on one lattice."""
    x, y = GRID.places
    return evened(GRID.curl(motion.noise((x / 62 + 0.3, y / 62 + 0.2), seed=SEED, num_octaves=3)))


WAYS = (Way("The number as an angle", "turn = number / spread * 0.62 * pi\n(cos(turn), sin(turn))", "All go at one speed, and nothing says that what comes in must go out.", raw),
        Way("Its curl", "(slope_y, -slope_x)\nof number", "They go along the level lines, faster where those crowd.", curled),
        Way("Its curl, bent round an island", "(slope_y, -slope_x)\nof held(number, island)", "The coast is made a level line first.", bent, island=True),
        Way("Its curl, and a tide", "0.8 * curl\n+ 0.95 * speed * (cos(turned), sin(turned))", "The same push for every place, which turns with the time.", turning, moves=True))
STREETS = Way("The noise as it comes", "noise((x, y), num_octaves=3)", "", streets)


@cache
def laid(way: Way, phase: int = 0, apart: float = 7.0) -> list[np.ndarray]:
    """Lines of a heading at a moment, evenly apart, over the picture alone."""
    window = Grid(0, 0, WIDE, HIGH, 4)
    x, y = window.places
    places = np.stack([x, y], axis=-1)
    return streamlines(window, way.velocity(places, phase * ROUND / PHASES), apart, step=2.0, shortest=18, slowest=0.6, longest=400)


@cache
def stepped(way: Way, phase: int = 0) -> list[np.ndarray]:
    """Level lines of the number that a heading is the curl of, at equal steps, each step what goes between two lines ten units apart at the common speed."""
    x, y = GRID.places
    curl = GRID.curl(VALUES)
    known = VALUES * SPEED / np.sqrt((curl ** 2).sum(-1).mean())
    if way.island:
        known = held(VALUES, [island()])[0] * SPEED / np.sqrt((curl ** 2).sum(-1).mean())
    elif way.moves:
        turned = tau * phase / PHASES
        known = 0.8 * known + 0.95 * SPEED * (cos(turned) * y - sin(turned) * x)
    inside = known[np.ix_((GRID.y > -8) & (GRID.y < HIGH + 8), (GRID.x > -8) & (GRID.x < WIDE + 8))]
    step = 10 * SPEED
    return [line for level in np.arange(np.floor(inside.min() / step) * step, inside.max(), step) for line in contours(GRID, known, level + step / 2, least=0, rounded=1)]


@cache
def ropes(way: Way) -> list[np.ndarray]:
    """The lines that floats run together on: from the fullest cells, a little way back and on along the heading."""
    found, _ = counted(way)
    order = np.argsort(-found.ravel())[:170]
    full_ones = np.column_stack([(order % CELLS[0] + 0.5) * WIDE / CELLS[0], (order // CELLS[0] + 0.5) * HIGH / CELLS[1]])
    kept: list[np.ndarray] = []
    for place in full_ones:
        if all(np.hypot(*(line - place).T).min() > 26 for line in kept):
            back = followed(lambda places, time: -way.velocity(places, time), place[None], 0.0, 1.3, 13)[:, 0]
            kept.append(np.vstack([back[:0:-1], followed(way.velocity, place[None], 0.0, 1.6, 16)[:, 0]]))
    return kept


def coast(pen: Graphics, way: Way) -> None:
    if way.island:
        filled(pen, PAPER)
        pen.polygon(ISLAND)
        stroked(pen, INK, 1.6)
        pen.polygon(ISLAND)


# The five drawings.


TICKS = np.stack(np.meshgrid(np.arange(6.5, WIDE, 13), np.arange(6.5, HIGH, 13)), axis=-1).reshape(-1, 2)


def ticks(way: Way, time: Readable[float]) -> Element:
    def draw(pen: Graphics) -> None:
        here = way.velocity(TICKS, time() if way.moves else 0.0)
        fast, turned = np.hypot(*here.T), np.arctan2(here[:, 1], here[:, 0])
        stroked(pen, INK, 1.1)
        pen.instances(Path.line(-0.5, 0, 0.5, 0), TICKS, rotate=turned, scale=np.clip(fast / SPEED * 9, 1.5, 15), stroke_scaling=False)
        filled(pen, INK)
        pen.instances(DOT, TICKS + here / np.maximum(fast, 1e-6)[:, None] * (np.clip(fast / SPEED * 9, 1.5, 15) / 2)[:, None], scale=1.3)
        coast(pen, way)
    return pictured(draw, HIGH)


def even_lines(way: Way, time: Readable[float]) -> Element:
    def draw(pen: Graphics) -> None:
        found = laid(way, round(time() / ROUND * PHASES) % PHASES if way.moves else 0)
        stroked(pen, INK, 0.9)
        lines(pen, found)
        long = [line for line in found if len(line) > 24]
        # A dart on each, no two neighbours' side by side.
        spots = [int(len(line) * (0.2 + 0.6 * (index * 0.618 % 1))) for index, line in enumerate(long)]
        ends = np.array([line[spot] for line, spot in zip(long, spots)])
        heads = np.array([ways(line)[spot] for line, spot in zip(long, spots)])
        filled(pen, INK)
        pen.instances(DART, ends, rotate=np.arctan2(heads[:, 1], heads[:, 0]), scale=3.1)
        coast(pen, way)
    return pictured(draw, HIGH)


STAFFS = np.stack(np.meshgrid(np.arange(14, WIDE, 27), np.arange(14, HIGH, 27)), axis=-1).reshape(-1, 2)
STEP = 10.0                                     # units a second that a whole feather stands for


def barbs(way: Way, time: Readable[float]) -> Element:
    """A staff that lies along the heading, with the speed told in feathers at its tail: a pennant for five, a feather for one, half of one for a half."""
    def draw(pen: Graphics) -> None:
        here = way.velocity(STAFFS, time() if way.moves else 0.0)
        fast = np.hypot(*here.T)
        ahead = here / np.maximum(fast, 1e-6)[:, None]
        side = np.column_stack([ahead[:, 1], -ahead[:, 0]])
        halves = np.round(fast / STEP * 2).astype(int)
        tip, tail = STAFFS + 8.5 * ahead, STAFFS - 8.5 * ahead
        strokes, flags = [np.column_stack([tail, tip])[halves > 0]], []
        for index in np.flatnonzero(halves):
            left, at = int(halves[index]), tail[index]
            if left == 1:
                at = at + 3.2 * ahead[index]        # a half by itself stands in from the end, so that it is not taken for a whole
            while left >= 10:
                flags.append([at, at + 6.5 * side[index] - 1.5 * ahead[index], at + 4 * ahead[index]])
                at, left = at + 5.2 * ahead[index], left - 10
            while left > 0:
                long = 1.0 if left >= 2 else 0.5
                strokes.append(np.concatenate([at, at + long * (6.5 * side[index] - 2.6 * ahead[index])])[None])
                at, left = at + 3.2 * ahead[index], left - 2
        stroked(pen, INK, 1.0)
        pen.lines(np.concatenate(strokes))
        pen.instances(Path.circle(0, 0, 2.2), STAFFS[halves == 0]) if (halves == 0).any() else None
        filled(pen, INK)
        lines(pen, [np.array(flag) for flag in flags], closed=True)
        pen.instances(DOT, tip[halves > 0], scale=1.4)
        coast(pen, way)
    return pictured(draw, HIGH)


def level_lines(way: Way, time: Readable[float]) -> Element:
    """The number itself, for a heading that is the curl of one. For one that is not, what it has instead: the lines that everything runs together on."""
    if way is WAYS[0]:
        def draw(pen: Graphics) -> None:
            for line in ropes(way):
                stroked(pen, RED, 1.3)
                lines(pen, [line])
                spots, on = line[2::4], ways(line)[2::4]
                beside = np.column_stack([-on[:, 1], on[:, 0]])
                stroked(pen, RED, 0.9)
                for hand in (1, -1):
                    pen.lines(np.column_stack([spots + 1.2 * hand * beside, spots + 5.5 * hand * beside - 3.6 * on]))
            words(pen, "no number has these lines", 9, 18, 10.5, INK)
        return pictured(draw, HIGH)

    def draw(pen: Graphics) -> None:
        stroked(pen, INK, 0.9)
        lines(pen, stepped(way, round(time() / ROUND * PHASES) % PHASES if way.moves else 0), closed=True)
        coast(pen, way)
    return pictured(draw, HIGH, overflow="hidden")


class Deposit:
    """Bundles of hairs that are carried along a heading, and what they laid down since the last picture."""

    def __init__(self, way: Way):
        self.way, self.chance, self.time = way, np.random.default_rng(7), 0.0
        self.places, self.gone = np.zeros((RIBBONS * BRISTLES, 2)), np.zeros(RIBBONS)
        self.wet = Graphics(WIDE, HIGH)
        self.marks: list[np.ndarray] = []
        for ribbon in range(RIBBONS):
            self.enter(ribbon)

    def enter(self, ribbon: int) -> None:
        """Sets a bundle down side by side across the way things go there, at a place that it will go far enough from without leaving the picture."""
        while True:
            middle = self.chance.uniform((0, 0), (WIDE, HIGH))
            x, y = self.way.velocity(middle[None], self.time)[0]
            if self.way.island and Path.polygon(ISLAND).contains(*middle.tolist()):
                continue
            ahead = followed(self.way.velocity, middle[None], self.time, self.time + 9, 18)[:, 0]
            stays = ((ahead > 0) & (ahead < (WIDE, HIGH))).all(axis=1)
            if np.hypot(*np.diff(ahead[: int(stays.argmin()) if not stays.all() else len(ahead)], axis=0).T).sum() > SHORTEST:
                break
        self.gone[ribbon] = 0.0
        side = np.array([-y, x]) / max(float(np.hypot(x, y)), 1e-6)
        beside = (np.arange(BRISTLES) - (BRISTLES - 1) / 2) * self.chance.uniform(0.9, 1.7)
        self.places[ribbon * BRISTLES:(ribbon + 1) * BRISTLES] = middle + beside[:, None] * side

    def step(self, delta: float) -> None:
        before = self.places
        self.time += delta
        half = before + delta / 2 * self.way.velocity(before, self.time)
        self.places = before + delta * self.way.velocity(half, self.time)
        self.marks.append(np.column_stack([before, self.places]))
        self.gone += np.hypot(*(self.places - before).T).reshape(RIBBONS, BRISTLES).mean(axis=1)
        x, y = self.places.reshape(RIBBONS, BRISTLES, 2).transpose(2, 0, 1)
        gone = ((x > WIDE + 10) | (x < -10) | (y < -10) | (y > HIGH + 10)).all(axis=1)
        for ribbon in np.flatnonzero(gone | (self.gone > SHORTEST) & (self.chance.random(RIBBONS) < delta / 10)):
            self.enter(ribbon)

    def picture(self, key: str):
        """The paper as it was with the new marks on it: a wide wet pass, and a narrow dry one in which a hair lifts now and then."""
        self.wet.clear()
        self.wet.stroke_linecap("round")
        if self.marks:
            ends = np.concatenate(self.marks)
            index = np.tile(np.arange(RIBBONS * BRISTLES), len(self.marks))
            down = self.chance.random(len(index)) > 0.06
            for pigment, ink in enumerate(PIGMENTS):
                for bristle, wide in enumerate((0.6, 1.15)):
                    which = down & (index // BRISTLES % len(PIGMENTS) == pigment) & (index % 2 == bristle)
                    for wider, opacity in ((4.2, 0.06), (1, 0.45)):
                        self.wet.stroke(color.with_alpha(ink, opacity))
                        self.wet.stroke_width(wide * wider)
                        self.wet.lines(ends[which])
        self.marks.clear()
        return stack(solid(PAPER), previous(), layer(self.wet, blend_mode="multiply")).keyed(key)


def pigment(way: Way) -> Element:
    deposit, drawn = Deposit(way), signal(0)

    @use_frame
    def go(frame: Frame) -> None:
        deposit.step(PACE * min(frame.delta, 0.1))
        drawn.set(drawn.peek() + 1)

    ground = image(computed(lambda: (drawn(), deposit.picture(way.name))[1]), width="100%", height=HIGH, position="absolute", inset=0)
    shore = canvas(lambda pen: coast(pen, way), position="absolute", inset=0)
    return kit.well(box(ground, shore, position="absolute", inset=0), height=HIGH, padding=0, position="relative", background=PAPER)


# Where they gather.


@cache
def counted(way: Way, seconds: float = AFTER) -> tuple[np.ndarray, int]:
    """How many floats there are to a cell after some seconds, of as many let go evenly over the picture and all round it."""
    each = (WIDE * HIGH / FLOATS) ** 0.5
    places = np.stack(np.meshgrid(np.arange(-MARGIN + each / 2, WIDE + MARGIN, each), np.arange(-MARGIN + each / 2, HIGH + MARGIN, each)), axis=-1).reshape(-1, 2)
    if way.island:
        places = places[GRID.at(island()[0].astype(float), places) < 0.5]
    end = followed(way.velocity, places, 0.0, seconds, max(1, round(seconds * 8)), every=10_000)[-1] if seconds else places
    inside = (end[:, 0] >= 0) & (end[:, 0] < WIDE) & (end[:, 1] >= 0) & (end[:, 1] < HIGH)
    held_in, _, _ = np.histogram2d(end[inside, 1], end[inside, 0], bins=CELLS[::-1], range=((0, HIGH), (0, WIDE)))
    water = CELLS[0] * CELLS[1] - (int(GRID.at(island()[0].astype(float), np.stack(np.meshgrid((np.arange(CELLS[0]) + 0.5) * WIDE / CELLS[0], (np.arange(CELLS[1]) + 0.5) * HIGH / CELLS[1]), axis=-1)).round().sum()) if way.island else 0)
    return held_in, water


def full(way: Way, seconds: float = AFTER) -> float:
    found, water = counted(way, seconds)
    return min(1.0, float((found > 0).sum()) / water)


def gathering(way: Way) -> Element:
    found, _ = counted(way)
    picture = io.image(np.clip(found / 12, 0, 1) ** 0.7, colors=(CELL, INK))

    def draw(pen: Graphics) -> None:
        pen.image(picture, 0, 0, WIDE, HIGH, image_rendering="pixelated")
        coast(pen, way)
    return kit.figure(pictured(draw, HIGH), code=f"{full(way):.0%} still holds one   {found.max():.0f} in the fullest", caption=way.said)


def crossing(time: Readable[float]) -> Element:
    """A column is one way of making a heading and a row one way of drawing it."""
    heads = [kit.figure(label=way.name, code=way.code, gap=3) for way in WAYS]
    named = [("Ticks", "at every place of a grid, longer where it is faster"), ("Barbs", f"on a sparser grid, that can be read off: a feather for {STEP:.0f} units a second and half of one for {STEP / 2:.0f}, at the tail"),
             ("Lines", "set evenly apart, wherever there is room for one, so that their crowding says nothing"),
             ("Level lines", "of the number at equal steps, so that their crowding is the speed. In red, for a heading that is the curl of no number, the lines where everything meets"),
             ("Pigment", "laid by bundles of hairs at twice the pace, on a ground that is kept"), ("How many to a cell", f"of {FLOATS:,} let go evenly, after {AFTER:.0f} seconds")]
    rows = [[ticks(way, time) for way in WAYS], [barbs(way, time) for way in WAYS], [even_lines(way, time) for way in WAYS], [level_lines(way, time) for way in WAYS], [pigment(way) for way in WAYS], [gathering(way) for way in WAYS]]
    said = lambda name, words_of: box(text(span(name, font_weight=700, color=INK), f"  {words_of}", classes="caption"), grid_column="1 / -1", margin_top=2)
    return box(*heads, *(each for (name, words_of), row in zip(named, rows) for each in (said(name, words_of), *row)),
               display="grid", grid_template_columns="repeat(4, minmax(0px, 1fr))", column_gap=20, row_gap=8)


# What the crossing leaves open.


def through_the_land() -> Element:
    """The same stream, with the island drawn on it and not told of it."""
    def draw(pen: Graphics) -> None:
        filled(pen, PAPER)
        pen.polygon(ISLAND)
        stroked(pen, INK, 0.9)
        lines(pen, laid(WAYS[1]))
        with pen.layer(clip=Path.polygon(ISLAND)):
            stroked(pen, RED, 1.8)
            lines(pen, laid(WAYS[1]))
        stroked(pen, INK, 1.6)
        pen.polygon(ISLAND)
    return broken(pictured(draw, HIGH), label="An island that is only drawn", code="curl(number)", caption="Its coast is no level line of the number, so the water goes through it, in red.")


def street_plan() -> Element:
    def draw(pen: Graphics) -> None:
        stroked(pen, INK, 0.9)
        lines(pen, laid(STREETS))
        corners = np.stack(np.meshgrid((np.arange(0, 7) - 0.3) * 62, (np.arange(0, 6) - 0.2) * 62), axis=-1).reshape(-1, 2)
        filled(pen, RED)
        pen.instances(DOT, corners, scale=2.6)
    return broken(pictured(draw, HIGH), label="The noise as it comes", code=STREETS.code,
                  caption="All its octaves rest at the corners of one lattice, in red, so the water stands still there and goes in streets between them. Here each octave is turned off the last by hand.")


def line_and_track(time: Readable[float]) -> Element:
    """Where all are going now, and where one has been."""
    way = WAYS[3]
    track = followed(way.velocity, np.array([[66.0, 114.0], [266.0, 34.0]]), 0.0, 2 * ROUND, 280)

    def draw(pen: Graphics) -> None:
        now = time() % (2 * ROUND)
        stroked(pen, "#a69f8f", 0.8)
        lines(pen, laid(way, round(now / ROUND * PHASES) % PHASES))
        count = max(2, int(now / (2 * ROUND) * 280))
        for each in (0, 1):
            stroked(pen, PAPER, 4.5)
            pen.polygon(track[:count, each], closed=False)
            stroked(pen, RED, 2)
            pen.polygon(track[:count, each], closed=False)
            filled(pen, RED)
            pen.circle(*track[count - 1, each], 4)
    return kit.figure(pictured(draw, HIGH), label="A line is not a track", code="streamlines(water)   followed(water, places)",
                      caption="A grey line is where everything is going at this moment. The red is where two floats have been, and lies on no line, since the lines were others when they were there.")


def how_they_gather() -> Element:
    at = np.linspace(0, AFTER, 8)
    series = {name: [(each, full(way, float(each))) for each in at] for name, way in (("an angle", WAYS[0]), ("its curl", WAYS[1]), ("with a tide", WAYS[3]))}
    lost = f"{1 - full(WAYS[0]):.0%}"
    return kit.figure(kit.chart(series, y=(0, 1.02), marked="an angle", x_ticks={0: "0", 2: "2", 4: "4", 7: "7 s"}, y_ticks=(0, 0.5, 1), y_tick_format=".0%", names_at={"an angle": 4.4, "its curl": 5.0, "with a tide": 6.4}, height=HIGH),
                      label="How they gather", code="(counted > 0).mean()",
                      caption=f"The share of the cells that still hold a float. By an angle {lost} have lost theirs to the ropes. By a curl each cell gives up as many as it is given, and what is lost is lost to chance.")


def section(time: Readable[float]) -> list[Element]:
    return [crossing(time), kit.comparison(through_the_land(), street_plan(), line_and_track(time), how_they_gather())]
