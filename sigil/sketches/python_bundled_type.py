"""A typeface the sketch carries: a font file beside it, registered once and then named like any family installed.

One word is set in the family of the file and in a family of the machine. Under them the letters of the word are
laid in turn, bar by bar, in the order the file has the bars in: the face is nothing but straight bars of one
thickness. Beside that stands every character the file holds, each with how many bars it takes. Last is the one
style the family has, and what is set where a weight, a slant or a letter is asked for that it has not.

EDIT THESE FIRST
  FONT — the font file. A face that is not made of straight bars has no letters to lay here.
  INSTALLED — the family of the machine it stands beside.
  WORD — what both are set in, and the letters that are laid.
  CHARACTERS — the characters of the file that are shown.
  EACH, HOLD — the seconds from one bar to the next, and those a letter has in all.
"""

import struct
from math import dist
from pathlib import Path as FilePath
from statistics import median
from string import ascii_uppercase, digits
from typing import NamedTuple

from sigil import Path, kit, motion, sketch, use_time
from sigil.elements import rule, text
from sigil.plot import dimension, label, path, plot
from sigil.signals import computed
from sigil.text import installed, layout, register_font

FONT = FilePath(__file__).with_suffix("") / "MachineType.ttf"
INSTALLED = "Avenir Next"
WORD = "SIGNAL 42"
CHARACTERS = ascii_uppercase + digits + "/-.:>?_"
EACH, HOLD = 0.14, 2.4

BUNDLED, = register_font(FONT)

INK, PAPER, RED = kit.PALETTE.figure, kit.PALETTE.background, kit.PALETTE.warm
STYLESHEET = [
    kit.STYLESHEET,
    rule(".bundled", font_family=BUNDLED),
    rule(".installed", font_family=f"{INSTALLED}, Helvetica Neue, sans-serif"),
    rule(".word", font_size=84, line_height=1, white_space="nowrap"),
    rule(".asked", font_size=44, line_height=1, white_space="nowrap"),
    rule(".character", font_size=42, line_height=1),
]


# -- What the file says ------------------------------------------------

def style_of(font: bytes) -> dict[str, str]:
    """The style a font states of itself.

    ``register_font`` answers the name of the family alone, so the rest is read from the tables of the file: the
    weight and the slant stand at fixed places in ``OS/2``, and the style is the second of the names in ``name``.
    """
    count, = struct.unpack_from(">H", font, 4)
    at = {tag: start for tag, _, start, _ in struct.iter_unpack(">4sIII", font[12:12 + 16 * count])}
    weight, = struct.unpack_from(">H", font, at[b"OS/2"] + 4)
    slant, = struct.unpack_from(">H", font, at[b"OS/2"] + 62)
    records, words = struct.unpack_from(">HH", font, at[b"name"] + 2)
    name = next(font[at[b"name"] + words + start:][:length].decode("utf-16-be")
                for platform, _, _, what, length, start in
                struct.iter_unpack(">6H", font[at[b"name"] + 6:][:12 * records]) if (platform, what) == (3, 2))
    return {"Style": name, "Weight": f"{weight}", "Slant": "italic" if slant & 1 else "upright"}


# -- A letter as bars --------------------------------------------------

class Bar(NamedTuple):
    """One of the straight bars a letter is made of, by its corners: the first two are one end of it."""

    corners: list[tuple[float, float]]

    @property
    def thickness(self) -> float:
        return dist(*self.corners[:2])

    @property
    def length(self) -> float:
        return dist(*self.corners[1:3])

    @property
    def middle(self) -> tuple[float, float]:
        return sum(x for x, _ in self.corners) / 4, sum(y for _, y in self.corners) / 4

    def laid(self, share: float) -> "Bar":
        """The bar as far as it has come from its first end."""
        a, b, c, d = self.corners
        return Bar([a, b, motion.lerp(b, c, share), motion.lerp(a, d, share)])


class Letter(NamedTuple):
    character: str
    width: float
    bars: list[Bar]


def letter(character: str) -> Letter:
    """A character of the file, in the units it is drawn in: a thousand of them are the size of the type."""
    line = layout(character, font_family=BUNDLED, font_size=1000)
    bars = []
    for outline in line.outline(line.glyphs[0]).subpaths():
        a, b, c, d = outline.points()[:4]
        bars.append(Bar([a, b, c, d] if dist(a, b) < dist(b, c) else [b, c, d, a]))
    return Letter(character, line.width, bars)


LETTERS = {character: letter(character) for character in CHARACTERS}
SPELT = [LETTERS[character] for character in WORD if character in LETTERS]
SQUARES = [Path.line(x, -650, x, 50) for x in range(0, 701, 50)] + [Path.line(0, y, 700, y) for y in range(-650, 51, 50)]


# -- The sheet ---------------------------------------------------------

def specimen(family: str, name: str, code: str, caption: str):
    return kit.figure(kit.well(text(WORD, classes=["word", family]), height=170), label=name, code=code, caption=caption)


def asked(words: str, code: str, caption: str, **style):
    return kit.figure(kit.well(text(words, classes="asked bundled", **style), height=96), code=code, caption=caption)


@sketch(size=(1200, 1090), capture_at=6.2)
def bundled_type():
    time = use_time()
    shown = computed(lambda: SPELT[int(time() / HOLD) % len(SPELT)])
    laid = computed(lambda: min(int(time() % HOLD / EACH) + 1, len(shown().bars)))

    def bars():
        """The bars laid so far with their numbers, the last of them in the accent and on its way."""
        *stand, last = shown().bars[:laid()]
        last = last.laid(motion.clamp(time() % HOLD / EACH - len(stand)))
        return [*(path(Path.polygon(bar.corners), fill=RED if bar is last else INK) for bar in (*stand, last)),
                *(label(f"{number}", *bar.middle, color=PAPER, font_size=11, font_weight=700)
                  for number, bar in enumerate((*stand, last), 1))]

    drawing = plot(
        [path(line, stroke=kit.PALETTE.rule) for line in SQUARES],
        [path(Path.line(0, y, 700, y), stroke=kit.PALETTE.ash) for y in (-600, 0)],
        computed(bars),
        computed(lambda: dimension(f"{shown().width:g}", (0, 50), (shown().width, 50), anchor="bottom", offset=10)),
        dimension("600", (700, -600), (700, 0), anchor="right", offset=10),
        view_box=(-10, -660, 810, 780), font_size=11)
    readings = {
        "Letter": computed(lambda: shown().character),
        "A bar is wide": computed(lambda: f"{median(bar.thickness for bar in shown().bars):.0f} units"),
        "End to end": computed(lambda: f"{sum(bar.length for bar in shown().bars[:laid()]):,.0f} units"),
        "The letter is wide": computed(lambda: f"{shown().width:.0f} units"),
    }

    def character(each: Letter):
        lit = computed(lambda: RED if shown() is each else INK)
        return kit.figure(text(each.character, classes="character bundled", color=lit), caption=f"{len(each.bars)}")

    return kit.stage(
        kit.section("One word in two families", kit.comparison(
            specimen("bundled", f"Bundled: {BUNDLED}", f'font_family="{BUNDLED}"',
                     f"From {FONT.parent.name}/{FONT.name}, beside the sketch."),
            specimen("installed", f"Installed: {INSTALLED}", f'font_family="{INSTALLED}"',
                     "Found on this machine, and perhaps on no other." if installed(INSTALLED) else
                     "Not on this machine, so the next family in the list stands in.")),
            note="Both are named in the same way.", code=kit.source(lambda: register_font(FONT))),
        kit.columns(
            kit.section("A letter, bar by bar", kit.columns(
                kit.figure(kit.well(drawing, height=378, place="stretch", padding=6),
                           caption="A square is 50 units, as wide as a bar."),
                [kit.numeral(computed(lambda: f"{laid()}"), caption="bars laid"), kit.output(readings, margin_top=24)],
                spans=(8, 4)), code="line.outline(glyph).subpaths()"),
            kit.section(f"The {len(LETTERS)} characters it draws",
                        kit.comparison((character(each) for each in LETTERS.values()), columns=9),
                        note=f"{sum(len(each.bars) for each in LETTERS.values())} bars in all.")),
        kit.columns(
            kit.section("The style it holds", kit.output({"Family": BUNDLED, **style_of(FONT.read_bytes()), "File": FONT.name})),
            kit.section("Asked for what it has not", kit.comparison(
                asked("SIGNAL", "font_weight=700", "Thickened, for it has one weight.", font_weight=700),
                asked("SIGNAL", 'font_style="italic"', "Leant over, for it has no italic.", font_style="italic"),
                asked("Signal", f'"{BUNDLED}, {INSTALLED}"', "Small letters come from the next family.",
                      font_family=f"{BUNDLED}, {INSTALLED}, sans-serif"))),
            spans=(4, 8)),
        title="Bundled type", subtitle="A font file beside the sketch is registered once, and is then a family by its name.",
        stylesheet=STYLESHEET)
