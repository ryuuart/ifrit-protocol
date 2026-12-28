"""What is so of the sky by all that was heard of it: for each aircraft what it said last, when it said that, and where it went."""

from collections import deque
from dataclasses import dataclass, field
from math import atan2, cos, degrees, hypot, radians, sin

from feed_doors import frames
from feed_doors.country import MAST, mapped
from feed_doors.flights import LAP, turned
from feed_doors.frames import Name, Position, Speed
from feed_doors.reading import Pairs, unstamped

# How long each kind of reading is believed, in seconds of the sky, and why.
BELIEVED = {
    "name": LAP,                        # a flight keeps its name until it has landed
    "place": 45.0,                      # carried on by its speed, one that turns is over two miles off by then, and three are to be kept
    "height": 20.0,                     # at 3,000 feet a minute that is the 1,000 feet that keep two apart
    "speed": 30.0,                      # one that slows down to land loses 30 knots in as long
}
KEPT = 400.0                            # how long a trail is
FARTHEST = 48.0                         # miles off within which it is asked why one is silent
BEAD = 10.0                             # the seconds from one mark of it to the next
ROUND = 250.0                           # an aircraft that turned by so many degrees within its trail goes round and round
NEAR, STRAIGHT = 17.0, 20.0             # miles from the field and degrees off the runway within which one is on its final way in

SWAY = 0.62                             # minutes off what is said before another is. With a half, one that is between two turns many cards for nothing


@dataclass
class Aircraft:
    address: int
    name: str = ""
    x: float = 0.0
    y: float = 0.0
    feet: float | None = None
    knots: float = 0.0
    heading: float = 0.0
    climb: float = 0.0
    times: dict[str, float] = field(default_factory=dict)       # when each kind of reading last came
    trail: deque = field(default_factory=deque)                 # (when, x, y, feet), a mark for every few seconds of what was heard
    heard: deque = field(default_factory=deque)                 # (when, which kind) of every reading
    headings: deque = field(default_factory=deque)              # (when, how far it had turned by then)
    landed: bool = False
    minutes: int = 999                  # how far off it was last said to be

    def age(self, kind: str, now: float) -> float:
        return now - self.times.get(kind, -LAP)

    def believed(self, kind: str, now: float) -> bool:
        """Whether a kind of reading of it is no older than such a one is good for."""
        return self.age(kind, now) <= BELIEVED[kind]

    def timed(self, now: float) -> bool:
        """Whether it can be said when it lands, which takes both where it is and how fast it goes."""
        return self.believed("place", now) and self.believed("speed", now)

    def carried(self, now: float) -> tuple[float, float]:
        """Where it is by now, if it went on as it went when it was last heard."""
        on, way = self.knots / 3600 * max(0.0, self.age("place", now)), radians(self.heading)
        return self.x + on * sin(way), self.y + on * cos(way)

    def status(self, now: float) -> str:
        """The word of the hall for it, by what it said and by nothing else. Once that is too old it gives no minutes."""
        if "place" not in self.times or not self.knots:
            return ""
        if self.landed:
            return "LANDED"
        if not self.timed(now):
            return "SILENT"
        if self.headings and abs(self.headings[-1][1] - self.headings[0][1]) > ROUND:
            return "HOLDING"
        away = hypot(self.x, self.y)
        if self.x > 0 and away < NEAR and abs(turned(self.heading, 270)) < STRAIGHT:
            return "FINAL"
        minutes = min(99.0, 60 * away / self.knots)
        if abs(minutes - self.minutes) > SWAY:
            self.minutes = round(minutes)
        return f"{self.minutes:2} MIN"


class Sky:
    """All the aircraft there are, by address."""

    def __init__(self) -> None:
        self.begin()

    def begin(self) -> None:
        self.aircraft: dict[int, Aircraft] = {}
        self.pairs = Pairs()
        self.now = 0.0
        self.unread = 0                                         # frames of a kind that nobody here reads
        self.names = 0
        self.newest: dict[tuple[int, type], tuple[float, bytes]] = {}

    def hear(self, at: float, frame: bytes, said: Name | Position | Speed | None) -> None:
        """Takes what a frame says. One from before the last begins the sky again."""
        if at < self.now - 60:
            self.begin()
        self.now = max(self.now, at)
        if said is None:
            self.unread += 1
            return
        self.newest[said.address, type(said)] = at, frame
        one = self.aircraft.setdefault(said.address, Aircraft(said.address))
        match said:
            case Name():
                one.name, one.times["name"] = said.name, at
                one.heard.append((at, "name"))
            case Speed():
                heading = degrees(atan2(said.east, said.north)) % 360
                gone = one.headings[-1][1] + turned(one.heading, heading) if one.headings else 0.0
                one.knots, one.heading, one.climb, one.times["speed"] = hypot(said.east, said.north), heading, said.climb, at
                one.headings.append((at, gone))
                one.heard.append((at, "speed"))
                while one.headings[0][0] < at - KEPT:
                    one.headings.popleft()
            case Position():
                if said.altitude is not None:
                    one.feet, one.times["height"] = said.altitude, at
                    one.heard.append((at, "height"))
                if where := self.pairs(at, said):
                    one.x, one.y = mapped(*where)
                    one.times["place"] = at
                    one.heard.append((at, "place"))
                    if one.feet is not None and (not one.trail or at - one.trail[-1][0] >= BEAD):
                        one.trail.append((at, one.x, one.y, one.feet))
                    one.landed = one.landed or (one.feet or 1e9) < 450 and hypot(one.x, one.y) < 2 and one.climb <= 0
        for marks in (one.trail, one.heard):
            while marks and marks[0][0] < self.now - KEPT:
                marks.popleft()

    def seen(self) -> list[Aircraft]:
        """Those whose place and height are known, in the order of their addresses. One that has landed is on the ground and is not
        among them, nor is one that has been silent for as long as a trail is kept."""
        return [one for _, one in sorted(self.aircraft.items())
                if "place" in one.times and one.feet is not None and not one.landed and one.age("place", self.now) < KEPT]


def silent(one: Aircraft, now: float) -> bool:
    """Whether a flight is one to ask after: a reading of it is too old, and it should be near enough to be heard."""
    x, y = one.carried(now)
    return not one.landed and not one.believed("height", now) and hypot(x - MAST[0], y - MAST[1]) < FARTHEST


def checked(raw: bytes) -> tuple[float, bytes, Name | Position | Speed | None]:
    """When a frame was heard, the frame, and what it says. A frame that did not come as it was sent is refused."""
    at, frame = unstamped(raw)
    return at, frame, frames.read(frame)
