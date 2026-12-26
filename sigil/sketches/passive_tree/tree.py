"""The tree as it was grown: its skills, the lines between them, and the nearest way from some of them to another."""

import json
from collections import deque
from math import atan2, cos, hypot, pi, sin, sqrt, tau
from pathlib import Path as File
from typing import NamedTuple

from sigil import Path, shapes

TREE = json.loads(File(__file__).with_name("tree.json").read_text(encoding="utf-8"))
WORDS = json.loads(File(__file__).with_name("words.json").read_text(encoding="utf-8"))
SMALL, ATTRIBUTE, NAMED, SETTING, PILLAR, GATE, LESSER, GREATER, MARK = range(len(TREE["kinds"]))
SUBJECTS = WORDS["subjects"]


class Skill(NamedTuple):
    at: tuple
    group: int
    orbit: int
    slot: int
    kind: int
    name: str
    lines: list
    subject: str | None
    picture: str | list | None  # its sign, or for a named skill its ground, its sign and what stands behind that
    saying: str | None


def slot_at(middle, orbit, slot):
    reach, slots = TREE["orbits"][orbit]
    turn = tau * slot / slots
    return middle[0] + reach * sin(turn), middle[1] - reach * cos(turn)


GROUPS = TREE["groups"]
SKILLS = [Skill(slot_at(GROUPS[group], orbit, slot), group, orbit, slot, kind, *TREE["texts"][said])
          for group, orbit, slot, kind, said in TREE["skills"]]


class Line:
    """What joins two skills: straight, along the orbit they share, or on an arc of some orbit's radius to one side."""

    def __init__(self, one, other, orbit=None, side=0):
        self.ends, self.orbit = (one, other), orbit
        first, second = SKILLS[one], SKILLS[other]
        (x0, y0), (x1, y1) = self.start, self.end = first.at, second.at
        self.middle = None
        if orbit is not None:
            self.radius = TREE["orbits"][orbit][0]
            chord = hypot(x1 - x0, y1 - y0)
            rise = side * sqrt(max(self.radius ** 2 - chord ** 2 / 4, 0)) / chord
            self.middle = (x0 + x1) / 2 - (y1 - y0) * rise, (y0 + y1) / 2 + (x1 - x0) * rise
        elif first.orbit and first[1:3] == second[1:3]:
            self.middle, self.radius = GROUPS[first.group], TREE["orbits"][first.orbit][0]
        if self.middle:
            start, end = (atan2(y - self.middle[1], x - self.middle[0]) for x, y in (self.start, self.end))
            sweep = (end - start + pi) % tau - pi
            start, end = (start, start + sweep) if sweep > 0 else (start + sweep, start)
            self.path = shapes.sector(start=start, end=end, inner_radius=1, radius=self.radius, x=self.middle[0], y=self.middle[1])
        else:
            self.path = Path.line(x0, y0, x1, y1)


LINES = [Line(*line) for line in TREE["lines"]]
JOINED = [{} for _ in SKILLS]
for line in LINES:
    for one, other in (line.ends, line.ends[::-1]):
        JOINED[one][other] = line

GATES = [one for one, skill in enumerate(SKILLS) if skill.kind == GATE]
CENTRE = next(one for one, skill in enumerate(SKILLS) if skill.kind == MARK)
# The tree that is counted: all of it but the little one of the calling, which has points of its own and came last.
MAIN, CALLINGS = range(TREE["stages"][-2]["skills"]), range(TREE["stages"][-2]["skills"], len(SKILLS))
MAIN_LINES = LINES[:TREE["stages"][-2]["lines"]]


# `route` draws a wire from one place to another past nothing but the two of them. Which skills a way goes by is a search over
# the lines of the tree.
def spread(starts, goal=None, closed=()):
    """How many points off each skill is and which it is come to from, step by step outward. With a ``goal`` it goes on until all
    that is as near as that is come to.

    No way goes through the gate of another beginning, nor through what is ``closed``."""
    came, far, waiting = dict.fromkeys(starts), dict.fromkeys(starts, 0), deque(starts)
    while waiting and (goal not in far or far[waiting[0]] < far[goal]):
        here = waiting.popleft()
        for beside in JOINED[here]:
            if beside not in came and beside not in closed and SKILLS[beside].kind != GATE:
                came[beside], far[beside] = here, far[here] + 1
                waiting.append(beside)
    return came, far


def nearest_way(starts, goal, closed=()):
    """The skills from one of ``starts`` to ``goal`` that cost the fewest points, or none where no way leads there."""
    came, _ = spread(starts, goal, closed)
    if goal not in came:
        return []
    way = [goal]
    while came[way[-1]] is not None:
        way.append(came[way[-1]])
    return way[::-1]
