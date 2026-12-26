"""The pages of one volume: its text by the numbering, set in type, on paper that has aged from its edges inward.

A space is one of the twenty-five signs, so no space may be widened, and eighty signs to a line are eighty bodies of one width: a
letter that is wider than its body is cut narrower. All drawings here are in millimetres.
"""

from collections import OrderedDict

import numpy as np
from borges_library.numbering import COLUMNS, LINES, PAGES, SIGN, SYMBOLS, number_of, text_of

from sigil import Gradient, Graphics, Path, color, fills, paths
from sigil.world import texture

from .lying import LEAVES

PAPER, INK, SPRINKLED = "#f0e6cf", "#0d0907", "#8e3322"
ROMAN = "Hoefler Text"
QUIRE = 8                                                    # leaves that are folded into one another and sewn as one


class Book:
    """The volume of an address, as a page of it is read and as it is seen."""

    def __init__(self, room, place, page, words, lies_well):
        """``lies_well`` answers whether a stone may lie on a page so far from its back, in centimetres."""
        self.words, self.lies_well = words, lies_well
        self.number = number_of(room, *place)
        self.signs = text_of(self.number).reshape(PAGES, LINES, COLUMNS)
        self.wide, self.long = page[0] * 1000, page[1] * 1000
        # The type page by the old division of a page into ninths, which holds for a page of any shape.
        self.inner, self.head = self.wide / 9, self.long / 9
        self.body, self.leading = self.wide * 2 / 3 / COLUMNS, self.long * 2 / 3 / LINES
        self.sorts, self.kept = self.cast(), OrderedDict()

    def lettering(self):
        """What is stamped on the back: letters that are as much by chance as the text, and tell nothing of it."""
        chance = np.random.default_rng(self.number)
        return ["".join(chance.choice(list(SYMBOLS[1:23]), size)).upper() for size in (4, 5)]

    def known(self, page, words):
        """The first of some words that stands where the page lies nearly level, or else the first that is on it at all, and its line and
        column; or, where none is, as much of the first one as there is."""
        signs = self.signs[page - 1].ravel()
        text = np.frombuffer(SYMBOLS.encode(), np.uint8)[signs].tobytes()
        for some in (words, [words[0][:most] for most in range(len(words[0]) - 1, 0, -1)]):
            steep = None
            for word in some:
                at = text.find(word.encode())
                while at >= 0:
                    line, column = divmod(at, COLUMNS)
                    if column + len(word) <= COLUMNS:        # past the end of a line nobody would read it as one word
                        if self.lies_well(page, self.from_back(page, column + len(word) / 2)):
                            return word, line, column
                        steep = steep or (word, line, column)
                    at = text.find(word.encode(), at + 1)
            if steep:
                return steep
        return "", LINES // 2, COLUMNS // 2

    def from_back(self, page, column):
        """How far from the back a column stands, in centimetres: the first of a page on the right, the last of one on the left."""
        return (self.inner + (column if page % 2 else COLUMNS - column) * self.body) / 10

    def stands(self, line, column):
        """Where on a page on the right a sign stands: from the back, and from the head."""
        return self.inner + (column + 0.5) * self.body, self.head + (line + 0.55) * self.leading

    def cast(self):
        """The twenty-four sorts that print: the letter, how wide it is, and how much narrower it has to be cut."""
        layout = Graphics(10, 10).text_layout(SYMBOLS[1:], font_family=ROMAN, font_size=self.body * 1.80)
        return [(int(SIGN[ord(SYMBOLS[1 + glyph.character])]), paths.offset(layout.outline(glyph), 0.05), glyph.advance, min(1, self.body * 0.99 / glyph.advance)) for glyph in layout.glyphs]

    def set_type(self, pen, page, ink=INK, mirrored=False):
        """Forty lines of eighty sorts. Ink spreads a little round each, not every one is inked alike, and a worn one stands a hair off
        its line."""
        signs = self.signs[page - 1]
        left = self.inner if (page % 2 == 1) != mirrored else 2 * self.inner
        if mirrored:
            signs = signs[:, ::-1]
        chance = np.random.default_rng(page)
        press = chance.uniform(0.84, 1, signs.shape) * (1 - 0.10 * np.sin(np.arange(LINES) / 7 + page)[:, None]**2)
        off = chance.normal(0, (0.02, 0.03), (*signs.shape, 2))
        tint = color.rgba(ink)
        pen.no_stroke()
        for sign, mark, advance, narrow in self.sorts:
            line, place = np.nonzero(signs == sign)
            across = -narrow if mirrored else narrow
            at = np.column_stack([left + (place + 0.5) * self.body - advance / 2 * across, self.head + (line + 0.72) * self.leading]) + off[line, place]
            inked = np.column_stack([np.tile(tint[:3], (len(at), 1)), tint[3] * press[line, place]])
            pen.instances(mark, at, scale=np.tile((across, 1.0), (len(at), 1)), fill=inked)

    def printed(self, pen, page):
        """A page as it is looked at: paper, what shows through of its other side, the type, and what air and thumbs have done."""
        wide, long, right = self.wide, self.long, page % 2 == 1
        inner, outer = (0, wide) if right else (wide, 0)

        def wash(paint):
            pen.fill(paint)
            pen.rect(0, 0, wide, long)

        pen.no_stroke()
        wash(PAPER)
        wash(fills.turbulence(("#8a6a3a00", 0.3), ("#8a6a3a38", 0.8), type="fractalNoise", base_frequency=(0.03, 0.02), num_octaves=6, seed=page % 7))
        # Pulp is not everywhere as thick, and has hairs in it.
        wash(fills.turbulence(("#6e4e2400", 0.45), ("#6e4e2422", 0.80), type="fractalNoise", base_frequency=(2.6, 1.5), num_octaves=2, seed=page % 5))
        pen.fill("#7a5c300d")                                # where a wire of the mould held up the pulp it lies thinner
        for at in np.arange(13, wide, 26):
            pen.rect(at, 0, 0.7, long)
        self.set_type(pen, page + 1 if right else page - 1, color.with_alpha(INK, 0.075), mirrored=True)
        self.set_type(pen, page)
        self.marked(pen, page)
        pen.no_stroke()
        # Air comes to a shut book from its edges alone, and so the brown does.
        wash(Gradient.linear(inner, 0, outer, 0, [("#6b451500", 0), ("#6b451500", 0.84), ("#6b451526", 0.96), ("#5a350f5c", 1)]))
        for start, end in ((0, 13), (long, long - 10)):
            wash(Gradient.linear(0, start, 0, end, [("#5a350f50", 0), ("#5a350f00", 1)]))
        # A leaf is taken by the corner at its tail, and thumbs are not clean.
        wash(Gradient.radial(outer, long, 46, [("#3a2c1c58", 0), ("#3a2c1c30", 0.35), ("#3a2c1c00", 1)]))

    def marked(self, pen, page):
        """The red pencil with which a word that is known was underlined when it was found, twice and in a hurry."""
        word, line, column = self.known(page, self.words)
        if word not in self.words:
            return
        (start, down), (end, _) = self.stands(line, column - 0.6), self.stands(line, column + len(word) - 0.4)
        if page % 2 == 0:                                    # the back is at the other side of it
            start, end = start + self.inner, end + self.inner
        pen.no_fill()
        pen.stroke_linecap("round")
        for low, thick, strong in ((2.1, 0.55, 0.85), (2.9, 0.4, 0.6)):
            pen.stroke(color.with_alpha("#b3261c", strong))
            pen.stroke_width(thick)
            pen.bezier(start, down + low, start + 3, down + low - 0.35, end - 4, down + low + 0.4, end - 0.2, down + low - 0.3)

    def page(self, page, density=3):
        """A page as a surface wears it. The last few that were asked for are kept."""
        if page not in self.kept:
            pen = Graphics(self.wide, self.long)
            self.printed(pen, min(max(page, 1), PAGES))
            self.kept[page] = pen, texture(pen, density=density)
            while len(self.kept) > 10:
                self.kept.popitem(last=False)
        self.kept.move_to_end(page)
        return self.kept[page][1]

    def drawn(self, page):
        """The same page as a drawing."""
        self.page(page)
        return self.kept[page][0]

    def close(self, page, times):
        """A page drawn so many times larger, for a glass to be held over."""
        pen = Graphics(self.wide * times, self.long * times)
        pen.scale(times)
        self.printed(pen, page)
        return pen


def edges(long, leaf, seed):
    """An edge of all the leaves of a volume, ten units to a centimetre along it and a hundred across: each leaf has its own tone,
    where a quire ends there is a gap, and the red was knocked off a brush on the edge of the shut book."""
    step = leaf * 100
    pen = Graphics(long * 10, LEAVES * step)
    chance = np.random.default_rng(seed)
    pen.no_stroke()
    pen.fill("#4a331b")
    pen.rect(0, 0, pen.width, pen.height)
    tones = np.array(color.rgba("#cbb384")[:3]) * chance.uniform(0.74, 1.05, (LEAVES, 1)) * (1 - 0.2 * chance.random((LEAVES, 1))**4)
    for index in range(LEAVES):
        ends = index % QUIRE == QUIRE - 1
        pen.fill(tuple(np.clip(tones[index], 0, 1)))
        pen.rect(0, index * step, pen.width, step * (0.55 if ends else 0.84))
    pen.fill(fills.turbulence(("#3a240e00", 0.42), ("#3a240e40", 0.85), type="fractalNoise", base_frequency=(0.02, 0.012), num_octaves=4, seed=seed))
    pen.rect(0, 0, pen.width, pen.height)
    drops = int(long * LEAVES * leaf * 110)
    size = np.minimum(chance.pareto(2.6, drops) * 0.06 + 0.04, 0.45)
    pen.fill(color.with_alpha(SPRINKLED, 0.7))
    pen.instances(Path.circle(0, 0, 1), chance.uniform((0, 0), (pen.width, pen.height), (drops, 2)), scale=np.column_stack([size, size * 10]))
    return texture(pen, density=4)
