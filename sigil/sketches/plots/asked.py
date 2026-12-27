"""The table itself, every row and every measure, and what it is asked, in SQL and in Python, with one function to draw all the answers."""

import csv
import sqlite3
from contextlib import closing
from typing import Callable, NamedTuple

from sigil import Graphics, kit, scales
from sigil.elements import Element, canvas, span, text
from sigil.plot import axis, bars, dots, label, plot, rules

from plots.worlds import ASH, FAINT, FILE, FOLLOWED, INK, PAPER, RULE, WARM, WORLDS, family, ink, tens

RAW = FILE.read_text(encoding="utf-8")
HOLES = list(csv.DictReader(RAW.splitlines()))  # as the csv module has them: all is text, and what is missing is a text with nothing in it

ROW = 16                                        # units from one row to the next
# What a column is called, what it is measured in, where it stands, and what it says of a row. One of numbers stands on its decimal points.
WORDS = [("Body", 0, "body"), ("Goes round", 78, "about"), ("Found by", 926, "by")]
COLUMNS = [
    ("Distance", "km", 254, lambda row: f"{row['distance_km']:,.0f}"), ("Goes round in", "days", 340, lambda row: f"{row['period_d']:,.10g}"),
    ("Radius", "km", 462, lambda row: f"{row['radius_km']:,.10g}"), ("Mass", "kg", 532, lambda row: tens(row["mass_kg"])),
    ("Density", "g/cm³", 664, lambda row: f"{row['density']:.2f}"), ("Turns in", "days", 740, lambda row: f"{row['turn_d']:,.10g}"),
    ("Temperature", "°C", 846, lambda row: f"{row['temperature_c']:g}"), ("Found", "", 900, lambda row: f"{row['found']:.0f}"),
]
KEYS = dict(zip((name for name, *_ in COLUMNS), ("distance_km", "period_d", "radius_km", "mass_kg", "density", "turn_d", "temperature_c", "found")))


def ledger(pen: Graphics):
    """All of the table. The kit's own ranges its figures at the right, so numbers of many lengths are set here, on their decimal points."""
    pen.text_style(font_size=10.5, font_variant_numeric="tabular-nums")
    pen.no_stroke()
    pen.fill(ASH)
    for name, x, _ in WORDS:
        pen.text_align("left", "alphabetic")
        pen.text(name, x, 22)
    for name, unit, x, _ in COLUMNS:
        pen.text_align("right", "alphabetic")
        pen.text(name, x + (30 if name == "Mass" else 6), 10 if unit else 22)
        pen.text(unit, x + (30 if name == "Mass" else 6), 22)
    for place, row in enumerate(WORLDS):
        foot = 28 + ROW * (place + 1) - 4.5
        first = place == 0 or WORLDS[place - 1]["about"] != row["about"]
        pen.stroke(INK if first else RULE)
        pen.stroke_width(1)
        pen.line(0, foot - 11, pen.width, foot - 11)
        pen.no_stroke()
        pen.fill(ink(row))
        pen.text_style(font_weight=700 if row["body"] == FOLLOWED else 400)
        for _, x, key in WORDS:
            pen.text_align("left", "alphabetic")
            pen.text(row[key] or "–", x, foot)
        for name, _, x, write in COLUMNS:
            whole, point, rest = ("–", "", "") if row[KEYS[name]] is None else write(row).replace("-", "−").partition(".")
            pen.text_align("right", "alphabetic")
            pen.text(whole, x, foot)
            pen.text_align("left", "alphabetic")
            pen.text(point + rest, x, foot)


class Question(NamedTuple):
    asks: str
    query: str
    python: Callable
    says: str
    most: float
    ticks: tuple
    form: str = ",.0f"
    unit: str = " km"
    beside: Callable = lambda: ""               # words after the number, from what else a row holds


def largest(rows: list) -> dict:
    return max(rows, key=lambda row: row["radius_km"])


QUESTIONS = [
    Question("As it stands", "SELECT body, radius_km FROM worlds LIMIT 9",
             lambda: [(row["body"], row["radius_km"]) for row in WORLDS[:9]],
             "The first nine, in the order they are written.", 90_000, (0, 40_000)),
    Question("Summed", "SELECT about, max(mass_kg) / sum(mass_kg) AS share, count(mass_kg), count(*) FROM worlds GROUP BY about ORDER BY share DESC, about",
             lambda: sorted(((about, max(masses) / sum(masses), len(masses), len(family(about))) for about in {row["about"] for row in WORLDS} for masses in [[row["mass_kg"] for row in family(about) if row["mass_kg"]]]), key=lambda one: (-one[1], one[0])),
             "Of what this table weighs round each, how much is in the heaviest. Round Saturn that is Titan. A hollow bar is of a sum with a hole in it.", 1.9, (0, 0.5, 1), ".0%", "",
             lambda weighed, bodies: f", {weighed} of {bodies} weighed"),
    Question("Narrowed", "SELECT body, radius_km FROM worlds WHERE found < 1700 ORDER BY radius_km DESC",
             lambda: [(row["body"], row["radius_km"]) for row in sorted(WORLDS, key=lambda row: -row["radius_km"]) if row["found"] and row["found"] < 1700],
             "The first century with a telescope. On one scale with the next.", 3300, (0, 1000, 2000)),
    Question("Ranked", "SELECT body, radius_km FROM (SELECT *, rank() OVER (PARTITION BY about ORDER BY radius_km DESC) AS place FROM worlds) WHERE place = 1 AND about <> 'Sun' ORDER BY radius_km DESC",
             lambda: sorted(((row["body"], row["radius_km"]) for about in {row["about"] for row in WORLDS} - {"Sun"} for row in [largest(family(about))]), key=lambda one: -one[1]),
             "The largest round each planet. Titan is the first of ten.", 3300, (0, 1000, 2000)),
]


def answer(rows: list[tuple], question: Question) -> Element:
    """Any answer of names with a number each, as bars across with the number at the end, the first of them topmost.

    Where a row counts what it was summed from and what there was to sum, and they differ, its bar is hollow.
    """
    holed = [row for row in rows if len(row) > 2 and row[2] < row[3]]

    def hollow(pen: Graphics, field):
        pen.stroke(INK)
        pen.fill(PAPER)
        for name, value, *_ in holed:
            (end, middle), high = field.at(value, name), field.y.bandwidth
            pen.rect(field.x(0) + 0.5, middle - high / 2 + 0.5, end - field.x(0) - 1, high - 1)

    marked = lambda one: WARM if one[0] == (FOLLOWED if question.unit else "Saturn") else INK
    return plot(axis("x", ticks=question.ticks, tick_format=question.form, line=False, tick_size=0), rules(x=question.ticks, stroke=RULE), axis("y", ticks=[row[0] for row in rows], line=False, tick_size=0, margin=54),
                bars(rows, x=1, y=0, fill=marked), hollow, [label(format(value, question.form) + question.beside(*rest), value, name, text_align="left", offset=(3, 0), color=marked((name, value)), background=PAPER, padding=(0, 2)) for name, value, *rest in rows],
                x=(0, question.most), y=scales.band([row[0] for row in rows][::-1], padding=0.22), height=176, font_size=10)


def unread() -> Element:
    """The rows as the csv module has them, handed to a plot: a scale of names each way, and no word of it. The first layer decides their order."""
    ends = lambda key: tuple(HOLES[place][key] for place in (0, 21, 42))
    return plot(dots(HOLES, x="distance_km", y="radius_km", radius=2, fill=FAINT), axis("x", ticks=ends("distance_km"), line=False), axis("y", ticks=ends("radius_km"), line=False), height=128, color=ASH, font_size=9.5)


def stage(time) -> list[Element]:
    names = list(HOLES[0])
    with closing(sqlite3.connect(":memory:")) as store:
        store.execute(f"CREATE TABLE worlds ({', '.join(names)}, density)")
        store.executemany(f"INSERT INTO worlds VALUES ({', '.join('?' * (len(names) + 1))})", [[row[name] for name in (*names, "density")] for row in WORLDS])
        store.execute(f"CREATE TABLE as_read ({', '.join(f'{name} NUMERIC' for name in names)})")
        store.executemany(f"INSERT INTO as_read VALUES ({', '.join('?' * len(names))})", [list(row.values()) for row in HOLES])
        answers = [store.execute(question.query).fetchall() for question in QUESTIONS]
        true, false = (store.execute(f"SELECT avg(temperature_c), max(temperature_c) FROM {name}").fetchone() for name in ("worlds", "as_read"))
        refused = "SELECT colour FROM worlds"
        try:
            store.execute(refused)
            error = ""
        except sqlite3.Error as raised:
            error = str(raised)

    def both(question: Question, rows: list) -> Element:
        same = [tuple(row) for row in rows] == question.python()
        return kit.figure(answer(rows, question), text(question.query, classes=["code", "made"]), text(kit.source(question.python), classes=["code", "made", "wrong"]),
                          text(f"Both ways, the same {len(rows)} rows." if same else "The two do not agree.", classes="label"), label=question.asks, caption=question.says)

    lines = RAW.splitlines()
    shown = [lines[0], *(line for line in lines if line.split(",")[0] in (FOLLOWED, "Hyperion"))]
    known = sum(row["temperature_c"] is not None for row in WORLDS)
    degrees = lambda value: f"{value:.1f} °C".replace("-", "−")
    return [
        kit.columns(
            kit.section(f"The table, all {len(WORLDS)} rows of it", canvas(ledger, height=30 + ROW * len(WORLDS)), note="From the Jet Propulsion Laboratory and NASA's fact sheets. A dash is a figure that it does not hold.", code="worlds.csv"),
            kit.columns(
                kit.section("As it is kept", kit.listing(*(line.replace(",", ",\u200b") for line in shown), marked=FOLLOWED, font_size=10.5, white_space="pre-wrap"),
                            text("csv.DictReader gives every cell as text, and a hole as a text with nothing in it. Each is made a number, or None, as it is read.", classes="caption"), code="csv.DictReader(lines)"),
                kit.section("A hole is not a nought", kit.table([
                    ("None", degrees(true[0]), degrees(true[1])), ("''", text(span(degrees(false[0]), text_decoration="line-through")), text(span(f"{false[1]!r}, a text", text_decoration="line-through")))],
                    heads=("a hole is kept as", "the mean", "the most")),
                    text(f"{known} of {len(WORLDS)} rows have a temperature. A text counts as nought in a mean, and as more than any number in a most, and SQLite says nothing of it.", classes="caption"), code="avg(temperature_c), max(temperature_c)"),
                kit.section("A question it cannot answer", text(refused, classes=["code", "made"]), text(error, font_size=22, font_weight=500, letter_spacing="-0.02em", line_height=1.1),
                            text("What went wrong stands where the answer would have.", classes="caption")),
                kit.section("A number that is still a text", unread(), text("Radius against distance, straight from csv. Every cell is taken for a name, and the names stand evenly in the order of the file. A perfect line, and it means nothing.", classes="caption"), code="dots(HOLES, …)"),
                spans=(12, 12, 12, 12)), spans=(9, 3)),
        kit.section("What it is asked", kit.comparison(*(both(question, rows) for question, rows in zip(QUESTIONS, answers))), note="In SQL, in Python under it, and drawn by one function.", code='sqlite3.connect(":memory:")'),
    ]
