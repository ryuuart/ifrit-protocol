"""The marks crossed with what they are made to say. Along a row one word is the same, down a column the data, the scales and the axes are."""

from datetime import date
from typing import Any, Callable, NamedTuple

from sigil import kit, scales
from sigil.elements import Element, box, text
from sigil.plot import area, axis, bars, dots, label, line, plot, rules

from plots.worlds import ASH, FAINT, INK, NAMED, PLANETS, RULE, WARM, WORLDS, family

SATURN = family("Saturn")[1:]                   # Pan is left out, so that a name has room
SMALL = dict(font_size=9, height=104)


def known() -> list[tuple[date, int]]:
    """How many bodies had been found by each year in which one was. The seven that nobody found are not among them."""
    years = sorted({int(row["found"]) for row in WORLDS if row["found"]})
    return [(date(year, 1, 1), sum(row["found"] is not None and row["found"] <= year for row in WORLDS)) for year in years]


class Variable(NamedTuple):
    """One thing to be shown: its data as pairs, each with a word for it, the two scales it is on, and what it is read against."""

    name: str
    data: list[tuple[Any, Any, str]]
    x: Any
    y: Any
    layers: tuple
    curve: str = "linear"


def degrees(value: float) -> str:
    return f"{value:g}".replace("-", "−")


WARMED = [NAMED[name] for name in PLANETS]
VARIABLES = [
    Variable("A number by a number", [(row["distance_km"], row["period_d"], row["body"]) for row in SATURN], scales.log((1.2e5, 3e7)), scales.log((0.5, 1500)),
             (axis("x", ticks=(1e6, 1e7), tick_format=lambda km: f"{km / 1e6:g} M km"), axis("y", ticks=(1, 10, 100, 1000), tick_format=lambda days: f"{days:,} days" if days == 1000 else f"{days}"))),
    Variable("By a name", [(row["body"][:2], row["radius_km"], f"{row['radius_km']:,.0f}") for row in SATURN], scales.band([row["body"][:2] for row in SATURN], padding=0.2), (0, 3000),
             (axis("x", tick_size=0, line=False), axis("y", ticks=(0, 1000, 2000), tick_format=lambda km: f"{km:,} km" if km == 2000 else f"{km:,}"), rules(y=0, stroke=INK))),
    Variable("Over time", [(year, count, str(count)) for year, count in known()], scales.time((date(1600, 1, 1), date(2015, 1, 1))), (0, 38),
             (axis("x", ticks=[date(year, 1, 1) for year in (1600, 1800, 2000)], tick_format="%Y", flush=True), axis("y", ticks=(0, 15, 30), tick_format=lambda count: f"{count} found" if count == 30 else f"{count}")), "step-after"),
    Variable("Either side of nought", [(row["body"][:2], row["temperature_c"], degrees(row["temperature_c"])) for row in WARMED], scales.band([row["body"][:2] for row in WARMED], padding=0.2), (-290, 530),
             (axis("x", tick_size=0, line=False), axis("y", ticks=(-200, 0, 200, 400), tick_format=lambda value: degrees(value) + (" °C" if value == 400 else "")), rules(y=0, stroke=RULE))),
    Variable("One number alone", [(row["mass_kg"], 1, row["body"]) for row in SATURN], scales.log((1e18, 1e24)), (0, 2),
             (axis("x", ticks=(1e19, 1e23), tick_format=lambda mass: "10¹⁹ kg" if mass == 1e19 else "10²³ kg"),)),
]
# Titan among each variable's data, by the word it goes by there.
TITAN = {id(one) for of, place in zip(VARIABLES, ("Titan", "Ti", None, None, "Titan")) for one in of.data if place in (one[0], one[2])}

# Each mark by its word, from the data of a variable and the colour a true one or a false one has.
MARKS: dict[str, Callable[[Variable, str], Any]] = {
    "line": lambda of, color: line(of.data, curve=of.curve, stroke=color),
    "area": lambda of, color: area(of.data, curve=of.curve, fill=color),
    "bars": lambda of, color: bars(of.data, width=None if hasattr(of.x, "bandwidth") and of.x.bandwidth else 4, fill=lambda one: WARM if id(one) in TITAN else color),
    "dots": lambda of, color: dots(of.data, radius=2.8, fill=lambda one: WARM if id(one) in TITAN else color),
    "rules": lambda of, color: rules(x=[one[0] for one in of.data], stroke=color),
    "label": lambda of, color: [label(one[2], one[0], one[1], color=WARM if id(one) in TITAN else color, font_size=9) for one in of.data],
}
# What is not so, where a mark says it, which is drawn in grey.
FALSE = {
    ("area", 0): "How much is there under it? Nothing.", ("bars", 0): "From where? There is no nought here.",
    ("line", 1): "Nothing is between two names.", ("area", 1): "Nor under it.",
    ("line", 3): "As if one turned into the next.", ("area", 3): "And as if that added up.", ("bars", 3): "Venus is not 31 times as warm as Earth.",
    ("line", 4): "It goes nowhere.", ("area", 4): "A height that was made up.", ("bars", 4): "And again, for each.",
}
# What is so and does not serve, as half of it is not said or none of it can be read. The mark is in ink, and what is said of it in grey.
SHORT = {
    ("rules", 0): "How far, and not how long.", ("rules", 1): "Which, and not how much.", ("rules", 3): "Which, and not how warm.",
    ("label", 0): "Which is which, but for the near ones.", ("label", 2): "Exact, and one on another.", ("label", 4): "One on another, but for Titan.",
}
TRUE = {
    ("line", 0): "One law holds between them too.", ("dots", 0): "Two places, and no more is claimed.",
    ("bars", 1): "As long as it is large.", ("dots", 1): "As high. Nought may be left out.", ("label", 1): "Exact, and slow to compare.",
    ("line", 2): "So many, until there is one more.", ("area", 2): "A heap that grows.", ("bars", 2): "What it came to, each time.", ("dots", 2): "The same, lighter.", ("rules", 2): "Only when. Often that is it.",
    ("dots", 3): "Which side, and how many degrees off.", ("label", 3): "Side, and figure.",
    ("dots", 4): "Where they crowd.", ("rules", 4): "The same, and closer.",
}


def cell(word: str, place: int) -> Element:
    of, wrong = VARIABLES[place], FALSE.get((word, place))
    mark = MARKS[word](of, FAINT if wrong else INK)
    return box(plot(*of.layers, mark, x=of.x, y=of.y, color=ASH if wrong else INK, **SMALL), text(wrong or SHORT.get((word, place)) or TRUE[word, place], classes=["caption", {"holds": (word, place) in TRUE}]), gap=3)


def curves() -> list[Element]:
    """The first century of finding, by each way a line may go from one datum to the next."""
    count = [(when, many) for when, many in known() if when.year < 1800]
    says = {"linear": "Nine worlds and a half, by 1733.", "step": "Found half way between.", "step-before": "Known before it was found.", "step-after": "As it was.", "monotone-x": "As if it were growing."}
    # The true one lies over its area, with the level marked at which it stood the longest.
    stood = area(count, curve="step-after", fill=RULE), rules(y=9, stroke=INK, stroke_dasharray=(3, 3)), label("nine, for 97 years", date(1612, 1, 1), 9, text_align="left", text_baseline="bottom", offset=(0, -4))
    return [kit.figure(plot(stood if name == "step-after" else None, axis("x", ticks=[date(year, 1, 1) for year in (1610, 1700, 1789)], tick_format="%Y", flush=True), axis("y", ticks=(0, 5, 10, 15)),
                            line(count, curve=name, stroke=INK if name == "step-after" else FAINT, stroke_width=1.6), dots(count, radius=2.4, fill=INK if name == "step-after" else FAINT), y=(0, 16), **SMALL),
                       code=f'curve="{name}"', caption=words) for name, words in says.items()]


def stage(time) -> list[Element]:
    return [
        kit.section("A mark makes a claim", box(
            text("", classes="caption"), [text(of.name, classes="label") for of in VARIABLES],
            [[text(word, classes=["code", "word"]), [cell(word, place) for place in range(len(VARIABLES))]] for word in MARKS], classes="crossing"),
            note="One word a row. A grey mark says what is not so. A black one with grey words says too little, or cannot be read.", code="from sigil.plot import line, area, bars, dots, rules, label"),
        kit.section("From one datum to the next", kit.comparison(*curves()), minor=True, note="How many had been found, 1610 to 1789. Only one of the five was ever so.", code="line(known, curve=…)"),
    ]
