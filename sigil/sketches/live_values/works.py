"""What moves in the box: the levers under a hand or a script, two trains, and the values that follow them."""

from collections.abc import Callable
from math import sin, sqrt

from sigil import Frame, use_frame
from sigil.motion import clamp, cubic_bezier, remap, sine, smoothstep
from sigil.signals import computed, signal

from live_values.circuit import Circuit, Node
from live_values.junction import (
    ARMS, BOLTED, CLEAR, KEY_OF, LEVERS, LINE_CLEAR, MET, NEEDED_BY, NEEDS, NORMAL, OVER, PIECES, SLACK, WAYS,
)

PULL = 0.9                          # the seconds of a whole stroke
CATCH = 0.06                        # how far a lever that is held gives, as a share of its stroke
QUIET = 20.0                        # the seconds without a hand after which the script goes on

#: How an arm rises once the wire is taut: slow off its rest, past its stop, and back on it.
RISE = cubic_bezier(0.6, 0, 0.7, 1.35)
ON, WRONG, OFF = "ON", "WRONG", "OFF"
CONTACTS = 5.0, 35.0                # the degrees at which the repeater's two contacts change

# Where things are along the line, in the units of the model. STOP is where a down train stands before 2 and 3, FACING where its way
# parts, FOULING where a train on either way is clear of the other line, STARTER where it stands before 4.
STOP, FACING, FOULING, STARTER, RUN_OUT = 1.2, 2.6, 7.4, 16.0, 21.0
FIRST_IN, RUN_IN = -13.0, -36.0     # where the first down train is as the sheet opens, and where every later one comes from
LENGTH, UP_LENGTH = 6.6, 2.1        # of the down train, and of the engine on the up line
UP_STOP, UP_POINTS, UP_STARTER, UP_CLEAR, UP_RUN_IN = 8.4, 2.25, -9.0, -20.0, 17.4

TRACKS = {"A": "Down, before 2 and 3", "B": "Down junction", "C": "Up Branch, beyond 11"}      # the sections that have a track circuit
DROPS = 0.9                         # the volts under which a relay lets its contacts fall
SHUNTED = 0.04                      # what is left at the relay while a train's wheels join the rails before it


def risen(stroke: float) -> float:
    """The degrees of an arm for the stroke of its lever: nothing while the wire is slack, then up to its stop and a little past."""
    return CLEAR * RISE(clamp(remap(stroke, SLACK, MET, 0, 1)))


def told(degrees: float) -> str:
    return ON if degrees < CONTACTS[0] else OFF if degrees > CONTACTS[1] else WRONG


class Lever:
    """One lever: where it is, and what a hand is doing to it."""

    def __init__(self, number: int, over: bool, stroke: Node):
        self.number, self.stroke = number, stroke
        self.give = signal(0.0)                 # how far it is from there while a lock holds it: its play, by which nothing is worked
        self.goal, self.progress = over, float(over)
        self.tried: float | None = None         # seconds since a hand met the lock, while it gives and comes back
        self.dragged: float | None = None       # where a hand has it, while one drags it

    @property
    def is_moving(self) -> bool:
        return self.progress != self.goal or self.tried is not None or self.dragged is not None

    def step(self, delta: float) -> None:
        if self.dragged is not None:
            self.progress = self.dragged
            self.stroke.set(self.dragged)
        elif self.tried is not None:
            self.tried += delta
            share = self.tried / 0.36
            self.give.set((-1 if self.goal else 1) * CATCH * sine(min(share, 1), 0, 1, phase=-0.25))
            if share >= 1:
                self.tried = None
        elif self.progress != self.goal:
            way = 1 if self.goal else -1
            self.progress = clamp(self.progress + way * delta / PULL)
            self.stroke.set(smoothstep(0, 1, self.progress))


class Works:
    """The whole box. A component calls it once, in its body."""

    def __init__(self, script: list[tuple[float, int | str]], loop: float, begins: tuple[int, ...]):
        self.circuit = circuit = Circuit()
        self.log = signal([])
        self.pulled = signal(3)                 # the lever last taken hold of
        self.refused = signal(0)                # the lever that a lock held in the last three seconds, or 0
        self.refused_at = 0.0
        self.chosen = signal(None)              # the lever or the piece a hand points at, from whatever part of the sheet
        self.probed = signal(None)              # the piece the probe of the bench is on by itself
        self.meant = computed(self.pointed_at)
        self.keys_down = signal(())
        self.now = signal(0.0)
        self.script, self.loop, self.begins = script, loop, begins
        self.started, self.next, self.hand, self.plans = 0.0, 0, -QUIET, []

        strokes = {number: circuit.signal(f"stroke {number}", float(number in begins)) for number in LEVERS}
        self.levers = {number: Lever(number, number in begins, strokes[number]) for number in LEVERS}
        self.stroke = strokes
        self.lean = {number: computed(lambda lever=lever: lever.stroke() + lever.give()) for number, lever in self.levers.items()}
        self.train = circuit.signal("train", FIRST_IN)
        self.up_train = circuit.signal("up train", UP_RUN_IN)
        self.line_clear = {way: circuit.signal(f"line clear {way}", False) for way in ("down", "up")}
        self.turned_out = circuit.signal("turned out", False)       # which way the points sent the train
        self.volts = {name: circuit.signal(f"volts {name}", value) for name, value in self.readings(0).items()}
        self.edits = circuit.signal("tile", (None,) * 4)            # the last change to each plate of the panel
        self.speeds = {"train": 0.0, "up train": 0.0}

        self.stands = {number: circuit.computed(f"stands {number}", lambda stroke=stroke: standing(stroke())) for number, stroke in strokes.items()}
        self.relay = {name: circuit.computed(f"relay {name}", lambda name=name: self.volts[name]() > DROPS) for name in TRACKS}
        self.beyond = circuit.computed("beyond", lambda: self.train() > FOULING)
        self.up_near = circuit.computed("up near", lambda: self.up_train() < UP_RUN_IN - 1 and self.up_train() + UP_LENGTH > UP_STOP)
        self.up_points = circuit.computed("up points", lambda: self.up_train() < UP_STOP and self.up_train() + UP_LENGTH > UP_POINTS)
        self.up_beyond = circuit.computed("up beyond", lambda: self.up_train() < UP_POINTS)
        self.held = {number: circuit.computed(f"held {number}", lambda number=number: self.holds(number)) for number in LEVERS if LEVERS[number].works != "spare"}
        self.arm = {number: circuit.computed(f"arm {number}", lambda number=number: self.raised(number)) for number in ARMS}
        self.blades = {number: circuit.computed(f"blades {number}", lambda number=number: round(clamp(remap(strokes[number](), 0.15, 0.85, 0, 1)), 4))
                       for number in (7, 8)}
        self.told = {number: circuit.computed(f"told {number}", lambda number=number: told(self.arm[number]())) for number in ARMS}
        self.route = circuit.computed("route", self.set_for)

        self.read = {name: circuit.computed(f"read {name}", lambda name=name: f"{self.volts[name]():.2f}") for name in TRACKS}
        self.plate = [circuit.computed(f"plate {index + 1}", lambda index=index: self.edits()[index]) for index in range(4)]
        self.track = {name: circuit.computed(f"track {name}", function) for name, function in self.tracks().items()}

        circuit.effect("route held", self.route, self.hold_route, defer=False)
        circuit.effect("told A", self.relay["A"], lambda holds: self.say("A picks up: the down train is by" if holds else "bell: A drops, a down train is before 2 and 3"))
        circuit.effect("told B", self.relay["B"], lambda holds: self.say("B picks up: the points are clear" if holds else "B drops: a train is on the points, and 5 is kept"))
        circuit.effect("told C", self.relay["C"], lambda holds: self.say("C picks up: 11 is free of it" if holds else "C drops with no train there: 11 is kept"))

        use_frame(self.follow_script)
        use_frame(self.move, time_step=1 / 240)
        use_frame(self.report, time_step=0.5)

    # What is worked out.

    def pointed_at(self) -> tuple[int, str, int | None]:
        """What is pointed at, whether a lever or a piece of the bench: its lever or 0, the value it follows, and its number over the model."""
        what = self.chosen() or self.probed()
        return PIECES[what] if what in PIECES else (what, f"stroke {what}", None) if what else (0, "", None)

    def holds(self, number: int) -> str:
        """What keeps a lever where it is, in words, or nothing where it may be moved."""
        here = self.stands[number]()
        if number == 11 and here is not OVER and not self.relay["C"]():
            return "held by the track"
        if number in (7, 8) and self.up_points():
            return "held by the up train"
        if here is not OVER:
            for other, way in NEEDS.get(number, {}).items():
                if self.stands[other]() is not way:
                    return f"needs {other} {WAYS[way]}"
            if number in LINE_CLEAR and not self.line_clear[LINE_CLEAR[number]]():
                return "needs Line Clear"
        for other in NEEDED_BY[number]:
            if self.stands[other]() is not NORMAL:
                return f"held by {other}"
        if number in BOLTED and self.stands[BOLTED[number]]() is not NORMAL:
            return f"bolted by {BOLTED[number]}"
        if number == 5 and here is OVER and not self.relay["B"]():
            return "held by the train"
        return ""

    def set_for(self) -> str:
        if self.stands[5]() is not OVER or self.stands[7]() is None:
            return ""
        return "branch" if self.stands[7]() else "main"

    def raised(self, number: int) -> float:
        """The degrees of an arm. 11 has a slot in its wire that a dropped relay lets go of, so that whatever the lever does it falls to danger."""
        if number == 11 and not self.relay["C"]():
            return 0.0
        return round(risen(self.stroke[number]()), 3)

    def tracks(self) -> dict[str, Callable[[], str]]:
        """Each piece of the line on the diagram: "train" where one is taken to be, "set" where a route lies over it, or nothing."""
        def piece(taken: Callable[[], bool], is_set: Callable[[], bool] = lambda: False) -> Callable[[], str]:
            return lambda: "train" if taken() else "set" if is_set() else ""

        def dropped(name: str) -> Callable[[], bool]:
            return lambda: not self.relay[name]()

        main_up, branch_up = (lambda: self.stands[10]() is OVER), (lambda: self.stands[11]() is OVER)
        return {
            "down": piece(dropped("A")), "junction": piece(dropped("B"), lambda: self.route() != ""),
            "main": piece(lambda: self.beyond() and not self.turned_out(), lambda: self.route() == "main"),
            "branch": piece(lambda: self.beyond() and self.turned_out(), lambda: self.route() == "branch"),
            "up": piece(self.up_near), "up junction": piece(self.up_points, main_up),
            "up on": piece(self.up_beyond, lambda: main_up() or branch_up()), "up branch": piece(dropped("C"), branch_up),
        }

    # What is done.

    def say(self, words: str, level: str = "") -> None:
        self.log.set([*self.log.peek(), (f"{self.now.peek():5.1f}  {words}", level)][-40:])

    def hold_route(self, name: str) -> Callable[[], None] | None:
        if name:
            self.say(f"the {name} route is bolted")
            return lambda: self.say(f"the {name} route is let go")

    def ask(self, number: int) -> bool:
        """A pull at a lever, whichever way it stands. It goes the whole way, or gives on its catch and comes back."""
        lever = self.levers[number]
        if LEVERS[number].works == "spare" or lever.is_moving:
            return False
        held = self.held[number].peek()
        if held:
            lever.tried = 0.0
            self.refused.set(number)
            self.refused_at = self.now.peek()
            self.say(f"{number} is held: it {held}" if held.startswith("needs") else f"{number} is {held}", "warn")
            return False
        lever.goal = not lever.goal
        self.begin(number)
        return True

    def begin(self, number: int) -> None:
        """Whatever runs from now on because this lever moves is of this pull."""
        lever = self.levers[number]
        self.pulled.set(number)
        self.circuit.begin("pull", f"{'Pull' if lever.goal else 'Put back'} {number}", f"stroke {number}")
        self.say(f"{'pull' if lever.goal else 'put back'} {number}, {LEVERS[number].name}")

    # Hands.

    def taken(self) -> None:
        """Somebody is here: the script waits until they have been gone for a while."""
        self.hand = self.now.peek()

    def press(self, number: int) -> None:
        self.taken()
        self.ask(number)

    def let_go(self, number: int) -> None:
        """A lever that is let go of before its catch has dropped goes back to where it came from."""
        self.taken()
        lever = self.levers[number]
        lever.dragged = None
        if lever.progress != lever.goal:
            lever.goal = not lever.goal

    def drag(self, number: int, place: float) -> None:
        self.taken()
        lever = self.levers[number]
        home = float(lever.goal)
        if lever.dragged is None:
            if abs(place - home) < 0.03 or LEVERS[number].works == "spare":
                return
            if self.held[number].peek():
                self.ask(number)
                return
            lever.goal = not lever.goal
            self.begin(number)
        lever.dragged = clamp(place)
        if lever.dragged == lever.goal:         # its catch has dropped, and to go on with it is another pull
            lever.progress, lever.dragged = lever.dragged, None
            lever.stroke.set(lever.progress)

    # By itself.

    def follow_script(self, frame: Frame) -> None:
        self.now.set(frame.time)
        if frame.time - self.refused_at > 3:
            self.refused.set(0)
        if frame.time - self.hand < QUIET and self.hand >= 0:
            self.started = None
            return
        if self.started is None:                # everything back, then as the script begins
            self.started, self.next = -1.0, 0
            self.plans = [dict.fromkeys(LEVERS, NORMAL), {number: number in self.begins for number in LEVERS}]
        if self.plans:
            if not any(lever.is_moving for lever in self.levers.values()):
                wrong = [number for number, way in self.plans[0].items() if self.levers[number].goal is not way]
                if not wrong:
                    self.plans.pop(0)
                    self.started = frame.time
                for number in wrong:
                    if not self.held[number].peek():
                        self.ask(number)
                        break
            return
        into = frame.time - self.started
        if self.next < len(self.script) and into >= self.script[self.next][0]:
            _, what = self.script[self.next]
            self.next += 1
            if what in self.line_clear:
                given = self.line_clear[what]
                given.set(not given.peek())
                self.say(f"Line Clear for the {what} line {'is given' if given.peek() else 'is taken off again'}")
            else:
                self.ask(what)
        elif into >= self.loop:
            self.started, self.next = frame.time, 0

    def move(self, frame: Frame) -> None:
        for lever in self.levers.values():
            if lever.is_moving:
                lever.step(frame.delta)
        self.run(frame.delta)

    def run(self, delta: float) -> None:
        """The trains. Each comes up to its signal, stands while that is not clear, and goes on once it is."""
        def off(*numbers: int) -> bool:
            return any(self.told[number].peek() == OFF for number in numbers)

        place = self.train.peek()
        turned = place > FACING and self.turned_out.peek()
        on = self.driven("train", place, [(STOP, off(2, 3)), (STARTER, turned or off(4))], 3.4, 1.7, delta)
        if place <= FACING < on:
            self.turned_out.set(self.blades[7].peek() > 0.5)
        self.train.set(on if on < RUN_OUT else RUN_IN)

        # The up line is run the other way, so its places are counted from below nought.
        on = -self.driven("up train", -self.up_train.peek(), [(-UP_STOP, off(10)), (-UP_STARTER, off(9))], 2.6, 0.9, delta)
        self.up_train.set(on if on > UP_CLEAR else UP_RUN_IN)

    def driven(self, name: str, place: float, signals: list[tuple[float, bool]], top: float, pick_up: float, delta: float) -> float:
        """Where a train is a step later. The first signal before it that is not clear is a mark that no step takes it over."""
        mark = next((mark for mark, clear in signals if place <= mark and not clear), None)
        self.speeds[name] = speed = paced(self.speeds[name], top, pick_up, None if mark is None else mark - place, delta)
        return place + speed * delta if mark is None else min(place + speed * delta, mark)

    def report(self, frame: Frame) -> None:
        """Twice a second all three are told again, and what is told as it was is no change."""
        self.circuit.begin("report", "A report", *(f"volts {name}" for name in TRACKS))
        for name, value in self.readings(round(frame.time * 2)).items():
            self.volts[name].set(value)

    def readings(self, count: int) -> dict[str, float]:
        """The volts at the three relays at the count-th report. A train on a section joins its rails, and next to nothing is left at the
        relay. C has no train on it, but wet ballast there leaks more at one time than at another, and the relay cannot tell that from one."""
        front = self.train.peek()
        return {
            "A": SHUNTED if STOP - 5 < front and front - LENGTH < STOP else 1.36,
            "B": SHUNTED if STOP < front and front - LENGTH < FOULING else 1.4,
            "C": round(1.02 + 0.16 * sin(0.3 * count + 0.5), 2),
        }


def standing(stroke: float) -> bool | None:
    """Which way a lever stands, or neither while it is on its way."""
    return NORMAL if stroke <= 0.001 else OVER if stroke >= 0.999 else None


def paced(speed: float, top: float, pick_up: float, room: float | None, delta: float) -> float:
    """The next speed of a train that has so much room before a signal, or a clear way where that is nothing."""
    wanted = top if room is None else min(top, sqrt(2 * pick_up * max(room, 0)))
    return wanted if wanted < speed else min(speed + pick_up * delta, wanted)


def key_of(number: int) -> str:
    return {"-": "\N{MINUS SIGN}"}.get(KEY_OF[number], KEY_OF[number])
