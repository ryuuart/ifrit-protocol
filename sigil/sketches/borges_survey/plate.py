"""What is engraved, the same on every print: the plan of twenty-five rooms, the title, and what comes of a floor whose rooms are
all alike.

The drawings hold facts and not colours. In ``Plate.engraved`` the red of a line is at which stage of the work it is cut and its
green how late its room comes in that stage, so that the plate can be seen being cut; in ``Plate.solid`` the red is what is
solid, between whose lines the printer drags a film of ink.
"""

from functools import cached_property
from itertools import pairwise
from math import atan2, cos, log, pi, radians, sin

import numpy as np
from borges_library.numbering import SYMBOLS, grouped

from sigil import Graphics, Path, paths

from .floor import CORNERS, FACING, ONE_BETWEEN, TOUCHING, TREADS, around_ring, moved, turned
from .journey import closing_error, stations

SCALE, REDUCED = 48, 40                                      # units of the sheet to a metre of the floor, and how many times smaller the sheet is
ACROSS, DOWN, OWN = 5, 5, 1                                  # rooms and rows to a print, and which row from its head is his
PANELS = (4, 3)                                              # the squares the print is cut in
SHEET = (1640, 1290)
SQUARE = (SHEET[0] / PANELS[0], SHEET[1] / PANELS[1])
TOP, BAND = 42, 104                                          # where the plan begins, and how high the title's ground is
SMALL = 9.0                                                  # units to a metre in the small plans
STAGES = {"walls": (0.0, 0.22), "shores": (0.16, 0.74), "books": (0.28, 0.6), "wells": (0.5, 0.86), "halls": (0.62, 0.9), "words": (0.8, 1.0)}
ITALIC = {"font_family": "Bodoni 72, Didot, serif", "font_style": "italic"}
ROMAN = {"font_family": "Bodoni 72 Oldstyle, Bodoni 72, Didot, serif"}


def stage(name, share=0.0):
    begun, done = STAGES[name]
    return begun + (done - begun) * share


def number_of(name):
    """The room whose number is written so."""
    number = 0
    for letter in name:
        number = number * len(SYMBOLS) + SYMBOLS.index(letter)
    return number


def how_far(metres):
    """A distance in the unit in which it is still a number to be read."""
    if metres < 1e8:
        return f"{grouped(round(metres / 1000))} km"
    suns = metres / 1.495978707e11
    return f"{suns:.1f} times as far as the sun" if suns < 10 else f"{suns:.0f} times as far as the sun"


class Plate:
    def __init__(self, floor, survey, start, words):
        self.floor, self.survey, self.start, self.words = floor, survey, start, words
        self.wide, self.high = ACROSS * floor.pitch, DOWN * floor.beside
        self.left = (SHEET[0] - self.wide) / 2
        self.frame = Path.rect(self.left, TOP, self.wide, self.high)
        self.band = (self.left, TOP + self.high + 7, self.wide, BAND)
        self.foot = self.band[1] + BAND + 16
        if self.left < 40 or SHEET[1] - self.foot < 180:
            raise ValueError(f"five rows of five rooms are {self.wide / SCALE:.1f} m by {self.high / SCALE:.1f} m, more than the sheet holds: "
                             "take a thinner LEAF or a smaller PAGE")
        self.middle = (self.foot + SHEET[1] - 26) / 2
        rooms, back = around_ring(TOUCHING, floor.of.pitch)
        others, back_too = around_ring(ONE_BETWEEN, floor.of.pitch)
        assert back and back_too and not around_ring(FACING, floor.of.pitch)[1]
        self.rings = [(TOUCHING, self.ringed(rooms, self.left + 58, self.middle), rooms), (ONE_BETWEEN, self.ringed(others, self.left + 452, self.middle), others)]
        self.row_from = self.left + 838
        self.engraved, self.solid = self.cut(), self.shaded()

    # Where things are on the sheet.

    def room(self, row, place):
        """The middle of a room of the print, by its row from the head and its place in it."""
        shift = 0.5 * ((row - OWN) % 2)
        return self.left + self.floor.reach + (place + shift) * self.floor.pitch, TOP + (row + 0.5) * self.floor.beside

    def places(self):
        """Every room of the print, whole or in part, and how late it is cut: the graver goes from the head of the plate to its foot."""
        found = [(*self.room(row, place), row, place) for row in range(-1, DOWN + 1) for place in range(-2, ACROSS + 1)]
        spots = np.array([each[:2] for each in found])
        late = np.clip((spots[:, 1] - TOP) / self.high * 0.75 + (spots[:, 0] - self.left) / self.wide * 0.25, 0, 1)
        return spots, late

    @staticmethod
    def ringed(rooms, x, y):
        spots = np.array([each[:2] for each in rooms]) * SMALL
        middle = (spots.max(0) + spots.min(0)) / 2
        return x - middle[0], y - middle[1]

    # The plate.

    def ground(self):
        """The lines along the shores of what is solid, for one room."""
        pen = Graphics(10, 10)
        pen.no_fill()
        pen.stroke_linejoin("round")
        shores = self.floor.shores(26, 2.5, 0.05)
        for index, runs in enumerate(shores):
            pen.stroke((stage("shores", index / len(shores)), 1.0, 0.0))
            pen.stroke_width(self.weight(index))
            for run in runs:
                pen.polygon(run, closed=False)
        return pen

    @staticmethod
    def weight(index):
        """The graver leans on the line at the wall and less on each that follows."""
        return max(1.55 - 0.055 * index, 0.7)

    def cut(self):
        pen = Graphics(*SHEET)
        spots, late = self.places()
        tint = np.column_stack([np.ones(len(late)), late, np.ones(len(late))])
        with pen.layer(clip=self.frame):
            pen.instances(self.ground(), spots, tint=tint)
            with pen.layer(blend_mode="destination-out"):    # the ground is left open round the letters
                pen.no_stroke()
                pen.fill("black")
                for words in self.open_words:
                    pen.path(words)
            self.word_ink(pen)
            for words in self.said:
                pen.path(words)
            pen.instances(self.floor.engraved(stage), spots, tint=tint)
            self.dimensions(pen)
        self.title(pen)
        self.neatline(pen)
        self.figures(pen)
        return pen

    def word_ink(self, pen, late=0.5):
        pen.no_stroke()
        pen.fill((stage("words", late), 0.5, 0.0))

    def line_ink(self, pen, width, late=0.5):
        pen.no_fill()
        pen.stroke((stage("words", late), 0.5, 0.0))
        pen.stroke_width(width)

    def shaded(self):
        """What is solid, on the plan and round the letters of the title."""
        pen = Graphics(*SHEET)
        pen.clear("black")
        pen.no_stroke()
        with pen.layer(clip=self.frame):
            pen.fill("#ff0000")
            pen.path(self.frame)
            pen.fill("black")
            pen.instances(self.floor.void, self.places()[0])
            for words in self.open_words:
                pen.path(words)
        pen.fill("#ff0000")
        pen.rect(*self.band)
        pen.fill("black")
        pen.path(self.letters)
        return pen

    @cached_property
    def said(self):
        """A sentence true of every print, a few words to each stretch of what is solid between his row and the next."""
        pen, found = Graphics(10, 10), []
        for place, words in enumerate(("NO DOOR", "LEADS", "FROM ONE", "ROW TO", "THE NEXT")):
            layout = pen.text_layout(words, font_size=15.5, letter_spacing=2.6, font_family="Bodoni 72, Didot, serif", font_weight=600)
            x, y = self.room(OWN, place)
            x += self.floor.reach + (self.floor.hall - self.floor.closet) / 2 - layout.width / 2
            found.append(moved(layout.outline(), x, y + self.floor.door + 0.78 * SCALE))
        return found

    @cached_property
    def open_words(self):
        """What is left of the ground round those words, without a notch between two letters."""
        return [paths.offset(paths.offset(words, 11, linejoin="round"), -6.5, linejoin="round") for words in self.said]

    def title(self, pen):
        """The title is let into the same ground as the rooms: its letters are what is left open."""
        layout = pen.text_layout("LA BIBLIOTECA DE BABEL", font_size=100, letter_spacing=7, word_spacing="16px", **ROMAN)
        outline = layout.outline()
        x, y, wide, high = outline.bounds()
        share = min((self.wide - 64) / wide, (BAND - 32) / high)
        left, top, _, _ = self.band
        self.letters = letters = moved(outline, left + (self.wide - wide * share) / 2 - x * share, top + (BAND - high * share) / 2 - y * share, share)
        box = Path.rect(*self.band)
        with pen.layer(clip=box):
            pen.no_fill()
            away = 0.0
            for index in range(44):
                away += 2.5 + 0.05 * index
                grown = paths.offset(letters, away, linejoin="round")
                pen.stroke((stage("shores", 0.3 + index / 63), 0.9, 0.0))
                pen.stroke_width(self.weight(index))
                pen.path(grown)
        self.word_ink(pen, 0.0)
        pen.path(paths.subtract(letters, moved(letters, 2.0, 2.0)))
        self.line_ink(pen, 0.9, 0.0)
        pen.path(letters)

    def neatline(self, pen):
        """The frame, a metre of the floor to a step."""
        left, top, wide, high = self.left, TOP, self.wide, self.band[1] + BAND - TOP
        self.line_ink(pen, 0.8, 0.2)
        pen.rect(*self.band)
        pen.path(self.frame)
        pen.rect(left - 6.5, top - 6.5, wide + 13, high + 13)
        self.line_ink(pen, 2.6, 0.2)
        pen.rect(left - 11, top - 11, wide + 22, high + 22)
        self.word_ink(pen, 0.3)
        steps = np.arange(0, wide / SCALE, 2)
        for y in (top - 6.5, top + high + 3.2):
            for step in steps:
                pen.rect(left + step * SCALE, y, min(SCALE, wide - step * SCALE), 3.3)
        for x in (left - 6.5, left + wide + 3.2):
            for step in np.arange(0, high / SCALE, 2):
                pen.rect(x, top + step * SCALE, 3.3, min(SCALE, high - step * SCALE))

    def dimension(self, pen, one, other, words, off=0.0, size=11.5):
        """A measure between two points: a line with a tick across at either end, and the number on it."""
        (x0, y0), (x1, y1) = one, other
        way = atan2(y1 - y0, x1 - x0)
        self.line_ink(pen, 0.55)
        pen.line(x0, y0, x1, y1)
        tick = np.array([cos(way + pi / 4), sin(way + pi / 4)]) * 3.6
        self.line_ink(pen, 1.1)
        for x, y in (one, other):
            pen.line(x - tick[0], y - tick[1], x + tick[0], y + tick[1])
        self.word_ink(pen)
        with pen.state():
            pen.translate((x0 + x1) / 2, (y0 + y1) / 2)
            pen.rotate(way if abs(way) <= pi / 2 + 0.01 else way - pi)
            self.label(pen, words, 0, off - 2.5, size, "center")

    def dimensions(self, pen):
        """One room of the first row carries the measures of all, and the circles it was set out by."""
        of, floor = self.floor.of, self.floor
        x, y = self.room(0, 1)
        spot = lambda across, down: (x + across * SCALE, y + down * SCALE)
        self.line_ink(pen, 0.45)
        pen.circle(x, y, floor.reach - floor.deep)
        pen.stroke_dasharray((7, 2.5, 1.5, 2.5))
        for turn in np.radians((30, 90, 150)):
            for side in (-1, 1):
                way = np.array([cos(turn), sin(turn)]) * side
                pen.line(*(np.array([x, y]) + way * floor.rim * 1.03), *(np.array([x, y]) + way * (floor.side - floor.deep * 1.2)))
        pen.stroke_dasharray(None)
        wall = radians(240)
        out, way = np.array([cos(wall), sin(wall)]), np.array([-sin(wall), cos(wall)])
        front = out * (of.reach - of.deep - 0.13)
        self.dimension(pen, spot(*(front - way * of.face / 2)), spot(*(front + way * of.face / 2)), f"{of.face:.2f}", 11)
        self.dimension(pen, spot(-of.well, of.rim + 0.19), spot(of.well, of.rim + 0.19), f"{2 * of.well:.2f}", 11.5)
        self.dimension(pen, spot(of.reach, 0.26), spot(of.reach + of.hall, 0.26), f"{of.hall:.2f}")
        self.dimension(pen, spot(of.reach + 1.0, -of.door), spot(of.reach + 1.0, of.door), f"{2 * of.door:.2f}")
        self.dimension(pen, spot(-of.reach, 0.05), spot(-of.well, 0.05), f"{of.reach - of.well:.2f}")
        self.dimension(pen, spot(of.reach + 0.06, -0.98), spot(of.reach + 0.06 + of.closet, -0.98), f"{of.closet:.2f}")

    def label(self, pen, words, x, y, size=13, align="left", face=ITALIC, **style):
        pen.text_align(align, "alphabetic")
        pen.text(words, x, y, font_size=size, **{**face, **style})
        pen.text_align("left", "alphabetic")

    # What comes of rooms that are all alike.

    def small_plan(self, pen, rooms, turn_by, x, y, scale=SMALL):
        """The plan of some rooms, each entered by one free side and left by the other."""
        floor, share = self.floor, scale / SCALE
        spots = [(np.array([x + across * scale, y + down * scale]), heading) for across, down, heading in rooms]
        void = paths.union(*(moved(floor.room, *spot, share, heading) for spot, heading in spots),
                           *(moved(floor.passage, *spot, share, heading + turn_by) for spot, heading in spots))
        self.word_ink(pen, 0.7)
        pen.path(paths.subtract(paths.offset(void, 0.30 * scale, linejoin="miter"), void))
        for spot, heading in spots:
            pen.path(Path.polygon(turned(CORNERS * floor.rim * share, heading) + spot))
            for wall in np.radians(np.arange(0, 360, 60)):
                if all(cos(wall - free) < 0.99 for free in (pi, turn_by)):
                    pen.path(moved(floor.bar(wall, floor.reach - floor.deep, floor.reach, -floor.face / 2, floor.face / 2), *spot, share, heading))
        self.line_ink(pen, max(0.05 * scale, 0.2), 0.7)
        for spot, heading in spots:
            middle, spokes = turned([floor.shaft], heading + turn_by)[0] * share + spot, np.arange(TREADS) * 2 * pi / TREADS
            pen.lines(np.hstack([np.tile(middle, (TREADS, 1)), middle + floor.stair * share * np.column_stack([np.cos(spokes), np.sin(spokes)])]))

    def along_row(self, rooms):
        """Where a room of his row stands in the small plan of it that has room for them all: the first three as large as in the plans
        beside it, and from there every step the shorter the more rooms went before, as on a slide rule."""
        rooms, step, straight = np.asarray(rooms, float), self.floor.of.pitch * SMALL, 3
        longest = max(number_of(word) for word in self.words) * 1.4
        room = self.left + self.wide - self.row_from - straight * step
        near = 1.0
        for _ in range(60):                                  # so that the step after the third room is as long as the one before it
            near = room / (step * log(1 + longest / near))
        past = np.log(1 + np.maximum(rooms - straight, 0) / near) / log(1 + longest / near)
        return self.row_from + np.minimum(rooms, straight) * step + room * past

    def figures(self, pen):
        """How two free sides can lie in rooms that are all alike, walked by the program till it is back or has given up: round three
        rooms, round six, and along a row that never ends, on which the words stand that are also rooms."""
        for (turn_by, (x, y), rooms), lead in zip(self.rings, ("Free sides that touch:", "A wall between them:"), strict=True):
            self.small_plan(pen, rooms, turn_by, x, y)
            error = 1000 * closing_error(rooms, turn_by, self.survey.reads)
            self.word_ink(pen, 0.8)
            spots = np.array([each[:2] for each in rooms]) * SMALL + (x, y)
            right = spots.max(0)[0] + self.floor.of.side * SMALL + 14
            self.label(pen, str(len(rooms)), right, self.middle + 28, 84, face=ITALIC | {"font_style": "normal"})
            for line, words in enumerate((lead, "he is back after so many,", f"and out by {error:.1f} mm.")):
                self.label(pen, words, right + 46, self.middle - 8 + 19 * line, 15)
        ends = self.along_row(np.arange(0, 400))
        level = self.middle + 2
        for here, after in pairwise(ends):
            unit = (after - here) / self.floor.of.pitch
            if unit < 0.5:                                   # from here a room is no wider than the line
                break
            self.small_plan(pen, [(0, 0, 0)], FACING, here + self.floor.of.reach * unit, level, unit)
        self.line_ink(pen, 1.3, 0.9)
        pen.line(here, level, self.left + self.wide, level)
        self.word_ink(pen, 0.9)
        self.label(pen, f"They face each other, as here: he never comes back. After {self.survey.lost_after()} rooms his line is as likely out of his row as in it.", self.row_from, self.foot + 12, 15)
        for index, word in enumerate(self.words):
            x, below = float(self.along_row(number_of(word) - self.start)), index % 2
            self.line_ink(pen, 0.6, 0.9)
            pen.line(x, level - 5, x, level + 5)
            pen.line(x, level, x, level + (20 if below else -14))
            self.word_ink(pen, 0.9)
            align = "right" if index == len(self.words) - 1 else "center"
            x += 6 if align == "right" else 0
            self.label(pen, word, x, level + (34 if below else -30), 19, align)
            self.label(pen, how_far((number_of(word) - self.start) * self.floor.of.pitch), x, level + (47 if below else -18), 11.5, align)
        base = SHEET[1] - 17
        self.word_ink(pen, 1.0)
        self.label(pen, "After the tale by Jorge Luis Borges, 1941", self.left, base, 12.5)
        self.label(pen, f"One floor, measured.  1 to {REDUCED}, a step of the frame to the metre", self.left + 452 - 73, base, 12.5)
        self.label(pen, "The rooms are all alike, so one print serves for every five: at its right edge he goes on from its left.", self.left + self.wide, base, 12.5, "right")
        pen.no_stroke()

    # What was scribed on the copper before anything was cut.

    def scribed(self):
        """The setting-out: the middles of the rooms, the circles that a wall and a corner touch, the lines along the rows and across them."""
        floor, pen = self.floor, Graphics(*SHEET)
        spots, late = self.places()

        def scratch(width, late=0.0):
            pen.no_fill()
            pen.stroke((1.0, late, 0.0))
            pen.stroke_width(width)

        mark = Graphics(10, 10)
        mark.no_fill()
        for radius, width, share in ((floor.reach, 0.7, 0.35), (floor.side, 0.5, 0.45), (floor.rim, 0.7, 0.55), (floor.reach - floor.deep, 0.5, 0.65)):
            mark.stroke((1.0, share, 0.0))
            mark.stroke_width(width)
            mark.circle(0, 0, radius)
        mark.stroke((1.0, 0.75, 0.0))
        mark.stroke_width(0.6)
        mark.path(floor.room)
        mark.circle(*floor.shaft, floor.stair)
        for level in (-floor.door, floor.door):
            mark.line(floor.reach, level, floor.reach + floor.hall, level)
        with pen.layer(clip=self.frame):
            scratch(0.7, 0.05)
            for row in range(DOWN):
                y = self.room(row, 0)[1]
                pen.line(0, y, SHEET[0], y)
            scratch(0.45, 0.15)
            for turn in (60, 120, 90):                       # through the middles, along both walls of books and along the corners
                way = np.array([cos(radians(turn)), sin(radians(turn))]) * 2000
                for spot in np.unique(np.round(spots, 3), axis=0):
                    if abs(spot[1] - self.room(OWN, 0)[1]) < 1 or turn == 90 and abs(spot[1] - self.room(OWN + 1, 0)[1]) < 1:
                        pen.line(*(spot - way), *(spot + way))
            pen.instances(mark, spots)
        scratch(0.7, 0.0)
        pen.rect(self.left, TOP, self.wide, self.high)
        pen.rect(*self.band)
        pen.no_stroke()
        pen.fill((1.0, 0.85, 0.0))
        x, y = self.room(2, 2)
        of = floor.of
        sizes = ((f"r {of.reach:.3f}", 0, 0.16), (f"{of.pitch:.3f}", of.pitch / 2, -0.08), (f"{of.side:.3f}", -0.35, -of.side - 0.10),
                 (f"{floor.beside / SCALE:.3f}", of.pitch / 4 + 0.3, of.side + 0.1))
        for words, across, down in sizes:
            self.label(pen, words, x + across * SCALE, y + down * SCALE, 16, "center")
        return pen

    def walked_small(self):
        """The ways round the small plans, for his red."""
        found = [np.vstack([run, run[:1]]) for turn_by, spot, rooms in self.rings for run in [stations(rooms, turn_by) * SMALL + spot]]
        ends = self.along_row(np.arange(0, 60))
        row = []
        for here, after in pairwise(ends):
            unit = (after - here) / self.floor.of.pitch
            row.append(stations([(0, 0, 0)], FACING) * unit + (here + self.floor.of.reach * unit, self.middle + 2))
        return [*found, np.vstack([*row, [(self.left + self.wide, self.middle + 2)]])]
