"""What is added to a print by hand: his line, walk after walk over the same five rooms, the names of the rooms, and in blue what he
cannot know.

Red is what his figures say, and nothing else is red. The first walk is drawn leg by leg with what he read, the last as well; those
between are a line each, which fades, but every tenth is drawn over again and goes out to its name in the margin. Where he letters over
old lines he has scraped them out. What is finished is kept as one drawing, so that a moment draws only what is under way.
"""

from functools import cache, lru_cache
from math import ceil, exp, pi

import numpy as np
from borges_library.numbering import spelled

from sigil import Graphics, Path
from sigil.color import rgba

from .journey import CORNERS
from .places import CASE, SOLID, WELL, Places, Word, along, round_a
from .plate import OWN, SCALE, SHEET, TOP
from .script import Pen, reach

RED, OLD, BLUE, BROWN, PAPER = "#b4231b", "#96180f", "#123a66", "#2a2021", "#f3ead6"
# In what shares of the time he takes to a room its three legs are measured, and when its name is written.
LEGS, NAMED = (0.0, 0.13, 0.26, 0.40), (0.40, 0.56)
NUMBERS, NOTES, NAMES, TENTH, FADED = 6.2, 7.0, 9.4, 10, 34  # how high he letters; which walks he keeps up; after how many a line is as faint as it gets
RING = 12
# What a line can go through that a man cannot, and where he writes it if there is room: how far from the place, and at what angle.
MET = {
    CASE: ("case", [(32, -28, -0.63), (-32, -28, 0.63)]),
    SOLID: ("wall", [(40, -9, 0.0), (-53, 31, -0.63), (60, 160, 0.0)]),
    WELL: ("well", [(-34, 6, -0.52), (34, 6, 0.52), (0, 60, 0.0)]),
}
THROUGH = 14                                                 # units a line lies in a thing when it goes through it and does not only touch it


def shown(name):
    """A name with its noughts to be seen, since the sign for nought is the space."""
    return name.replace(" ", "\N{OPEN BOX}")


def held(value):
    return min(max(value, 0.0), 1.0)


class Added:
    """What one print has been given by hand, at any moment."""

    def __init__(self, plate, bare, made, number, first_room, row):
        self.plate, self.bare, self.made, self.number, self.first_room, self.row = plate, bare, made, number, first_room, row
        self.own = np.array(plate.room(OWN, 0))
        self.lines = [self.own + made.walk(walk) * SCALE for walk in range(made.walks)]
        self.across, self.last = made.across, made.walks - 1
        self.reckoned = self.lines[-1][CORNERS * self.across]
        self.stands = self.own + (made.straight[made.rooms * CORNERS - 1] - (self.last * self.across * made.pitch, 0)) * SCALE
        self.placed()
        self.walked, self.finished, self.named, self.small = (lru_cache(4)(each) for each in (self.walked, self.finished, self.named, self.small))
        # Every tenth walk he keeps up, if there is room in the margin for its name under the last.
        self.kept, last = [], self.own[1]
        for walk in range(TENTH, made.walks, TENTH):
            if (high := np.interp(plate.left, *self.lines[walk][:2].T)) - last > 14:
                self.kept.append(walk)
                last = high
        self.edges, self.gaps = cache(self.edges), cache(self.gaps)

    def on_sheet(self, walk, station):
        """Where a station of a walk is plotted. Station 0 is the last one of the walk before, but on the first, which begins at 1."""
        return self.lines[walk][station - (walk == 0)]

    # Where everything is written, before anything is.

    def placed(self):
        floor = self.plate.floor
        (x, y), true = self.reckoned, self.stands
        places = Places(self.bare, [self.lines[0][:-1], self.lines[-1][:-1], round_a(*true, RING), np.array([true, (true[0], y)])])
        self.names, self.stations, self.lengths = {}, {}, {}
        for walk, row in ((0, OWN), (self.last, self.row)):
            for place in range(self.across):
                (x0, y0), number = self.plate.room(row, place), self.first_room + walk * self.across + place
                name, count = shown(spelled(number)), str(number)
                over, along = floor.well + 5, reach(count) * NUMBERS / 2
                self.names[walk, place] = (places.keep(Word(name, x0 - reach(name) * NAMES / 2, y0 - floor.rim - 6.5, NAMES)),
                                           places.keep(Word(count, x0 + 2 * 0.866 + over * 0.5 - along * 0.866, y0 + 2 * 0.5 - over * 0.866 - along * 0.5, NUMBERS, pi / 6)))
        self.told = [places.near("he is here", true[0] + 46, true[1] + 6, 9.8), places.near("not here", x + 46, y + 8, 9.8)]
        middle = self.plate.room((OWN + self.row) // 2, self.across - 1)
        self.told.append(places.near(f"{self.made.out():.2f} metres", true[0] - 11, middle[1] + 5, 9.0, "right"))
        for walk in (0, self.last):
            low = 1 if walk else -1                          # the old lines lie over the last walk and under the first
            for index in range(CORNERS * self.across):
                (x, y), number, corner = self.on_sheet(walk, index + 1), str(walk * CORNERS * self.across + index + 1), index % CORNERS
                if corner == 1:                              # there it stands between the line and the books, and goes along with both
                    self.stations[walk, index] = places.near(number, x - 30, y - 7, NUMBERS, "center", 0.63)
                else:
                    self.stations[walk, index] = places.near(number, x + (-3 if corner == 0 else 3), y + (16 if low > 0 else -10), NUMBERS, "right" if corner == 0 else "left")
                if corner == 0 and self.on_sheet(walk, index)[0] > self.plate.left:
                    before = self.on_sheet(walk, index)
                    length = self.made.lengths[walk * CORNERS * self.across + index - 1]
                    self.lengths[walk, index] = places.near(f"{length:.3f}", (x + before[0]) / 2, (y + before[1]) / 2 + (15 if low > 0 else -5), NUMBERS, "center")
        self.met = self.first_met(places)

    def first_met(self, places):
        """Where his line first goes through books, a wall and a well: the walk, the place, and what he writes there."""
        found = {}
        for walk, line in enumerate(self.lines):
            spots = along(line, 1.0)
            spots = spots[(spots[:, 0] > self.plate.left + 4) & (spots[:, 0] < self.plate.left + self.plate.wide - 4)]
            kinds = self.bare.kinds(spots)
            for kind, (thing, beside) in MET.items():
                within = np.convolve(kinds == kind, np.ones(THROUGH), "valid") > THROUGH - 0.5
                if kind not in found and within.any():
                    x, y = spots[np.flatnonzero(within)[0]]
                    number = self.first_room + walk * self.across + int((x - self.own[0] + self.plate.floor.reach) // self.plate.floor.pitch)
                    found[kind] = walk, (x, y), places.near_one(f"{thing} {number}", [(x + across, y + down, angle) for across, down, angle in beside], NOTES)
            if len(found) == len(MET):
                break
        return list(found.values())

    @staticmethod
    def lettered(pen, word, ink, share=1.0):
        pen.write(word.words, word.x, word.y, word.size, ink, share=share, angle=word.angle)

    # A walk that is drawn with all that he read.

    def leg(self, pen, walk, index, share, strong):
        """The leg that ends at a station of a walk, as far as he has come along it, with its length where there is room for it."""
        if walk == 0 and index == 0 or share <= 0:
            return
        (x0, y0), (x1, y1) = self.on_sheet(walk, index), self.on_sheet(walk, index + 1)
        pen.on.no_fill()
        pen.on.stroke(RED)
        pen.on.stroke_width(strong)
        pen.on.line(x0, y0, x0 + (x1 - x0) * share, y0 + (y1 - y0) * share)
        pen.on.no_stroke()
        if share == 1 and (walk, index) in self.lengths:
            self.lettered(pen, self.lengths[walk, index], RED)

    def station(self, pen, walk, index):
        x, y = self.on_sheet(walk, index + 1)
        pen.on.stroke(RED)
        pen.on.stroke_width(1.2)
        pen.on.fill(PAPER)
        pen.on.polygon([(x, y - 6.4), (x + 5.6, y + 3.2), (x - 5.6, y + 3.2)])
        pen.on.no_stroke()
        pen.on.fill(RED)
        pen.on.circle(x, y, 0.9)
        self.lettered(pen, self.stations[walk, index], RED)

    def walked(self, walk, legs, strong):
        """So many legs of a walk, finished."""
        graphics = Graphics(*SHEET)
        with graphics.layer(clip=self.plate.frame):
            for index in range(legs):
                self.leg(Pen(graphics, 100 * walk + index), walk, index, 1, strong)
            for index in range(legs):
                self.station(Pen(graphics, 100 * walk + index + 50), walk, index)
        return graphics

    def name(self, pen, walk, place, share):
        """A room's name over its well, and its number along the edge of that."""
        for word in self.names[walk, place]:
            self.lettered(pen, word, BROWN, share)

    def named(self, walk, rooms):
        graphics = Graphics(*SHEET)
        for place in range(rooms):
            self.name(Pen(graphics, 900 + walk + place), walk, place, 1)
        return graphics

    def slowly(self, graphics, walk, now, strong):
        """A walk whose rooms are measured one after another, ``now`` being how many he has done."""
        place = min(int(now), self.across - 1)
        there = now - place
        legs = CORNERS * place + sum(there >= end for end in LEGS[1:])
        rooms = place + (there >= NAMED[1])
        graphics.draw(self.walked(walk, legs, strong))
        graphics.draw(self.named(walk, rooms))
        if legs < CORNERS * (place + 1):
            leg = legs - CORNERS * place
            share = held((there - LEGS[leg]) / (LEGS[leg + 1] - LEGS[leg]))
            with graphics.layer(clip=self.plate.frame):
                self.leg(Pen(graphics, 0), walk, legs, min(share, 0.999), strong)
            self.sighted(graphics, walk, legs)
        elif rooms == place:
            self.name(Pen(graphics, 900 + walk + place), walk, place, held((there - NAMED[0]) / (NAMED[1] - NAMED[0])))

    def sighted(self, graphics, walk, index):
        """His instrument, and the leg it looks along."""
        if walk == 0 and index == 0:
            return
        start, end = self.on_sheet(walk, index), self.on_sheet(walk, index + 1)
        with graphics.layer(clip=self.plate.frame):
            graphics.no_fill()
            graphics.stroke(RED)
            graphics.stroke_width(1.1)
            graphics.circle(*start, 11)
            graphics.stroke_width(0.8)
            graphics.stroke_dasharray((5, 4))
            graphics.line(*start, *end)
            graphics.stroke_dasharray(None)

    # The walks between, a line each.

    def gaps(self, reached, names, told):
        """Where no old line is: at what he wrote on the first walk and at the letters of the print he lifts his pen, and what he writes
        later he scrapes them out for, so many ``names`` of the last walk among it."""
        graphics = Graphics(*SHEET)
        graphics.no_stroke()
        graphics.fill("black")
        for tablet in self.plate.open_words:
            graphics.path(tablet)
        words = [word for written in (self.stations, self.lengths) for (walk, index), word in written.items() if walk == 0 or index < CORNERS * names]
        words += [word for (walk, place), pair in self.names.items() for word in pair if walk == 0 or place < names]
        words += [word for walk, _, word in self.met if walk <= reached]
        for word in words + (self.told if told else []):
            graphics.path(word.patch())
        return graphics

    def finished(self, walks):
        """The first walks after the first of all, which are as faint as they get."""
        graphics = Graphics(*SHEET)
        for walk in range(1, walks + 1):
            self.one_line(graphics, walk, 99)
        return graphics

    def one_line(self, graphics, walk, ago, share=1.0):
        """A walk that he went ``ago`` walks before. Red ink is a dye and goes with the light, most of it soon; the tenths he draws over."""
        line, tenth = self.lines[walk], walk in self.kept
        way, begins = line[1] - line[0], self.plate.left - (13 if tenth else 0)   # a tenth begins at its name, over the frame
        line = np.vstack([line[0] + way * (begins - line[0][0]) / way[0], line[1:]])
        if share < 1:
            line = line[:max(ceil(len(line) * share), 2)]
        graphics.no_fill()
        graphics.stroke((*rgba(OLD if tenth else RED)[:3], 0.95 if tenth else 0.26 + 0.6 * exp(-ago / 7)))
        graphics.stroke_width(1.35 if tenth else 0.5)
        graphics.path(Path.polygon(line, closed=False))

    def between(self, graphics, walks, names, told):
        """So many walks after the first, in a number with a fraction, less what is kept bare for the ``names`` and for the end."""
        done = int(walks)
        old = max(done - FADED, 0) // TENTH * TENTH
        with graphics.layer(clip=Path.rect(0, TOP, self.plate.left + self.plate.wide, self.plate.high)):
            graphics.draw(self.finished(old))
            for walk in range(old + 1, done + 1):
                self.one_line(graphics, walk, walks - walk)
            if walks > done:
                self.one_line(graphics, done + 1, 0, walks - done)
            with graphics.layer(blend_mode="destination-out"):
                graphics.draw(self.gaps(max((walk for walk, _, _ in self.met if walk <= done), default=0), names, told))
        graphics.draw(self.edges(sum(walk <= done for walk in self.kept), sum(walk <= done for walk, _, _ in self.met)))

    def edges(self, kept, met):
        """Beside the print the room in which he goes on from its left edge, for every tenth walk, and on it where his line first ran into
        what he could not have walked through."""
        graphics = Graphics(*SHEET)
        for walk in [0, *self.kept[:kept]]:
            line = self.lines[walk]
            y = np.interp(self.plate.left, *line[:2].T) if walk else line[0][1]
            Pen(graphics, 40 + walk).write(shown(spelled(self.first_room + walk * self.across)), self.plate.left - 15.5, y + 3, 6.4, OLD, "right")
        for walk, (x, y), word in self.met[:met]:
            self.lettered(Pen(graphics, 70 + walk), word, OLD)
            graphics.no_fill()
            graphics.stroke(OLD)
            graphics.stroke_width(1.5)
            graphics.circle(x, y, 4.6)
            box = word.box(0.6)
            corner = box[np.argmin(np.hypot(*(box - (x, y)).T))]
            far = np.hypot(*(corner - (x, y)))
            if far > 9:
                graphics.stroke_width(0.8)
                graphics.line(*(np.array([x, y]) + (corner - (x, y)) * 4.6 / far), *corner)
            graphics.no_stroke()
        return graphics

    # What he cannot know.

    def truth(self, graphics, share):
        """Where he stands and where his figures have him, and how far that is."""
        if share <= 0:
            return
        x, y = self.reckoned
        true, tip = self.stands, y - 13
        words = self.told if share == 1 else self.told[:1]
        graphics.no_stroke()
        graphics.fill("#fbf3df8c")                           # the knife takes the colour off the paper with the line
        for word in words:
            graphics.path(word.patch(3.4))
        graphics.no_fill()
        graphics.stroke(BLUE)
        graphics.stroke_width(2.8)
        graphics.circle(*true, RING)
        graphics.stroke_width(2.6)
        graphics.stroke_dasharray((9, 5))
        end = true[1] + RING + (tip - 6 - true[1] - RING) * share
        graphics.line(true[0], true[1] + RING, true[0] + (x - true[0]) * share, end)
        graphics.stroke_dasharray(None)
        if share == 1:
            graphics.no_stroke()
            graphics.fill(BLUE)
            graphics.polygon([(x, tip), (x - 5.5, tip - 12), (x, tip - 9), (x + 5.5, tip - 12)])
        for index, word in enumerate(words):
            Pen(graphics, 3 + index).write(word.words, word.x, word.y, word.size, BLUE, broad=0.25)

    def small(self, tenths):
        """His way round the small plans, so many tenths of it."""
        graphics = Graphics(*SHEET)
        graphics.no_fill()
        graphics.stroke(RED)
        graphics.stroke_width(1.2)
        for line in self.plate.walked_small():
            gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
            upto = gone[-1] * tenths / 60
            count = int(np.searchsorted(gone, upto))
            if count:
                end = np.array([np.interp(upto, gone, axis) for axis in line.T])
                graphics.path(Path.polygon(np.vstack([line[:count], [end]]), closed=False))
        return graphics

    def numbered(self, graphics):
        Pen(graphics, 5).write(f"print {self.number + 1}", SHEET[0] - self.plate.left, TOP - 18, 8.5, RED, "right")
