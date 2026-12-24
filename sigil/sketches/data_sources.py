"""One dataset of cities answers three questions, each drawn by the same bars.

The rows are read as they stand, summed by country, and narrowed to the
coast. Each answer is measured against its own largest value, and its
first row is the lit one. The rows are kept in this file as CSV; both
queries are SQL over a table filled from them, held in memory by the
`sqlite3` of Python's standard library.

EDIT THESE FIRST
  CITIES — the rows, as a CSV file would hold them.
  BY_COUNTRY, COASTAL — the two questions asked in SQL.
"""

import csv
import sqlite3
from contextlib import closing

from sigil import kit, sketch
from sigil.elements import Tree, row, rule, text

CITIES = """\
city,country,population,coastal,founded
Antwerp,Belgium,530000,true,1200-01-01
Ghent,Belgium,265000,false,0650-01-01
Bruges,Belgium,118000,true,0840-01-01
Rotterdam,Netherlands,655000,true,1270-01-01
Utrecht,Netherlands,360000,false,0047-01-01
Groningen,Netherlands,235000,false,1040-01-01
Hamburg,Germany,1850000,true,0808-01-01
Bremen,Germany,570000,true,0787-01-01
Leipzig,Germany,600000,false,1015-01-01
Aarhus,Denmark,285000,true,0770-01-01
Odense,Denmark,180000,false,0988-01-01
Bergen,Norway,285000,true,1070-01-01
"""
BY_COUNTRY = "SELECT country, SUM(population) AS total FROM cities GROUP BY country ORDER BY total DESC"
COASTAL = "SELECT city, population FROM cities WHERE coastal = 'true' ORDER BY population DESC LIMIT 6"

FIGURE = kit.PALETTE.figure
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".comparison", gap=24),
    rule(".well", height=290, padding=14, gap=4),
    rule(".track", width=112, background=FIGURE + "40"),
    rule(".readout", font_size=11, letter_spacing=0.5, color=FIGURE),
]


def answer(rows):
    """A bar for each `(name, value)` against the largest of them, the first lit and the rest quiet."""
    largest = max(value for _, value in rows)
    return [
        row(
            text(name, classes="caption", width=96, **({} if index else {"color": FIGURE})),
            kit.meter(value / largest, bar=FIGURE + "80" if index else FIGURE),
            text(f"{value:.0f}", classes="readout"),
            gap=10, align_items="center",
        )
        for index, (name, value) in enumerate(rows)
    ]


@sketch(size=(1100, 640), capture_at=0.05)
class DataSources:
    def setup(self):
        cities = list(csv.DictReader(CITIES.splitlines()))
        with closing(sqlite3.connect(":memory:")) as store:
            store.execute("CREATE TABLE cities (city TEXT, country TEXT, population REAL, coastal TEXT, founded TEXT)")
            store.executemany("INSERT INTO cities VALUES (:city, :country, :population, :coastal, :founded)", cities)
            answers = [
                ("READ EVERY CITY", "csv.DictReader(CITIES)", "The rows as they stand, in the order they are written.",
                 [(each["city"], float(each["population"])) for each in cities]),
                ("TOTAL BY COUNTRY", "sqlite3 · GROUP BY country",
                 "SUM(population), ordered from the largest country total.", store.execute(BY_COUNTRY).fetchall()),
                ("ONLY COASTAL CITIES", "sqlite3 · WHERE coastal",
                 "The six largest coastal cities selected from the same table.", store.execute(COASTAL).fetchall()),
            ]
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET, font_family="system-ui")
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(answer(rows)), label=title, code=source, caption=note)
                for title, source, note, rows in answers
            ),
            kit.section(
                "WHERE THE ROWS ARE",
                row(
                    text("CITIES\nTwelve rows of CSV, written in the sketch", width=324),
                    text("csv.DictReader\nEach row by the names of its columns", width=324),
                    text("sqlite3.connect(\":memory:\")\nOne table, asked twice", width=308),
                    classes="readout", gap=32,
                ),
                note="Nothing is read from a file", gap=28,
            ),
            title="One dataset, three questions",
            subtitle="Read the cities, aggregate their countries, then select the coast. "
                     "All three answers use the same rows and one function that draws bars.",
            footer="Bar lengths are normalized within each result. "
                   "Country totals and individual city populations use different scales.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
