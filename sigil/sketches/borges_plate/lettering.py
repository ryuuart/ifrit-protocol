"""What is scored on the plate before anything is cut, and what is lettered on it at the last.

The setting-out is that of the picture: the one point, the level and the upright through it, the row and the storeys on the plane
of the cut, the lines from their corners to the point, and the first hexagon of the well. The letters are capitals ruled within, as
on the foot of an engraved portrait, and round the roundel stands what is written first in each volume of one shelf, which the
numbering gives.
"""

from math import cos, floor, hypot, log10, pi, sin

from borges_library.numbering import BOOKS, FREE, LETTERS, SHELVES, SIDES, SYMBOLS, grouped, number_of, text_of

from sigil import Graphics, Path

from .plate import MIDDLE, PICTURE, RING, ROUND, SHEET

FACE = "Cochin, Baskerville, serif"
SCORED, CUT = "#ff0000", "#00ff00"                           # a line of the setting-out, and one that is cut
PERSON = 1.70                                                # metres of one librarian


def reckoned(plate):
    """What there is on this plate and what there is in all: rooms, volumes, the figures that the number of all volumes has, and the power
    of ten that comes nearest to how many plates it needs."""
    of = plate.of
    row = [room for room in range(-9, 10) if abs(room * of.pitch * plate.scale) - of.reach * plate.scale < (PICTURE[2] - PICTURE[0]) / 2]
    high = [floor_ for floor_ in range(-9, 10) if PICTURE[1] < MIDDLE[1] - (floor_ * of.storey + of.high / 2 - plate.level) * plate.scale < PICTURE[3]]
    rooms = len(row) * len(high)
    volumes = rooms * (SIDES - FREE) * SHELVES * BOOKS
    power = LETTERS * log10(len(SYMBOLS))
    return rooms, volumes, floor(power) + 1, round(power - log10(volumes))


class Letters:
    """The scored lines in the red of one drawing and the cut letters in its green."""

    def __init__(self, plate, shelf, title, year):
        self.pen = pen = Graphics(*SHEET)
        pen.clear("black")
        pen.no_fill()
        self.set_out(plate)
        self.ring(shelf)
        self.foot(plate, shelf, title, year)

    def lines(self, runs, width, color=CUT):
        pen = self.pen
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(width)
        for (ax, ay), (bx, by) in runs:
            pen.line(ax, ay, bx, by)
        pen.no_stroke()

    def words(self, words, x, y, size, align="center", **style):
        pen = self.pen
        pen.no_stroke()
        pen.fill(CUT)
        pen.text_align(align)
        return pen.text(words, x, y, font_family=FACE, font_size=size, **style)

    def set_out(self, plate):
        of, (x, y), (left, top, right, foot) = plate.of, MIDDLE, PICTURE
        across = [x + plate.scale * (room * of.pitch + side * of.reach) for room in range(-2, 3) for side in (-1, 1)]
        up = [y - plate.scale * (level * of.storey - plate.level) for level in range(-4, 6)]
        across, up = [a for a in across if left < a < right], [u for u in up if top < u < foot]
        self.lines([((left, y), (right, y)), ((x, top), (x, foot))], 0.7, SCORED)
        self.lines([((a, top), (a, foot)) for a in across] + [((left, u), (right, u)) for u in up], 0.45, SCORED)
        for a in across:                                     # from each corner as far toward the point as the roundel lets it
            for u in up:
                share = 1 - ROUND / max(hypot(a - x, u - y), ROUND)
                self.lines([((a, u), (a + (x - a) * share, u + (y - u) * share))], 0.3, SCORED)
        pen = self.pen
        pen.no_fill()
        for radius, wide in ((ROUND, 0.7), (RING, 0.7), ((ROUND + RING) / 2, 0.35)):
            pen.stroke(SCORED)
            pen.stroke_width(wide)
            pen.circle(x, y, radius)
        for level in range(0, -8, -1):
            corners = [(of.well * cos(turn * pi / 3 + pi / 6), level * of.storey, of.well * sin(turn * pi / 3 + pi / 6)) for turn in range(6)]
            seen = [tuple(place) for place in plate.well(corners)[0]]
            self.lines(list(zip(seen, seen[1:] + seen[:1], strict=True)), 0.4, SCORED)

    def ring(self, shelf):
        """The band: two lines on each side of it, and in the thirty-second part of each volume the signs it begins with."""
        pen, (x, y) = self.pen, MIDDLE
        pen.no_fill()
        for radius, wide in ((ROUND, 1.7), (ROUND + 4, 0.6), (RING - 4, 0.6), (RING, 1.7)):
            pen.stroke(CUT)
            pen.stroke_width(wide)
            pen.circle(x, y, radius)
        room, wall, row = shelf
        for volume in range(BOOKS):
            turn = (volume + 0.5) * 2 * pi / BOOKS - pi / 2
            edge = turn - pi / BOOKS
            self.lines([((x + cos(edge) * (ROUND + 4), y + sin(edge) * (ROUND + 4)), (x + cos(edge) * (RING - 4), y + sin(edge) * (RING - 4)))], 0.6)
            words = [SYMBOLS[sign] for sign in text_of(number_of(room, wall, row, volume + 1))[:5]]
            for index, sign in enumerate(words):             # each sign has a place of its own, as in the books, and one of them is a space
                at = turn + (index - 2) * 0.0335
                pen.push()
                pen.translate(x + cos(at) * (ROUND + 12.5), y + sin(at) * (ROUND + 12.5))
                pen.rotate(at + pi / 2)
                self.words(sign, 0, 0, 20)
                pen.pop()

    def foot(self, plate, shelf, title, year):
        left, _, right, foot = PICTURE
        x = MIDDLE[0]
        self.lines([((left, foot + 9), (right, foot + 9))], 0.8)
        self.ruled(title, x, foot + 62, 41, 7)
        self.words(f"after the tale of Jorge Luis Borges, {year}", x, foot + 88, 17, font_style="italic")
        rooms, volumes, figures, plates = reckoned(plate)
        self.words(f"On this plate are {rooms} rooms with {grouped(volumes)} volumes.", right, foot + 32, 15, "right")
        self.words(f"The number of all volumes has {grouped(figures)} figures,", right, foot + 51, 15, "right")
        set_ = self.words(f"{plates}", right, foot + 63, 10, "right")
        self.words("and they would need as many plates as 10", right - set_.width - 1, foot + 70, 15, "right")
        self.words("In the ring: how each volume begins of", right, foot + 91, 13, "right", font_style="italic")
        self.words(f"room {shelf[0]}, wall {shelf[1]}, shelf {shelf[2]}.", right, foot + 106, 13, "right", font_style="italic")
        self.measures(plate.scale, left + 78, foot + 46)
        for where, align in (((left - 7, MIDDLE[1] + 5), "right"), ((right + 7, MIDDLE[1] + 5), "left"), ((x, PICTURE[1] - 9), "center")):
            self.words("&c.", *where, 17, align, font_style="italic")

    def ruled(self, words, x, y, size, spacing):
        """Capitals bounded by a hair line and ruled within, with the side away from the light cut deep."""
        pen = self.pen
        set_ = pen.text_layout(words, font_family=FACE, font_size=size, letter_spacing=spacing, font_weight=700)
        left, top = x - (set_.width - spacing) / 2, y - set_.baseline
        shape = Path()
        for glyph in set_.glyphs:
            shape.extend(set_.outline(glyph).transformed([1, 0, 0, 1, left + glyph.x, top + glyph.y]))
        self.lines([((left - 40, level), (left + set_.width + 40, level)) for level in (y - size * 0.685, y)], 0.4, SCORED)
        pen.fill(CUT)
        pen.path(shape.transformed([1, 0, 0, 1, 1.5, 1.2]))
        pen.fill("black")
        pen.path(shape)
        pen.no_fill()
        pen.stroke(CUT)
        pen.stroke_width(0.8)
        pen.path(shape)
        pen.no_stroke()
        with pen.layer(clip=shape):
            self.lines([((left - 4, y - size + step * 2.0), (left + set_.width + 4, y - size + step * 2.0)) for step in range(int(size * 0.65))], 0.8)

    def measures(self, scale, x, y):
        """One length twice: in metres above, in librarians below."""
        metres = 5
        self.lines([((x, y), (x + metres * scale, y))], 1.4)
        self.lines([((x, y + 4), (x + metres * scale, y + 4))], 0.7)
        for step in range(metres * 2 + 1):
            at = x + step * scale / 2
            self.lines([((at, y - (8 if step % 2 == 0 else 4)), (at, y + 4))], 0.8)
            if step % 2 == 0:
                self.words(str(step // 2), at, y - 11, 13)
        for man in range(int(metres / PERSON) + 1):
            at = x + man * PERSON * scale
            self.lines([((at, y + 4), (at, y + 12))], 0.8)
            self.words(str(man), at, y + 25, 13, font_style="italic")
        self.words("Metres", x - 12, y - 3, 14, "right")
        self.words("Librarians", x - 12, y + 18, 14, "right", font_style="italic")


def pencilled(number):
    """The number of a print and of how many, under the plate at its left, in the hand of the one who printed it."""
    pen = Graphics(*SHEET)
    pen.clear("black")
    pen.fill("white")
    pen.text(f"{number} / \N{INFINITY}", PICTURE[0] + 6, SHEET[1] - 14, font_family="Bradley Hand, Noteworthy, cursive", font_size=22)
    return pen
