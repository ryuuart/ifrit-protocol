"""What moves in the box: the levers under a hand or a script, two trains, and the values that follow them."""

from collections.abc import Callable
from math import sin, sqrt

from sigil import Frame, use_frame
from sigil.motion import clamp, cubic_bezier, remap, sine, smoothstep
from sigil.signals import signal

from live_values.circuit import Circuit, Node
from live_values.junction import (
    ARMS, BOLTED, CLEAR, KEY_OF, LEVERS, MET, NEEDED_BY, NEEDS, NORMAL, OVER, SLACK, WAYS,
)

PULL = 0.9                          # the seconds of a whole stroke
CATCH = 0.06                        # how far a lever that is held gives, as a share of its stroke
QUIET = 20.0                        # the seconds without a hand after which the script goes on

#: How an arm rises once the wire is taut: slow off its rest, past its stop, and back on it.
RISE = cubic_bezier(0.6, 0, 0.7, 1.35)
ON, WRONG, OFF = "ON", "WRONG", "OFF"
CONTACTS = 5.0, 35.0                # the degrees at which the repeater's two contacts change

# Where things are along the line, in the units of the model.
STOP, FACING, FOULING, RUN_IN, RUN_OUT = 0.5, 2.6, 7.4, -13.0, 21.0
LENGTH = 6.6                        # of the train on the down line
UP_STOP, UP_CLEAR = 8.4, -20.0
DROPS = 0.9                         # the volts under which a relay lets its contacts fall


def risen(stroke: float) -> float:
    """The degrees of an arm for the stroke of its lever: nothing while the wire is slack, then up to its stop and a little past."""
    return CLEAR * RISE(clamp(remap(stroke, SLACK, MET, 0, 1)))


def told(degrees: float) -> str:
    return ON if degrees < CONTACTS[0] else OFF if degrees > CONTACTS[1] else WRONG


class Lever:
    """One lever: where it is, and what a hand is doing to it."""

    def __init__(self, number: int, over: bool, stroke: Node):
        self.number, self.stroke = number, stroke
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
            give = CATCH * sine(min(share, 1), 0, 1, phase=-0.25)
            self.stroke.set(abs(self.goal - give))
            if share >= 1:
                self.tried = None
        elif self.progress != self.goal:
            way = 1 if self.goal else -1
            self.progress = clamp(self.progress + way * delta / PULL)
            self.stroke.set(smoothstep(0, 1, self.progress))


class Works:
    """The whole box. A component calls it once, in its body."""

    def __init__(self, script: list[tuple[float, int]], loop: float, begins: tuple[int, ...]):
        self.circuit = circuit = Circuit()
        self.log = signal([])
        self.pulled = signal(3)                 # the lever last taken hold of
        self.refused = signal(0)                # the lever that a lock held in the last three seconds, or 0
        self.refused_at = 0.0
        self.chosen = signal(None)              # the lever or the piece pointed at, from whatever part of the sheet
        self.keys_down = signal(())
        self.now = signal(0.0)
        self.script, self.loop, self.begins = script, loop, begins
        self.started, self.next, self.hand, self.plans = 0.0, 0, -QUIET, []

        strokes = {number: circuit.signal(f"stroke {number}", float(number in begins)) for number in LEVERS}
        self.levers = {number: Lever(number, number in begins, strokes[number]) for number in LEVERS}
        self.stroke = strokes
        self.train = circuit.signal("train", RUN_IN)
        self.up_train = circuit.signal("up train", UP_STOP + 9)
        self.line_clear = circuit.signal("line clear", False)
        self.turned_out = circuit.signal("turned out", False)       # which way the points sent the train
        self.volts = {name: circuit.signal(f"volts {name}", value) for name, value in zip("ABC", readings(0))}
        self.edits = circuit.signal("tile", (None,) * 4)            # the last change to each plate of the panel
        self.speeds = {"train": 0.0, "up train": 0.0}

        self.stands = {number: circuit.computed(f"stands {number}", lambda stroke=stroke: standing(stroke())) for number, stroke in strokes.items()}
        self.on_points = circuit.computed("on points", lambda: self.train() > FACING and self.train() - LENGTH < FOULING)
        self.at_home = circuit.computed("at home", lambda: STOP - 5 < self.train() and self.train() - LENGTH < STOP)
        self.up_near = circuit.computed("up near", lambda: UP_STOP - 1 < self.up_train() < UP_STOP + 6)
        self.held = {number: circuit.computed(f"held {number}", lambda number=number: self.holds(number)) for number in LEVERS if LEVERS[number].works != "spare"}
        self.arm = {number: circuit.computed(f"arm {number}", lambda number=number: round(risen(strokes[number]()), 3)) for number in ARMS}
        self.blades = {number: circuit.computed(f"blades {number}", lambda number=number: round(clamp(remap(strokes[number](), 0.15, 0.85, 0, 1)), 4))
                       for number in (7, 8)}
        self.told = {number: circuit.computed(f"told {number}", lambda number=number: told(self.arm[number]())) for number in ARMS}
        self.route = circuit.computed("route", self.set_for)

        self.relay = {name: circuit.computed(f"relay {name}", lambda name=name: self.volts[name]() > DROPS) for name in "ABC"}
        self.read = {name: circuit.computed(f"read {name}", lambda name=name: f"{self.volts[name]():.2f}") for name in "ABC"}
        self.plate = [circuit.computed(f"plate {index + 1}", lambda index=index: self.edits()[index]) for index in range(4)]
        self.track = {name: circuit.computed(f"track {name}", function) for name, function in self.tracks().items()}

        circuit.effect("route held", self.route, self.hold_route, defer=False)
        circuit.effect("bell", self.at_home, lambda here: self.say("bell: the down train is on the track circuit" if here else "bell: it is clear of it"))
        circuit.effect("bolt kept", self.on_points, lambda on: self.say("a train is on the points, and 5 is kept" if on else "the points are clear, and 5 is free"))

        use_frame(self.follow_script)
        use_frame(self.move, time_step=1 / 240)
        use_frame(self.report, time_step=0.5)

    # What is worked out.

    def holds(self, number: int) -> str:
        """What keeps a lever where it is, in words, or nothing where it may be moved."""
        here = self.stands[number]()
        if here is not OVER:
            for other, way in NEEDS.get(number, {}).items():
                if self.stands[other]() is not way:
                    return f"needs {other} {WAYS[way]}"
            if number == 4 and not self.line_clear():
                return "needs Line Clear"
        for other in NEEDED_BY[number]:
            if self.stands[other]() is not NORMAL:
                return f"held by {other}"
        if number in BOLTED and self.stands[BOLTED[number]]() is not NORMAL:
            return f"bolted by {BOLTED[number]}"
        if number == 5 and here is OVER and self.on_points():
            return "held by the train"
        return ""

    def set_for(self) -> str:
        if self.stands[5]() is not OVER or self.stands[7]() is None:
            return ""
        return "branch" if self.stands[7]() else "main"

    def tracks(self) -> dict[str, Callable[[], str]]:
        """Each piece of the line on the diagram: "train" where one is on it, "set" where a route lies over it, or nothing."""
        def piece(train: Callable[[], bool], routes: tuple[str, ...] = ()) -> Callable[[], str]:
            return lambda: "train" if train() else "set" if self.route() in routes else ""

        def beyond(turned: bool) -> Callable[[], bool]:
            return lambda: self.train() > FOULING and self.turned_out() is turned

        up_over = lambda: self.stands[10]() is OVER
        return {
            "down": piece(self.at_home), "junction": piece(self.on_points, ("main", "branch")),
            "main": piece(beyond(False), ("main",)), "branch": piece(beyond(True), ("branch",)),
            "up": lambda: "train" if self.up_near() else "set" if up_over() else "",
            "up on": lambda: "train" if self.up_train() < UP_STOP - 1 else "set" if up_over() else "",
            "up branch": lambda: "set" if self.stands[11]() is OVER else "",
        }

    # What is done.

    def say(self, words: str, level: str = "") -> None:
        self.log.set([*self.log.peek(), (f"{self.now.peek():5.1f}  {words}", level)][-40:])

    def hold_route(self, name: str) -> Callable[[], None] | None:
        if name:
            self.say(f"the {name} route is bolted", "warn" if name == "branch" else "")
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
        if lever.progress not in (0.0, 1.0):
            if lever.tried is None:
                lever.goal = not lever.goal
        else:
            lever.goal = bool(lever.progress)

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
            _, number = self.script[self.next]
            self.next += 1
            if number == 0:
                self.line_clear.set(not self.line_clear.peek())
                self.say("Line Clear, from the box ahead" if self.line_clear.peek() else "Line Clear is taken off again")
            else:
                self.ask(number)
        elif into >= self.loop:
            self.started, self.next = frame.time, 0

    def move(self, frame: Frame) -> None:
        for lever in self.levers.values():
            if lever.is_moving:
                lever.step(frame.delta)
        self.run(frame.delta)

    def run(self, delta: float) -> None:
        """The trains. Each comes up to its signal, stands while that is not clear, and goes on once it is."""
        place, top, pick_up = self.train.peek(), 3.4, 1.7
        waits = place <= STOP and self.told[2].peek() != OFF and self.told[3].peek() != OFF
        self.speeds["train"] = speed = paced(self.speeds["train"], top, pick_up, STOP - place if waits else None, delta)
        if place <= FACING < place + speed * delta:
            self.turned_out.set(self.blades[7].peek() > 0.5)
        self.train.set(place + speed * delta if place < RUN_OUT else RUN_IN)

        place = self.up_train.peek()
        waits = place >= UP_STOP and self.told[10].peek() != OFF and self.told[11].peek() != OFF
        self.speeds["up train"] = speed = paced(self.speeds["up train"], 2.6, 0.9, place - UP_STOP if waits else None, delta)
        self.up_train.set(place - speed * delta if place > UP_CLEAR else UP_STOP + 9)

    def report(self, frame: Frame) -> None:
        """Twice a second all three are told again, and what is told as it was is no change."""
        self.circuit.begin("report", "A report", "volts A", "volts B", "volts C")
        for name, value in zip("ABC", readings(round(frame.time * 2))):
            self.volts[name].set(value)


def readings(count: int) -> tuple[float, float, float]:
    """The volts at three relays at the count-th report. B has never been any other."""
    return round(1.34 + 0.09 * sin(0.5 * count), 2), 1.4, round(1.02 + 0.16 * sin(0.3 * count + 0.8), 2)


def standing(stroke: float) -> bool | None:
    """Which way a lever stands, or neither while it is on its way."""
    return NORMAL if stroke <= 0.001 else OVER if stroke >= 0.999 else None


def paced(speed: float, top: float, pick_up: float, room: float | None, delta: float) -> float:
    """The next speed of a train that has so much room before a signal, or a clear way where that is nothing."""
    wanted = top if room is None else min(top, sqrt(2 * pick_up * max(room, 0)))
    return wanted if wanted < speed else min(speed + pick_up * delta, wanted)


def key_of(number: int) -> str:
    return {"-": "\N{MINUS SIGN}"}.get(KEY_OF[number], KEY_OF[number])
