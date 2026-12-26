"""The one man who goes on: his way through room after room, what he does when, and the little that moves with him, which is his
image in a glass and a volume that somebody lets go.

All of it is worked out from the time alone. It is drawn on a board of its own, which lies over the finished drawing, and what
of the building stands before him is taken out of that board again.
"""

from collections import namedtuple
from functools import partial
from itertools import pairwise
from math import atan2, cos, cosh, log, radians, tanh

import numpy as np

from sigil import Path, motion, shapes

from .board import Board, board_edge
from .bodies import DOES, Dress, between, brick, walking
from .building import on_floor
from .hands import lettered, width_of
from .numbering import BOOKS
from .people import draw

PACE, STRIDE = 1.15, 1.32                                    # metres a second, and metres to two steps
READS, LOOKS, TAKES = 9.0, 2.4, 0.5                          # seconds that he copies, stands before the glass, and turns in
WEARS = Dress("parted", collar="up")
TERMINAL, GRAVITY = 24.0, 9.81                               # a volume that falls gains on the air no more at so many metres a second

#: Where he is at a moment: in which room of the row and where on the floor of it, which way he faces, how he holds himself, how far
#: he has come along the row, in which room he copies or last copied, how much of its page is done, and how far the leaf before it
#: is turned.
Moment = namedtuple("Moment", "n place heading pose along copies done turned")

#: A share of a way, begun and ended slowly.
eased = partial(motion.smoothstep, 0, 1)


def turned_to(one, other, share):
    """A way of facing between two, round the shorter side."""
    return one + ((other - one + np.pi) % (2 * np.pi) - np.pi) * share


class Way:
    """How he goes through a room: from the glass of the hall before it round the well, by the shelf where his volume stands, and on
    through the next door to the next glass. He cuts corners as anybody does, so the way is a line of corners, rounded."""

    def __init__(self, library, place):
        self.of = of = library
        wall, shelf, volume = place
        ring = of.ring
        glass = 0.10, of.end + 0.13
        self.corners = [(glass[0], glass[1] + of.pitch), (0.06, of.reach - 0.10), (-ring / 2, ring * 3**0.5 / 2), (-ring, 0), (-ring / 2, -ring * 3**0.5 / 2), (-0.02, -of.reach + 0.12), (0.05, of.end + 0.7), glass]
        rounded = shapes.rounded(Path.polygon(self.corners, closed=False), 0.30)
        self.places = np.array(next(part.points(0.001) for part in rounded.subpaths()))
        steps = np.linalg.norm(np.diff(self.places, axis=0), axis=1)
        self.far = np.concatenate([[0], np.cumsum(steps)])
        self.long = float(self.far[-1])
        turn = np.radians((120, 60)[wall - 1])
        self.facing = np.array([np.sin(turn), np.cos(turn)])
        along = (volume - 0.5) * of.run / BOOKS - of.run / 2
        self.volume = -self.facing * (of.reach - of.deep) + np.array([np.cos(turn), -np.sin(turn)]) * along
        self.shelf = float(of.shelf_tops[shelf - 1] + of.page[1] / 2)
        stop = self.volume + self.facing * 0.40
        self.stop = float(self.far[np.argmin(np.linalg.norm(self.places - stop, axis=1))])
        self.to_volume, self.to_glass = self.stop / PACE, (self.long - self.stop) / PACE
        self.period = self.to_volume + READS + self.to_glass + LOOKS

    def at(self, far):
        place = np.array([np.interp(far, self.far, self.places[:, part]) for part in (0, 1)])
        ahead = np.array([np.interp(min(far + 0.16, self.long), self.far, self.places[:, part]) for part in (0, 1)])
        behind = np.array([np.interp(max(far - 0.16, 0), self.far, self.places[:, part]) for part in (0, 1)])
        way = ahead - behind
        return place, atan2(way[0], way[1])

    def ribbon(self, wide=0.045):
        """The line that he leaves on the floor, as pieces of a band, and which of them are in the room and which in its hall."""
        side = np.gradient(self.places, axis=0)
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        side = np.column_stack([-side[:, 1], side[:, 0]]) * wide / 2
        one, other = on_floor(self.places + side), on_floor(self.places - side)
        return np.stack([one[:-1], one[1:], other[1:], other[:-1]], 1), self.places[1:, 1] >= -self.of.reach

    def moment(self, n, time, done=1.0):
        """Room ``n`` of a sheet, ``time`` seconds after he turned from the glass before it."""
        walk = lambda far: walking(far / STRIDE % 1)
        at_glass = radians(-78)
        reads = atan2(*-self.facing) + 0.55
        begins, ends = self.to_volume, self.to_volume + READS
        if time < begins:
            far = self.stop * time / begins
            place, heading = self.at(far)
            start, stop = eased(1 - time / TAKES), eased((time - begins + TAKES) / TAKES)
            pose = between(between(walk(far), DOES["looks"], start), DOES["reaches"], stop)
            heading = turned_to(turned_to(heading, at_glass, start), atan2(*-self.facing), stop)
        elif time < ends:
            far, since = self.stop, time - begins
            place, _ = self.at(far)
            down, back = eased((since - 0.5) / 0.7), eased((since - READS + 0.8) / 0.7)
            pose = between(DOES["reaches"], DOES["reads"], down * (1 - back))
            heading = turned_to(atan2(*-self.facing), reads, down * (1 - back))
        elif time < ends + self.to_glass:
            part = (time - ends) / self.to_glass
            far = self.stop + (self.long - self.stop) * part
            place, heading = self.at(far)
            start, stop = eased(1 - (time - ends) / TAKES), eased((time - ends - self.to_glass + TAKES) / TAKES)
            pose = between(between(walk(far), DOES["reaches"], start), DOES["looks"], stop)
            heading = turned_to(turned_to(heading, atan2(*-self.facing), start), at_glass, stop)
        else:
            far = self.long
            place, heading = self.at(far)[0], at_glass
            pose = DOES["looks"]
        copied = min(max((time - begins - 1.0) / (READS - 1.6), 0.0), 1.0)
        return Moment(n, place, heading, pose, -n * self.of.pitch + place[1], n if time >= begins else n - 1, copied if time >= begins else done, min((time - begins) / 0.8, 1.0) if time >= begins else 1.0)


def fallen(time):
    """How far a volume has fallen after so many seconds, and how fast it goes: the air holds it back as the square of its speed."""
    return TERMINAL**2 / GRAVITY * log(cosh(GRAVITY * time / TERMINAL)), TERMINAL * tanh(GRAVITY * time / TERMINAL)


class Moving:
    """What is drawn anew for every frame."""

    def __init__(self, library, view, givers):
        self.of, self.view, self.givers = library, view, givers
        self.kept = {}

    def sets(self, moment, inked, washed, let_go):
        """The drawings of a moment, to lie over the finished ones. ``inked`` and ``washed`` are how much of him is there, and
        ``let_go`` for each that holds a volume over a well how long ago he let it go."""
        def people(board):
            if inked > 0:
                self.man(board, moment, inked, washed)

        def books(board):
            for giver, since in zip(self.givers, let_go, strict=True):
                self.volume(board, giver, since)

        # While he stands and reads the same drawing serves again, and so while nothing falls does that of the volumes.
        stands = moment.n, moment.along, moment.heading, *(tuple(np.ravel(value)) for value in moment.pose.values()), inked, washed
        falls = tuple(min(max(since, 0.0), 16.0) for since in let_go)
        for part, key, draws in (("books", falls, books), ("people", stands, people)):
            if self.kept.get(part, (None,))[0] != key:
                board = Board(self.view, ground=False)
                draws(board)
                self.kept[part] = key, board
        return [*self.kept["books"][1].sets, *self.kept["people"][1].sets]

    def man(self, board, moment, inked, washed):
        of, at = self.of, self.of.base(moment.n, 0)
        pose = moment.pose
        hall = moment.place[1] < -of.reach
        tint = washed
        pane = of.pane + of.base(moment.n if moment.place[1] < of.reach else moment.n - 1, 0)
        middle = at + (moment.place[0], 0, moment.place[1])
        if abs(middle[2] - pane[:, 2].mean()) < 1.6 and middle[0] > pane[0, 0]:
            flat, _ = self.view.seen(pane)
            with board.glass(pane[0, 0], Path.polygon(flat)):
                draw(board, pose, at, moment.place, moment.heading, of, dress=WEARS, hall=hall, blue=tint * 0.8, fine=0.45, shadow=False, line=inked)
        draw(board, pose, at, moment.place, moment.heading, of, dress=WEARS, hall=hall, blue=tint, fine=0.7, shadow=washed > 0.5, line=inked)
        self.hidden(board, at, moment.place)

    def hidden(self, board, at, place):
        """Takes out what of him is behind something: the rail, where he is outside it, and the walls that stand nearer."""
        of = self.of
        before = []
        if place[1] > -of.reach:
            out = 1 + 0.05 / of.rim
            rim = np.array([(x * out, 0, z * out) for x, z in of.notch])
            for one, two in pairwise(rim):
                outward = np.array([one[0] + two[0], one[2] + two[2]]) / 2
                if outward @ (np.asarray(place) - outward) > 0:
                    before += [np.array([one + (0, up, 0), two + (0, up, 0), two + (0, up + thick, 0), one + (0, up + thick, 0)]) for up, thick in ((of.rail / 2 - 0.008, 0.016), (of.rail - 0.017, 0.034))]
                    for post in np.linspace(one, two, 5):
                        before.append(np.array([post - (0.008, 0, 0), post + (0.008, 0, 0), post + (0.008, of.rail, 0), post + (-0.008, of.rail, 0)]))
        eye = self.view.eye - at
        for along in (of.reach, -of.reach, of.end, of.reach + of.hall):
            if place[1] < along - 0.02 < eye[2]:
                before.append(np.array([(-of.side / 2 - 0.4, 0, along), (-of.door, 0, along), (-of.door, of.high, along), (-of.side / 2 - 0.4, of.high, along)]))
        flats = [self.view.seen(ring + at)[0] for ring in before]
        for pen in board.all:
            with pen.layer(blend_mode="destination-out"):
                pen.no_stroke()
                pen.fill("black")
                for flat in flats:
                    pen.path(Path.polygon(flat))

    def volume(self, board, giver, since):
        """A volume in the hands that hold it over the well, and then on its way."""
        (n, m), person = giver
        turn = person.heading
        hands = np.array([0, 0.99, 0.66])
        place = np.array([person.place[0] + hands[2] * np.sin(turn), hands[1], person.place[1] + hands[2] * cos(turn)]) + self.of.base(n, m)
        fall, speed = fallen(max(since, 0.0))
        place = place - (0, fall, 0)
        if place[1] < -330 or not self.of.reached(self.view, place)[0]:
            return
        scale = self.view.scale(place)
        around, over = turn + since * 1.7 * (since > 0), since * 2.9 * (since > 0)
        net = brick(np.zeros(3), (0.30, 0.225, 0.05))
        c, s = cos(over), np.sin(over)
        net = net @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]]) @ np.array([[cos(around), 0, -np.sin(around)], [0, 1, 0], [np.sin(around), 0, cos(around)]]) + place
        board.floors = max(-int(np.floor(place[1] / self.of.storey)), 0)
        flat, _ = self.view.seen(net)
        faces = [flat[1:3, side:side + 2].reshape(4, 2)[[0, 1, 3, 2]] for side in range(4)] + [flat[row, :4] for row in (1, 2)]
        for index, face in enumerate(faces):
            x, y = face.T
            if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() < 0:
                board.lay(Path.polygon(face), (0.4, 0.7, 0), (1, 3, 5, 2, 4, 4)[index])
                board.line.no_fill()
                board.line.stroke(board.shade(0.9))
                board.line.stroke_width(float(np.clip(0.5 * (scale / 110)**0.5, 0.14, 0.6)))
                board.line.path(Path.polygon(face))
                board.line.no_stroke()
        board.floors = 0
        high = 7.0
        if since > 0.35 and scale * 0.30 > high:             # how deep it is and how fast it goes, for as long as it is larger than a letter
            # A line along the row through the volume runs to the same point as the floors, and is drawn on past them to where the
            # paper is bare; the words stand on it there, as the depths of the floors do on theirs.
            (x, y), (far, level) = self.view.seen(place)[0], self.view.vanishing((0, 0, -1))
            slope = float((level - y) / (far - x))
            line = lambda along: float(y + slope * (along - x))
            end = next(along for along in np.arange(float(x), 0, -4) if board_edge(along, line(along)) < -26)
            words = f"{fall:.0f} M  {speed:.0f} M/S"
            long = width_of(words, high)
            left = end - long * cos(atan2(slope, 1))
            board.line.stroke(board.shade(0.9))
            board.line.stroke_width(0.4)
            board.line.line(left - 4, line(left - 4), float(x) - scale * 0.19, line(float(x) - scale * 0.19))
            board.line.no_stroke()
            with board.line.state():
                board.line.translate(left, line(left) - 3.5)
                board.line.rotate(atan2(slope, 1))
                lettered(board.line, words, 0, 0, high, ink="black")
