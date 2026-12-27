"""One harbour by day, a sheet that makes it night, and what becomes of each thing in it while the one goes over into the other."""

from typing import NamedTuple

from sigil import Graphics, kit
from sigil.color import css
from sigil.elements import Tree, box, row, rule, text, var

from .articles import BOATS

FADE = 0.9                                      # seconds
STEP = 0.18                                     # from one still to the next
INK, RED, GREY, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "rule"))

DAY = [
    rule(":root", background="#f3e2c6", color="#2b2a33", font_family="system-ui", padding=(30, 34, 24), justify_content="space-between",
         position="relative", overflow="hidden", transition=f"background {FADE}s ease-in-out", variables={"soft": "#8a7452"}),
    rule(".sun", position="absolute", right=60, top=34, width=118, height=118, border_radius=59, background="#ee7f3a",
         transition=f"{FADE}s ease-in-out"),
    rule(".sea", position="absolute", left=0, right=0, bottom=0, height=128, background="#7fb0ad", transition=f"background {FADE}s ease-in-out"),
    rule(".place", font_size=62, font_weight=700, letter_spacing=-2, line_height=1),
    rule(".said", font_size=15, color=var("soft")),
    rule(".boat", flex_grow=1, flex_basis=0, padding=(14, 16), gap=3, border_radius=12, background="#fffaf0",
         transition=f"background {FADE}s ease-in-out"),
    rule(".hour", font_size=26, font_weight=600, font_variant_numeric="tabular-nums", line_height=1.1),
    rule(".kind", font_size=14.5),
    rule(".advice", font_size=13, color=var("soft")),
]
NIGHT = [
    rule(":root", background="#0d1424", color="#dfe6f5", variables={"soft": "#8494bb"}),
    rule(".sun", translate_x=-120, translate_y=-6, scale=0.5, background="#eef0f7"),
    rule(".sea", background="#16304a"),
    rule(".boat", background="#1b2742"),
]


def harbour(**stated):
    """The boats of the day at a quay. Nothing in it says which it is, day or night."""
    return box(
        box(classes="sea", key="sea"), box(classes="sun", key="sun"),
        box(text("Harbour", classes="place", key="place"), text("Three boats, and the tide does not wait for them.", classes="said", key="said"), gap=6),
        row((box(text(hour, classes="hour"), text(boat, classes="kind"), text(note, classes="advice"), classes="boat", key=f"boat {at}")
             for at, (hour, boat, note) in enumerate(BOATS)), gap=14),
        key="ground", **{"height": "100%"} | stated)


class Turned(NamedTuple):
    """What a tree of the harbour was at each hundredth of a second after it was made night, and its picture at every step."""
    colors: dict[str, list[str]]
    places: list[float]
    pictures: list


SIZE = 640, 330
# What is followed: its name on the chart, the part, and the declaration; those the parts of are handed on have no time.
FOLLOWED = [("Ground", "ground", "background"), ("Sea", "sea", "background"), ("Cards", "boat 0", "background"), ("Disc", "sun", "background"),
            ("Words", "place", "color"), ("Small words", "said", "color")]


def turned(back_at: float | None = None, until: float = FADE) -> Turned:
    """The harbour made night, and day again after ``back_at`` seconds where that is said."""
    tree = Tree(*SIZE)
    tree.render(harbour(stylesheet=DAY))
    tree.update(0)
    tree.render(harbour(stylesheet=[*DAY, *NIGHT]))
    colors, places, pictures = {name: [] for name, *_ in FOLLOWED}, [], []
    for hundredth in range(round(until * 100) + 1):
        if back_at is not None and hundredth == round(back_at * 100):
            tree.update(hundredth / 100)
            tree.render(harbour(stylesheet=DAY))
        tree.update(hundredth / 100)
        for name, part, declared in FOLLOWED:
            placed = tree.find(part)
            colors[name].append(css(placed.own[declared] if declared == "background" else placed.inherited["color"]))
        places.append((SIZE[0] - 60 - 59 - tree.bounds("sun").center[0]) / 120)
        if back_at is None and hundredth % round(STEP * 100) == 0:
            pictures.append(tree.picture())
    return Turned(colors, places, pictures)


def in_time(pen: Graphics, seen: Turned) -> None:
    """What each thing was at every moment of the change, under the still of that moment."""
    count = len(seen.pictures)
    wide = (pen.width + 16) / count
    left, right, high = (wide - 16) / 2, pen.width - (wide - 16) / 2, 17
    pen.text_style(kit.SANS, 11.5, font_variant_numeric="tabular-nums")

    def at(second: float) -> float:
        return left + (right - left) * second / FADE

    foot = 22 * len(FOLLOWED) + 54
    for name, y in zip(seen.colors, range(0, 1000, 22)):
        colors = seen.colors[name]
        pen.no_stroke()
        pen.fill(INK)
        pen.text(name, 0, y + 13)
        for hundredth, color in enumerate(colors[:-1]):
            pen.fill(color)
            pen.rect(at(hundredth / 100), y, at((hundredth + 1) / 100) - at(hundredth / 100) + 1, high)
        pen.no_fill()
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.rect(at(0), y, at(FADE) - at(0), high)
        if len({*colors}) <= 2:
            pen.no_stroke()
            pen.fill(RED)
            pen.text("at once", at(FADE) + 10, y + 13)
        else:
            pen.no_stroke()
            pen.fill(GREY)
            pen.text(f"{FADE} s", at(FADE) + 10, y + 13)
    top = 22 * len(FOLLOWED) + 4
    pen.no_stroke()
    pen.fill(INK)
    pen.text("Disc’s place", 0, top + 24)
    pen.no_fill()
    pen.stroke(HAIR)
    pen.stroke_width(1)
    pen.lines([(at(0), top, at(FADE), top), (at(0), top + 40, at(FADE), top + 40)])
    pen.stroke(INK)
    pen.stroke_width(2)
    pen.polygon([(at(hundredth / 100), top + 40 - 40 * place) for hundredth, place in enumerate(seen.places)], closed=False)
    for still in range(count):
        x = at(still * STEP)
        pen.stroke(INK)
        pen.stroke_width(1)
        pen.line(x, foot - 4, x, foot + 2)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_align("center")
        pen.text(f"{still * STEP * 1000:.0f} ms", x, foot + 15)
    pen.text_align("left")


def turned_back(at: float = 0.4):
    """How far the disc has come where it is let go on, and where it is made day again on its way."""
    until = FADE + 0.4
    seen = {"let go on": turned(until=until).places, "turned back": turned(at, until).places}
    return kit.chart({name: [(hundredth / 100, place) for hundredth, place in enumerate(places)] for name, places in seen.items()}, marked="turned back",
                     x=(0, until), y=(0, 1), x_ticks={0: "0", at: f"{at} s", FADE: f"{FADE} s"}, y_ticks=(0, 0.5, 1), y_tick_format=".0%",
                     names_at={"let go on": 1.0, "turned back": 0.62}, height=300)
