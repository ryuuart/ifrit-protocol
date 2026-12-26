"""What is added to a print by hand: his line, walk after walk over the same five rooms, the names of the rooms, and in blue what he
cannot know.

Red is what his figures say, and nothing else is red. The first walk is drawn leg by leg with what he read, the last as well; those
between are a line each. What is finished is kept as one drawing, so that a moment draws only what is under way.
"""

from functools import cache, lru_cache
from math import ceil, pi

import numpy as np
from borges_library.numbering import spelled

from sigil import Graphics, Path
from sigil.geometry import Transform
from sigil.text import PlacedGlyph

from .journey import CORNERS
from .plate import OWN, SCALE, SHEET, TOP

RED, BLUE, BROWN, PAPER = "#b4231b", "#1f5f9e", "#2a2021", "#f3ead6"
WRITTEN = {"font_family": "Baskerville, Georgia, serif", "font_style": "italic"}
# In what shares of the time he takes to a room its three legs are measured, and when its name is written.
LEGS, NAMED = (0.0, 0.13, 0.26, 0.40), (0.40, 0.56)


def shown(name):
    """A name with its noughts to be seen, since the sign for nought is the space."""
    return name.replace(" ", "\N{OPEN BOX}")


def held(value):
    return min(max(value, 0.0), 1.0)


class Pen:
    """One man's writing: a letter leans, sits and swells a little otherwise each time."""

    def __init__(self, graphics, seed):
        self.on, self.chance = graphics, np.random.default_rng(seed)

    def write(self, words, x, y, size=13, ink=RED, align="left", share=1.0):
        layout = self.on.text_layout(words, font_size=size, **WRITTEN)
        x -= {"left": 0, "center": layout.width / 2, "right": layout.width}[align]
        placed = []
        for glyph in layout.glyphs[:ceil(len(layout.glyphs) * share)]:
            lean, drop, large = self.chance.normal(0, (0.03, 0.014 * size, 0.025))
            placed.append(PlacedGlyph(glyph.run, glyph.index, Transform.translate(glyph.x, glyph.y + drop) @ Transform.rotate(lean) @ Transform.scale(1 + large), ink))
        if placed:
            self.on.glyphs(layout, placed, x, y - layout.baseline)


class Added:
    """What one print has been given by hand, at any moment."""

    def __init__(self, plate, made, number, first_room, row):
        self.plate, self.made, self.number, self.first_room, self.row = plate, made, number, first_room, row
        self.own = np.array(plate.room(OWN, 0))
        self.lines = [self.own + made.walk(walk) * SCALE for walk in range(made.walks)]
        self.across = made.across
        last = made.rooms * CORNERS - 1
        self.reckoned = self.lines[-1][CORNERS * self.across]
        self.stands = self.own + (made.straight[last] - ((made.walks - 1) * self.across * made.pitch, 0)) * SCALE
        self.slip = (self.stands[0] - 104, (self.stands[1] + self.reckoned[1]) / 2 - 12, 96, 22)
        self.walked, self.finished, self.named, self.small = (lru_cache(4)(each) for each in (self.walked, self.finished, self.named, self.small))
        self.edges = cache(self.edges)

    def on_sheet(self, walk, station):
        """Where a station of a walk is plotted. Station 0 is the last one of the walk before, but on the first, which begins at 1."""
        return self.lines[walk][station - (walk == 0)]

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
        if share == 1 and index % CORNERS == 0 and x0 > self.plate.left:
            length = self.made.lengths[walk * CORNERS * self.across + index - 1]
            pen.write(f"{length:.3f}", (x0 + x1) / 2 - 6, (y0 + y1) / 2 + (13 if walk else -5), 12.5, align="center")

    def station(self, pen, walk, index):
        x, y = self.on_sheet(walk, index + 1)
        pen.on.stroke(RED)
        pen.on.stroke_width(1.2)
        pen.on.fill(PAPER)
        pen.on.polygon([(x, y - 6.4), (x + 5.6, y + 3.2), (x - 5.6, y + 3.2)])
        pen.on.no_stroke()
        pen.on.fill(RED)
        pen.on.circle(x, y, 0.9)
        number = walk * CORNERS * self.across + index + 1
        # The first walk has the old lines under it and the last has them over it, so each is lettered on its free side.
        corner = index % CORNERS
        across, down, align = ((-1, -11, "center"), (0, -9, "center"), (-1, -11, "center"))[corner]
        if walk:
            across, down, align = ((4, 16, "right"), (10, 7, "left"), (2, 16, "left"))[corner]
            if index == 0:
                across, align = -15, "left"
        pen.write(str(number), x + across, y + down, 12, align=align)

    def walked(self, walk, legs, strong):
        """So many legs of a walk, finished."""
        graphics = Graphics(*SHEET)
        with graphics.layer(clip=self.plate.frame):
            for index in range(legs):
                self.leg(Pen(graphics, 100 * walk + index), walk, index, 1, strong)
            for index in range(legs):
                self.station(Pen(graphics, 100 * walk + index + 50), walk, index)
        return graphics

    def name(self, pen, walk, place, row, share):
        """A room's name over its well, and its number along the edge of that."""
        floor, number = self.plate.floor, self.first_room + walk * self.across + place
        x, y = self.plate.room(row, place)
        pen.write(shown(spelled(number)), x, y - floor.rim - 10, 27, BROWN, "center", share)
        with pen.on.state():
            pen.on.translate(x, y)
            pen.on.rotate(pi / 6)
            pen.write(str(number), 5, -floor.well - 5, 12.5, BROWN, "center", share)

    def named(self, walk, rooms, row):
        graphics = Graphics(*SHEET)
        for place in range(rooms):
            self.name(Pen(graphics, 900 + walk + place), walk, place, row, 1)
        return graphics

    def slowly(self, graphics, walk, now, row, strong):
        """A walk whose rooms are measured one after another, ``now`` being how many he has done."""
        place = min(int(now), self.across - 1)
        there = now - place
        legs = CORNERS * place + sum(there >= end for end in LEGS[1:])
        rooms = place + (there >= NAMED[1])
        graphics.draw(self.walked(walk, legs, strong))
        graphics.draw(self.named(walk, rooms, row))
        if legs < CORNERS * (place + 1):
            leg = legs - CORNERS * place
            share = held((there - LEGS[leg]) / (LEGS[leg + 1] - LEGS[leg]))
            with graphics.layer(clip=self.plate.frame):
                self.leg(Pen(graphics, 0), walk, legs, min(share, 0.999), strong)
            self.sighted(graphics, walk, legs)
        elif rooms == place:
            self.name(Pen(graphics, 900 + walk + place), walk, place, row, held((there - NAMED[0]) / (NAMED[1] - NAMED[0])))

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

    def scraped(self, graphics, names, told):
        """Where he scrapes his old lines out with a knife before he letters over them: under so many names of the last walk, and at the
        end for the blue."""
        graphics.no_stroke()
        graphics.fill("black")
        floor = self.plate.floor
        for place in range(names):
            x, y = self.plate.room(self.row, place)
            graphics.rect(x - 34, y - floor.rim - 32, 68, 29, 9)
            with graphics.state():
                graphics.translate(x, y)
                graphics.rotate(pi / 6)
                graphics.rect(-16, -floor.well - 17, 42, 15, 6)
        if told:
            graphics.rect(*self.slip, 7)

    def finished(self, tens):
        """The first ``tens`` times ten walks after the first."""
        graphics = Graphics(*SHEET)
        for walk in range(1, 10 * tens + 1):
            self.one_line(graphics, walk)
        return graphics

    def one_line(self, graphics, walk, share=1.0):
        line = self.lines[walk]
        if share < 1:
            line = line[:max(ceil(len(line) * share), 2)]
        graphics.no_fill()
        graphics.stroke(RED)
        graphics.stroke_width(0.55)
        with graphics.layer(clip=self.plate.frame):
            graphics.path(Path.polygon(line, closed=False))

    def between(self, graphics, walks, names, told):
        """So many walks after the first, in a number with a fraction, less what is scraped out for the ``names``."""
        done = int(walks)
        with graphics.layer():
            graphics.draw(self.finished(done // 10))
            for walk in range(done // 10 * 10 + 1, done + 1):
                self.one_line(graphics, walk)
            if walks > done:
                self.one_line(graphics, done + 1, walks - done)
            if names or told:
                with graphics.layer(blend_mode="destination-out"):
                    self.scraped(graphics, names, told)
        graphics.draw(self.edges(done + 1))

    def edges(self, walks):
        """Beside the print, in which room he goes on from its left edge: as many walks as have room for a name."""
        graphics, last = Graphics(*SHEET), -99.0
        pen = Pen(graphics, 7)
        for walk in range(walks):
            y = float(np.interp(self.plate.left, *self.lines[walk][:2].T)) if walk else float(self.own[1])
            if y - last > 12.5:
                pen.write(shown(spelled(self.first_room + walk * self.across)), self.plate.left - 15, y + 4, 12.5, align="right")
                last = y
        return graphics

    # What he cannot know.

    def truth(self, graphics, share):
        """Where he stands and where his figures have him, and how far that is."""
        if share <= 0:
            return
        (x, y), true = self.reckoned, self.stands
        graphics.no_fill()
        graphics.stroke(BLUE)
        graphics.stroke_width(2.6)
        graphics.circle(*true, 12)
        graphics.stroke_width(2.4)
        graphics.stroke_dasharray((9, 5))
        far = y - true[1]
        graphics.line(true[0], true[1] + 12, true[0] + (x - true[0]) * share, true[1] + max(far * share, 12))
        graphics.stroke_dasharray(None)
        if share == 1:
            graphics.lines([(x, y - 9, x - 5, y - 19), (x, y - 9, x + 5, y - 19)])
            graphics.no_stroke()
            pen = Pen(graphics, 3)
            pen.write("where he stands", true[0] + 17, true[1] - 5, 17, BLUE)
            pen.write("by his figures", x + 34, y + 17, 17, BLUE)
            left, top, wide, high = self.slip
            pen.write(f"{self.made.out():.2f} metres", left + wide / 2, top + high - 5, 19, BLUE, "center")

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
        Pen(graphics, 5).write(f"print {self.number + 1}", SHEET[0] - self.plate.left, TOP - 17, 17, align="right")
