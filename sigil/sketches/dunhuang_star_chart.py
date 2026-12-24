"""The Dunhuang star chart, the star atlas that closes a Tang paper scroll 244 mm high and is read from right to left.

Twelve maps of the sky by the hour, each with its calendar text in a column
at its left, are followed by a disc of the stars round the pole. The scroll is
shown in two lengths, maps 1 to 7 on the first and maps 8 to 12 with the disc
on the second. Its stars are not traced from it: they are the 1,460 of Chen
Zhuo's catalogue where they stood in the year 700, carried onto the paper by
the chart's own projection. A star is a dot in the colour of the school that
catalogued it, joined to its asterism by thin lines, and an asterism is named
beside its first star. Where no school has been read off the scroll the dot is
a faded ochre.

Beside this file, `stars.csv` holds a right ascension and a declination in
degrees for each star; `asterisms.csv` a name, a school and the lines, as
numbers of stars with a bar between one line and the next; `maps.csv` the
middle of each map and its calendar text.

EDIT THESE FIRST
  SCALE — how many units a millimetre of the scroll is.
  PIGMENTS — the colour of each school's stars.
  PAPER, FIBRES, WEAR — the paper, the grain along it and the slow blotches over it.
"""

import csv
import functools
import math
import pathlib
from dataclasses import dataclass

import numpy as np

from sigil import Graphics, Path, fills, shapes, sketch
from sigil.elements import Shadow, box, canvas, image, linear_gradient, row, rule, text

WIDTH, HEIGHT = 2560, 1600
DATA = pathlib.Path(__file__).with_suffix("")

GROUND, CAPTION, TITLE = "#16130f", "#b8a47e", "#e7d6b0"
INK, CINNABAR, LEAD_WHITE, UNREAD = "#231b13", "#b23a26", "#f2e8d0", "#9a7a48"
PIGMENTS = {"R": CINNABAR, "H": CINNABAR + "99", "B": INK, "W": LEAD_WHITE, "": UNREAD}    # H is one asterism's haze
SCHOOLS = [("R", "石氏", "Shi Shen"), ("B", "甘氏", "Gan De"), ("W", "巫咸", "Wu Xian"), ("", "", "school not read")]

PAPER = "#d9c197"
WEAR = ("#d3bb94", 0.2), ("#fbe0ae", 0.8)
FIBRES = "#dfdfdf", "#ffffff"       # what the worn paper is multiplied by, which brings it back to PAPER
LINING = linear_gradient("#8f6a3e8c", ("#8f6a3e00", 0.06), ("#8f6a3e00", 0.94), "#8f6a3e8c")

# The scroll's own measures, in millimetres, and in degrees of the sky to a millimetre.
SCALE = 2.2
SCROLL_HEIGHT = 244
SLOT = 158                          # a map and the column at its left
MAP_WIDTH = 105.3
RIGHT_ASCENSION, DECLINATION = 0.456, 0.528
DISC = 12 * SLOT + 102              # the middle of the disc, which stands 2.4 degrees off the pole
DISC_DECLINATION, POLAR_DISTANCE = 87.6, 0.510
DISC_TURN = 1.05                    # the disc goes round a little faster than the sky

STYLESHEET = [
    rule(":root", background=GROUND, color=CAPTION, font_family="Baskerville, Optima, Georgia, serif", font_size=13),
    rule(".title", font_size=30, letter_spacing=1.5, color=TITLE),
    rule(".column, .name, .school", font_family="'Songti TC', 'Songti SC', 'Noto Serif TC', STSong, 'PingFang SC'"),
    rule(".column", font_size=19),
    rule(".name", font_size=10.5, color=INK + "e6"),
    rule(".school", font_size=15),
]


@dataclass(frozen=True)
class Length:
    """One of the two lengths of the scroll: the millimetre it starts at, and where its paper stands."""

    start: float
    top: float
    left: float

    def place(self, along, down):
        """A place on the scroll, in millimetres from its right end and its top, in the units of this paper."""
        return np.stack([WIDTH - 64 - self.left - (along - self.start) * SCALE, down * SCALE], axis=-1)


UPPER, LOWER = Length(0, 206, 0), Length(7 * SLOT, 858, 250)


def read(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8", newline="") as rows:
        return list(csv.DictReader(rows))


def wrapped(degrees):
    """An angle brought to between -180 and 180."""
    return (degrees + 180) % 360 - 180


class Map:
    """A map of the sky by the hour: a plain cylinder, right ascension growing to the left as the scroll reads."""

    def __init__(self, entry: dict):
        self.slot = (int(entry["map"]) - 1) * SLOT
        self.length = UPPER if self.slot < LOWER.start else LOWER
        self.right_ascension, self.declination, self.column = float(entry["ra"]), float(entry["dec"]), entry["column"]

    def places(self, sky):
        return self.length.place(
            self.slot + MAP_WIDTH / 2 + wrapped(sky[:, 0] - self.right_ascension) / RIGHT_ASCENSION,
            SCROLL_HEIGHT / 2 + (self.declination - sky[:, 1]) / DECLINATION)


class Disc:
    """The map of the stars round the pole, each by its distance from the middle and the way it lies from there."""

    length = LOWER

    def places(self, sky):
        radius = (DISC_DECLINATION - sky[:, 1]) / POLAR_DISTANCE
        angle = np.radians(DISC_TURN * (sky[:, 0] - 278))
        return LOWER.place(DISC - radius * np.cos(angle), SCROLL_HEIGHT / 2 + radius * np.sin(angle))


def sheet_of(sky, maps: list[Map], disc: Disc) -> Map | Disc | None:
    """Where an asterism is drawn whole: the disc, the map of its twelfth of the sky, or nowhere if too far south."""
    declination = sky[:, 1].mean()
    if declination < -45:
        return None
    if declination >= 50:
        return disc
    around = np.radians(sky[:, 0])
    middle = math.degrees(math.atan2(np.sin(around).sum(), np.cos(around).sum()))
    return maps[round(wrapped(middle - 308) / 30) % 12]


def draw_stars(pen: Graphics, places, school: str, radius: float = 3.3):
    """Dots of one size, each ringed in ink inside its edge."""
    pen.fill(PIGMENTS[school])
    if school == "H":                   # the red haze has no ring
        pen.no_stroke()
    else:
        pen.stroke(INK)
        pen.stroke_weight(1.1)
        radius -= 0.55
    pen.instances(shapes.circle(radius=radius), places)


def vertical(words: str, classes: str, x: float, y: float):
    return text(words, classes=classes, writing_mode="vertical-rl", position="absolute", left=x, top=y)


def paper(length: Length, maps: list[Map], figures: list):
    """One length of the scroll: its paper, the calendar texts, and the asterisms whose maps are on it."""
    width, height = WIDTH - length.left, SCROLL_HEIGHT * SCALE
    chart, names = Graphics(width, height), []
    for name, school, lines, sheet in figures:
        if sheet.length is not length:
            continue
        lines = [sheet.places(line) for line in lines]
        chart.no_fill()
        chart.stroke(INK + "d9")
        chart.stroke_weight(0.9)
        for line in lines:
            chart.path(Path.polygon(line, closed=False))
        draw_stars(chart, np.concatenate(lines), school)
        x, y = lines[0][0]
        names.append(vertical(name, "name", x + 5, y + 4))
    columns = []
    for hour in maps:
        if hour.length is length:
            x, y = length.place(hour.slot + MAP_WIDTH + 8, 14)
            columns.append(vertical(hour.column, "column", x - 12, y))
    noise = functools.partial(fills.turbulence, type="fractalNoise", num_octaves=3, seed=int(length.top))
    return box(
        columns, image(chart, position="absolute", inset=0), names,
        position="absolute", left=length.left, top=length.top, width=width, height=height, color=INK, overflow="hidden",
        box_shadow=Shadow(0, 10, 24, color="#0000008c"),
        background_blend_mode=["normal", "multiply", "normal"], background=[
            LINING,
            noise(*FIBRES, base_frequency=(0.032, 0.2)),
            noise(*WEAR, base_frequency=0.003)])


def key():
    """The three schools, on a slip of the same paper so that the black dots and the white read as on the scroll."""
    def dot(school):
        return canvas(lambda pen: draw_stars(pen, [(6, 6)], school, radius=5.5), width=12, height=12)

    return box(
        (row(dot(school), text(name, classes="school") if name else box(), text(reading), gap=10, align_items="center")
         for school, name, reading in SCHOOLS),
        position="absolute", left=40, top=1010, width=180, height=170, padding=18, gap=14, background=PAPER, color=INK)


@sketch(size=(WIDTH, HEIGHT), capture_at=0.05, tags=("data", "astronomy"))
class DunhuangStarChart:
    def setup(self):
        stars = np.array([(float(star["ra"]), float(star["dec"])) for star in read("stars.csv")])
        maps, disc = [Map(entry) for entry in read("maps.csv")], Disc()
        figures = []
        for asterism in read("asterisms.csv"):
            if not asterism["line"]:
                continue                        # a cloud among the stars, with no star of its own
            lines = [stars[[int(star) for star in line.split()]] for line in asterism["line"].split("|")]
            sheet = sheet_of(np.concatenate(lines), maps, disc)
            if sheet:
                figures.append((asterism["name"], asterism["school"], lines, sheet))
        return box(
            box(text("THE DUNHUANG STAR CHART", classes="title"),
                text("British Library Or.8210/S.3326 · Tang, +649–684 · ink and colour on paper, 2,100 × 244 mm · "
                     "read right to left, maps 1–7 above, 8–12 and the circumpolar disc below"),
                position="absolute", left=64, top=64, gap=10),
            paper(UPPER, maps, figures), paper(LOWER, maps, figures), key(),
            text("1,460 stars of Chen Zhuo's catalogue placed at the epoch +700 through the chart's own projection: "
                 "4.56° of right ascension and 5.28° of declination to the centimetre, the disc 5.10° to the "
                 "centimetre about a centre 2.4° off the pole", position="absolute", left=64, top=1500),
            stylesheet=STYLESHEET)
