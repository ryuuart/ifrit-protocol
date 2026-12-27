"""The case with its panels and its cords: what is patched, where each cord lies, and the hand that moves a panel or a plug."""

from collections.abc import Callable, Sequence
from math import hypot, radians, sin
from typing import NamedTuple

import numpy as np

from sigil import Frame, Gradient, Graphics, physics, use_bounds, use_frame, use_time
from sigil.color import with_alpha
from sigil.elements import Element, Shadow, box, canvas
from sigil.events import PointerEvent
from sigil.signals import Readable, computed, signal
from wires_function.alive import alive
from wires_function.cords import Look, Point, Points, Port, Swing, bead, cord, hung, straight
from wires_function.modules import HEIGHT, MODULES, UNIT, WIDTH_STEP, panel, places, plate
from wires_function.patch import ROUND, Cord, Jack, Volts, carried, strikes

WIDE, HIGH = 1160, 1000
CHEEK = 12
TOPS = 38, 414          # where the two rows of panels begin
FOOT = 780              # where the case stands on the table
TABLE = 950             # and where a cord that is pulled out comes to lie on it
GRAVITY = 9810 * UNIT   # units a second squared
SPEED = 420             # units a second, of a strike along a cord
NEAR = 14               # how near a plug has to come to a jack to go in
HELD_SHADOW = Shadow(16, 34, 44, color="#17130c66")

#: The jacks one strike goes to in turn, from the clock to where it is heard.
WAY = [("Strike", "trigger"), ("Level", "A"), ("Filter", "in"), ("Mix", "1"), ("Room", "in"), ("Out", "left")]


class Round(NamedTuple):
    """What the patch is while the other end of the one cord is in a jack: its name, and what is said of it in each place."""
    source: Jack | None
    name: str
    being: str          # what the whole is patched to be
    touch: str          # what there is at each strike
    clock: str          # what the clock makes of it
    caption: str


class Strand:
    """One cord of the patch: its two ends, each a jack or nothing, and how it hangs."""

    def __init__(self, source: Jack | None, target: Jack | None, millimetres: float):
        self.ends: list[Jack | None] = [source, target]
        self.millimetres = millimetres
        self.carries = MODULES[source[0]].jacks[source[1]].carries if source else ""
        self.swing, self.tilt = Swing(), 0.0
        self.hand: tuple[int, Point] | None = None          # which end a hand has, and where
        self.rope: physics.Points | None = None             # and with an end in nothing it is a rope

    @property
    def length(self) -> float:
        return self.millimetres * UNIT

    @property
    def cord(self) -> Cord:
        return self.ends[0], self.ends[1]


class Case:
    """What the page asks of the case: `patched`, the volts at every jack, where the cords lie and how far the round has come."""

    def __init__(self, patch: Sequence[tuple[Jack, Jack]], lengths: Sequence[float], held_out: dict, looks: dict[str, Look],
                 pulled: Jack, rounds: Sequence[Round], curve: str):
        self.time, self.looks, self.held_out, self.pulled, self.rounds = use_time(), looks, held_out, pulled, rounds
        self.patch, self.curve = tuple(patch), curve
        self.modules: dict[str, Element] = {}
        self.ports: dict[Jack, Port] = {}
        self.moved: dict[str, tuple[float, float]] = {}     # how far a hand has taken a panel from its place
        self.lean: dict[str, float] = {}
        self.lifted = signal(frozenset(held_out))
        self.followed = signal(None)
        self.touched = False
        self.dragged: Strand | str | None = None            # a cord by its plug, or a panel by its name
        self.carried_from: Point = (0.0, 0.0)               # where the plug that goes about by itself set out
        self.phase = computed(lambda: self.time() % ROUND)

        homes, self.blanks = places()
        self.home = {name: (CHEEK + along * WIDTH_STEP * UNIT, TOPS[row]) for name, (row, along) in homes.items()}
        self.strands = [Strand(*pair, self.long_enough(*pair, lengths)) for pair in patch]
        jack = pulled
        self.stays = [rounds[0].source, *(each.source for each in rounds)]      # the first of them has two rounds
        self.wanderer = next(strand for strand in self.strands if strand.ends[1] == jack)
        farthest = max(self.away(source, jack) for source in self.stays if source)
        self.wanderer.millimetres = next((length for length in lengths if length > farthest + 8), lengths[-1])
        self.patched = signal(tuple(strand.cord for strand in self.strands))
        self.volts: Readable[dict[Jack, Volts]] = computed(lambda: carried(self.whole(self.patched()), curve))
        self.struck = computed(lambda: strikes(self.volts()))
        self.lying = computed(self.lie)
        self.round = computed(self.named)
        self.element = self.made()

    @staticmethod
    def whole(cords: tuple[Cord, ...]) -> tuple[Cord, ...]:
        """The cords with both ends in."""
        return tuple(cord for cord in cords if None not in cord)

    def long_enough(self, source: Jack, target: Jack, lengths: Sequence[float]) -> float:
        """The shortest cord there is that reaches with an eighth to spare."""
        return next((length for length in lengths if length > 1.12 * self.away(source, target) + 8), lengths[-1])

    def away(self, source: Jack, target: Jack) -> float:
        """How many millimetres are between two jacks, both panels where they are to be."""
        ends = []
        for name, jack in (source, target):
            x, y, turn, scale = self.held_out.get(name, (0, 0, 0, 1))
            middle = np.array((MODULES[name].wide, HEIGHT)) / 2 * UNIT
            cosine, sine = np.cos(radians(turn)), np.sin(radians(turn))
            place = np.multiply(MODULES[name].jacks[jack][:2], UNIT) - middle
            ends.append(self.home[name] + middle + (x, y) + scale * np.array((place @ (cosine, -sine), place @ (sine, cosine))))
        return float(np.hypot(*(ends[1] - ends[0]))) / UNIT

    def with_source(self, source: Jack | None) -> tuple[Cord, ...]:
        """The patch as it is at first, with the one cord coming from another jack or from none."""
        return self.whole(tuple((source, to) if to == self.pulled else (one, to) for one, to in self.patch))

    def named(self) -> Round | None:
        """Which of the rounds this is by its strikes, and by the jack the one cord comes from, or none of them.

        What a hand has patched beside it makes no other patch of it while the same is heard, but for a strike at the end.
        """
        source = next((one for one, to in self.whole(self.patched()) if to == self.pulled), None)
        each = next((each for each in self.rounds if each.source == source), None)
        if each is None:
            return None
        seconds, meant = self.struck()[0], strikes(carried(self.with_source(source), self.curve))[0]
        count = min(len(seconds), len(meant))
        return each if abs(len(seconds) - len(meant)) <= 1 and count and np.allclose(seconds[:count], meant[:count], atol=0.002) else None

    def plugs_out(self) -> int:
        return sum(end is None for strand in self.strands for end in strand.ends)

    # Where everything is.

    def at(self, jack: Jack) -> Point:
        """A place on the stage: a port is told of from the corner of the page."""
        (x, y), hold = self.ports[jack].place(), self.hold()
        return x - hold.x, y - hold.y

    def lie(self) -> list[tuple[Strand, Points]]:
        self.time()             # how a cord swings is plain data, and this has it read again in every picture
        self.patched()
        return [(strand, self.points(strand)) for strand in self.strands]

    def points(self, strand: Strand) -> Points:
        if strand.rope is not None:
            points = strand.rope.positions.copy()
            points[0] = self.at(next(jack for jack in strand.ends if jack))
            return points if strand.ends[0] else points[::-1]
        start, end = (self.at(jack) if jack else None for jack in strand.ends)
        if strand.hand:
            start, end = (strand.hand[1], end) if strand.hand[0] == 0 else (start, strand.hand[1])
        points = hung(start, end, strand.length, strand.tilt)
        return straight(start, end) if points is None else points

    # What is done to it.

    def tell(self) -> None:
        self.patched.set(tuple(strand.cord for strand in self.strands))

    def take(self, strand: Strand, end: int, x: float, y: float) -> None:
        """A hand has a plug by its end. What the patch gives is told by whoever took it."""
        if strand.ends[1 - end] is None:
            return                      # its other end is in nothing, and a cord has to hold on somewhere
        strand.ends[end], strand.rope, strand.hand = None, None, (end, (x, y))

    def let_go(self, strand: Strand) -> None:
        """Into the nearest jack that has room, or into nothing."""
        end, (x, y) = strand.hand
        taken = {jack for other in self.strands for jack in other.ends}
        free = [(hypot(x - self.at(jack)[0], y - self.at(jack)[1]), jack) for jack in self.ports
                if jack not in taken and bool(MODULES[jack[0]].jacks[jack[1]].carries) == (end == 0)]
        away, jack = min(free)
        if away < NEAR:
            strand.ends[end] = jack
            if end == 0:
                strand.carries = MODULES[jack[0]].jacks[jack[1]].carries
        else:
            self.drop(strand, self.points(strand))
        strand.hand = None
        self.tell()

    def drop(self, strand: Strand, points: Points) -> None:
        """The cord hangs by the end that is still in, and begins from where it lay."""
        points = points if strand.ends[0] else points[::-1]
        strand.rope = physics.rope(*points[0], *points[-1], count=len(points), length=strand.length, pins=(0,), iterations=24)
        strand.rope.positions[:] = points

    @staticmethod
    def on_the_table(places: np.ndarray) -> np.ndarray:
        """A cord lies on the table and not in it, some of it nearer than the rest."""
        places[:, 1] = np.minimum(places[:, 1], TABLE + 7 * np.sin(1.1 * np.arange(len(places))))
        return places

    def step(self, frame: Frame) -> None:
        if not self.touched:
            self.unwatched(frame.time)
        for name, module in self.modules.items():
            across, down = self.moved.get(name, (0, 0))
            turn, scale = 0.0, 1.0
            if name in self.held_out and name not in self.moved:
                out_x, out_y, turn, scale = self.held_out[name]
                across, down = out_x + 7 * sin(0.9 * frame.time), out_y + 5 * sin(1.3 * frame.time + 1)
                turn += 1.3 * sin(0.9 * frame.time + 0.7)
            elif name in self.lifted():
                turn, scale = self.lean.get(name, 0), 1.03
                self.lean[name] = turn * (1 - min(1, 6 * frame.delta))
            if name in self.held_out or name in self.moved:
                module.translate_x, module.translate_y, module.rotate, module.scale = across, down, radians(turn), scale
        if not self.hold().width:
            return                      # nothing stands yet, so no cord has a place to swing from
        for strand, points in self.lying():
            if strand.rope is not None:
                strand.rope.positions[0] = points[0] if strand.ends[0] else points[-1]
                strand.rope.step(frame.delta, physics.gravity(GRAVITY / 6), physics.drag(1.6), constraints=[self.on_the_table])
                strand.rope.velocities[strand.rope.positions[:, 1] > TABLE - 8] *= 0.8
                continue
            (x, y), (to_x, to_y) = points[0], points[-1]
            deep = float(points[:, 1].max()) - (y + to_y) / 2
            strand.tilt = strand.swing.step(frame.delta, (x + to_x) / 2, deep, GRAVITY)
            if strand.hand is None and hypot(to_x - x, to_y - y) >= strand.length:
                strand.ends[1] = None               # a cord that is pulled too far comes out
                self.drop(strand, points)
                self.tell()

    def unwatched(self, time: float) -> None:
        """One plug goes from jack to jack, a round in each, for as long as nobody has touched anything."""
        strand, stays = self.wanderer, self.stays
        turn, phase = divmod(time, ROUND)
        now, then = (stays[int(turn + ahead) % len(stays)] for ahead in (0, 1))
        begins, takes = ROUND - 0.6, 0.5        # once the last strike has been heard, and what is computed changes when it is in
        if now == then or phase < begins:
            if strand.hand:
                self.let_go(strand)
            return
        share = min(1, (phase - begins) / takes)
        if share < 1 and strand.hand is None:
            x, y = self.lying()[self.strands.index(strand)][1][0]
            self.carried_from = float(x), float(y)
            self.take(strand, 0, x, y)
        if strand.hand:
            (x, y), ease = self.carried_from, share * share * (3 - 2 * share)
            to_x, to_y = self.at(then) if then else (x + 30, y + 130)
            strand.hand = 0, (x + (to_x - x) * ease, y + (to_y - y) * ease - 46 * sin(np.pi * ease))
            if share == 1:
                self.let_go(strand)

    def pressed(self, event: PointerEvent) -> None:
        x, y = event.x - self.hold().x, event.y - self.hold().y
        event.set_pointer_capture()
        if not self.touched:
            self.touched = True
            hand = self.wanderer.hand
            if hand and hypot(x - hand[1][0], y - hand[1][1]) >= NEAR:
                self.let_go(self.wanderer)      # nobody carries it any longer, so it falls
        for strand, points in reversed(self.lying()):
            for end, place in ((0, 0), (1, -1)):
                if hypot(x - points[place][0], y - points[place][1]) < NEAR:
                    self.take(strand, end, x, y)
                    self.tell()
                    self.dragged = strand
                    return
        self.dragged = next((name for name in sorted(self.modules, key=lambda name: name not in self.lifted())
                             if self.modules[name].contains_point(event.x, event.y)), None)
        if self.dragged:
            module = self.modules[self.dragged]
            self.moved.setdefault(self.dragged, (module.translate_x, module.translate_y))
            self.lifted.set(self.lifted() | {self.dragged})

    def moves(self, event: PointerEvent) -> None:
        x, y = event.x - self.hold().x, event.y - self.hold().y
        if not event.has_pointer_capture():
            far, place = min(((float(np.hypot(*(points - (x, y)).T).min()), index) for index, (_, points) in enumerate(self.lying())),
                             default=(99, None))
            self.followed.set(place if far < 12 else None)
        elif isinstance(self.dragged, Strand) and self.dragged.hand:
            end = self.dragged.hand[0]
            hold_x, hold_y = self.at(self.dragged.ends[1 - end])
            reach = min(1, 0.995 * self.dragged.length / max(hypot(x - hold_x, y - hold_y), 1))     # a cord does not stretch
            self.dragged.hand = end, (hold_x + (x - hold_x) * reach, hold_y + (y - hold_y) * reach)
        elif isinstance(self.dragged, str):
            across, down = self.moved[self.dragged]
            self.moved[self.dragged] = across + event.movement_x, down + event.movement_y
            self.lean[self.dragged] = min(max(self.lean.get(self.dragged, 0) + 0.25 * event.movement_x, -14), 14)

    def released(self) -> None:
        if isinstance(self.dragged, Strand) and self.dragged.hand:
            self.let_go(self.dragged)
        elif isinstance(self.dragged, str) and hypot(*self.moved[self.dragged]) < 40:
            self.moved[self.dragged] = 0, 0
            self.modules[self.dragged].rotate, self.modules[self.dragged].scale = 0, 1
            self.lifted.set(self.lifted() - {self.dragged})
        self.dragged = None

    # How it is drawn.

    def loops(self, in_front: bool) -> Callable[[Graphics], None]:
        """The cords behind every panel that is held out, or those that go to one, and those with a plug that hangs free, which fall over it."""
        def draw(pen: Graphics):
            followed, lifted = self.followed(), self.lifted()
            starts, runs = self.beads()
            for index, (strand, points) in enumerate(self.lying()):
                if any(jack is None or jack[0] in lifted for jack in strand.ends) != in_front:
                    continue
                seen = 1 if followed in (None, index) else 0.2
                cord(pen, points, self.looks[strand.carries], opacity=seen,
                     free=(strand.ends[0] is None, strand.ends[1] is None))
                if strand.ends[1] in starts:
                    for run, strength in runs:
                        share = (run - starts[strand.ends[1]]) / strand.length
                        if -0.03 < share < 1.03:
                            bead(pen, points, share, strand.length, seen * strength(strand.ends[1]))

        return draw

    def beads(self) -> tuple[dict[Jack, float], list]:
        """How far along the way each of its cords begins, and how far each strike has run, with how bright it is by then."""
        starts, along = {}, 0.0
        into = {strand.ends[1]: strand for strand in self.strands if None not in strand.ends}
        for jack in WAY:
            if jack not in into:
                break
            starts[jack] = along
            along += into[jack].length
        phase, (seconds, loud), runs = self.phase(), self.struck(), []
        for since in (phase, phase + ROUND) if self.time() > ROUND else (phase,):
            runs += [(SPEED * (since - at), lambda jack, share=share: 1 if jack == WAY[0] else 0.2 + 0.8 * share)
                     for at, share in zip(seconds, loud) if 0 <= SPEED * (since - at) < along]
        return starts, runs

    def frame(self, pen: Graphics) -> None:
        """The wall, the table, the two cheeks of walnut, the rails and what is behind the panels."""
        pen.no_stroke()
        pen.fill(Gradient.linear(0, 0, 500, HIGH, [("#e9e5da", 0), ("#dcd7ca", 0.6), ("#cec8b9", 1)]))
        pen.rect(0, 0, WIDE, HIGH)
        pen.fill(Gradient.linear(0, FOOT - 10, 0, HIGH, [("#b9b1a0", 0), ("#c9c2b2", 0.12), ("#d8d2c4", 1)]))
        pen.rect(0, FOOT - 8, WIDE, HIGH - FOOT + 8)
        with pen.layer(blur=16):
            pen.fill(with_alpha("#17130c", 0.42))
            pen.rect(8, FOOT - 24, WIDE + 6, 46)
        pen.fill("#0d0c0a")
        pen.rect(0, 14, WIDE, FOOT - 14)
        for x in (0, WIDE - CHEEK):
            pen.fill(Gradient.linear(x, 0, x + CHEEK, 0, [("#8a5a37", 0), ("#6d4427", 0.5), ("#4f2f1a", 1)]))
            pen.rect(x, 4, CHEEK, FOOT - 4, 2)
            pen.no_fill()
            pen.stroke_width(0.8)
            for grain in range(5):
                pen.stroke(with_alpha("#2c180b", 0.35))
                pen.bezier(x + 2 + 2.4 * grain, 6, x + 4 + 2.4 * grain, 260, x + 1 + 2.2 * grain, 520, x + 2.5 + 2.3 * grain, FOOT - 4)
            pen.no_stroke()
        steps = 84
        for top in (TOPS[0] - 20, TOPS[0] + HEIGHT * UNIT - 6, TOPS[1] - 20, TOPS[1] + HEIGHT * UNIT - 6):
            pen.fill(Gradient.linear(0, top, 0, top + 26, [("#f2f0ea", 0), ("#b9b5ab", 0.2), ("#d9d6ce", 0.55), ("#8d897f", 1)]))
            pen.rect(CHEEK, top, WIDE - 2 * CHEEK, 26)
            pen.fill("#191815")
            for step in range(steps):
                pen.circle(CHEEK + (step + 0.5) * WIDTH_STEP * UNIT, top + 13, 3.1)
        for row, along, wide in self.blanks:
            with pen.state():
                pen.translate(CHEEK + along * WIDTH_STEP * UNIT, TOPS[row])
                pen.scale(UNIT)
                plate(pen, wide * WIDTH_STEP - 0.35)

    def ribbon(self, name: str) -> Callable[[Graphics], None]:
        """The sixteen wires behind a panel that is out, from the board in the case to the panel's back."""
        x, y = self.home[name]
        wide = MODULES[name].wide * UNIT
        behind = use_bounds(self.modules[name])

        def draw(pen: Graphics):
            to_x, to_y = behind().center.x - self.hold().x - 32, behind().center.y - self.hold().y - 150
            pen.no_stroke()
            pen.fill("#2c4a35")
            pen.rect(x + wide - 92, y + 26, 74, 30, 1)
            pen.no_fill()
            for wire in range(16):
                start, end = x + wide - 86 + 4 * wire, to_x + 4 * wire
                pen.stroke("#a3392f" if wire == 0 else ("#b6b2a7" if wire % 2 else "#98948a"))
                pen.stroke_width(3.6)
                pen.bezier(start, y + 42, start + 6, y + 150, end - 10, to_y - 40, end, to_y)

        return draw

    def made(self) -> Element:
        for name in MODULES:
            x, y = self.home[name]
            module, ports = panel(
                name, *alive(name, self), left=0, top=0, z_index=computed(lambda name=name: 3 if name in self.lifted() else 1),
                box_shadow=computed(lambda name=name: HELD_SHADOW if name in self.lifted() else Shadow(1, 2, 2, color="#00000055")),
                margin_left=x, margin_top=y)
            self.modules[name] = module
            self.ports |= {(name, jack): port for jack, port in ports.items()}
        # A drawing lies at one depth, so the cords are two of them, with the panels that are held out between.
        front = [canvas(self.loops(ahead), position="absolute", inset=0, z_index=4 if ahead else 2, pointer_events="none")
                 for ahead in (False, True)]
        stage = box(canvas(self.frame, position="absolute", inset=0), *(canvas(self.ribbon(name), position="absolute", inset=0)
                                                                       for name in self.held_out),
                    *self.modules.values(), *front, position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden",
                    on_pointer_down=self.pressed, on_pointer_move=self.moves, on_pointer_up=self.released)
        self.hold = use_bounds(stage)
        use_frame(self.step)
        return stage
