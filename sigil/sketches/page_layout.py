"""A page on 58 units: what a grid is for, every way a box is placed in a room, and every piece of the kit.

The page is a true report, of how full the storage lakes of Switzerland stood in each week of 2026, and is made of nothing but pieces
of sigil.kit. Its measure is 58 units, which divide into one to six columns with two units always between them, and it is taken through
all six while everything on it finds its place. A division is right for some sizes of type and wrong for others, and the same page is
then put under strain: half as wide, in German, with a value that is missing and one below zero, on a dark field.

After the page come the ways to place, each on few things, on many and on unequal ones, with the numbers that growing and shrinking are
worked out by. At the foot stands every piece of the kit over its own call. All that is live follows one signal, the week.

Red is the grid, and what is live or spoken of. The gaps in red among the ways to place, and every width said under them, were asked of
the layout.

EDIT THESE FIRST
  PLANS, in report.py: what stands where in each division, a letter for a piece. A new line is a new page.
  SETTINGS, there too: the size, the leading and the columns of text each division sets its paragraph in.
  WEEK, HELD_FOR: how long a week stands, and how long a division does. OPENING: the week and the division it opens on.
  CONTENTS and WAYS, in placing.py: three contents, and a way for each row of the crossing. SUMS, there too: a row that is worked out.
  groups(), in pieces.py: a piece, what it is for and its call. Change one and its words change.
"""

from math import floor

from page_layout import cards, lakes, loose, pieces, placing, report, setting
from page_layout.report import BETWEEN, MEASURE, PLANS, wide
from sigil import kit, sketch, use_time
from sigil.elements import box, canvas, rule, text
from sigil.signals import computed, signal

WEEK, HELD_FOR = 0.5, lakes.WEEKS / 12
OPENING = (35, 4)

UNIT, HIGH = 15, 82                 # px to a unit, and the units the page is high, which with 58 across is the shape of a sheet of A4
MARGIN = UNIT

RED, INK, HAIR = kit.PALETTE.warm, kit.PALETTE.figure, kit.PALETTE.rule
STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".sheet", background=kit.PALETTE.background, position="relative"),
    rule(".held", outline=(2, "solid", RED)),
    *placing.STYLESHEET, *loose.STYLESHEET, *cards.STYLESHEET, *pieces.STYLESHEET,
]


def sizes(columns):
    """How many units each column of a division is wide and how many lie between two, each number over what it tells."""
    def draw(pen):
        many = columns()
        pen.no_stroke()
        pen.text_align("center", "alphabetic")
        for place in range(many):
            left = MARGIN + place * (wide(many) + BETWEEN) * UNIT
            pen.fill(INK)
            pen.text(f"{wide(many)}", left + wide(many) * UNIT / 2, 17)
            if place:
                pen.fill(RED)
                pen.text(f"{BETWEEN}", left - BETWEEN * UNIT / 2, 17)
    return draw


def ruler():
    return kit.timeline([(unit / MEASURE, f"{unit}") if unit % 10 == 0 or unit == MEASURE else unit / MEASURE for unit in range(MEASURE + 1)],
                        margin=(9, MARGIN, 0))


def programme(week, columns, hold):
    """The page in the division that is on, with the grid over it, and beside it the six it can stand in and what each asks for."""
    page, pieces = report.report(week, columns, unit=UNIT, height=HIGH * UNIT)
    sheet = box(page, report.lines(columns, UNIT, MARGIN), classes="sheet", padding=MARGIN)

    def small(many: int):
        """The whole page in one division, laid out at its size and shown at a sixth of it. Pressed, it is held."""
        whole, _ = report.report(week, many, unit=UNIT, height=HIGH * UNIT)
        return kit.figure(
            kit.thumbnail(box(whole, padding=MARGIN), size=((MEASURE + 2) * UNIT, (HIGH + 2) * UNIT), width=132, background=kit.PALETTE.background,
                          classes={"held": computed(lambda: columns() == many)}, on_click=lambda: hold.set(None if hold() == many else many)),
            caption=summed(many), gap=5)

    def taken(letter: str):
        return computed(lambda: f"{report.reach(PLANS[columns()], letter)[1]} of {columns()}")

    calls = [(kit.tag(index), text(kit.source(call).replace("kit.", ""), classes="code"), taken(letter)) for index, (letter, call) in enumerate(pieces.items(), 1)]
    return kit.columns(
        kit.section(
            "One page, six divisions",
            kit.figure(
                kit.well(box(canvas(sizes(columns), height=24, font_size=12, font_weight=500, font_variant_numeric="tabular-nums"), sheet, ruler(), width="100%"), height=HIGH * UNIT + 2 * MARGIN + 62, place="start"),
                caption=f"The page is {MEASURE} units by {HIGH}, {UNIT} px to a unit. It steps every {HELD_FOR:.1f} s, as a snap: the six are alternatives, and not frames of one. The figure is set as large as "
                        f"its columns let it, up to {report.LARGEST} px. The chart takes what height is left, and where the table stands beside it, so do its rows."),
            index=1, note="Ten pieces of sigil.kit, each with its number in the room beside it", code=computed(lambda: f"report(week, columns={columns()})")),
        box(kit.section(
                "The sum", kit.numeral(computed(lambda: summed(columns())), minor=True, caption="columns and units, and the units between them. 58 and 2 more is 60, which 1 to 6 divide."),
                kit.comparison(*(small(many) for many in PLANS), columns=3, row_gap=10, column_gap=22), gap=14, note="Press a page to hold it"),
            kit.section("What it is made of", kit.table(calls, heads=("", "the call", "columns"), left=[1], grid_template_columns="26px minmax(0, 1fr) auto"), gap=8),
            kit.section("The line chooses the column", setting.crossing(columns, UNIT), text(setting.set_at(columns, UNIT), classes="caption"),
                        note="Characters to a line, 45 to 75 in ink", gap=8),
            gap=20),
        spans=(8, 4))


def strained(week):
    """The page at half its measure, one thing after another made harder for it."""
    halved = {"unit": 7, "height": 1030, "plans": report.NARROW, "settings": {2: (9, 12, 1)}}
    none = signal(lakes.WEEKS - 1)

    def field(page, dark=False):
        return kit.well(box(page, report.lines(2, 7, 17), padding=17, position="relative", **({} if dark else {"background": kit.PALETTE.background})),
                        dark=dark, place="start", outline=(1, "solid", HAIR))
    english, german, last = (report.report(which, 2, say=say, look=look, **halved)[0] for which, say, look in (
        (week, report.ENGLISH, kit.PALETTE), (week, report.GERMAN, kit.PALETTE), (none, report.GERMAN, kit.DARK)))
    return kit.section(
        "The same page under strain",
        kit.comparison(
            kit.figure(field(english), index="a", label="Half the measure", code="report(week, columns=2, unit=7)",
                       caption="Two columns of 28, each now as wide as one of four was. The figure is set to its column by the sketch, since a numeral has one size for four characters however wide its column is. The light line in a tank is its highest of the year."),
            kit.figure(field(german), index="b", label="In German, by the official names", code="report(week, columns=2, unit=7, say=GERMAN)",
                       caption="The longest name takes two lines, and its figures keep to one. A compound breaks only where hyphenate() has marked it. What the pumps take is below zero; "
                               "Beznau I stood still in 2017 and gave 0; Mühleberg was shut by 2020 and has no figure."),
            kit.figure(field(last, dark=True), index="c", label="A week with no reading, on a dark field", code="report(none, columns=2, unit=7, say=GERMAN, look=DARK)",
                       caption=f"{lakes.day(lakes.WEEKS - 1)} has no reading. The dashes are written by the page: a piece given nothing leaves its unit alone, or raises. A tank with nothing said of it and one that is empty look alike.")),
        index=3, note="One thing more is asked of it in each")


def summed(many: int) -> str:
    between = f" + {many - 1} × {BETWEEN}" if many > 1 else ""
    return f"{many} × {wide(many)}{between} = {many * wide(many) + (many - 1) * BETWEEN}"


@sketch(size=(1440, 9620), capture_at=0.1)
def page_layout():
    time, hold = use_time(), signal(None)
    week = computed(lambda: (OPENING[0] + floor(time() / WEEK)) % lakes.WEEKS)
    columns = computed(lambda: hold() or (OPENING[1] - 1 + floor(time() / HELD_FOR)) % len(PLANS) + 1)
    every, named, left = pieces.pieces(week, time)
    return kit.stage(
        programme(week, columns, hold),
        kit.section("Four sizes, one baseline", setting.baselines(), index=2, note="Rules lie 12 apart, and are red every 72, where all four stand",
                    code='text(…, line_height="18px", translate_y=18 - baseline)'),
        strained(week),
        kit.section("Ways to share a room", placing.ways(), index=4, note="Any way with any contents. Red is the gap, and under each field is how wide its cards came to stand"),
        kit.section("How much each gives and takes", placing.sums(), index=5, note=f"The row as it is asked for, over the row as it comes to stand, {placing.GAP} px between. Red is what is left over, or too much",
                    code='box(…, flex=(grow, shrink, basis))'),
        kit.section("Out of the flow", loose.loose(week), index=6, note="Outlined in red is what the red name is counted from, or what holds more than it has room for"),
        kit.section("Twelve cards, four ways", *cards.twelve(columns), index=7,
                    note="The level at the first Monday of each month, set at 12 under 30 %, at 16 under 60 % and at 20 over that"),
        kit.section("Every piece of the kit", every, index=8, note=f"{named} of the {len(kit.__all__)} names of sigil.kit, each over its call" + (f"; not here: {', '.join(left)}" if left else "")),
        title="A page on 58 units",
        subtitle="Red is the grid, and what is live: how full the storage lakes of Switzerland stood, week by week through 2026.",
        footer="Swiss Federal Office of Energy: Wochenbericht Speicherinhalt 2026 · Schweizerische Elektrizitätsstatistik 2025",
        stylesheet=STYLESHEET)
