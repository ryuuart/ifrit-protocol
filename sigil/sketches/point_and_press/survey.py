"""What a hand did in the yard, and is still so: where it points, what is planted, how the instrument stands.

Each act is a method, which a handler calls when a pointer did it. While nobody points a stand-in goes through the same
methods by a script, since a sketch cannot say where the pointer is.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from itertools import count
from math import atan2, dist, pi, radians, tau
from operator import eq

from sigil.events import PointerEvent, WheelEvent
from sigil.signals import signal
from sigil.world import Intersection

from .lines import along, draped
from .yard import STAFF, TRUNNION, square_of

NUMBER = count(1)
SPEED = radians(30)                             # how far the turntable goes in a second
RINGS = 0.17, 0.085, 0.036, 0.018               # how large a ring may be, in metres: the largest that lies on what is met
SMALL = radians(1 / 60)                         # a notch of the slow-motion screw, a minute of arc
STILL = 5.0                                     # how far a hand may go between press and release, in units, and have pressed only

#: What is met and not spoken of: the shade that is laid about a foot, and the floor under it all, which the studio lays and gives no key.
UNSEEN = {"shade", None}
#: What the hand goes through, though a ray meets it.
PASSED = {"glass"}


@dataclass(frozen=True)
class Planted:
    """A pole or a target: where it is in what holds it, and in the yard as it was set."""

    place: tuple[float, ...]
    normal: tuple[float, ...] = (0.0, 1.0, 0.0)
    on: str = "yard"
    number: int = field(default_factory=lambda: next(NUMBER))


def name_of(met: Intersection) -> str:
    """What a person would call what is met."""
    key = str(met.body.key)
    if key == "ground":
        return f"ground, {square_of(met.point)}"
    return f"peg {met.instance + 1}" if key == "pegs" else key


class Survey:
    """The signals of one yard, and what is done to them."""

    def __init__(self) -> None:
        self.at = signal((0.0, 0.0))                                # where the hand is, on the page
        self.met: Callable = signal([], equals=eq)                  # all that is on its line, the nearest first
        self.peg = signal(None)                                     # which peg is seen there, of nine
        self.ring, self.stem = signal([], equals=eq), signal([], equals=eq)
        self.standing, self.riding, self.plates = signal([]), signal([]), signal([])
        self.yaw, self.pitch = signal(0.0), signal(0.0)
        self.clamped, self.lid, self.braked = signal(False), signal(False), signal(False)
        self.turned = signal(0.4)                                   # the turntable, which goes on by itself
        self.log = signal([], equals=eq)                            # what was done
        self.over = signal("")                                      # what the hand is over now
        self.held: str | None = None                                # what the hand has hold of
        self.off = False                                            # whether it has hold of it and is off the picture
        self.start, self.pressed_at = 0.0, (0.0, 0.0)
        self.order: list[Planted] = []                              # what was planted, in the order it was
        self.space = None                                           # the scene, once there is one
        self.table = None

    # What the hand is over.

    def cast(self, origin: Sequence[float], direction: Sequence[float]) -> list[Intersection]:
        return [met for met in self.space.raycast(origin, direction) if met.body.key not in UNSEEN]

    def point_at(self, x: float, y: float) -> None:
        """Asks the scene what is at a point of the page, and lays a ring on what is seen there."""
        self.at.set((x, y))
        met, ground = [], False
        for each in self.space.raycast(x, y):
            # The base is a slab with a sheet on it, and a line goes into the ground once.
            if each.body.key not in UNSEEN and not (each.body.key == "ground" and ground):
                met.append(each)
                ground = ground or each.body.key == "ground"
        self.met.set(met)
        found = self.seen()
        self.over.set(name_of(found) if found else "nothing")
        self.peg.set(found.instance if found and found.body.key == "pegs" else None)
        if found is None or self.held:
            self.ring.set([])
            self.stem.set([])
            return
        # Glass is passed over by the ray that lays the ring too, as it is by the hand.
        solid = lambda origin, way: [each for each in self.cast(origin, way) if each.body.key not in PASSED]
        for radius in RINGS:
            laid = draped(solid, found.point, found.normal, radius, 0.02 + 0.25 * radius)
            if sum(point is not None for point in laid) > 0.6 * len(laid):
                break
        self.ring.set(laid)
        self.stem.set([along(found.point, found.normal, 0.004), along(found.point, found.normal, 0.26)])

    def seen(self) -> Intersection | None:
        """The first thing on the line that the hand does not go through."""
        return next((each for each in self.met.peek() if each.body.key not in PASSED), None)

    def nowhere(self) -> None:
        self.met.set([])
        self.over.set("")
        self.ring.set([])
        self.stem.set([])
        self.peg.set(None)

    # What it does.

    def say(self, act: str, words: str) -> None:
        self.log.set([*self.log.peek(), (f"{act:<14}{words}", "act")][-40:])

    def lines(self) -> list:
        """The acts in their order, and at the foot what the hand is over, which is written anew each time and so pushes none of them out."""
        return [*self.log()[-7:], f"{'over':<14}{self.over()}"]

    def plant(self) -> None:
        """Sets a pole where the ground or a step bears one, and a target on a face that is upright."""
        met = self.seen()
        if met is None or met.body.key in ("pole", "target") or any(dist(met.point, each.place) < 0.05 for each in self.standing.peek()):
            # The second click of a double one meets what the first one made, or the ground about its foot.
            return
        where, name = met.point, name_of(met)
        if met.normal[1] < 0.8:
            made = Planted(where, met.normal, "plate")
            self.plates.set([*self.plates.peek(), made])
            self.say("click", f"a target goes on the {name}")
        elif met.body.key in ("turntable", "block"):
            made = Planted(self.table.to_local(where), on="table")
            self.riding.set([*self.riding.peek(), made])
            self.say("click", f"a pole that rides the {name}")
        else:
            made = Planted(where)
            self.standing.set([*self.standing.peek(), made])
            self.say("click", f"a pole at {square_of(where)}, on {'the ground' if met.body.key == 'ground' else name}")
        self.order.append(made)

    def take_up(self, made: Planted) -> None:
        for kept in (self.standing, self.riding, self.plates):
            kept.set([each for each in kept.peek() if each is not made])
        self.order = [each for each in self.order if each is not made]
        self.say("double click", "it is taken up again")

    def tops(self) -> list[tuple[float, float, float]]:
        """The tops of the last two poles, as they stand now."""
        poles = [each for each in self.order if each.on != "plate"][-2:]
        return [self.table.to_global(along(each.place, (0, 1, 0), 1.2)) if each.on == "table" else along(each.place, (0, 1, 0), 1.2) for each in poles]

    def take_hold(self, x: float, y: float) -> None:
        """The hand closes on the standards. From here on the head goes round as the hand does."""
        if self.clamped.peek():
            self.say("press", "the clamp is down: no turn")
            return
        self.held, self.off = "head", False
        self.start = self.bearing(x, y) - self.yaw.peek()
        self.say("press", "the head, and the pointer")

    def bearing(self, x: float, y: float) -> float:
        """Which way from the instrument the hand is, where its line of sight meets the level of the telescope.

        A pointer that is off the thing is met nowhere on it, so the place is of a line and a plane and of no body.
        """
        origin, way = self.space.ray(x, y)
        reach = (TRUNNION[1] - origin[1]) / way[1] if way[1] < -1e-4 else 100.0
        px, _, pz = along(origin, way, reach)
        return atan2(px - TRUNNION[0], pz - TRUNNION[2])

    def turn_with(self, x: float, y: float) -> None:
        self.yaw.set((self.bearing(x, y) - self.start + pi) % tau - pi)

    def tip(self, by: float) -> None:
        self.pitch.set(min(0.6, max(-0.7, self.pitch.peek() + by)))

    def let_go(self, off: bool = False) -> None:
        if self.held:
            self.say("release", f"the {self.held} is let go{', off it' if off else ''}")
        self.held = None

    def fine(self, notches: float) -> None:
        """The slow screw. It bears on the clamp, so it turns the head only while that is down."""
        if self.clamped.peek():
            self.yaw.set(self.yaw.peek() + SMALL * notches)
        if not str(self.log.peek()[-1:]).count("wheel"):
            self.say("wheel", "a minute of arc to the notch" if self.clamped.peek() else "the clamp is up: no hold")

    def flip(self, what: str) -> None:
        kept, words = {"clamp": (self.clamped, ("the clamp is up", "the clamp is down")), "lid": (self.lid, ("the hood is shut", "the hood is open")),
                       "brake": (self.braked, ("the table goes round again", "the table is braked"))}[what]
        kept.set(not kept.peek())
        self.say("click", words[kept.peek()])

    # The same by a pointer.

    def handlers(self) -> dict:
        """What each thing of the large picture is told to do. What is held is told of a touch before what holds it."""
        def ending(act: Callable[[PointerEvent], object]) -> Callable[[PointerEvent], None]:
            """Once and no more: what holds several hears of every one that is under the pointer."""
            def hear(event: PointerEvent) -> None:
                event.stop_propagation()
                # An event comes before the frame that would ask what is here, so it is asked now.
                self.point_at(event.x, event.y)
                act(event)
            return hear

        def press(event: PointerEvent) -> None:
            self.pressed_at = event.x, event.y

        def click(event: PointerEvent) -> None:
            if dist(self.pressed_at, (event.x, event.y)) < STILL:       # a press that went somewhere is a click all the same
                self.plant()

        def grab(event: PointerEvent) -> None:
            event.set_pointer_capture()
            self.take_hold(event.x, event.y)

        def drag(event: PointerEvent) -> None:
            if self.held == "head":
                self.off = event.point is None
                self.turn_with(event.x, event.y)

        def grab_telescope(event: PointerEvent) -> None:
            event.set_pointer_capture()
            self.held = "telescope"
            self.say("press", "the telescope, and the pointer")

        def tip(event: PointerEvent) -> None:
            if self.held == "telescope":
                self.tip(-0.004 * event.movement_y)

        def wheel(event: WheelEvent) -> None:
            self.fine(event.delta_y / 40)

        def of_pole(made: Planted) -> dict:
            return {"on_click": ending(lambda _: None), "on_double_click": ending(lambda _: self.take_up(made))}

        return {
            "yard": {"on_pointer_down": ending(press), "on_click": ending(click)},
            "head": {"on_pointer_down": ending(grab), "on_pointer_move": drag, "on_pointer_up": ending(lambda event: self.let_go(event.point is None)),
                     "on_click": ending(lambda _: None), "on_wheel": ending(wheel)},
            "telescope": {"on_pointer_down": ending(grab_telescope), "on_pointer_move": tip, "on_pointer_up": ending(lambda event: self.let_go(event.point is None)),
                          "on_click": ending(lambda _: None)},
            "clamp": {"on_pointer_down": ending(lambda _: None), "on_click": ending(lambda _: self.flip("clamp"))},
            "lid": {"on_pointer_down": ending(lambda _: None), "on_click": ending(lambda _: self.flip("lid"))},
            "brake": {"on_pointer_down": ending(lambda _: None), "on_click": ending(lambda _: self.flip("brake"))},
            "pole": of_pole,
        }

    def reset(self) -> None:
        """The yard as the script finds it: two poles, the table going round, the instrument looking beside the staff."""
        self.order = [Planted((2.28, 0.42, -1.16)), Planted((-1.02, 0.0, 1.5))]
        self.standing.set(list(self.order))
        self.riding.set([])
        self.plates.set([])
        self.clamped.set(False)
        self.lid.set(False)
        self.braked.set(False)
        self.held = None
        self.pitch.set(0.0)
        self.yaw.set(bearing_of(STAFF) - 0.55)


def bearing_of(place: Sequence[float]) -> float:
    """Which way from the instrument a place of the ground is."""
    return atan2(place[0] - TRUNNION[0], place[-1] - TRUNNION[2])

