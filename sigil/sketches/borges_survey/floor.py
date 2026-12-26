"""The plan of one floor: a room and the hall after it, which repeat along a row and, half a step to the side, from row to row.

Everything is worked out for one room, in units of the sheet from its middle, with its row along x and y down the sheet, and put
wherever a room is.
"""

from functools import cached_property
from math import cos, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, Path, paths

EYE = 4                                                      # floors: from so high over a well its rails below are seen
TREADS = 13
WALLS = np.radians([60, 120, 240, 300])                      # which way the four walls of books lie
CORNERS = np.column_stack([np.cos(np.radians(np.arange(30, 390, 60))), np.sin(np.radians(np.arange(30, 390, 60)))])


def turned(points, angle):
    points = np.asarray(points, float)
    return np.column_stack([points[:, 0] * cos(angle) - points[:, 1] * sin(angle), points[:, 0] * sin(angle) + points[:, 1] * cos(angle)])


def moved(path, x, y, scale=1.0, angle=0.0):
    return path.transformed([scale * cos(angle), scale * sin(angle), -scale * sin(angle), scale * cos(angle), float(x), float(y)])


def runs_within(ring, box):
    """The stretches of a closed line that lie in a box, as open lines. A clip would do for a drawing, but a mark that is laid
    many times over holds no layer of its own."""
    low, high = np.array(box[:2]), np.array(box[:2]) + box[2:]
    after = np.roll(ring, -1, 0)
    step = after - ring
    with np.errstate(divide="ignore", invalid="ignore"):
        one, other = (low - ring) / step, (high - ring) / step
    still, inside = step == 0, (ring >= low) & (ring <= high)
    enter = np.where(still, np.where(inside, 0, 2), np.minimum(one, other)).max(1).clip(0, None)
    leave = np.where(still, np.where(inside, 1, -1), np.maximum(one, other)).min(1).clip(None, 1)
    kept, runs = enter < leave, []
    for index in np.flatnonzero(kept):
        ends = ring[index] + step[index] * np.array([[enter[index]], [leave[index]]])
        if runs and np.abs(runs[-1][-1] - ends[0]).max() < 1e-6:
            runs[-1].append(ends[1])
        else:
            runs.append([ends[0], ends[1]])
    return [np.array(run) for run in runs]


class Floor:
    """The plan of the library that ``library`` has the measures of, at so many units of the sheet to a metre."""

    def __init__(self, library, scale):
        self.of, self.scale = library, scale
        of = library
        self.reach, self.side, self.deep, self.face = (scale * each for each in (of.reach, of.side, of.deep, of.face))
        self.rim, self.well, self.hall, self.pitch = (scale * each for each in (of.rim, of.well, of.hall, of.pitch))
        self.door, self.closet, self.stair, self.glass = (scale * each for each in (of.door, of.closet, of.stair, of.glass))
        self.shaft = np.array([self.reach + self.closet + 0.1 * scale + self.stair, -self.door - self.stair])
        self.lamp = np.array([0.72 * of.reach, 0.30 * of.reach]) * scale
        # The next row lies half a step to the side, so that the corner of a room comes over a stair, with a wall between them.
        self.beside = scale * (of.door + 2 * of.stair + of.side + 0.21)
        self.cell = (-self.reach, -self.beside / 2, self.pitch, self.beside)
        near = paths.union(*(moved(self.void, x, y) for x, y in self.around() if (x, y) != (0, 0)))
        shared = paths.intersect(self.void, near).bounds()   # with the rooms before and after it a hall shares its doors, and no more
        if shared[3] > 2 * self.door + 1:
            raise ValueError(f"rooms whose sides are {of.side:.2f} m long run into those of the next row: LEAF and PAGE want other sizes")

    def around(self):
        """Where the rooms stand about one, itself among them."""
        return [(self.pitch * (along + 0.5 * (row % 2)), self.beside * row) for row in (-1, 0, 1) for along in (-2, -1, 0, 1)]

    def bar(self, turn, near, far, left, right):
        """A rectangle before the wall that is turned so: from one distance to another of the middle, and so far along the wall."""
        return Path.polygon(turned([(near, left), (far, left), (far, right), (near, right)], turn))

    @cached_property
    def room(self):
        return Path.polygon(CORNERS * self.side)

    @cached_property
    def passage(self):
        """What one can walk in from one room to the next: the hall, a closet at either hand, and the shaft of the stair."""
        metre, reach, door, end = self.scale, self.reach, self.door, self.reach + self.hall
        return paths.union(
            Path.rect(reach - 0.25 * metre, -door, self.hall + 0.5 * metre, 2 * door), Path.rect(reach + 0.06 * metre, -1.62 * metre, self.closet, 1.14 * metre),
            Path.rect(reach + 0.15 * metre, -door - 0.2 * metre, 0.44 * metre, 0.3 * metre), Path.circle(*self.shaft, self.stair),
            Path.rect(self.shaft[0] - 0.42 * metre, -door - 0.3 * metre, 0.84 * metre, 0.4 * metre),
            Path.rect(end - self.closet - 0.06 * metre, door + 0.06 * metre, self.closet, 0.6 * metre),
            Path.rect(end - 0.59 * metre, door - 0.1 * metre, 0.44 * metre, 0.3 * metre))

    @cached_property
    def void(self):
        return paths.union(self.room, self.passage)

    @cached_property
    def walked(self):
        """All that can be walked in about one room."""
        return paths.union(*(moved(self.void, x, y) for x, y in self.around()))

    @cached_property
    def cases(self):
        return [self.bar(wall, self.reach - self.deep, self.reach, -self.face / 2, self.face / 2) for wall in WALLS]

    @cached_property
    def boards(self):
        """What one walks on, from one side of a room to the same side of the next."""
        x, y, wide, high = self.cell
        here = paths.intersect(self.walked, Path.rect(x, -self.side, wide + 0.6, 2 * self.side), self.void)
        return paths.subtract(here, Path.polygon(CORNERS * self.rim), *self.cases)

    @cached_property
    def lining(self):
        """The face of the walls about a room and its hall, so deep as a mason would show them."""
        x, _, wide, _ = self.cell
        row = paths.union(*(moved(self.void, along * self.pitch, 0) for along in (-1, 0, 1)))
        deep = paths.subtract(paths.offset(row, 0.30 * self.scale, linejoin="round"), self.walked)
        return paths.intersect(deep, Path.rect(x, -9 * self.scale, wide + 0.3, 18 * self.scale))

    @cached_property
    def mirror(self):
        end = self.reach + self.hall
        return end - self.glass - 0.1 * self.scale, end - 0.1 * self.scale, -self.door

    def shores(self, count, first, wider):
        """The lines that follow the walls through what is solid, as an engraver of charts follows a shore: each so far from the one
        before, and every step a little wider. Each is given as its open runs in the cell of one room."""
        lines, away = [], 0.0
        for index in range(count):
            away += first + wider * index
            grown = paths.offset(self.walked, away, linejoin="round")
            runs = [run for part in grown.subpaths() for run in runs_within(np.array(part.points(0.05)), self.cell)]
            if not runs:
                break
            lines.append(runs)
        return lines

    # What the graver cuts. The red of a stroke says at which stage of the work it is cut, and its green is left at one, so that the
    # tint of a place can say how late that room comes.

    def engraved(self, stage):
        """A room and its hall as they are cut: ``stage`` answers the red for a part of the work, by its name and a share of it."""
        pen, metre, of = Graphics(10, 10), self.scale, self.of

        def cut(name, share=0.0, width=None):
            shade = (stage(name, share), 1.0, 0.0)
            if width is None:
                pen.no_stroke()
                pen.fill(shade)
            else:
                pen.no_fill()
                pen.stroke(shade)
                pen.stroke_width(width)

        # The wall: a line round all that is open, and a deep one down the sides that keep the light off.
        cut("walls")
        pen.path(paths.subtract(self.void, moved(self.walked, 1.7, 1.7)))
        cut("walls", 0.3, 0.9)
        for part in self.walked.subpaths():
            for run in runs_within(np.array(part.points(0.05)), self.cell):
                pen.polygon(run, closed=False)
        # A case seen from over it: its uprights, its back, and the thirty-two volumes of the topmost shelf.
        for index, wall in enumerate(WALLS):
            out, way = np.array([cos(wall), sin(wall)]), np.array([-sin(wall), cos(wall)])
            cut("books", index / 5)
            for side in (-1, 1):
                pen.path(self.bar(wall, self.reach - self.deep, self.reach, side * self.face / 2 - 1, side * self.face / 2 + 1))
            pen.path(self.bar(wall, self.reach - self.deep + (of.page[0] + 0.012) * metre, self.reach, -self.face / 2, self.face / 2))
            count = 32
            spines = (np.arange(count + 1) - count / 2)[:, None] * of.run * metre / count * way
            front = out * (self.reach - self.deep + 0.4)
            cut("books", index / 5, 0.42)
            pen.lines(np.hstack([spines + front, spines + front + out * of.page[0] * metre]))
            cut("books", index / 5, 0.95)
            pen.path(self.cases[index])
        cut("books", 0.9)
        for wall in np.radians([90, 270]):                   # where two cases meet there is a corner that nothing reaches
            one, other = ([np.array([cos(each), sin(each)]) * far + np.array([-sin(each), cos(each)]) * side * self.face / 2
                           for far in (self.reach, self.reach - self.deep)] for each, side in ((wall - pi / 6, 1), (wall + pi / 6, -1)))
            pen.polygon(np.array([np.array([cos(wall), sin(wall)]) * self.side, *one, *other[::-1]]))
        self.sunk(pen, cut)
        self.furnished(pen, cut)
        return pen

    def seen_below(self, floor):
        """How wide the rail so many floors down is seen, against the curb of this one."""
        return 0.94 * EYE / (EYE + floor)

    def rails(self):
        """How many rails can be left between two cuts before the copper there would be too thin to stand."""
        return next(floor for floor in range(1, 99) if (self.seen_below(floor) - self.seen_below(floor + 1)) * self.rim * 0.866 < 0.36)

    def sunk(self, pen, cut):
        """The well: a curb with its rail, and under it floor after floor. What is seen of each is a ring of its boards, ruled the closer
        the deeper it lies until the ruling is black, and the edge of its floor, a line of bare paper that grows finer."""
        curb, count = CORNERS * self.rim, self.rails()
        for floor in range(count):
            outer, inner = (self.seen_below(floor) if floor else 0.94), self.seen_below(floor + 1)
            edge = 0.050 * EYE / (EYE + floor + 1)           # the thickness of the floor, as far as the slant of the look shows it
            share, dark = floor / count, min(0.16 + 0.17 * floor, 1.0)
            if dark < 0.8:
                lines = 5 + 2 * floor
                pitch = (outer - inner - edge) / lines
                cut("wells", share, pitch * self.rim * dark)
                for line in range(lines):
                    pen.polygon(curb * (outer - pitch * (line + 0.5)))
            else:
                cut("wells", share)
                pen.path(paths.subtract(Path.polygon(curb * outer), Path.polygon(curb * (inner + edge))))
            cut("wells", share, 0.4)
            pen.polygon(curb * (inner + edge))
        cut("wells", 1.0)
        pen.polygon(curb * self.seen_below(count))
        cut("wells", 0.0, 1.5)
        pen.polygon(curb)
        cut("wells", 0.0, 0.6)
        pen.polygon(curb * 0.94)
        cut("wells")
        posts = np.concatenate([np.linspace(start, end, 4)[:3] for start, end in zip(curb, np.roll(curb, -1, 0), strict=True)]) * 0.97
        pen.instances(Path.circle(0, 0, 1.3), posts)

    def furnished(self, pen, cut):
        """The hall and the lamps: the treads of the stair, a bench to lean on in the one closet and the seat of the other, the leaves of
        their doors, the glass, and two round lamps to a room."""
        metre, door, end = self.scale, self.door, self.reach + self.hall
        middle, spokes = self.shaft, np.arange(TREADS) * tau / TREADS + 0.24
        rays = np.column_stack([np.cos(spokes), np.sin(spokes)])
        cut("halls", 0.0, 0.55)
        pen.lines(np.hstack([middle + rays * 0.09 * metre, middle + rays * self.stair]))
        pen.circle(*middle, 0.53 * metre)
        cut("halls")
        pen.circle(*middle, 0.09 * metre)
        cut("halls", 0.2, 0.75)
        pen.arc(*middle, 0.34 * metre, 0.34 * metre, 1.9, 1.9 + 4.4)
        tip = middle + 0.34 * metre * np.array([cos(6.3), sin(6.3)])
        pen.polygon([tip + (-2.6, -3.4), tip, tip + (2.2, -3.6)], closed=False)
        left = self.reach + 0.06 * metre
        cut("halls", 0.4, 0.6)
        pen.rect(left + 0.05 * metre, -1.57 * metre, self.closet - 0.1 * metre, 0.12 * metre)
        pen.lines(np.array([(left + (0.05 + 0.13 * step) * metre, -1.57 * metre, left + (0.05 + 0.13 * step) * metre, -1.45 * metre) for step in range(1, 4)]))
        seat = end - self.closet - 0.06 * metre, door + 0.32 * metre
        pen.line(*seat, seat[0] + self.closet, seat[1])
        pen.circle(seat[0] + self.closet / 2, seat[1] + 0.17 * metre, 0.1 * metre)
        for hinge_x, hinge_y, way in ((self.reach + 0.15 * metre, -door, 1), (end - 0.15 * metre, door, -1)):
            cut("halls", 0.6, 0.9)
            pen.line(hinge_x, hinge_y, hinge_x, hinge_y + way * 0.44 * metre)
            cut("halls", 0.6, 0.35)
            pen.arc(hinge_x, hinge_y, 0.44 * metre, 0.44 * metre, *((0, pi / 2) if way > 0 else (pi, 1.5 * pi)))
        one, other, level = self.mirror
        cut("halls", 0.8, 2.2)
        pen.line(one, level, other, level)
        cut("halls", 0.8, 0.4)
        pen.line(one, level + 2.8, other, level + 2.8)
        glow = np.arange(8) * tau / 8
        rays = np.column_stack([np.cos(glow), np.sin(glow)])
        for side in (-1, 1):
            cut("halls", 1.0, 0.6)
            pen.circle(*(self.lamp * side), 2.7)
            pen.lines(np.hstack([self.lamp * side + rays * 3.9, self.lamp * side + rays * 5.8]))

    # In what order a room is coloured.

    @cached_property
    def shore(self):
        """The wall over a row and the wall under it as a brush follows them, from the corner of one room to the corner of the
        next, over three rooms: places, and how many rooms each is along."""
        row = paths.union(*(moved(self.void, along * self.pitch, 0) for along in (-2, -1, 0, 1, 2)))
        ring = max((np.array(part.points(0.1)) for part in row.subpaths()), key=lambda part: np.ptp(part[:, 0]))
        even = np.vstack([ring, ring[:1]])
        gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(even, axis=0).T))])
        dense = np.arange(0, gone[-1], 1.5)
        ring = np.column_stack([np.interp(dense, gone, axis) for axis in even.T])
        sides = []
        for side in (-1, 1):
            tips = [int(np.argmin(np.hypot(*(ring - (along * self.pitch, side * self.side)).T))) for along in (-1, 0, 1, 2)]
            if (tips[1] - tips[0]) % len(ring) > len(ring) / 2:
                ring = ring[::-1]
                tips = [len(ring) - 1 - tip for tip in tips]
            places, rooms = [], []
            for along, (start, end) in enumerate(zip(tips, tips[1:], strict=False)):
                run = np.arange(start, start + (end - start) % len(ring)) % len(ring)
                places.append(ring[run])
                rooms.append(along - 1 + np.arange(len(run)) / len(run))
            sides.append((np.vstack(places), np.concatenate(rooms)))
        return sides

    def laid(self, hours, step=1.0):
        """When the brush comes to each place about a room, in rooms, as an array over ``laid_box``. ``hours`` says from when to when each
        part is done: the floor and the walls are one wash that goes on from room to room, the others are begun anew in each."""
        x, y, wide, high = self.laid_box
        across, down = np.meshgrid(np.arange(x, x + wide, step) + step / 2, np.arange(y, y + high, step) + step / 2)
        places = np.stack([across, down], -1)
        when = np.zeros(across.shape)
        for side, (line, rooms) in zip((-1, 1), self.shore, strict=True):
            half = down * side >= 0
            spots, found = places[half], []
            for start in range(0, len(spots), 4000):
                found.append(rooms[((spots[start:start + 4000, None] - line) ** 2).sum(-1).argmin(1)])
            when[half] = hours["walls"][0] + (0.12 if side > 0 else 0) + np.concatenate(found)
        open_ground = _within(self.walked, places)
        when[open_ground] = (hours["floor"][0] + across / self.pitch)[open_ground]
        for index, wall in enumerate(WALLS):
            out, way = np.array([cos(wall), sin(wall)]), np.array([-sin(wall), cos(wall)])
            far, along = places @ out, places @ way * (-1 if index in (1, 2) else 1)
            here = (far > self.reach - self.deep - 1) & (abs(along) < self.face / 2 + 1) & (far < self.reach + 1.5)
            begun, done = hours["books"]
            each = (done - begun) / 4
            when[here] = (begun + each * ((2, 0, 1, 3)[index] + (along / self.face + 0.5)))[here]
        inward = np.max([places @ np.array([cos(turn), sin(turn)]) for turn in np.radians(np.arange(0, 360, 60))], 0) / self.well
        begun, done = hours["wells"]
        when[inward < 1] = (done - (done - begun) * inward)[inward < 1]
        one, other, level = self.mirror
        when[(across > one - 2) & (across < other + 2) & (abs(down - level) < 4)] = hours["glass"][0]
        for side in (-1, 1):
            when[np.hypot(*(places - self.lamp * side).transpose(2, 0, 1)) < 8] = hours["lamps"][0]
        return when

    @property
    def laid_box(self):
        return -self.reach, -self.beside * 0.62, self.pitch, self.beside * 1.24


def _within(path, places):
    """Which of many places lie in an area. ``Path.contains`` answers of one."""
    inside = np.zeros(places.shape[:-1], bool)
    x, y = places[..., 0], places[..., 1]
    for part in path.subpaths():
        ring = np.array(part.points(0.1))
        for (x0, y0), (x1, y1) in zip(ring, np.roll(ring, -1, 0), strict=True):
            if y0 != y1:
                inside ^= ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return inside


def around_ring(turn_by, pitch, most=400):
    """The rooms of a walker who comes in by one free side and goes out by the other, turning by so much in every room, until he
    is where he began: their places and headings, and whether he came back."""
    place, heading, rooms = np.zeros(2), 0.0, []
    while len(rooms) < most:
        rooms.append((*place, heading))
        heading += turn_by
        place = place + pitch * np.array([cos(heading), sin(heading)])
        if np.hypot(*place) < 1e-6 and abs(sin(heading / 2)) < 1e-6:
            return rooms, True
    return rooms, False


TOUCHING, ONE_BETWEEN, FACING = radians(120), radians(60), 0.0
