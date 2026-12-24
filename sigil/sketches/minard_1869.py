"""Minard's map of 1869, the French army's Russian campaign of 1812 as a band as wide as its men, run as time.

A lithograph lies on a dark board. A buff band grows east from the Niemen
day by day, and each strength is written across it once it has passed. It
waits five weeks at Moscow, and comes back black and thin, while the cold of
the retreat is drawn beneath it, each reading hung from the band by a line
that drops on the day it was taken. The date and the army's number run in
the corner, and a ring marks the Berezina with what the crossing cost. The
sheet then stands whole, fades to its printed part, and begins again.

Beside this file, `march.csv` holds the strength each part of the army
carried on from each place, `temperatures.csv` the readings in degrees
Réaumur, `rivers.csv`, `cities.csv` with how far each name stands from its
place, and `legend.csv`. All of these are Minard's but the `day` columns,
counted from 24 June 1812, which are the campaign's own dates where the sheet
gives none.

EDIT THESE FIRST
  CAMPAIGN — which day of the campaign is shown at each second of the loop.
  MEN — how many units wide a man is.
  ADVANCE, RETREAT, PAPER, INK — the two bands, the sheet and what is printed on it.
"""

import csv
import datetime
import math
import pathlib
from bisect import bisect_right
from itertools import groupby, pairwise

import numpy as np

from sigil import Path, fills, motion, sketch
from sigil.elements import Shadow, box, radial_gradient, rule, text
from sigil.signals import computed, signal

WIDTH, HEIGHT = 2560, 1240
DATA = pathlib.Path(__file__).with_suffix("")

BOARD, INK, HAIRLINE = "#2b241d", "#201a14", "#5b4c3a"
ADVANCE, RETREAT = "#d6b27c", "#17120e"
PAPER = "#e0d3b7", "#f2e5c9"            # its tooth runs between these two
MOTTLE = "#dddddd", "#f8f8f8"           # slow blotches of age, which the paper is multiplied by
BROWNING = radial_gradient(("#ffffff", "873px"), ("#d9c2a0", "1587px"), shape="circle")
PLATE = "#f5eee1"                       # where the stone was inked, a breath darker

MEN = 4.2 / 10_000
CAMPAIGN = motion.keyframes([(0, -1.5), (1.5, 0), (13.5, 82), (16, 117), (30, 173)])
FADE, LOOP = 36.8, 38
BEREZINA = 155
MAIN_COLUMN = "advance trunk", "retreat east", "retreat west"

DIDONE, ROUND_HAND = "Didot, 'Bodoni 72', Baskerville, serif", "'Snell Roundhand', 'Apple Chancery', Baskerville, serif"
STYLESHEET = [
    rule(":root", background=BOARD, color=INK, font_family=DIDONE, font_style="italic", font_size=17),
    rule(".title", font_style="normal", font_size=38, letter_spacing=0.6),
    rule(".byline", font_size=20),
    rule(".numeral", font_style="normal", font_size=19, letter_spacing=0.4),
    rule(".reading", font_style="normal", font_size=16),
    rule(".place, .river, .note", font_family=ROUND_HAND, font_style="normal"),
    rule(".place", font_size=23),
    rule(".river", font_size=19, color=HAIRLINE),
    rule(".note", font_size=30),
    rule(".capital", font_style="normal", font_size=28, letter_spacing=7),
    rule(".imprint", font_size=13, color=HAIRLINE),
    rule(".date", font_size=34),
    rule(".count", font_style="normal", font_size=24, letter_spacing=1),
]
MONTHS = {6: "Juin", 7: "Juillet", 8: "Août", 9: "7bre", 10: "8bre", 11: "9bre", 12: "Xbre"}


def read(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8", newline="") as rows:
        return list(csv.DictReader(rows))


def place(row: dict) -> tuple[float, float]:
    """Where a longitude and a latitude lie on the sheet, stretched a little from north to south."""
    return across(float(row["lon"])), down(float(row["lat"]))


def across(longitude: float) -> float:
    return 150 + (longitude - 23.6) * 160


def down(latitude: float) -> float:
    return 300 + (56 - latitude) * 232


def cold(reaumur: float) -> float:
    """How far down the graph a temperature stands."""
    return 942 - reaumur * 6.6


def french(men: int) -> str:
    return f"{men:,}".replace(",", ".")


def dated(day: float) -> str:
    """A day of the campaign as Minard writes his dates."""
    date = datetime.date(1812, 6, 24) + datetime.timedelta(days=max(0, math.floor(day)))
    return f"{date.day} {MONTHS[date.month]} 1812"


def label(words, x: float, y: float, classes: str | None = None, **declared):
    return text(words, classes=classes, position="absolute", left=x, top=y, **declared)


def centred(words, x: float, y: float, classes: str, **declared):
    return label(words, x, y, classes, translate_x="-50%", translate_y="-50%", **declared)


def line(path: Path, width: float, ink: str = HAIRLINE, **declared):
    """A line on the sheet. Its `stroke_end` is how much of it is drawn."""
    return box(position="absolute", inset=0, border_shape=lambda *_: path, stroke=ink, stroke_width=width, **declared)


def sheet_edge() -> Path:
    """The paper's edge, torn and not cut: a rectangle whose sides wander a few units in and out."""
    corners = np.array([(14, 14), (WIDTH - 14, 14), (WIDTH - 14, HEIGHT - 14), (14, HEIGHT - 14)], float)
    points = []
    for start, end in zip(corners, np.roll(corners, -1, axis=0)):
        side = end - start
        length = np.hypot(*side)
        for share in np.arange(0, 1, 7 / length):
            step = len(points)
            wander = motion.random(step, -2.2, 2.2, seed=1869) + 1.6 * math.sin(step * 0.07) + 2.5
            points.append(start + side * share + np.array([-side[1], side[0]]) / length * wander)
    return Path.polygon(points)


def river(points: list) -> Path:
    """A smooth line drawn towards each point in turn and through the middle between it and the next."""
    course = Path()
    course.move_to(*points[0])
    for (x, y), (next_x, next_y) in pairwise(points[1:]):
        course.quadratic_curve_to(x, y, (x + next_x) / 2, (y + next_y) / 2)
    course.line_to(*points[-1])
    return course


def paper():
    edge = sheet_edge()
    return [
        box(position="absolute", inset=0, border_shape=lambda *_: edge, box_shadow=Shadow(0, 6, 28, color="#0000008c"),
            background_blend_mode=["multiply", "multiply", "normal"], background=[
                BROWNING,
                fills.turbulence(*MOTTLE, type="fractalNoise", base_frequency=0.004, num_octaves=3, seed=12),
                fills.turbulence(*PAPER, type="fractalNoise", base_frequency=0.06, num_octaves=2)]),
        box(position="absolute", inset=40, background=PLATE, mix_blend_mode="multiply"),
    ]


def heading():
    return box(
        text("Carte Figurative des pertes successives en hommes de l'Armée Française dans la campagne de Russie "
             "1812–1813.", classes="title"),
        text("Dressée par M. Minard, Inspecteur Général des Ponts et Chaussées en retraite.          "
             "Paris, le 20 Novembre 1869.", classes="byline"),
        box((text(row["text"]) for row in read("legend.csv")), align_items="center", gap=2, margin_top=6),
        position="absolute", left=0, top=72, width=WIDTH, align_items="center", gap=6)


def rivers():
    for name, rows in groupby(read("rivers.csv"), key=lambda row: row["river"]):
        points = [place(row) for row in rows]
        x, y = points[-1]
        yield line(river(points), 1.2)
        yield label(name, x - 70, y + 4, "river")


def cities():
    for row in read("cities.csv"):
        x, y = place(row)
        moscow = row["name"] == "Moscou"
        yield label(row["name"].upper() if moscow else row["name"], x + float(row["dx"]), y + float(row["dy"]),
                    "capital" if moscow else "place")


def scale_of_leagues():
    x, y = across(34.9), down(54.05)
    yield label("Lieues communes de France (Carte de M. de Fezensac)", x, y - 30, font_size=15)
    yield line(Path.line(x, y, x + 300, y), 1.2, INK)
    for leagues in (0, 5, 10, 15, 20, 25, 50):
        tick = x + leagues * 6
        yield line(Path.line(tick, y - 7, tick, y), 1, INK)
        yield centred(str(leagues), tick, y + 12, "reading", font_size=12)


def graph_rules():
    left, right = across(24.4), across(38)
    yield label("TABLEAU GRAPHIQUE de la température en degrés du thermomètre de Réaumur au dessous de zéro.",
                across(26.2), cold(0) - 62, font_size=19)
    for degrees in range(0, 31, 5):
        y = cold(-degrees)
        yield line(Path.line(left, y, right, y), 0.5 if degrees % 10 else 0.9)
        yield label({0: "Zéro", 30: "-30 degrés"}.get(degrees, f"-{degrees}"), right + 10, y - 9, "reading",
                    font_size=14)


def printed():
    """Everything that stands still, a little soft, as ink that sat a moment in the paper before it dried."""
    return box(
        box(position="absolute", inset=40, stroke=INK, stroke_width=2.6),
        box(position="absolute", inset=50, stroke=INK, stroke_width=0.8),
        heading(), rivers(), cities(), scale_of_leagues(), graph_rules(),
        label("Les Cosaques passent au galop\nle Niémen gelé.", 74, cold(-21), font_size=15),
        label("Autog. par Regnier, 8. Pas. Sᵗᵉ Marie Sᵗ Gᵃᵉᵐ à Paris.", 60, HEIGHT - 42, "imprint"),
        label("Imp. Lith. Regnier et Dourdet", WIDTH - 250, HEIGHT - 42, "imprint"),
        position="absolute", inset=0, blur=0.45)


@sketch(size=(WIDTH, HEIGHT), capture_at=33, duration=LOOP, tags=("data", "history"))
class Minard1869:
    def setup(self):
        self.seconds = signal(0.0)
        self.day = computed(lambda: CAMPAIGN(self.seconds()))
        march = [(name, list(rows)) for name, rows in groupby(read("march.csv"), key=lambda row: row["group"])]
        main = [row for name, rows in march if name in MAIN_COLUMN for row in rows]
        return box(
            paper(), printed(),
            box([self.band(name, rows) for name, rows in march],
                [self.strengths(name, rows) for name, rows in march],
                self.thermometer([place(row) for row in main if row["group"] != "advance trunk"]),
                self.berezina(), self.almanac(main),
                position="absolute", inset=0,
                opacity=computed(lambda: 1 - motion.clamp((self.seconds() - FADE) / (LOOP - FADE)))),
            stylesheet=STYLESHEET)

    def update(self):
        self.seconds.set(self.context.clock.time % LOOP)

    def between(self, start: float, stop: float):
        """How much of the time from one day to another has passed, from 0 to 1."""
        return computed(lambda: motion.clamp((self.day() - start) / max(stop - start, 0.01)))

    def legs(self, points: list, days: list, widths: list, ink: str):
        """A line through some points, drawn leg by leg between the days they are reached, each leg as wide as is said.

        A leg sets out one unit before its first point, along the leg before
        it, so that the pen turns the corner between them.
        """
        for index, (start, end) in enumerate(pairwise(points)):
            corner = [start, end]
            if index:
                x, y = points[index - 1]
                length = math.dist((x, y), start)
                corner.insert(0, (start[0] - (start[0] - x) / length, start[1] - (start[1] - y) / length))
            yield line(Path.polygon(corner, closed=False), widths[index], ink, stroke_linejoin="miter",
                       stroke_miterlimit=1.6, stroke_end=self.between(days[index], days[index + 1]))

    def band(self, name: str, rows: list[dict]):
        """One part of the army, as wide on every leg as the men it carried on from the place the leg begins at."""
        return self.legs([place(row) for row in rows], [float(row["day"]) for row in rows],
                         [int(row["men"]) * MEN for row in rows], RETREAT if name.startswith("retreat") else ADVANCE)

    def strengths(self, name: str, rows: list[dict]):
        """The men written across the middle of a leg, and just below the band where it is black."""
        written = None
        for row, following in pairwise(rows):
            men = int(row["men"])
            if men == written:
                continue
            written = men
            (x, y), (end_x, end_y) = place(row), place(following)
            turn = math.degrees(math.atan2(end_y - y, end_x - x)) - 90
            turn += 180 if turn < -90 else -180 if turn > 90 else 0
            words = french(men)
            below = men * MEN / 2 + 6.5 * len(words) + 6 if name.startswith("retreat") else 0
            passed = (float(row["day"]) + float(following["day"])) / 2
            yield centred(words, (x + end_x) / 2, (y + end_y) / 2 + below, "numeral", rotate=f"{turn}deg",
                          opacity=self.between(passed, passed + 2))

    def thermometer(self, retreat: list):
        """The curve as the readings come in, each hung from the retreat. A reading at zero stands above the line."""
        readings, west_to_east = read("temperatures.csv"), np.array(retreat[::-1])
        points, days = [], []
        for row in readings:
            x, y, day = across(float(row["lon"])), cold(float(row["reaumur"])), float(row["day"])
            points.append((x, y))
            days.append(day)
            hung_from = np.interp(x, *west_to_east.T)
            yield line(Path.line(x, hung_from, x, y), 0.9, stroke_end=self.between(day - 1, day + 2))
            yield label(row["label"], *((x - 118, y - 24) if row["reaumur"] == "0" else (x + 7, y + 7)), "reading",
                        opacity=self.between(day + 1, day + 3))
        yield self.legs(points, days, [2.4] * len(points), INK)

    def berezina(self):
        """A ring round the crossing and, beside it, what it cost."""
        x, y = across(28.42), down(54.24)
        note_x, note_y = across(30.9), down(53.98)
        return box(
            line(Path.ellipse(x, y, 58, 46.4), 1.2, INK),
            line(Path.line(x + 56, y + 22, note_x - 12, note_y + 26), 0.9, INK),
            box(text("Passage de la Bérézina", classes="note"),
                text("du 26 au 28 9bre 1812", classes="numeral", font_size=16),
                text("50.000 hommes y arrivent, 28.000 la passent."),
                position="absolute", left=note_x, top=note_y, gap=2),
            position="absolute", inset=0, opacity=self.between(BEREZINA, BEREZINA + 3))

    def almanac(self, main: list[dict]):
        """The running date, and the men at the head of the army on it."""
        days, men = [float(row["day"]) for row in main], [int(row["men"]) for row in main]
        head = computed(lambda: men[max(bisect_right(days, self.day()) - 1, 0)])
        return [label(computed(lambda: dated(self.day())), 80, 150, "date"),
                label(computed(lambda: f"{french(head())} hommes"), 80, 196, "count")]
