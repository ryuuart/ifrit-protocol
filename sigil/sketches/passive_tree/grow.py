"""Grows the whole of a passive tree and writes it as tree.json beside this file: python grow.py [seed]

Nothing in it has a place of its own. A skill is in a group, on one of that group's orbits and in one of the orbit's
slots, and a line is straight or an arc whose radius is one of the orbits. It is grown in the order a player walks it:

  the gates, six of them, sixty degrees apart round the medallion;
  the roads, attribute skills in bands about the middle, each joined to those that no third one stands between, and the
    bands that are ring roads all the way round;
  the pillars, each on one line off a road, before the rest takes the room;
  the clusters, each a figure of FIGURES turned to face the skill of a road that it hangs from and set down only where its
    skills and its lines keep clear of all there is, the larger ones first and then small ones in the room between;
  the settings for stones, one orbit further out behind some of the named skills;
  and a second way into the clusters that lie between two roads.

A subject falls to a cluster by the bearing it lies on. What its skills are called and give, and the signs their pictures
are made of, are drawn from words.json. How many skills and lines each stage came to is written with the tree, and so is
how each cluster was hung and where it was refused before that.
"""

import json
import sys
from collections import Counter, defaultdict, deque
from itertools import pairwise
from math import atan2, ceil, cos, degrees, hypot, pi, radians, sin, sqrt, tau
from pathlib import Path
from random import Random

HERE = Path(__file__).parent
# How far out each orbit lies, and how many slots it has. The first slot is at the top, and they go round clockwise.
ORBITS = [(0, 1), (82, 12), (164, 24), (334, 24), (488, 72), (657, 72), (839, 72), (250, 24), (1076, 72), (1320, 144)]
SMALL, ATTRIBUTE, NAMED, SETTING, PILLAR, GATE, LESSER, GREATER, MARK = range(9)
KINDS = ["small", "attribute", "named", "setting", "pillar", "gate", "lesser", "greater", "mark"]
HALF = [51, 51, 76, 76, 110, 60, 80, 103, 45]  # half the width of each kind's frame

RIM = 1467  # where the gates are
# The bands of the roads: how far out, how many attribute skills, how far they stray, and whether it is a ring road.
BANDS = [(2050, 12, 0, False), (2760, 14, 90, False), (3420, 25, 130, False), (4900, 38, 200, False), (6350, 36, 330, False),
         (8300, 63, 120, True), (9600, 34, 260, False), (10900, 61, 120, True), (12000, 20, 120, False)]
PILLARS, SETTINGS, ENOUGH = 38, 66, 4400

# A cluster as it is walked in from the road: the middles of its groups; each skill's group, orbit, bearing and kind; and
# what is joined to what. A third number is the orbit whose radius bends the line, about a middle on the side of the group
# that the second skill is of, or on the other side where it is below nought. Where that skill stands on its group's own
# middle there is no such side, and the sign alone says which it is. The first skill is the one the road comes to, at
# bearing 0. Last, how often the figure is wanted.
S, N = SMALL, NAMED


def ring(orbit, bearings, named=(), closed=True):
    """Skills round one orbit, both ways from the first, the two arms closing on the last where it is ``closed``."""
    skills = [(0, orbit, bearing, N if bearing in named else S) for bearing in bearings]
    order = sorted(range(len(bearings)), key=lambda at: bearings[at] % 360)
    pairs = list(zip(order, order[1:] + order[:1]))
    return [(0, 0)], skills, pairs if closed else [(one, other) for one, other in pairs
                                                   if not bearings[one] % 360 < 180 <= bearings[other] % 360]


FIGURES = {
    # One orbit, cut round.
    "wheel": (*ring(3, (0, 45, -45, 90, -90, 135, -135, 180), (180,)), 5),
    "wheel of two": (*ring(3, (0, 45, -45, 90, -90, 135, -135, 180), (90, -90)), 7),
    "hexagon": (*ring(7, (0, 60, -60, 120, -120, 180), (180,)), 9),
    "horns": (*ring(7, (0, 60, -60, 120, -120), (120, -120), closed=False), 8),
    "square": (*ring(2, (0, 90, -90, 180), (180,)), 16),
    # Two and three orbits of one group, which the lines cross between.
    "leaf": ([(0, 0)], [(0, 7, 0, S), (0, 2, 60, S), (0, 2, -60, S), (0, 7, 180, N)], [(0, 1, 7), (0, 2, 7), (1, 3, 3), (2, 3, 3)], 7),
    "antlers": ([(0, 0)], [(0, 7, 0, S), (0, 2, 90, S), (0, 2, -90, S), (0, 3, 150, N), (0, 3, -150, N)],
                [(0, 1, 7), (0, 2, 7), (1, 3, 7), (2, 4, 7)], 13),
    "tied antlers": ([(0, 0)], [(0, 7, 0, S), (0, 2, 90, S), (0, 2, -90, S), (0, 3, 150, N), (0, 3, -150, N), (0, 3, 180, S)],
                     [(0, 1, 7), (0, 2, 7), (1, 3, 7), (2, 4, 7), (3, 5), (4, 5)], 9),
    "spiral": ([(0, 0)], [(0, 3, 0, S), (0, 7, 45, S), (0, 2, 105, S), (0, 1, 210, N)], [(0, 1, 7), (1, 2, 7), (2, 3, 2)], 12),
    "long spiral": ([(0, 0)], [(0, 3, 0, S), (0, 3, 45, S), (0, 7, 90, S), (0, 2, 150, S), (0, 1, 255, N)],
                    [(0, 1), (1, 2, 3), (2, 3, 7), (3, 4, 2)], 10),
    "rosette": ([(0, 0)], [(0, 7, 0, S), (0, 2, 60, S), (0, 1, 150, S), (0, 2, 240, N)], [(0, 1, 7), (1, 2, 2), (2, 3, -7)], 11),
    "snail": ([(0, 0)], [(0, 2, 0, S), (0, 2, 75, S), (0, 2, 150, S), (0, 1, 255, N)], [(0, 1), (1, 2), (2, 3, 2)], 14),
    "trident": ([(0, 0)], [(0, 7, 0, S), (0, 0, 0, S), (0, 7, 120, N), (0, 7, -120, N)], [(0, 1), (1, 2, 7), (1, 3, 7)], 11),
    "closed trident": ([(0, 0)], [(0, 7, 0, S), (0, 0, 0, S), (0, 7, 120, S), (0, 7, -120, S), (0, 3, 180, N)],
                       [(0, 1), (1, 2, 7), (1, 3, 7), (2, 4, 7), (3, 4, 7)], 5),
    "crown": ([(0, 0)], [(0, 7, 0, S), (0, 2, 90, S), (0, 2, -90, S), (0, 7, 150, N), (0, 7, -150, N), (0, 4, 180, N)],
              [(0, 1, 7), (0, 2, 7), (1, 3, 7), (2, 4, 7), (3, 5, 4), (4, 5, 4)], 11),
    "eye": ([(0, 0)], [(0, 7, 0, S), (0, 7, 60, S), (0, 7, -60, S), (0, 7, 120, S), (0, 7, -120, S), (0, 0, 0, N)],
            [(0, 1), (0, 2), (1, 3), (2, 4), (3, 5, 2), (4, 5, 2)], 5),
    "sickle": ([(0, 0)], [(0, 3, 0, S), (0, 3, 45, S), (0, 3, 90, S), (0, 7, 135, S), (0, 0, 0, N)],
               [(0, 1), (1, 2), (2, 3, 3), (3, 4, 2)], 8),
    # Two groups and three, one curl let out of another.
    "eel": ([(0, 0), (0, 328)], [(0, 2, 0, S), (0, 2, 90, S), (0, 2, 180, S), (1, 2, -90, S), (1, 2, 180, N)],
            [(0, 1), (1, 2), (2, 3, 2), (3, 4)], 13),
    "eight": ([(0, 0), (0, 414)], [(0, 2, 0, S), (0, 2, 90, S), (0, 2, -90, S), (0, 2, 180, S), (1, 2, 75, S), (1, 2, -75, S), (1, 2, 180, N)],
              [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4, 7), (3, 5, 7), (4, 6), (5, 6)], 5),
    "stream": ([(0, 0), (0, 500)], [(0, 7, 0, S), (0, 7, 60, S), (0, 7, 120, S), (0, 7, 180, S), (1, 7, -60, S), (1, 7, -120, S), (1, 7, 180, N)],
               [(0, 1), (1, 2), (2, 3), (3, 4, 7), (4, 5), (5, 6)], 3),
    "two curls": ([(0, 0), (-250, 330), (250, 330)],
                  [(0, 2, 0, S), (0, 2, 105, S), (0, 2, -105, S), (1, 2, 195, N), (2, 2, 165, N)],
                  [(0, 1), (0, 2), (2, 3, 3), (1, 4, 3)], 12),
    "clover": ([(0, 0), (-300, 210), (300, 210), (0, 420)],
               [(0, 2, 0, S), (0, 2, 180, S), (1, 1, 210, N), (2, 1, 150, N), (3, 2, 180, N)],
               [(0, 1), (1, 2, 7), (1, 3, 7), (1, 4, 3)], 9),
    # Skills that are each a group of their own, on lines bent now one way and now the other.
    "vine": ([(0, 0), (165, 135), (150, 345), (-45, 460), (-190, 640)], [(0, 0, 0, S), (1, 0, 0, S), (2, 0, 0, S), (3, 0, 0, S), (4, 0, 0, N)],
             [(0, 1, 2), (1, 2, 2), (2, 3, 7), (3, 4, -7)], 6),
    "bramble": ([(0, 0), (0, 205), (-170, 340), (170, 340), (-165, 560), (165, 560)],
                [(0, 0, 0, S), (1, 0, 0, S), (2, 0, 0, S), (3, 0, 0, S), (4, 0, 0, N), (5, 0, 0, N)],
                [(0, 1), (1, 2, -2), (1, 3, 2), (2, 4, -7), (3, 5, 7)], 7),
    "closed bramble": ([(0, 0), (0, 205), (-180, 340), (180, 340), (0, 520)],
                       [(0, 0, 0, S), (1, 0, 0, S), (2, 0, 0, S), (3, 0, 0, S), (4, 0, 0, N)],
                       [(0, 1), (1, 2, -7), (1, 3, 7), (2, 4, -7), (3, 4, 7)], 5),
    "bend": ([(0, 0), (-150, 165), (-10, 340), (190, 300)], [(0, 0, 0, S), (1, 0, 0, S), (2, 0, 0, S), (3, 0, 0, N)],
             [(0, 1, -7), (1, 2, -2), (2, 3, -2)], 6),
    # What goes into the room that is left.
    "hook": ([(0, 0)], [(0, 2, 0, S), (0, 2, 75, S), (0, 7, 150, N)], [(0, 1), (1, 2, 7)], 10),
    "sprig": ([(0, 0), (175, 120), (240, 330)], [(0, 0, 0, S), (1, 0, 0, S), (2, 0, 0, N)], [(0, 1, 2), (1, 2, 7)], 10),
    "comma": ([(0, 0)], [(0, 2, 0, S), (0, 2, 90, S), (0, 1, 210, N)], [(0, 1), (1, 2, 2)], 9),
    "forked twig": ([(0, 0), (0, 200), (-190, 330), (190, 330)], [(0, 0, 0, S), (1, 0, 0, S), (2, 0, 0, N), (3, 0, 0, N)],
                    [(0, 1), (1, 2, -2), (1, 3, 2)], 9),
    "pair": ([(0, 0)], [(0, 2, 0, S), (0, 2, 105, N), (0, 2, -105, N)], [(0, 1), (0, 2)], 9),
}
LITTLE = ("forked twig", "pair", "hook", "sprig", "comma", "square", "rosette", "snail", "spiral")


def bearing_of(x, y):
    return atan2(x, -y)


def off(point, reach, bearing):
    return point[0] + reach * sin(bearing), point[1] - reach * cos(bearing)


def about(start, end, radius, side):
    """The middle of the arc of a ``radius`` through two places, to the right of the way between them or, below 0, the left."""
    across, down = end[0] - start[0], end[1] - start[1]
    chord = hypot(across, down)
    rise = side * sqrt(max(radius * radius - chord * chord / 4, 0)) / chord
    return (start[0] + end[0]) / 2 - down * rise, (start[1] + end[1]) / 2 + across * rise


def side_of(start, end, point):
    """On which side of the way between two places a third one lies."""
    return 1 if (end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0]) >= 0 else -1


def along(start, end, middle):
    """Places along a line, close enough together to stand for it: the shorter arc about ``middle``, or straight."""
    if middle is None:
        count = max(ceil(hypot(end[0] - start[0], end[1] - start[1]) / 60), 2)
        return [(start[0] + (end[0] - start[0]) * at / count, start[1] + (end[1] - start[1]) * at / count)
                for at in range(count + 1)]
    first, last = (atan2(point[1] - middle[1], point[0] - middle[0]) for point in (start, end))
    sweep = (last - first + pi) % tau - pi
    radius = hypot(start[0] - middle[0], start[1] - middle[1])
    count = max(ceil(radius * abs(sweep) / 60), 3)
    return [(middle[0] + radius * cos(first + sweep * at / count), middle[1] + radius * sin(first + sweep * at / count))
            for at in range(count + 1)]


def to_segment(point, start, end):
    across, down = end[0] - start[0], end[1] - start[1]
    share = ((point[0] - start[0]) * across + (point[1] - start[1]) * down) / (across * across + down * down or 1)
    share = min(max(share, 0), 1)
    return hypot(point[0] - start[0] - share * across, point[1] - start[1] - share * down)


def crosses(first, second):
    (ax, ay), (bx, by) = first
    (cx, cy), (dx, dy) = second

    def turn(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    return turn(ax, ay, bx, by, cx, cy) * turn(ax, ay, bx, by, dx, dy) < 0 and \
        turn(cx, cy, dx, dy, ax, ay) * turn(cx, cy, dx, dy, bx, by) < 0


class Tree:
    """All that is set down so far, in squares, so that what is near a place is found without asking all of it."""

    CELL, GAP, CLEAR = 420, 46, 24  # between two frames, and between a frame and a line that passes it

    def __init__(self):
        self.groups, self.skills, self.at, self.lines, self.joined = [], [], [], [], defaultdict(set)
        self.skills_by, self.segments_by = defaultdict(list), defaultdict(list)

    def group(self, x, y):
        self.groups.append((round(x), round(y)))
        return len(self.groups) - 1

    def place(self, group, orbit, slot):
        reach, slots = ORBITS[orbit]
        return off(self.groups[group], reach, tau * slot / slots)

    def skill(self, group, orbit, slot, kind):
        self.skills.append([group, orbit, slot, kind])
        self.at.append(self.place(group, orbit, slot))
        self.skills_by[self.cell(self.at[-1])].append(len(self.skills) - 1)
        return len(self.skills) - 1

    def alone(self, x, y, kind):
        return self.skill(self.group(x, y), 0, 0, kind)

    def cell(self, point):
        return int(point[0] // self.CELL), int(point[1] // self.CELL)

    def near(self, held, points, reach=200):
        xs, ys = [point[0] for point in points], [point[1] for point in points]
        (left, top), (right, bottom) = self.cell((min(xs) - reach, min(ys) - reach)), self.cell((max(xs) + reach, max(ys) + reach))
        return {one for x in range(left, right + 1) for y in range(top, bottom + 1) for one in held.get((x, y), ())}

    def has_room(self, point, kind, but=()):
        """Whether a frame may stand there, clear of every other and of every line."""
        half = HALF[kind]
        return all(hypot(point[0] - self.at[one][0], point[1] - self.at[one][1]) > half + HALF[self.skills[one][3]] + self.GAP
                   for one in self.near(self.skills_by, [point], 260) if one not in but) and \
            all(to_segment(point, *segment) > half + self.CLEAR for segment in self.near(self.segments_by, [point], 160))

    def is_open(self, points, but=()):
        """Whether a line may run there, past every frame but those it ends at and over no other line."""
        inner = points[1:-1]
        for one in self.near(self.skills_by, points):
            if one not in but and any(hypot(x - self.at[one][0], y - self.at[one][1]) < HALF[self.skills[one][3]] + self.CLEAR + 8
                                      for x, y in points):
                return False
        ends = points[0], points[-1]
        for segment in self.near(self.segments_by, points, 60):
            if any(crosses(pair, segment) for pair in pairwise(points)):
                return False
            if any(to_segment(point, *segment) < 46 for point in inner
                   if min(hypot(point[0] - end[0], point[1] - end[1]) for end in ends) > 130):
                return False
        return True

    def join(self, one, other, bend=None):
        """Joins two skills, by a straight line, along the orbit they share, or by a ``bend``, an orbit's radius and a side."""
        first, second = self.skills[one], self.skills[other]
        middle = self.groups[first[0]] if first[1] and first[:2] == second[:2] else None
        if bend:
            middle = about(self.at[one], self.at[other], ORBITS[bend[0]][0], bend[1])
        self.lines.append([one, other, *(bend or ())])
        self.joined[one].add(other)
        self.joined[other].add(one)
        points = along(self.at[one], self.at[other], middle)
        for segment in pairwise(points):
            for cell in {self.cell(segment[0]), self.cell(segment[1])}:
                self.segments_by[cell].append(segment)

    def try_join(self, one, other, bend=None):
        """Joins two skills if a line has room, and says whether it had."""
        middle = about(self.at[one], self.at[other], ORBITS[bend[0]][0], bend[1]) if bend else None
        if not self.is_open(along(self.at[one], self.at[other], middle), (one, other)):
            return False
        self.join(one, other, bend)
        return True


def bends(start, end, chance, orbits=(2, 7, 3, 4, 5, 6, 8, 9)):
    """An orbit whose radius takes a line round by between thirty and eighty degrees, and a side, or none where there is none."""
    chord = hypot(end[0] - start[0], end[1] - start[1])
    fit = [orbit for orbit in orbits if 0.52 < chord / ORBITS[orbit][0] < 1.28]
    return (chance.choice(fit), chance.choice((1, -1))) if fit else None


def gates(tree):
    """Six places on the rim, and out of each two ways, a small skill and then the first attribute skill of a road."""
    first = []
    for hour in range(6):
        bearing = tau * hour / 6
        gate = tree.alone(*off((0, 0), RIM, bearing), GATE)
        for side in (-1, 1):
            small = tree.alone(*off((0, 0), 1745, bearing + side * radians(9.5)), SMALL)
            road = tree.alone(*off((0, 0), BANDS[0][0], bearing + side * radians(17)), ATTRIBUTE)
            tree.join(gate, small)
            tree.join(small, road)
            first.append(road)
    return first


def roads(tree, chance, first):
    bands = [first]
    for reach, count, strays, _ in BANDS[1:]:
        turned, band = chance.random() * tau / count, []
        for at in range(count):
            for _ in range(60):
                bearing = turned + tau * (at + chance.gauss(0, 0.13)) / count
                point = off((0, 0), reach + chance.gauss(0, 1) * strays, bearing)
                if all(hypot(point[0] - tree.at[one][0], point[1] - tree.at[one][1]) > 430 for one in range(len(tree.at))):
                    band.append(tree.alone(*point, ATTRIBUTE))
                    break
        bands.append(band)
    all_roads = [one for band in bands for one in band]

    def link(one, other, share):
        (x, y), end = tree.at[one], tree.at[other]
        if one in bands[0] and other in bands[0]:
            # What goes round the medallion keeps outside it.
            tree.join(one, other, (9, side_of((x, y), end, (0, 0))))
            return
        # A long stretch has a small skill half way, which is a point more to pay.
        half = (x + end[0]) / 2, (y + end[1]) / 2
        if hypot(x - end[0], y - end[1]) > 1010 and tree.has_room(half, SMALL) and tree.is_open(along((x, y), end, None), (one, other)):
            middle = tree.alone(*half, SMALL)
            tree.join(one, middle)
            tree.join(middle, other)
            return
        bend = bends((x, y), end, chance, (5, 6, 8, 9)) if chance.random() < share else None
        # Most roads that bend go round the middle of the tree as the ring roads do.
        if bend and chance.random() < 0.8:
            bend = bend[0], side_of((x, y), end, (0, 0))
        bend and tree.try_join(one, other, bend) or tree.try_join(one, other)

    for band, (*_, whole) in zip(bands, BANDS):
        if whole:
            for one, other in zip(band, band[1:] + band[:1]):
                link(one, other, 0.45)
    for place, one in enumerate(all_roads):
        for other in all_roads[place + 1:]:
            (ax, ay), (bx, by) = tree.at[one], tree.at[other]
            apart = hypot(ax - bx, ay - by)
            if other in tree.joined[one] or apart > 1650:
                continue
            if all(max(hypot(ax - tree.at[third][0], ay - tree.at[third][1]), hypot(bx - tree.at[third][0], by - tree.at[third][1]))
                   > apart * 0.98 for third in all_roads if third not in (one, other)):
                link(one, other, 0.15)
    # Whatever stretch of road still stands apart is joined to the rest by the shortest way that is open.
    while len(reached := steps_from(tree, 0)) < len(tree.skills):
        pairs = sorted((hypot(tree.at[one][0] - tree.at[other][0], tree.at[one][1] - tree.at[other][1]), one, other)
                       for one in all_roads if one in reached for other in all_roads if other not in reached)
        if not any(tree.try_join(one, other) for _, one, other in pairs[:400]):
            break
    return all_roads


def pillars(tree, chance, all_roads):
    hosts = [one for one in all_roads if 5600 < hypot(*tree.at[one]) < 10900]
    made = []
    for at in range(PILLARS):
        wanted = tau * (at + chance.uniform(-0.3, 0.3)) / PILLARS
        for host in sorted(hosts, key=lambda one: abs((bearing_of(*tree.at[one]) - wanted + pi) % tau - pi) + chance.random() * 0.12):
            spots = (off(tree.at[host], chance.uniform(330, 520), chance.random() * tau) for _ in range(40))
            point = next((point for point in spots if tree.has_room(point, PILLAR) and
                          tree.is_open(along(tree.at[host], point, None), (host,))), None)
            if point:
                made.append(tree.alone(*point, PILLAR))
                tree.join(host, made[-1])
                hosts.remove(host)
                break
    return made


def laid_out(figure, middle, turn, mirror):
    """A figure turned and set about a place: the middles of its groups; its skills as group, orbit, slot, kind and place; and
    its lines as two skills, the bend between them and the middle that turns about."""
    centres, skills, joins, _ = FIGURES[figure]
    placed = []
    for x, y in centres:
        away, way = hypot(x, y), atan2(x, -y) * mirror + radians(turn)
        placed.append(tuple(map(round, off(middle, away, way))))
    spots = []
    for group, orbit, bearing, kind in skills:
        radius, slots = ORBITS[orbit]
        slot = round(((bearing * mirror + turn) % 360) * slots / 360) % slots
        spots.append((group, orbit, slot, kind, off(placed[group], radius, tau * slot / slots)))
    lines = []
    for one, other, *orbit in joins:
        first, second = spots[one], spots[other]
        start, end, bend = first[4], second[4], None
        if orbit:
            side = side_of(start, end, placed[second[0]]) if second[1] else mirror
            bend = abs(orbit[0]), side if orbit[0] > 0 else -side
        turns = about(start, end, ORBITS[bend[0]][0], bend[1]) if bend else placed[first[0]] if first[1] and first[:2] == second[:2] else None
        lines.append((one, other, bend, turns))
    return placed, spots, lines


def set_down(tree, chance, host, figure, reach):
    """A figure hung from a skill of a road, ``reach`` away, or where it was refused and by what it touched."""
    turn, mirror = chance.randrange(24) * 15, chance.choice((1, -1))
    # The first skill is toward the road, so the middle of the cluster lies on from it.
    middle = off(tree.at[host], reach + ORBITS[FIGURES[figure][1][0][1]][0], radians(turn + 180) + radians(chance.choice((0, 0, 0, -12, 12))))
    at = [round(middle[0]), round(middle[1]), turn, mirror]
    if not 2450 < hypot(*middle) < 11900:
        return None, [*at, "edge"]
    placed, spots, lines = laid_out(figure, middle, turn, mirror)
    if not all(tree.has_room(spot[4], spot[3]) for spot in spots):
        return None, [*at, "skill"]
    if not all(tree.is_open(along(spots[one][4], spots[other][4], turns)) for one, other, _, turns in lines):
        return None, [*at, "line"]
    entry = spots[0][4]
    bend = bends(tree.at[host], entry, chance) if chance.random() < 0.12 else None
    turns = about(tree.at[host], entry, ORBITS[bend[0]][0], bend[1]) if bend else None
    if not tree.is_open(along(tree.at[host], entry, turns), (host,)):
        return None, [*at, "way in"]
    groups = [tree.group(*centre) for centre in placed]
    made = [tree.skill(groups[group], orbit, slot, kind) for group, orbit, slot, kind, _ in spots]
    for one, other, inner, _ in lines:
        tree.join(made[one], made[other], inner)
    tree.join(host, made[0], bend)
    return made, at


def clusters(tree, chance, hosts, stage):
    """Goes round the roads again and again, hanging one cluster at a time from each, with the room growing less."""
    made = []
    larger = [figure for figure in FIGURES if figure not in LITTLE]
    rounds = [(larger, 16, (170, 320), 6)] * 2 + [(list(FIGURES), 18, (170, 400), 7)] * 3 + [(list(FIGURES), 28, (170, 620), 8)] * 3 \
        + [(LITTLE, 44, (165, 860), 9)] * 4
    for at, (figures, tries, reaches, most) in enumerate(rounds):
        weights = [FIGURES[figure][3] for figure in figures]
        tried = 0
        for host in chance.sample(hosts, len(hosts)):
            # A small skill half way along a road takes one cluster to each side of it at most.
            if len(tree.joined[host]) >= (most if tree.skills[host][3] == ATTRIBUTE else 4) or len(tree.skills) > ENOUGH:
                continue
            refused = []
            for _ in range(tries):
                figure = chance.choices(figures, weights)[0]
                skills, spot = set_down(tree, chance, host, figure, chance.uniform(*reaches))
                tried += 1
                if skills:
                    made.append({"figure": figure, "host": host, "skills": skills, "at": spot, "refused": refused[-3:], "tries": len(refused) + 1})
                    break
                refused.append([figure, *spot])
        if at in (1, len(rounds) - 1):
            stage("clusters" if at == 1 else "clusters between", tried)
        else:
            stage(None, tried)
    return made


def settings(tree, chance, made):
    """An empty setting behind a named skill, on an orbit further out of the same group and in the slot that lies the same way."""
    left = SETTINGS
    for cluster in chance.sample(made, len(made)):
        for named in [one for one in cluster["skills"] if tree.skills[one][3] == NAMED]:
            group, orbit, slot = tree.skills[named][:3]
            further = {1: 7, 7: 4, 2: 3, 3: 5, 0: 7}.get(orbit)
            if not left or further is None:
                continue
            slots = ORBITS[further][1]
            slot = chance.randrange(slots) if not orbit else slot * slots // ORBITS[orbit][1]
            point = tree.place(group, further, slot)
            if hypot(*point) > 3400 and tree.has_room(point, SETTING) and tree.is_open(along(tree.at[named], point, None), (named,)):
                cluster["skills"].append(tree.skill(group, further, slot, SETTING))
                tree.join(named, cluster["skills"][-1])
                left -= 1
                break


def second_ways(tree, chance, made, hosts):
    for cluster in made:
        if chance.random() < 0.45:
            continue
        for one in chance.sample(cluster["skills"], len(cluster["skills"])):
            if tree.skills[one][3] != SMALL or one == cluster["skills"][0]:
                continue
            others = [other for other in hosts if other != cluster["host"] and
                      hypot(tree.at[one][0] - tree.at[other][0], tree.at[one][1] - tree.at[other][1]) < 560]
            if any(tree.try_join(one, other, bends(tree.at[one], tree.at[other], chance) if chance.random() < 0.12 else None) for other in others[:2]):
                break


def calling(tree):
    """The little tree of the calling, on the medallion, with points of its own: five branches fanned round the side of it
    that the painting leaves empty, each a lesser skill and a greater, and beyond two of them a lesser and a greater more."""
    middle = tree.group(0, 0)
    mark, skills = tree.skill(middle, 0, 0, MARK), []
    for branch, turn in enumerate((165, 210, 255, 300, 345)):
        lesser = tree.skill(middle, 4, turn // 5, LESSER)
        greater = tree.skill(middle, 6, (turn // 5 + 4) % 72, GREATER)
        tree.join(mark, lesser)
        tree.join(lesser, greater, (4, side_of(tree.at[lesser], tree.at[greater], (0, 0))))
        skills += [lesser, greater]
        if branch % 2:
            beyond, last = tree.skill(middle, 8, (turn // 5 - 2) % 72, LESSER), tree.skill(middle, 8, (turn // 5 - 7) % 72, GREATER)
            tree.join(greater, beyond, (4, side_of(tree.at[greater], tree.at[beyond], (0, 0))))
            tree.join(beyond, last)
            skills += [beyond, last]
    return [mark, *skills]


class Words:
    """What each skill is called and gives, and the signs its picture is made of."""

    def __init__(self, chance):
        self.chance = chance
        self.given = json.loads((HERE / "words.json").read_text(encoding="utf-8"))
        self.texts, self.places, self.names = [], {}, {pillar["name"] for pillar in self.given["pillars"]}

    def text(self, name, lines, subject=None, picture=None, saying=None):
        entry = [name, list(lines), subject, picture, saying]
        key = json.dumps(entry)
        if key not in self.places:
            self.places[key] = len(self.texts)
            self.texts.append(entry)
        return self.places[key]

    def region(self, x, y, strays=17):
        return self.given["regions"][round((degrees(bearing_of(x, y)) + self.chance.gauss(0, strays)) / 60) % 6]

    def small(self, subject, which=None):
        """A small skill gives one of three things, and has the sign that stands for that."""
        entry = self.given["subjects"][subject]
        line, sign = entry["small"][which] if which is not None else self.chance.choice(entry["small"])
        return self.text(entry["title"], [line], subject, sign), sign

    def named(self, subject, sign):
        """The first word of a name says what ground its picture has and the last what stands behind its sign. A name of
        one word stands for a thing by itself. No two skills have one name, so no two have one picture."""
        entry, alone = self.given["subjects"][subject], [name for name in self.given["alone"] if name not in self.names]
        if alone and self.chance.random() < 0.02:
            name = self.chance.choice(alone)
            ground, thing = self.chance.choice(list(entry["first"].values())), self.given["alone"][name]
        else:
            free = [(first, last) for first in entry["first"] for last in self.given["second"] if f"{first} {last}" not in self.names]
            first, last = self.chance.choice(free)
            name, ground, thing = f"{first} {last}", entry["first"][first], self.given["second"][last]
        self.names.add(name)
        count = self.chance.choices((1, 2, 3), (36, 49, 15))[0]
        return self.text(name, self.chance.sample(entry["named"], min(count, len(entry["named"]))), subject, [ground, sign, thing])


def said(tree, chance, made, stones):
    """Gives every skill its words, and each cluster that has the room a picture behind it, in the middle of what it lies under."""
    words = Words(chance)
    given, clustered = words.given, {one for cluster in made for one in cluster["skills"]}
    for one, skill in enumerate(tree.skills):
        if skill[3] == ATTRIBUTE:
            skill.append(words.text(given["attribute"]["name"], [given["attribute"]["any"]]))
        elif skill[3] == SETTING:
            skill.append(words.text(given["setting"]["name"], given["setting"]["lines"]))
        elif skill[3] == GATE:
            hour = round(bearing_of(*tree.at[one]) / tau * 6) % 6
            name, pair = given["starts"][hour]
            skill.append(words.text(name, []))
            # The two first steps of a beginning are its own.
            for small, subject in zip((one + 1, one + 3), pair):
                tree.skills[small].append(words.small(subject, 0)[0])
        elif skill[3] == MARK:
            skill.append(words.text("The Calling", []))
        elif skill[3] == SMALL and len(skill) < 5 and one not in clustered:
            # A small skill that stands alone on a road is of the country it lies in.
            skill.append(words.small(chance.choice(words.region(*tree.at[one])))[0])
    taken, pictures = [], []
    for cluster in made:
        skills = cluster["skills"]
        spots = [tree.at[one] for one in skills if tree.skills[one][3] != SETTING]
        left, right = min(x for x, _ in spots), max(x for x, _ in spots)
        top, foot = min(y for _, y in spots), max(y for _, y in spots)
        x, y = round((left + right) / 2), round((top + foot) / 2)
        near = {subject for px, py, subject in taken if hypot(px - x, py - y) < 1500}
        region = words.region(x, y)
        subject = chance.choice([one for one in region if one not in near] or region)
        taken.append((x, y, subject))
        small, sign = words.small(subject)
        cluster.update(subject=subject, sign=sign, middle=(x, y), wide=max(right - left, foot - top))
        for one in skills:
            if tree.skills[one][3] in (SMALL, NAMED):
                tree.skills[one].append(small if tree.skills[one][3] == SMALL else words.named(subject, sign))
    # The widest clusters first, each picture as large as its cluster asks or as its neighbours leave it.
    for cluster in sorted(made, key=lambda cluster: -cluster["wide"]):
        (x, y), skills = cluster["middle"], cluster["skills"]
        room = min([2 * hypot(x - px, y - py) - size for px, py, size, *_ in pictures] + [2 * (hypot(x, y) - 2060)])
        size = min(max(cluster["wide"] * 1.05, 470), 720, room)
        if len(skills) > 3 and size > 380:
            pictures.append([x, y, round(size), cluster["sign"], cluster["subject"], [one for one in skills if tree.skills[one][3] == NAMED]])
    for one, pillar in zip(stones, chance.sample(given["pillars"], len(given["pillars"]))):
        tree.skills[one].append(words.text(pillar["name"], pillar["lines"], pillar["subject"], None, pillar["saying"]))
    count = Counter()
    for skill in tree.skills:
        if skill[3] in (LESSER, GREATER):
            # A branch takes up forty-five degrees, and what is beyond its end lies back over it.
            subject = given["calling"][round((skill[2] * 5 - (142 if skill[1] == 8 else 165)) % 360 / 45) % 5]
            which = count[subject, skill[3]] % 3
            count[subject, skill[3]] += 1
            sign = given["subjects"][subject]["small"][which][1]
            skill.append(words.named(subject, sign) if skill[3] == GREATER else words.small(subject, which)[0])
    return words.texts, pictures


def steps_from(tree, begin):
    far, waiting = {begin: 0}, deque([begin])
    while waiting:
        here = waiting.popleft()
        for beside in tree.joined[here]:
            if beside not in far:
                far[beside] = far[here] + 1
                waiting.append(beside)
    return far


def main(seed=64):
    chance, tree = Random(seed), Tree()
    stages, tried = [], [0]

    def stage(name, tries=0):
        """Notes how far the tree has come at the end of a stage. The skills and the lines of it are those since the last."""
        tried[0] += tries
        if name:
            stages.append({"name": name, "skills": len(tree.skills), "lines": len(tree.lines), "tries": tried[0]})
            tried[0] = 0

    first = gates(tree)
    stage("gates")
    all_roads = roads(tree, chance, first)
    stage("roads")
    stones = pillars(tree, chance, all_roads)
    stage("pillars")
    between = [one for one in range(max(first) + 1, stones[0]) if tree.skills[one][3] == SMALL]
    made = clusters(tree, chance, [*all_roads, *between], stage)
    settings(tree, chance, made)
    stage("settings")
    second_ways(tree, chance, made, all_roads)
    stage("second ways")
    far = steps_from(tree, 0)
    # What no road came to is no part of the tree.
    assert len(far) == len(tree.skills), f"{len(tree.skills) - len(far)} skills are joined to nothing"
    calling(tree)
    stage("calling")
    texts, pictures = said(tree, chance, made, stones)
    hung = [[cluster[part] for part in ("figure", "host", "skills", "at", "tries", "refused")] for cluster in made]
    (HERE / "tree.json").write_text(json.dumps(
        {"seed": seed, "orbits": ORBITS, "kinds": KINDS, "stages": stages, "groups": tree.groups, "skills": tree.skills, "lines": tree.lines,
         "pictures": pictures, "texts": texts, "hung": hung}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    report(tree, stages, made, pictures)


def report(tree, stages, made, pictures):
    """What a tree came to: its counts, the shares of its kinds of line and figure, and how far each gate is from things."""
    main_lines = tree.lines[:stages[-2]["lines"]]
    print(dict(Counter(KINDS[skill[3]] for skill in tree.skills)), len(tree.groups), "groups,", len(main_lines), "lines,", len(pictures), "pictures")
    between = sum(len(line) > 2 for line in main_lines)
    shared = sum(len(line) == 2 and tree.skills[line[0]][1] > 0 and tree.skills[line[0]][:2] == tree.skills[line[1]][:2] for line in main_lines)
    print("lines: along an orbit", round(shared / len(main_lines), 3), "between orbits", round(between / len(main_lines), 3))
    print("stages", stages)
    print("figures", Counter(cluster["figure"] for cluster in made).most_common())
    named = Counter(sum(tree.skills[one][3] == NAMED for one in cluster["skills"]) for cluster in made)
    print(len(made), "clusters by how many of them are named", dict(named))
    print("on each orbit", sorted(Counter(skill[1] for skill in tree.skills).items()))
    rings = Counter(int(hypot(*point) // 1000) for point in tree.at)
    print("by ring", [rings[ring] for ring in range(1, 13)])
    for hour in range(6):
        gate = [one for one, skill in enumerate(tree.skills) if skill[3] == GATE][hour]
        far = steps_from(tree, gate)
        print("gate", hour, {kind: min(far[one] for one in far if KINDS[tree.skills[one][3]] == kind)
                             for kind in ("attribute", "named", "pillar", "setting")}, "farthest", max(far.values()))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:2]))
