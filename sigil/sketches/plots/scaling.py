"""Every scale with the question it answers, and the same data on one that answers another.

A row is one picture drawn twice. What differs is the scale it is handed, which stands over it as it is written.
"""

from bisect import bisect
from datetime import date
from typing import Any, Callable, NamedTuple

from sigil import Graphics, kit, scales
from sigil.color import mix, rgba
from sigil.elements import Element, box, text
from sigil.plot import axis, bars, dots, label, line, plot, rules

from plots.worlds import ASH, FAINT, FOLLOWED, INK, LARGE_MOONS, NAMED, PAPER, PLANETS, ROUND, RULE, SHORT, WARM, WORLDS, family, ink

HIGH = 132                                      # how high the pictures are
SMALL = dict(font_size=9.5, height=HIGH)

MEASURED = [NAMED[name] for name in PLANETS]
MOONS = [NAMED[name] for name in LARGE_MOONS]
HEAVY = [row for row in WORLDS if row["mass_kg"]]
GIANTS = "Jupiter", "Saturn", "Uranus", "Neptune"
SOLID = sorted((row for row in HEAVY if row["body"] not in GIANTS), key=lambda row: row["density"])     # a giant is light with gas, not with ice
FOUND = sorted((row for row in WORLDS if row["found"]), key=lambda row: row["found"])
WHEN = list(dict.fromkeys(int(row["found"]) for row in FOUND))
SATURN = family("Saturn")
DAYS_LONG = sorted((NAMED[name] for name in ("Venus", "Pluto", "Uranus", "Jupiter", "Earth", FOLLOWED, "Mercury")), key=lambda row: -row["turn_d"])
POWERS = {1e18: "¹⁸", 1e22: "²²", 1e26: "²⁶", 1e27: "²⁷"}
CUTS = 1, 2, 3.5                                # g/cm³: what would float, ice with rock in it, mostly rock, and rock with iron in it


# A scale's range is two ends and all that lies between. These two answer one of a list, so they are functions here, with no ticks and no way back.

def quantized(domain: tuple[float, float], into: list) -> Callable[[float], Any]:
    """One of some values by equal lots of the domain."""
    share = scales.linear(domain, (0, len(into)))
    return lambda value: into[max(0, min(len(into) - 1, int(share(value))))]


def threshold(cuts: tuple, into: list) -> Callable[[float], Any]:
    """One of some values by how many of the cuts a value has reached."""
    return lambda value: into[bisect(cuts, value)]


GREYS = [mix(PAPER, INK, share) for share in (0.1, 0.3, 0.5, 0.74, 1)]


# The pictures. Each is handed a scale and whether it is the wrong one, which is drawn in grey.

def tone(wrong: bool) -> Callable[[dict], str]:
    return lambda row: ink(row, FAINT if wrong else INK)


def names_of(names):
    """An axis with every one of its names. One left to itself leaves out each second name where they are close, and a mark with it has no owner."""
    return axis("y", ticks=names, line=False, tick_size=0)


def warmth(scale, wrong):
    return plot(axis("x", ticks=(1, 100) if wrong else (-200, 0, 200, 400), tick_format=lambda degrees: f"{degrees:g}".replace("-", "−") + (" °C" if degrees in (400, 100) else ""), line=False), names_of(PLANETS),
                rules(y=PLANETS, stroke=RULE), None if wrong else rules(x=0, stroke=INK),
                dots(MEASURED, x="temperature_c", y="body", radius=3, fill=tone(wrong)), x=scale, y=PLANETS[::-1], **SMALL)


def weight(scale, wrong):
    return plot(axis("x", ticks=(0, 1e27) if wrong else (1e18, 1e22, 1e26), tick_format=lambda value: f"10{POWERS[value]} kg" if value else "0", line=False),
                names_of(ROUND), rules(y=ROUND, stroke=RULE),
                dots(sorted(HEAVY, key=lambda row: row["body"] == FOLLOWED), x="mass_kg", y="about", radius=2.6, fill=tone(wrong)), x=scale, y=ROUND[::-1], **SMALL)


def period(scale, wrong):
    lines = [[(0, 0), *((row["distance_km"], row["period_d"]) for row in family(about) if row["distance_km"] < 2e6)] for about in ("Saturn", "Jupiter")]
    held = [row for about in ("Saturn", "Jupiter") for row in family(about) if row["distance_km"] < 2e6]
    return plot(axis("x", ticks=(0, 1e6, 2e6), tick_format=lambda km: f"{km / 1e6:g} M km" if km else "0", flush=True), axis("y", ticks=(0, 10, 20), tick_format=lambda days: f"{days:g} days" if days == 20 else f"{days:g}"),
                [line(data, stroke=FAINT if wrong else INK, stroke_width=1, curve="monotone-x" if wrong else "linear") for data in lines],
                dots(held, x="distance_km", y="period_d", radius=2.6, fill=tone(wrong)),
                None if wrong else [label("round Saturn", 1.2219e6, 16, text_align="right", offset=(-9, -3)), label("round Jupiter", 1.45e6, 10, text_align="left", offset=(4, 4))],
                x=scale, y=(0, 24), **SMALL)


def discs(radius, wrong):
    """The radius of a disc is read as units of the page, so it has gone through its scale before the plot is told of it."""
    return plot(axis("x", line=False, tick_size=0, tick_format=lambda name: name if not wrong or name in ("Moon", "Ganymede") else ""),
                dots(MOONS, x="body", y=lambda row: 1, radius=lambda row: radius(row["mass_kg"]), fill=tone(wrong)),
                None if wrong else [dots([("Moon", 2.2)], radius=radius(1e23), fill="transparent", stroke=ASH, stroke_width=1), label("10²³ kg", "Moon", 2.2, text_align="left", offset=(17, 0), color=ASH)],
                x=LARGE_MOONS, y=(0.3, 2.9), **SMALL)


def turning(scale, wrong):
    return plot(axis("x", ticks=(-200, 0) if wrong else (-100, -1, 0, 1, 100), tick_format=lambda days: f"{days:g}".replace("-", "−") + (" days" if days in (100, -200) else ""), line=False), names_of([row["body"] for row in DAYS_LONG]),
                rules(y=[row["body"] for row in DAYS_LONG], stroke=RULE), rules(x=0, stroke=FAINT if wrong else INK),
                dots(DAYS_LONG, x="turn_d", y="body", radius=3, fill=tone(wrong)), x=scale, y=[row["body"] for row in DAYS_LONG], **SMALL)


def finding(scale, wrong):
    known = (lambda row: int(row["found"])) if wrong else (lambda row: date(int(row["found"]), 1, 1))
    return plot(axis("x", ticks=[WHEN[2], WHEN[-6]] if wrong else [date(year, 1, 1) for year in (1600, 1700, 1800, 1900, 2000)], tick_format=str if wrong else "%Y", flush=True),
                axis("y", ticks=(10, 100, 1000), tick_format=lambda km: f"{km:,} km" if km == 1000 else f"{km}"), dots(FOUND, x=known, y="radius_km", radius=2.6, fill=tone(wrong)),
                x=scale, y=scales.log((4, 40_000)), **SMALL)


def tiles(paint, key: str, tones: list[tuple[float, str]], smooth: bool = False):
    """Every body there is a figure for, beside what it goes round, each a tile in its tone, with a key of some values at the right.

    Where there is room a tile has the first two letters of its body, which no two in a row share.
    """
    rows = [(place, about, row) for about in ROUND for place, row in enumerate(row for row in family(about) if row["mass_kg"])]
    along, wide = 19.3 if smooth else 12.4, 0.92

    def marked(pen: Graphics, field):
        """Titan in a red frame, and the key of a tone that has no steps, which has none either."""
        place, about, row = next(one for one in rows if one[2]["body"] == FOLLOWED)
        (left, middle), right, high = field.at(place, about), field.x(place + wide), field.y.bandwidth
        pen.no_fill()
        pen.stroke(WARM)
        pen.stroke_width(2)
        pen.rect(left, middle - high / 2, right - left, high)
        if smooth:
            pen.no_stroke()
            low, most = tones[0][0], tones[-1][0]
            slice = (field.bottom - field.top - field.y.step) / 60
            for step in range(60):
                pen.fill(paint(low + (most - low) * step / 59))
                pen.rect(field.x(along), field.bottom - slice * (step + 1), field.right - field.x(along), slice + 0.5)

    def letters(value: float):
        return PAPER if rgba(paint(value))[0] < 0.55 else INK

    ends = [label(tones[-1][1], 21, ROUND[0], text_align="right", color=ASH), label(tones[0][1], along, ROUND[-1], text_align="right", offset=(-5, 0), color=ASH)] if smooth else []
    return plot(names_of(ROUND), bars([(place + wide, about, place, row) for place, about, row in rows], x=0, y=1, base=lambda one: one[2], fill=lambda one: paint(one[3][key])),
                None if smooth else [label(row["body"][:2], place + wide / 2, about, color=letters(row[key]), font_size=8) for place, about, row in rows],
                None if smooth else [(bars([(along + wide, about)], base=along, fill=paint(value)), label(said, along + wide, about, text_align="left", offset=(7, 0), color=ASH)) for (value, said), about in zip(tones[::-1], ROUND[1:])],
                marked, ends, x=(0, 21 if smooth else 16.5), y=scales.band(ROUND[::-1], padding=0.1), **SMALL)


def sides(paint, wrong):
    cuts = (0, 1.4, 2.8, 4.2, 5.6) if wrong else CUTS
    return plot(axis("x", ticks=cuts[:-1] if wrong else cuts, tick_format=lambda dense: f"{dense:g}" + (" g/cm³" if dense == (4.2 if wrong else 3.5) else ""), line=False), None if wrong else names_of(ROUND),
                rules(y=ROUND, stroke=RULE), rules(x=cuts[1:-1] if wrong else cuts, stroke=FAINT if wrong else INK),
                dots(sorted(SOLID, key=lambda row: row["body"] == FOLLOWED), x="density", y="about", radius=3.4, fill=lambda row: ink(row, paint(row["density"])), stroke=FAINT if wrong else INK, stroke_width=0.8),
                x=(0, 5.9), y=ROUND[::-1], **SMALL)


def order(scale_of, wrong):
    """Saturn's ten by three measures. Each upright has a scale of its own, and a line is one moon."""
    measures = {"distance": "distance_km", "radius": "radius_km", "mass": "mass_kg"}
    scale = {name: scale_of(sorted(SATURN, key=lambda row: -row[key]), key) for name, key in measures.items()}
    ways = [(row, [(name, scale[name](row)) for name in measures]) for row in sorted(SATURN, key=lambda row: row["body"] == FOLLOWED)]
    named = dict.fromkeys(("distance", "mass"))
    return plot(axis("x", line=False, tick_size=0), rules(x=measures, stroke=RULE),
                [(line(way, stroke=tone(wrong)(row), stroke_width=2 if row["body"] == FOLLOWED else 1), dots(way, radius=2.4, fill=tone(wrong)(row))) for row, way in ways],
                None if wrong else [label(row["body"], end, scale[end](row), text_align=align, offset=(-7 if align == "right" else 7, 0), color=ink(row))
                                    for row, _ in ways for end, align in zip(named, ("right", "left"))],
                x=scales.point(measures, padding=0.12 if wrong else 0.42), y=(-0.03, 1.03), **{**SMALL, "font_size": 8.5})


def sizes(scale, wrong):
    """Saturn's ten as bars, on their names or where they are."""
    if wrong:
        return plot(axis("x", ticks=(0, 1e7), tick_format=lambda km: "10 M km" if km else "0"), bars(SATURN, x="distance_km", y="radius_km", width=9, fill=lambda row: ink(row, FAINT)), x=scale, y=(0, 2700), **SMALL)

    def rooms(pen: Graphics, field):
        """The two rooms of the scale, each between two lines that lead from the bars out to what it is called and what share of a step it is."""
        ends = field.x(960)
        pen.text_align("left", "middle")
        for name, share, clear, high, low in (("outer", scale.padding_outer, 50, field.top, field.y(SATURN[0]["body"])),
                                              ("inner", scale.padding_inner, 800, field.y("Dione") + field.y.bandwidth, field.y("Rhea"))):
            pen.stroke(INK)
            pen.stroke_width(0.7)
            pen.line(field.x(clear), high, ends, high)
            pen.line(field.x(clear), low, ends, low)
            pen.no_stroke()
            pen.fill(INK)
            pen.text(f"{name} {share:g}", field.x(1000) + 5, (high + low) / 2)

    return plot(axis("x", ticks=(0, 1000, 2000), tick_format=lambda km: f"{km:,.0f} km" if km == 2000 else f"{km:,.0f}", line=False, grid=True), bars(SATURN, x="radius_km", y="body", corner_radius=1, fill=ink),
                names_of([row["body"] for row in SATURN]), rooms, x=(0, 2700), y=scale, **SMALL)


def places(scale, wrong):
    """Nine temperatures, each at a place of its own or at its planet's distance from the Sun."""
    along = "distance_km" if wrong else "body"
    written = (lambda km: f"{km / 1e9:g} billion km" if km else "0") if wrong else SHORT.get
    return plot(axis("y", ticks=(-200, 0, 200, 400), tick_format=lambda degrees: f"{degrees:g}".replace("-", "−") + (" °C" if degrees == 400 else "")), axis("x", ticks=(0, 5e9) if wrong else PLANETS, line=False, tick_size=0, tick_format=written),
                rules(y=0, stroke=FAINT if wrong else RULE), rules(x=[row[along] for row in MEASURED], stroke=RULE),
                dots(MEASURED, x=along, y="temperature_c", radius=3, fill=FAINT if wrong else INK), x=scale, y=(-250, 490), **SMALL)


# The shape of each scale: what goes in runs along the foot, evenly, and where it is carried to runs up from 0 to 1.

def shape(*layers, x=(0, 1)):
    return plot(rules(y=(0, 1), stroke=RULE), *layers, x=x, y=(0, 1), height=62, font_size=8.5)


def tenfold(scale):
    """A logarithmic scale at its own ticks. Each is ten times the one before, so they crowd along the foot, and go up by even steps."""
    ticks = scale.ticks(3)
    return shape(rules(x=ticks, y=[scale(tick) for tick in ticks], stroke=RULE), line(scale, stroke=INK, stroke_width=1.6), x=(1, 1000))


def curve(scale, along=None):
    return shape(line(scale, stroke=INK, stroke_width=1.6), x=along or scale.domain)


def stairs(answers: Callable[[float], float], corners: list[float]):
    """A function that goes up by steps is drawn from its corners. Read at even places and joined, its risers would lean."""
    return shape(line([(value, answers(value)) for value in corners], stroke=INK, stroke_width=1.6, curve="step-after", shape_rendering="crisp-edges"), x=(corners[0], corners[-1]))


class Row(NamedTuple):
    question: str
    name: str
    shape: Element
    picture: Callable
    right: Callable
    wrong: Callable
    says: str
    belies: str


def asked() -> list[Row]:
    evenly = scales.point(range(5), padding=0), scales.point(range(5), padding=0.5)
    fifths = quantized((0, 100), [0, 0.25, 0.5, 0.75, 1])
    cut = threshold((15, 40, 80), [0, 1 / 3, 2 / 3, 1])
    lots = [(1.1 * lot + 0.5, f"{1.12 * lot:.1f} to {1.12 * (lot + 1):.1f}") for lot in range(5)]
    decades = [(1e16, "10¹⁶ kg"), (1e19, "10¹⁹"), (1e22, "10²²"), (1e25, "10²⁵"), (1e27, "10²⁷")]
    first, second = WHEN[2], WHEN[3]
    names = [row["body"] for row in SATURN][::-1]
    ratio = NAMED["Ganymede"]["mass_kg"] / NAMED["Moon"]["mass_kg"]
    cold = sum(row["temperature_c"] <= 0 for row in MEASURED)
    return [
        Row("How much more?", "Linear", curve(scales.linear()), warmth, lambda: scales.linear((-250, 500)), lambda: scales.log((1, 500)),
            "Degrees Celsius. As far apart as they differ.", f"{cold} of {len(MEASURED)} are below nought and have no place. Nothing says so."),
        Row("How many times?", "Logarithmic", tenfold(scales.log((1, 1000))), weight, lambda: scales.log((1e15, 1e28)), lambda: scales.linear((0, 2e27)),
            "Mass. Twelve powers of ten, and room for each.", "Jupiter, Saturn, and all that is left in a heap."),
        Row("Is it this law?", "Power", curve(scales.power(exponent=1.5)), period, lambda: scales.power((0, 2e6), exponent=1.5), lambda: scales.power((0, 2e6), exponent=1),
            "Days to go round. Straight, and through nought: it is.", "Both bend. Any of many laws would."),
        Row("How large, as a disc?", "Square root", curve(scales.power(exponent=0.5)), discs, lambda: scales.power((0, 1.5e23), (0, 15), exponent=0.5), lambda: scales.power((0, 1.5e23), (0, 15), exponent=1),
            "Mass, by the area of a disc. One of known mass stands by.", f"Ganymede is {ratio:.1f} times the Moon, and is drawn {ratio * ratio:.1f} times as large."),
        Row("Which way, and how long?", "Symmetric logarithmic", curve(scales.symlog((-100, 100)), (-100, 100)), turning, lambda: scales.symlog((-300, 300), constant=0.1), lambda: scales.linear((-300, 300)),
            "Days to turn round once. Left of nought it turns backward.", "Venus, Mercury, and a pile at nought."),
        Row("How long between?", "Time", shape(line(scales.time((0, 120)), stroke=INK, stroke_width=1.6), axis("x", ticks=2, tick_size=0, line=False, flush=True), x=scales.time((0, 120))),
            finding, lambda: scales.time((date(1600, 1, 1), date(2010, 1, 1))), lambda: scales.point(WHEN),
            "Radius by the year it was found. Nothing for 97 years after 1684, then in bursts.", f"From {WHEN[4]} to {WHEN[5]} is as far as from {first} to {second}."),
        Row("About how much?", "Quantized", stairs(fifths, [0, 20, 40, 60, 80, 100]), lambda paint, wrong: tiles(paint, "density", [(0, "0"), (5.6, "5.6")] if wrong else lots, wrong),
            lambda: quantized((0, 5.6), GREYS), lambda: scales.linear((0, 5.6), (GREYS[0], INK)),
            "Density in g/cm³, in five equal lots. A tone is found again in the key.", "Is Titan 1 or 2? The key does not say."),
        Row("Which side?", "Threshold", stairs(cut, [0, 15, 40, 80, 100]), sides, lambda: threshold((1, 2, 3.5), [PAPER, GREYS[1], GREYS[3], INK]), lambda: quantized((0, 5.6), [PAPER, GREYS[0], GREYS[1], FAINT]),
            "What would float, ice with rock in it, mostly rock, and rock with iron. The four giants are left out: they are light with gas.", "Equal lots. The cuts fall where nothing happens."),
        Row("In what order?", "Ordinal", shape(dots([(place, evenly[0](place)) for place in range(5)], radius=2.6, fill=INK), x=scales.point(range(5), padding=0)), order,
            lambda names, most: scales.point(names, padding=0), lambda names, most: scales.linear((0, most)),
            "Saturn's ten. Fourth farthest, and first in size and in mass.", "By how much, and one leaves no room for nine."),
        Row("Which one, and how much?", "Band", shape(bars([0.75] * 5, fill=INK), x=scales.band(range(5), padding_inner=0.25, padding_outer=0.75)), sizes, lambda: scales.band(names, padding_inner=0.25, padding_outer=0.75), lambda: scales.linear((0, 1.4e7)),
            "Saturn's ten by radius. A name has a width of its own, and at each end there is three times the room there is between two.", "The bars stand where the moons do, on one another."),
        Row("Which one?", "Point", shape(dots([(place, evenly[1](place)) for place in range(5)], radius=2.6, fill=INK), x=scales.point(range(5))), places, lambda: scales.point(PLANETS), lambda: scales.linear((0, 6.2e9)),
            "Degrees Celsius, one place for each, however far off it is.", "Each at its distance from the Sun. Four stand on one another."),
        Row("How strong, as a tone?", "Any of them, to colours", shape(bars([(place / 12, 1) for place in range(13)], width=6, fill=lambda one: mix(PAPER, INK, one[0]))),
            lambda paint, wrong: tiles(paint, "mass_kg", [(0, "0"), (1.9e27, "1.9 × 10²⁷ kg")] if wrong else decades, wrong),
            lambda: scales.log((1e15, 2e27), (PAPER, INK)), lambda: scales.linear((0, 2e27), (PAPER, INK)),
            "Mass once more, from light to heavy.", "One is black, one is grey, and the rest are as good as paper."),
    ]


def drawn(row: Row) -> Element:
    def side(made: Callable, wrong: bool, says: str) -> Element:
        if row.picture is order:                # it has three uprights, and a scale for each
            def handed(rows, key):
                scale = made([row["body"] for row in reversed(rows)], rows[0][key])
                return lambda row: scale(row[key] if wrong else row["body"])
        else:
            handed = made()
        return kit.figure(row.picture(handed, wrong), text(kit.source(made), classes=["code", "made", {"wrong": wrong}]), caption=says, gap=5)

    return box(box(text(row.question, classes="question"), text(row.name, classes="caption"), row.shape, gap=5), side(row.right, False, row.says), side(row.wrong, True, row.belies), classes="scale")


def stage(time) -> list[Element]:
    return [kit.section("Every scale, and the question it answers", box([drawn(row) for row in asked()], classes="scales"),
                        note="In ink, the scale that answers it. In grey, the same data on one that does not, and what that says.")]
