"""What the reader does with the book, and when: he lays its quires, carries the stone to a word, reads and turns the leaf."""

from math import atan2, cos, radians, tan

import numpy as np
from borges_library.numbering import PAGES

from .lying import LEAVES, along_leaf
from .pages import QUIRE

LAID = (0.8, 6.8)                                            # when the quires are laid, in seconds
CARRY, READS, TURN = 1.3, 6.5, 3.0                           # how long the stone is on its way, a page is read, a leaf goes over
STEEP = radians(15)                                          # a stone slides off a page that leans more, and is held over it instead
TYPES = 24                                                   # how many keys are struck in a second
REST = (30.5, 0.5)                                           # where the stone lies when it is not wanted


def eased(share):
    """A part of a stretch of time, begun and ended slowly."""
    share = min(max(share, 0.0), 1.0)
    return share * share * (3 - 2 * share)


def quires(since, page):
    """How many leaves are laid on either side so long after the beginning, or as many as there are, and how far the next quire has
    come down, in a book that is to lie open at a ``page``."""
    most = -(-max(page // 2, LEAVES - page // 2) // QUIRE)
    share = (since - LAID[0]) / (LAID[1] - LAID[0]) * most
    if share <= 0:
        return 0, 0.0
    if share >= most:
        return LEAVES, 1.0
    return int(share) * QUIRE, share % 1


class Reader:
    """What is done with the book: the quires are laid, the stone is carried to a word, leaves are turned, and the pointer may do either."""

    def __init__(self, lying, stone, sight, book, now, at_stone, struck, begun, address, opens_at, others, put_away, tall):
        self.lying, self.stone, self.sight, self.book, self.now, self.at_stone, self.struck = lying, stone, sight, book, now, at_stone, struck
        self.begun, self.address, self.opens_at, self.others, self.put_away, self.tall = begun, address, opens_at, others, put_away, tall
        self.begins, self.down = 0.0, False
        self.rests, self.turning, self.asked = None, None, 0
        self.place, self.lift, self.carried, self.held = np.array(REST, float), 0.0, None, None
        self.over, self.found = 0.0, None                    # how far over the page it is held, and when the word was found

    def height(self, x, z):
        """How high the ground is on the desk under a place, and how it slopes."""
        page = self.now.peek()[1]
        if abs(z) < self.lying.long / 2 + 0.5 and self.now.peek()[0] >= LEAVES:
            side = 1 if x > 0 else -1
            curve = self.lying.lies(LEAVES - page // 2 if side > 0 else page // 2, side)[-1]
            if abs(x) < abs(curve[-1, 0]):
                y = lambda at: float(np.interp(at * side, curve[:, 0] * side, curve[:, 1]))
                return y(x) + 0.012, atan2(y(x + 0.6) - y(x - 0.6), 1.2)
        return 0.0, 0.0

    def for_word(self, page):
        """Where the stone has to stand to show the word that is known on a page."""
        word, line, column = self.book.peek().known(page, self.book.peek().words)
        along, down = self.book.peek().stands(line, column + len(word) / 2 - 0.5)
        (x, y), slope = along_leaf(self.lying.lies(LEAVES - page // 2, 1)[-1], along / 10)
        z = down / 10 - self.lying.long / 2
        lies = float(np.clip(slope, -STEEP, STEEP))
        over = self.stone.foot * (tan(abs(slope)) - tan(abs(lies)))
        by = self.stone.stands_for(self.sight.eye, np.array([x, y, z]), lies, over)
        return np.array([x + by[0] * cos(lies), z + by[1]]), over

    def carry(self, to, time, long=CARRY, over=0.0):
        self.carried, self.over = (self.place.copy(), np.asarray(to, float), time, long, self.lift), over

    def seek(self, page, time):
        """Carries the stone to the word that is known on a page."""
        to, over = self.for_word(page)
        self.carry(to, time, over=over)
        self.found = time + CARRY

    def met(self, x, y):
        """Where the look at a place of the sheet comes to the desk or what lies open on it."""
        eye, way = self.sight.eye, self.sight.ray(x, y)
        if way[1] > -0.05:
            return None
        for reach in np.linspace(-(eye[1] - 7) / way[1], -eye[1] / way[1], 60):
            place = eye + way * reach
            if place[1] <= self.height(place[0], place[2])[0]:
                break
        return place

    def step(self, frame):
        pointer = frame.pointer
        if pointer.pressed and not self.down and pointer.inside:
            self.pressed(pointer, frame.time)
        self.down = pointer.pressed
        time = frame.time - self.begins
        laid, page, share, way = self.now.peek()
        if self.held is not None:
            if pointer.pressed:
                place = self.met(pointer.x, pointer.y)
                if place is not None:
                    to = np.array([place[0], place[2]]) - self.held
                    self.place += (np.clip(to, (-44, -20), (47, 28)) - self.place) * (1 - np.exp(-18 * frame.delta))
                self.lift += (0.35 - self.lift) * (1 - np.exp(-14 * frame.delta))
                self.carried, self.over = None, 0.0
            else:
                self.held = None
                self.carry(self.place, frame.time, 0.35)
        laid = quires(time, self.begun["page"])[0]
        if laid < LEAVES:
            self.now.set((laid, page, 0.0, 1))
        elif self.rests is None:
            self.rests = frame.time
            self.seek(page, frame.time + 0.3)
        elif self.turning is not None:
            way, start = self.turning
            share = (frame.time - start) / TURN
            if share >= 1:
                page, share, self.turning, self.rests = page + 2 * way, 0.0, None, frame.time
                self.now.set((LEAVES, page, 0.0, 1))
                if self.held is None:
                    self.seek(page, frame.time)
            elif share > 0:
                self.now.set((LEAVES, page, share, way))
        elif self.held is None and (self.asked or frame.time - self.rests > CARRY + READS):
            way = self.asked or (1 if page < PAGES - 2 else -1)
            self.asked = 0
            if 3 <= page + 2 * way < PAGES:
                over_page = abs(self.place[1]) < self.lying.long / 2 + 4 and abs(self.place[0]) < self.lying.wide + 5
                if over_page:
                    self.carry(REST, frame.time)
                self.turning, self.found = (way, frame.time + (CARRY * 0.75 if over_page else 0.0)), None
            self.now.set((LEAVES, page, 0.0, 1))
        else:
            self.now.set((LEAVES, page, 0.0, 1))
        if self.carried is not None:
            start, to, since, long, high = self.carried
            part = eased((frame.time - since) / long)
            self.place = start + (to - start) * part
            far = np.linalg.norm(to - start)
            self.lift = high * (1 - part) + self.over * part + min(far * 0.22, 5.0) * np.sin(np.pi * part)
            if frame.time - since >= long:
                self.carried, self.lift = None, self.over
        ground, slope = self.height(*self.place)
        # On its way it stays level, and only as it is set down does it take the slope of the page.
        near = np.exp(-abs(self.lift - self.over) * 2.5)
        slope = np.clip(slope, -STEEP, STEEP)
        self.struck.set(0 if self.found is None else int(max(frame.time - self.found, 0) * TYPES))
        self.at_stone.set((float(self.place[0]), float(ground), float(self.place[1]), float(slope * near), float(self.lift)))

    def pressed(self, pointer, time):
        """The stone is taken where it is pressed, a page is turned, or another volume is asked for."""
        x, y, z, _, lifted = self.at_stone.peek()
        way, eye = self.sight.ray(pointer.x, pointer.y), self.sight.eye
        toward = np.array([x, y + lifted + self.stone.tall * 0.4, z]) - eye
        if np.linalg.norm(toward - way * (toward @ way)) < self.stone.foot * 0.92:
            place = self.met(pointer.x, pointer.y)
            self.held = np.array([place[0] - x, place[2] - z]) if place is not None else np.zeros(2)
            return
        for index, tall in ((1, 2), (0, 1)):                 # the upper of the two first
            high = (tall - 0.5) * self.tall
            place = eye + way * ((high - eye[1]) / way[1]) if way[1] < 0 else eye
            if -41 < place[0] < -8 and -24 - self.lying.wide < place[2] < -21:
                self.ask(index, time)
                return
        place = self.met(pointer.x, pointer.y)
        if self.rests is not None and self.turning is None and place is not None and abs(place[2]) < self.lying.long / 2 and abs(place[0]) < self.lying.wide:
            self.asked = 1 if place[0] > 0 else -1

    def ask(self, index, time):
        """One of the two that lie behind is wanted, and the one that was open goes in its place."""
        room, wall, shelf, volume = self.address.peek()
        self.others[index], wanted = volume, self.others[index]
        self.put_away(index, volume)
        self.address.set((room, wall, shelf, wanted))
        self.begun["page"], self.begun["at"], self.begins = self.opens_at(), time, time
        self.rests, self.turning, self.asked, self.found = None, None, 0, None
        self.now.set((0, self.begun["page"], 0.0, 1))
        self.carry(REST, time)
