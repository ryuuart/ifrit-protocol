"""An endurance race of thirty laps, worked out from line to line: twelve cars, four timing lines a lap, and three that something happens to.

A car goes from one line to the next in a quarter of its lap, which is longer
with every lap its tyres have and every lap of fuel it carries, and a little
other each time. One that comes up on another stays behind it, unless it is
at one of the two straights and quick enough. A stop costs the way through
the lane, the fuel and four tyres. So whatever changes place on the sheet
does it for one of these reasons, and at a line.
"""

from dataclasses import dataclass, field
from random import Random
from typing import NamedTuple

LINES, LAPS, SEED = 4, 30, 189                    # the lines of a lap, the laps of the race, and which race of all it is
FOLLOWS, QUICKER = 0.35, 0.12                   # how close one car runs behind another, and by how much it has to be the quicker one to pass
LANE, TYRES, REFUEL = 31.0, 9.0, 1.7            # what a stop costs in seconds, the last for each lap of fuel


class Entry(NamedTuple):
    """A car as it was entered: its driver, its class, the seconds of a lap, the laps to a tank, and the seconds a lap that its tyres lose."""

    name: str
    group: str
    lap: float
    tank: int
    wear: float


#: Every car there is an entry for, in the order of the grid: prototypes, and then the GT. Two of the drivers are brothers.
ENTRIES = {
    "7": Entry("Halden", "P", 104.0, 13, 0.055), "12": Entry("Orsini", "P", 104.15, 12, 0.07), "5": Entry("Vance", "P", 104.1, 14, 0.05),
    "31": Entry("Teixeira", "P", 104.35, 13, 0.045), "8": Entry("Lindqvist", "P", 104.3, 12, 0.06), "22": Entry("Okafor", "P", 104.6, 14, 0.05),
    "50": Entry("Brandt", "P", 104.7, 13, 0.04), "64": Entry("Reyes", "GT", 112.5, 16, 0.05), "91": Entry("Moreau", "GT", 112.6, 15, 0.06),
    "77": Entry("Sato", "GT", 112.7, 16, 0.04), "46": Entry("Keane", "GT", 112.85, 15, 0.05), "33": Entry("Reyes", "GT", 113.0, 17, 0.045),
}


class Fault(NamedTuple):
    """Something that breaks half way round a lap: after how many laps, what it is, and the minutes until the car goes again, or ``None``."""

    lap: int
    what: str
    minutes: float | None
    in_garage: bool = False


#: What happens to whom. A car that stands for less than a sweep of its row is called back; one that is in the garage for longer comes to another row.
FAULTS = {"8": Fault(6, "gearbox", 9.5, in_garage=True), "77": Fault(11, "stopped on the track", 0.6), "31": Fault(17, "engine", None)}


class Passed(NamedTuple):
    """A car went over a timing line: when, in seconds of the race, which car, and how many lines it has behind it with this one."""

    at: float
    number: str
    lines: int
    lap: float | None = None                    # the seconds of the lap that this line ended


class Happened(NamedTuple):
    """Something became of a car: ``"stops"``, ``"goes"``, ``"pits"`` or ``"flag"``, with what is said of it."""

    at: float
    number: str
    what: str
    said: str = ""


@dataclass
class Car:
    number: str
    entry: Entry
    at: float
    fuel: int
    lap: int = 0
    line: int = 0
    age: int = 0
    begun: float = 0.0
    is_mended: bool = False
    stops: list[int] = field(default_factory=list)


def race(seed: int = SEED, laps: int = LAPS) -> list[Passed | Happened]:
    """All that comes about in a race, in order."""
    chance = Random(seed)
    running = [Car(number, entry, 0.55 * place, entry.tank - chance.choice((0, 2, 4, 6)), begun=0.55 * place)
               for place, (number, entry) in enumerate(ENTRIES.items())]
    told: list[Passed | Happened] = []
    over: dict[int, list[float]] = {}           # when each car went over a line, by how many lines it then had behind it
    finish = None
    while running:
        car = min(running, key=lambda car: car.at)
        entry, passed = car.entry, car.lap * LINES + car.line + 1
        arrives = car.at + (entry.lap + entry.wear * car.age + 0.03 * car.fuel + chance.gauss(0, 0.7)) / LINES
        ahead = max(over.get(passed, []), default=None)
        if ahead is not None and ahead - 3 < arrives < ahead + FOLLOWS and (ahead - arrives < QUICKER or car.line not in (0, 2)):
            arrives = ahead + FOLLOWS
        car.at, car.line = arrives, car.line + 1
        ended = None
        fault = FAULTS.get(car.number)
        if fault and car.line == 2 and car.lap == fault.lap and not car.is_mended:
            car.is_mended = True
            told.append(Happened(arrives + 0.01, car.number, "stops", fault.what))
            if fault.minutes is None:
                running.remove(car)
            else:
                car.at += 60 * fault.minutes
                told.append(Happened(car.at, car.number, "goes"))
        if car.line == LINES:
            car.line, car.lap, car.age, car.fuel = 0, car.lap + 1, car.age + 1, car.fuel - 1
            if car.fuel <= 1 and car.lap < laps - 2:
                car.stops.append(car.lap)
                told.append(Happened(arrives + 0.01, car.number, "pits"))
                car.at += LANE + TYRES + REFUEL * entry.tank
                car.fuel, car.age = entry.tank, 0
            ended, car.begun = car.at - car.begun, car.at
            if car.lap >= laps and finish is None:
                finish = arrives
                told.append(Happened(arrives + 0.01, car.number, "flag"))
            if finish is not None and car.at >= finish:
                running.remove(car)
        over.setdefault(passed, []).append(arrives)
        told.append(Passed(arrives, car.number, passed, ended))
    return sorted(told, key=lambda one: one.at)


if __name__ == "__main__":
    # What the captions of the sheet are held to: python sketches/lists/race.py
    standing: dict[str, tuple[int, float]] = {}
    order: list[str] = []
    leaders, changes = set(), 0
    for one in race():
        lead = max((lines for lines, _ in standing.values()), default=0) / LINES
        if isinstance(one, Happened):
            print(f"lap {lead:5.2f}  {one.at / 60:5.1f} min  {one.number:>2} {one.what} {one.said}")
            continue
        standing[one.number] = one.lines, -one.at
        now = sorted(standing, key=standing.get, reverse=True)
        changes += now != order and len(standing) == len(ENTRIES)
        order = now
        leaders.add(order[0])
    print("changes of order", changes, "leaders", *leaders, "at the end", *order)
