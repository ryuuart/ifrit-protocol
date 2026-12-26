"""What is scored on the plate before anything is cut, and what is lettered on it at the last.

The setting-out is that of the picture: the one point, the level and the upright through it, the row and the storeys on the plane
of the cut, the lines from their corners to the point, and the hexagons of the well; with the four measures that these follow from,
each at an end of its own line. The letters are capitals ruled within, as on the foot of an engraved portrait, and round the roundel
stands what is written first in each volume of one shelf, which the numbering gives. The number in pencil is written on the paper.
"""

from math import cos, floor, hypot, log10, pi, sin

import numpy as np
from borges_library.hands import WRITTEN, smooth
from borges_library.numbering import BOOKS, FREE, LETTERS, SHELVES, SIDES, SYMBOLS, grouped, number_of, text_of

from sigil import Graphics, Path
from sigil.compositor import shader

from .plate import MIDDLE, PICTURE, RING, ROUND, SHEET

FACE = "Cochin, Baskerville, serif"
SCORED, CUT = "#ff0000", "#00ff00"                           # a line of the setting-out, and one that is cut
PERSON = 1.70                                                # metres of one librarian


def reckoned(plate):
    """What the plate covers and what can be seen on it: rooms, their volumes, how many of those were in sight when the work
    stopped; the figures that the number of all volumes has; and the power of ten that comes nearest to how many plates they need."""
    of = plate.of
    row = [room for room in range(-9, 10) if abs(room * of.pitch * plate.scale) - of.reach * plate.scale < (PICTURE[2] - PICTURE[0]) / 2]
    high = [floor_ for floor_ in range(-9, 10) if PICTURE[1] < MIDDLE[1] - (floor_ * of.storey + of.high / 2 - plate.level) * plate.scale < PICTURE[3]]
    rooms = len(row) * len(high)
    volumes = rooms * (SIDES - FREE) * SHELVES * BOOKS
    power = LETTERS * log10(len(SYMBOLS))
    return rooms, volumes, plate.backs(row, high), floor(power) + 1, round(power - log10(volumes))


#: A scored line prints where nothing was cut through it, and is lost among cut lines.
BARE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let words = sample(input0, uv);
    var cut = 0.0;
    for (var y = -2; y <= 2; y++) { for (var x = -2; x <= 2; x++) {
        let at = uv + vec2(f32(x), f32(y)) * 2.3 / params.sheet;
        let lines = sample(input1, at).rgb * step(sample(input2, at).rgb, vec3(0.99));
        cut += max(lines.r, max(lines.g, lines.b));
    } }
    return vec4(words.rg, words.r * smoothstep(5.5, 1.5, cut), 1.0);
}
"""


class Letters:
    """The scored lines in the red of one drawing and the cut letters in its green, and in the blue what of the scored ones
    lies on bare plate."""

    def __init__(self, plate, etched, shelf, title, year):
        self.pen = pen = Graphics(*SHEET)
        pen.clear("black")
        pen.no_fill()
        self.set_out(plate)
        self.ring(shelf)
        self.foot(plate, shelf, title, year)
        self.pen = Graphics(*SHEET)
        self.pen.image(shader(BARE, pen, *etched, sheet=SHEET), 0, 0, *SHEET)

    def lines(self, runs, width, color=CUT):
        pen = self.pen
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(width)
        for (ax, ay), (bx, by) in runs:
            pen.line(ax, ay, bx, by)
        pen.no_stroke()

    def words(self, words, x, y, size, align="center", color=CUT, **style):
        pen = self.pen
        pen.no_stroke()
        pen.fill(color)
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
        self.sizes(plate)

    def sizes(self, plate):
        """The four measures of the setting-out, in metres, where each of their lines leaves the picture."""
        of, (x, y), (left, top, right, foot) = plate.of, MIDDLE, PICTURE
        said = dict(color=SCORED, font_style="italic")
        # From one room of the row to the next, and from one floor to the next: a line between two of the lines, with a stroke at each end.
        level = top - 13
        a, b = x - 2 * plate.scale * of.pitch, x - plate.scale * of.pitch
        self.lines([((a, level), (a + 122, level)), ((b - 122, level), (b, level))] + [((end - 4, level + 4), (end + 4, level - 4)) for end in (a, b)] + [((end, top - 20), (end, top)) for end in (a, b)], 0.7, SCORED)
        self.words(f"room to room {of.pitch:.2f} m", (a + b) / 2, level + 4, 14, **said)
        one, two = (y - plate.scale * (floor_ * of.storey - plate.level) for floor_ in (3, 2))
        side = left - 13
        self.lines([((side, one), (side, one + 24)), ((side, two - 24), (side, two))] + [((side - 4, end + 4), (side + 4, end - 4)) for end in (one, two)] + [((left - 20, end), (left, end)) for end in (one, two)], 0.7, SCORED)
        self.aside(f"floor {of.storey:.2f} m", side + 4, (one + two) / 2, **said)
        # How far off the one eye is, on the level that is its own; and how high the other is over the well, on the upright.
        self.lines([((right, y), (right + 30, y))], 0.7, SCORED)
        self.aside(f"the eye is {plate.away:g} m before the cut", right + 17, y - 118, **said)
        self.lines([((x, top - 30), (x, top))], 0.7, SCORED)
        self.words(f"over the well the eye is {plate.eye[1]:.2f} m up", x + 10, level + 4, 14, "left", **said)

    def aside(self, words, x, y, **style):
        """Words that go up the sheet."""
        self.pen.push()
        self.pen.translate(x, y)
        self.pen.rotate(-pi / 2)
        self.words(words, 0, 0, 14, **style)
        self.pen.pop()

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
        rooms, volumes, backs, figures, plates = reckoned(plate)
        self.words(f"This plate covers {rooms} rooms, which hold {grouped(volumes)} volumes;", right, foot + 30, 15, "right")
        self.words(f"the work stopped with {grouped(backs)} of them in sight.", right, foot + 48, 15, "right")
        self.words(f"The number of all volumes has {grouped(figures)} figures,", right, foot + 66, 15, "right")
        set_ = self.words(f"{plates}", right, foot + 78, 10, "right")
        self.words("and they would need as many plates as 10", right - set_.width - 1, foot + 84, 15, "right")
        self.words(f"In the ring: the first five signs of each volume in room {shelf[0]}, wall {shelf[1]}, shelf {shelf[2]}.", right, foot + 107, 13, "right", font_style="italic")
        self.measures(plate.scale, left + 78, foot + 46)
        for where, align in (((left - 7, MIDDLE[1] + 22), "right"), ((right + 7, MIDDLE[1] + 22), "left"), ((x - 8, PICTURE[1] - 9), "right")):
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
    """The number of a print and of how many, under the plate at its left, in the hand of the one who printed it. A stroke is pressed
    hardest where it comes down, and leaves the paper lightly; what the paper takes of it is for the press to say."""
    pen = Graphics(*SHEET)
    pen.clear("black")
    pen.no_stroke()
    chance = np.random.default_rng(number)
    size, slope, x, y = 13.0, 0.16, PICTURE[0] + 8.0, SHEET[1] - 15.0
    slash = (0.86, [[(0.10, -0.24), (0.44, 0.84), (0.72, 1.86)]])
    turn = np.linspace(0.6, 0.6 + 2 * pi * 1.03, 26)
    endless = (1.9, [np.column_stack([0.86 + 0.80 * np.cos(turn), 0.62 + 0.62 * np.sin(turn) * np.cos(turn)]).tolist()])
    for wide, strokes in (*(WRITTEN[figure] for figure in str(number)), slash, endless):
        for stroke in strokes:
            line = smooth(np.array(stroke, float) + chance.normal(0, 0.018, (len(stroke), 2)), closed=False, steps=6)
            many = np.linspace(0, len(line) - 1, int(len(line) * 7))
            across, up = (np.interp(many, np.arange(len(line)), line[:, axis]) for axis in (0, 1))
            share = np.linspace(0, 1, len(many))
            down = np.clip(-np.gradient(up) / np.maximum(np.hypot(np.gradient(across), np.gradient(up)), 1e-6), -1, 1)
            pressed = (0.60 + 0.24 * down) * np.clip(share * 9, 0.35, 1) * np.clip((1 - share) * 5, 0.25, 1) * (1 + 0.10 * np.sin(share * 9 + chance.uniform(0, 6)))
            for a, u, hard in zip(across, up, pressed, strict=True):
                pen.fill((min(hard, 1.0),) * 3)
                pen.circle(x + (a + u * slope) * size, y - u * size, 0.45 + 0.50 * hard)
        x += wide * size
    return pen
