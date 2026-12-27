"""The page: ten pieces of the kit on a measure of 58 units, set in as many columns as it is told.

The measure divides into one to six columns with two units always between them, because 58 and 2 more is 60. What stands where in
each division is drawn in PLANS, a letter for a piece, and everything else about a division follows from its letters: how many
columns a piece takes, how large the figure is set, how wide the picture beside the readings is.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from typing import Any

from sigil import kit, plot
from sigil.elements import Element, box, canvas, grid, row, rule, text
from sigil.signals import Readable, access, computed
from sigil.text import hyphenate, layout
from . import lakes
from .lakes import FULL, HELD, HOLDS, MONDAYS, NONE, SHARE, TOTAL, WEEKS, day, grouped, percent, share

MEASURE, BETWEEN = 58, 2

#: What stands where, a row of letters for a row of the page. A row with a star takes the height that the others leave.
PLANS = {
    1: "A B C* D E F G H I J",
    2: "AA CC* BD EI FJ GJ HH",
    3: "AAA BBD CCE* CCG IIJ IIF HHH",
    4: "AAAA BBDD CCCC* EEFG IIJJ HHHH",
    5: "AAAAA BBCCC DDCCC EECCC* IIIFF IIIGG IIIJJ HHHHH",
    6: "AAAAAA BBBDDD BBBFFF CCCCGG CCCCEE* CCCCII CCCCJJ HHHHHH",
}
#: The paragraph in each division: its size, its leading, and how many columns of text it runs in.
SETTINGS = {1: (13, 18, 2), 2: (13, 18, 1), 3: (24, 30, 1), 4: (9, 12, 2), 5: (20, 24, 1), 6: (11, 15, 1)}

LARGEST = 220                    # px a figure is set at, however wide its columns are
TANKS, LOW = 11, 8               # units a tank is high, with its name, and where one column is the whole page
RED = kit.PALETTE.warm
HUNG = [rule(".index", font_size=8, line_height="10px", padding=(0, 1), min_width=10)]      # the number of a piece, small enough for the room between columns


def wide(columns: int) -> int:
    """How many units each column has where there are so many."""
    return (MEASURE + BETWEEN) // columns - BETWEEN


def across(span: int, columns: int) -> int:
    """How many units so many columns take, with what lies between them."""
    return span * (wide(columns) + BETWEEN) - BETWEEN


@cache
def reach(plan: str, letter: str) -> tuple[int, int, int, int]:
    """Where a piece stands in a plan: its first column and row, and how many of each it takes."""
    rows = [row.strip("*") for row in plan.split()]
    down = [place for place, row in enumerate(rows) if letter in row]
    along = rows[down[0]]
    return along.index(letter), along.count(letter), down[0], len(down)


@cache
def fitted(words: str, room: float) -> float:
    """The size at which a figure and its sign fill a room, which no word of the kit or of the type asks for."""
    set_at_100 = layout(words, font_family=kit.SANS, font_weight=700, font_size=100, letter_spacing="-0.03em").width
    return min(LARGEST, (room - 46) / set_at_100 * 100)


@dataclass(frozen=True)
class Language:
    """Everything the page says that is not a number."""

    title: str
    kind: str
    subtitle: str
    of_full: Callable[[int], str]
    weeks: Callable[[int], str]
    all_of_it: str
    lakes: str
    readings: str
    heads: tuple[str, ...]
    months: tuple[str, ...]
    paragraph: str
    events: dict[int, str]
    since: str
    none: str
    names: dict[str, str]
    day: Callable[[int], str]
    whole: str
    decimal: str = "."
    rows: tuple[tuple, ...] = ()          # of the table, where it is not of the regions


_HALF = next(week for week, held in enumerate(SHARE) if week > lakes.LOWEST and held >= 0.5)
_AT = {name: percent(SHARE[week]) for name, week in (("lowest", lakes.LOWEST), ("highest", lakes.HIGHEST))}

ENGLISH = Language(
    title="Storage lakes of Switzerland",
    kind="Weekly level, 2026",
    subtitle="How full they stand, and what each week brings",
    of_full=lambda week: f"of {grouped(FULL)} GWh, on {day(week)}",
    weeks=lambda week: f"Week {week + 1} of {WEEKS}",
    all_of_it="All of it, by region",
    lakes="As wide as it holds",
    readings="GWh",
    heads=("Region", "GWh", "full"),
    months=tuple(month[:3] for month in lakes.MONTHS),
    paragraph=(
        "From May on the snow melts into the lakes behind the dams. In winter, when the rivers bring little, they are drawn down for their "
        f"electricity. Full, they hold {grouped(FULL)} GWh. In 2026 they stood lowest on {day(lakes.LOWEST)}, at {_AT['lowest']}, and highest on "
        f"{day(lakes.HIGHEST)}, at {_AT['highest']}. The week to {day(lakes.GAINED_MOST)} brought {grouped(max(lakes.GAINED))} GWh, more than any "
        f"other, and the week to {day(lakes.LOST_MOST)} took {grouped(-min(lakes.GAINED))}. For {day(WEEKS - 1)} there is no reading yet."),
    events={
        0: "the year opens",
        lakes.LOWEST: "the lowest",
        lakes.GAINED_MOST: "most in a week",
        _HALF: "half full again",
        lakes.HIGHEST: "the highest",
        lakes.LOST_MOST: "most lost",
    },
    since="this week",
    none="no reading",
    names={name: name for name in HOLDS},
    day=day,
    whole="All",
)


def _of_the_year(name: str, now: float | None, before: float | None) -> tuple[str, str, str]:
    """A row of the table of the year, in TWh: a dash for what is not there, and for a change from nought, which is none that can be said."""
    changed = None if now is None or not before else now / before - 1
    given = NONE if now is None else f"{now / 1000:.1f}" if now else "0"
    return tuple(cell.replace(".", ",").replace("-", "\N{MINUS SIGN}") for cell in (hyphenate(name, "de-1996"), given, percent(changed, 1, "+")))


_MONATE = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()


def _tag(week: int) -> str:
    return f"{MONDAYS[week].day}. {_MONATE[MONDAYS[week].month - 1]}"


_POWER, _PUMPED = lakes.YEAR, "Verbrauch der Speicherpumpen"
_BEZNAU, _MUEHLEBERG = lakes.REACTORS["Beznau I"], lakes.REACTORS["Mühleberg"]

#: The same page in German, whose table is of the kinds of power station by their official names, the longest and the least of them.
GERMAN = Language(
    title="Speicherseen der Schweiz",
    kind="Wochenbericht Speicherinhalt, 2026",
    subtitle="Füllungsgrad am Montag um null Uhr",
    of_full=lambda week: f"von {grouped(FULL)} GWh, {_tag(week)}",
    weeks=lambda week: f"Woche {week + 1} von {WEEKS}",
    all_of_it=hyphenate("Gesamtschweizerischer Speicherinhalt", "de-1996"),
    lakes=hyphenate("Speicherkapazität", "de-1996"),
    readings="GWh",
    heads=("Erzeugung in TWh", "2025", "zum Vorjahr"),
    months=tuple(month[:3] for month in _MONATE),
    paragraph=hyphenate(
        "Von Mai an füllt die Schneeschmelze die Speicherseen. Im Winter, wenn die Laufwasserkraftwerke wenig Wasser haben, wird ihr Inhalt zur "
        f"Elektrizitätserzeugung verbraucht. Am {_tag(lakes.LOWEST)} standen sie mit {_AT['lowest'].replace('.', ',')} am tiefsten, am {_tag(lakes.HIGHEST)} mit "
        f"{_AT['highest'].replace('.', ',')} am höchsten. Für den {_tag(WEEKS - 1)} liegt noch kein Messwert vor.", "de-1996"),
    events={
        0: "Jahresbeginn",
        lakes.LOWEST: "Tiefststand",
        lakes.GAINED_MOST: "stärkster Wochenzuwachs",
        _HALF: "wieder halb voll",
        lakes.HIGHEST: "Höchststand",
        lakes.LOST_MOST: "stärkste Wochenabnahme",
    },
    since="seit der Vorwoche",
    none="kein Messwert",
    names={"Valais": "Wallis", "Grisons": "Graubünden", "Ticino": "Tessin", "Elsewhere": "Übrige"},
    day=_tag,
    whole="Alle",
    decimal=",",
    rows=(
        *(_of_the_year(name, *_POWER[name]) for name in ("Laufkraftwerke", "Speicherkraftwerke", "Photovoltaikanlagen")),
        (hyphenate(lakes.LONGEST, "de-1996"), "1,4", "\N{MINUS SIGN}4,6 %"),
        _of_the_year(_PUMPED, *_POWER[_PUMPED]),
        _of_the_year("Kernkraftwerk Beznau I, 2017", _BEZNAU[2017], _BEZNAU[2016]),
        _of_the_year("Kernkraftwerk Mühleberg, 2020", _MUEHLEBERG[2020], _MUEHLEBERG[2019]),
    ),
)

#: The page at half its measure: two columns, of which each is as wide as one of four was, and its paragraph as one of four has it.
NARROW = {2: "AA BC DD EE* IF IG JJ HH"}


def said(week: Any, columns: Any, plan: Any, setting: Any, unit: float, say: Language, look: kit.Palette) -> dict[str, Callable[[], Element]]:
    """The ten pieces by the letters of the plans, each as the call that makes it."""
    def room(letter: str) -> float:
        return unit * across(reach(plan(), letter)[1], columns())

    percentage = computed(lambda: NONE if share(week()) is None else f"{100 * share(week()):.1f}".replace(".", say.decimal))
    size = computed(lambda: fitted("74.6", room("B")))
    of_full, on, count = (computed(lambda told=told: told(week())) for told in (say.of_full, say.day, say.weeks))
    held = {say.names[name]: computed(lambda name=name: grouped(lakes.of(HELD[name], week()))) for name in HOLDS}
    full = [computed(lambda name=name: percent(share(week(), name)).replace(".", say.decimal)) for name in HOLDS]
    all_held = computed(lambda: grouped(lakes.of(TOTAL, week())) + " GWh")

    # A piece takes no value that is not there, so one that draws a share is given nought, and says a dash beside it.
    level = computed(lambda: share(week()) or 0)
    parts = [computed(lambda name=name: (lakes.of(HELD[name], week()) or 0) / FULL) for name in HOLDS]
    now = computed(lambda: week() if week() < len(TOTAL) else None)
    fullest = computed(lambda: None if now() is None else max(HOLDS, key=lambda name: share(week(), name)))
    colors = [computed(lambda name=name: look.warm if fullest() == name else look.figure) for name in HOLDS]
    rows, marked = [*zip(held, held.values(), full)], computed(lambda: fullest() and [*HOLDS].index(fullest()))
    if say.rows:
        rows, marked = say.rows, None

    through = computed(lambda: (week() + 0.5) / WEEKS)
    turn = computed(lambda: f"{360 * through() - 90}deg")
    marks = computed(lambda: [(look.warm if place == week() else look.figure if place < week() else look.sky, lakes.of(SHARE, place) or 0)
                              for place in range(WEEKS)])
    months = [((MONDAYS[week].replace(day=1) - MONDAYS[0]).days / 364 if week else 0, name) for week, name in zip(lakes.FIRSTS, say.months)] + [1]
    # A chart leaves out numbers that would touch and not names, so a narrow one is given one month of three.
    names = computed(lambda: dict([*zip(lakes.FIRSTS, say.months)][::1 if room("C") > 330 else 3]))
    size_of, leading, lines = (computed(lambda place=place: setting()[place]) for place in range(3))
    # The instrument's two halves are parted as the columns are, so that each is of whole columns where the instrument is.
    halved = computed(lambda: across((reach(plan(), "D")[1] + 1) // 2, columns()) * unit if reach(plan(), "D")[1] > 1 else (room("D") - BETWEEN * unit) / 2)
    # The names of the curves stand past their ends, where a chart is wide enough to have room there.
    regions, named = each_region(say, look), computed(lambda: room("C") > 300)
    curves, under = computed(lambda: {say.whole: SHARE, **regions} if named() else SHARE), computed(lambda: () if named() else tuple(regions.values()))
    log = computed(lambda: happened(week(), say))
    picture = canvas(lambda pen: tanks(pen, week(), fullest(), look), width=halved, height=computed(lambda: (LOW if columns() == 1 else TANKS) * unit), font_size=10)
    stretch = {"align_items": "stretch", "flex_grow": 1}
    # In a row of the page that takes what height is left, the rows of the table share it, and its heads take none.
    spread = {"flex_grow": 1, "grid_template_rows": "max-content"}
    return {
        "A": lambda: kit.title_card(say.title, eyebrow=say.kind, subtitle=say.subtitle, notes=[on, count]),
        "B": lambda: kit.numeral(percentage, "%", caption=of_full, font_size=size),
        "C": lambda: kit.chart(curves, under, at=now, y=(0, 1), x_ticks=names, y_ticks=4, y_tick_format=".0%", **stretch),
        "D": lambda: kit.instrument(picture, kit.output(held), picture_label=say.lakes, readings_label=say.readings, gap=BETWEEN * unit),
        "E": lambda: kit.table(rows, heads=say.heads, marked=marked, **spread),
        "F": lambda: kit.meter(parts, say.all_of_it, all_held, bar=colors),
        "G": lambda: row(kit.gauge(level, percentage), kit.dial(turn, ticks=12), gap=14),
        "H": lambda: box(kit.strip(marks), kit.timeline(months, at=through), gap=8),
        "I": lambda: text(say.paragraph, font_size=size_of, line_height=computed(lambda: f"{leading()}px"), column_count=lines, column_gap=BETWEEN * unit),
        "J": lambda: kit.console(log, visible=7, flex_grow=1),
    }


def each_region(say: Language, look: kit.Palette) -> dict[str, Any]:
    """A thin line for each region, by its name."""
    return {say.names[name]: plot.line([(week, held / HOLDS[name]) for week, held in enumerate(HELD[name])], stroke=look.ash, stroke_width=1) for name in HOLDS}


def happened(week: int, say: Language) -> list[Any]:
    """What the year has brought by a week, a line for each thing, and what that week itself did."""
    def line(place: int, number: str, words: str) -> str:
        # Every character of a face of one width takes its place in the line, so the thousands stand one plain space apart.
        return f"{say.day(place):<13}{number.replace(lakes.THIN, chr(0xA0)):>6}  {words}"
    told = [line(place, grouped(TOTAL[place]), words) for place, words in say.events.items() if place <= week]
    if week >= len(TOTAL):
        return [*told, (line(week, NONE, say.none), "fail")]
    gained = lakes.GAINED[week - 1] if week else None
    return [*told, (line(week, ("+" if gained and gained > 0 else "") + grouped(gained), say.since), "warn")]


def tanks(pen, week: int, fullest: str | None, look: kit.Palette):
    """The regions as tanks, each as wide as it holds and as full as it is, so that what is filled is GWh. A light line is its highest."""
    gap, high, x = 4, pen.height - 14, 0.0
    for name, code in zip(HOLDS, ("VS", "GR", "TI", "CH")):
        width, level = (pen.width - 3 * gap) * HOLDS[name] / FULL, share(week, name) or 0
        pen.no_stroke()
        pen.fill(look.rule)
        pen.rect(x, 0, width, high)
        pen.fill(look.warm if name == fullest else look.figure)
        pen.rect(x, high * (1 - level), width, high * level)
        pen.fill(look.background)
        pen.rect(x, high * (1 - max(HELD[name]) / HOLDS[name]), width, 1)
        pen.fill(look.ash)
        pen.text(code, x, pen.height - 1)
        x += width + gap


def report(week: Readable[int], columns: Any, *, unit: float, height: float, say: Language = ENGLISH, plans: dict[int, str] = PLANS,
           settings: dict[int, tuple[int, int, int]] = SETTINGS, look: kit.Palette = kit.PALETTE, **declared: Any) -> tuple[Element, dict[str, Callable[[], Element]]]:
    """The page, and the calls its pieces were made by."""
    many = computed(lambda: access(columns))
    plan, setting = computed(lambda: plans[many()]), computed(lambda: settings[many()])
    pieces = said(week, many, plan, setting, unit, say, look)

    def placed(index: int, letter: str, made: Callable[[], Element]) -> Element:
        def lines(first: int):
            return computed(lambda: "{} / span {}".format(*(reach(plan(), letter)[first] + 1, reach(plan(), letter)[first + 1])))
        return box(made(), kit.tag(index, position="absolute", top=0, right="100%", margin_right=3, stylesheet=HUNG),
                   grid_column=lines(0), grid_row=lines(2), min_width=0, position="relative")

    def heights() -> str:
        return " ".join("minmax(0, 1fr)" if row.endswith("*") else "auto" for row in plan().split())

    page = grid(
        (placed(index, letter, made) for index, (letter, made) in enumerate(pieces.items(), 1)),
        grid_template_columns=computed(lambda: f"repeat({many()}, minmax(0, 1fr))"), grid_template_rows=computed(heights),
        column_gap=BETWEEN * unit, row_gap=18, width=MEASURE * unit, height=height, flex_shrink=0, **declared)
    return page, pieces


def lines(columns: Any, unit: float, margin: float):
    """The grid of a division, drawn over the page: a tint between two columns, and a line at each edge of every one."""
    def draw(pen):
        many = access(columns)
        step = (wide(many) + BETWEEN) * unit
        pen.no_stroke()
        for place in range(many):
            left, right = margin + place * step, margin + place * step + wide(many) * unit
            pen.fill(RED + "18")
            if place:
                pen.rect(left - BETWEEN * unit, 0, BETWEEN * unit, pen.height)
            pen.fill(RED)
            pen.rect(left - 1, 0, 1, pen.height)
            pen.rect(right, 0, 1, pen.height)
    return canvas(draw, position="absolute", inset=0)
