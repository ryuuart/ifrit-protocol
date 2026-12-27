"""What a plot is read against, where that is hard: no room, no value, a limit with a name, and a foot that is not nought."""

from math import log10, pi, sqrt

from sigil import Graphics, Path, kit, scales
from sigil.color import mix
from sigil.elements import Element, box, text
from sigil.motion import keyframes
from sigil.plot import axis, bars, dots, label, plot, rules
from sigil.signals import computed

from plots.worlds import ASH, FAINT, FOLLOWED, INK, NAMED, PAPER, PLANETS, RULE, WARM, WORLDS, family, ink

ACROSS, UP = scales.log((5e3, 3e10)), scales.log((0.2, 5e5))
LAST_RED = sorted(WORLDS, key=lambda row: row["body"] == FOLLOWED)


# No room.

def short(value: float) -> str:
    """A large number in as few signs as it has: 10k, 1M, 10B."""
    for size, unit in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if value >= size:
            return f"{value / size:g}{unit}"
    return f"{value:g}"


def squeezed(width, height: float = 176, **said) -> Element:
    """The plot of the head at a width. How many numbers there are is the axis's own affair, how they are written is told to it."""
    return plot(axis("x", tick_format=short, label="km"), axis("y", tick_format=short, label="days"), dots(LAST_RED, x="distance_km", y="period_d", radius=2, fill=ink), x=ACROSS, y=UP, width=width, height=height, font_size=9.5, **said)


def narrowing() -> Element:
    return box([kit.figure(squeezed(width), caption=f"{width} wide") for width in (560, 330, 190, 110, 64)], flex_direction="row", justify_content="space-between")


BREATH = keyframes([(0, 1.0), (4, 0.0, "cubic-in-out"), (5, 0.0), (9, 1.0, "cubic-in-out"), (10, 1.0)])


def breathing(time) -> Element:
    wide = computed(lambda: 70 + 575 * BREATH((time() + 0.95) % 10))
    return kit.figure(squeezed(wide, 190), caption=computed(lambda: f"{wide():.0f} wide. Numbers may go, since the ones that stay say where they were."))


def broken(name: str) -> str:
    """A name in two lines, as short as it can be."""
    return f"{name[:3]}-\n{name[3:]}" if len(name) > 4 else name


def named() -> list[Element]:
    """Nine bars and the names of nine planets, where there is no room for them side by side."""
    data = [(name, NAMED[name]["radius_km"]) for name in PLANETS]
    across = [(size, name) for name, size in data]
    same = dict(height=150, font_size=9.5)
    foot = rules(y=0, stroke=INK)
    return [
        kit.figure(plot(axis("x", line=False, tick_size=0), bars(data, fill=FAINT), foot, y=(0, 72_000), **same), label="Left out", caption="Each second bar is nobody's."),
        kit.figure(plot(axis("x", ticks=PLANETS, tick_format=broken, line=False, tick_size=0), bars(data, fill=FAINT), foot, y=(0, 72_000), **same), label="Broken", caption="They are there, and are spelt out."),
        kit.figure(plot(axis("y", ticks=PLANETS, line=False, tick_size=0), bars(across, fill=INK), rules(x=0, stroke=INK), x=(0, 72_000), y=scales.band(PLANETS[::-1], padding=0.2), **same), label="Across", caption="A name is as wide as it likes."),
    ]


# No value.

TURNS = [row for row in WORLDS if row["turn_d"] is not None]
BACKWARD, UNKNOWN = [row for row in TURNS if row["turn_d"] <= 0], [row for row in WORLDS if row["turn_d"] is None]


def dropped(told: bool) -> Element:
    """How long a day is by how large the body is, on two logarithmic scales, with or without a word for the rows that have no place there."""
    sizes, gutter = scales.log((4, 120_000)), 58
    days = plot(axis("x", ticks=(10, 100, 1000, 10_000, 100_000), tick_format=",", label=None if told else "radius, km"), axis("y", ticks=(1, 10, 100), tick_format=lambda day: f"{day:g} days" if day == 100 else f"{day:g}", margin=gutter),
                dots(sorted(TURNS, key=lambda row: row["body"] == FOLLOWED), x="radius_km", y="turn_d", radius=2.8, fill=ink if told else lambda row: ink(row, FAINT)), x=sizes, y=scales.log((0.25, 200)), height=170, color=INK if told else ASH, font_size=9.5)
    if not told:
        return days
    strips = plot(axis("y", ticks=("backward", "not given"), line=False, tick_size=0, margin=gutter), rules(y=("backward", "not given"), stroke=RULE),
                  dots([(row["radius_km"], kind) for kind, rows in (("backward", BACKWARD), ("not given", UNKNOWN)) for row in rows], radius=5, symbol=TICK, fill=INK),
                  [label(row["body"], row["radius_km"], kind, text_baseline="bottom", offset=(across, -5)) for kind, rows in (("backward", BACKWARD), ("not given", UNKNOWN)) for row in rows
                   for across in ({"Nix": -11, "Hydra": 15, "Hyperion": -20, "Nereid": 18}.get(row["body"], 0),)],
                  x=sizes, y=scales.point(("not given", "backward"), padding=0.5), height=58, font_size=9.5)
    return box(days, strips, gap=2)


TICK = Path.rect(-0.12, -1, 0.24, 2)            # what stands for a row whose place across is all that is known


# A limit with a name.

SATURN_RADIUS = 60_268                          # at its equator, in km
KEPT_OPEN = 133_589, 325                        # the gap that Pan keeps open in ring A: its middle and its width, in km
RINGS = {"D": (66_900, 74_510, 0.08), "C": (74_658, 91_975, 0.3), "B": (91_975, 117_507, 0.85), "A": (122_340, 136_780, 0.6), "F": (139_700, 139_950, 0.6), "G": (166_000, 173_000, 0.08)}
FAR = 52_000, 262_000                           # what is seen of it, in km from its middle
ICE = 0.9                                       # g/cm³
# How near a body as yielding as a fluid may come, in km. Only what Saturn weighs counts, and not how large it is.
ROCHE = 2.44 * (3 * NAMED["Saturn"]["mass_kg"] / (4 * pi * ICE * 1e3)) ** (1 / 3) / 1e3


ROOM = 143_000                                  # where the words for what is in ring A stand, in km


def rings() -> Element:
    """Saturn from over its pole, as far out as Enceladus, along the same line that its moons stand on. The rings are round, as they are."""
    near = [row for row in family("Saturn") if row["distance_km"] < 250_000]

    def round_it(pen: Graphics, field):
        unit = field.x(1) - field.x(0)
        x, y = field.x(0), (field.top + field.bottom) / 2
        pen.no_stroke()
        pen.fill(INK)
        pen.circle(x, y, SATURN_RADIUS * unit)
        pen.no_fill()
        for inner, outer, dark in RINGS.values():
            pen.stroke(mix(PAPER, INK, dark))
            pen.stroke_width((outer - inner) * unit)
            pen.circle(x, y, (inner + outer) / 2 * unit)
        pen.stroke(PAPER)
        pen.stroke_width(KEPT_OPEN[1] * unit)
        pen.circle(x, y, KEPT_OPEN[0] * unit)
        pen.stroke(INK)
        pen.stroke_width(1)
        for row in near[1:]:
            pen.stroke_dasharray((2, 3))
            pen.circle(x, y, row["distance_km"] * unit)
        pen.stroke_dasharray(None)
        for color, width in ((PAPER, 5), (INK, 1.6)):
            pen.stroke(color)
            pen.stroke_width(width)
            pen.circle(x, y, ROCHE * unit)
        # What leads from the limit, and from Pan, to where there is room for words is in paper over the ring and in ink beyond.
        edge, clear = RINGS["A"][1], field.x(ROOM)
        for height, radius in ((0.9, ROCHE), (0.5, near[0]["distance_km"])):
            up = field.y(height)
            left, turn = (x + sqrt((far * unit) ** 2 - (up - y) ** 2) for far in (radius, edge))
            pen.stroke_width(1)
            pen.stroke(PAPER)
            pen.line(left, up, turn, up)
            pen.stroke(INK)
            pen.line(turn, up, clear - 5, up)

    return plot(round_it, dots(near, x="distance_km", y=lambda row: 0.5, radius=4, fill=INK, stroke=PAPER, stroke_width=1.5),
                [label(row["body"], ROOM if row is near[0] else row["distance_km"], 0.5, text_align="left", offset=(0 if row is near[0] else 9, 0)) for row in near],
                [label(name, (inner + (ROCHE if name == "A" else outer)) / 2, 0.12, color=PAPER if dark > 0.5 and name != "F" else INK, offset=(10 if name == "F" else 0, 0), font_weight=700) for name, (inner, outer, dark) in RINGS.items()],
                label(f"Roche's limit,\nabout {round(ROCHE, -4):,.0f} km,\nfor ice of {ICE} g/cm³", ROOM, 0.9, text_align="left", text_baseline="top", offset=(0, -6), font_weight=700),
                label(f"{FOLLOWED} is {(NAMED[FOLLOWED]['distance_km'] - FAR[1]) / (FAR[1] - FAR[0]):.1f} times this width farther on \N{RIGHTWARDS ARROW}", FAR[1], 0.9, text_align="right", offset=(-2, 0), color=WARM, background=PAPER, padding=(2, 5), font_weight=700),
                axis("x", ticks=(60_000, 100_000, 150_000, 200_000, 250_000), tick_format=lambda km: f"{km:,.0f}" + (" km from the middle" if km == 250_000 else ""), flush=True),
                x=FAR, y=(0, 1), clip=True, height=190, font_size=10.5)


LUMP = Path.polygon([(0.2, -1.05), (1, -0.45), (0.75, 0.5), (0.15, 0.7), (-0.35, 1), (-1.05, 0.25), (-0.7, -0.6)])
PULLED_ROUND = 200                              # km. Round about this size a body of ice is strong enough to pull itself round
UNSEEN = "Puck", "Nereid"                       # what shape these are has not been seen well enough to say
LUMPS = "Phobos", "Deimos", "Amalthea", "Thebe", "Himalia", "Pan", "Hyperion", "Phoebe", "Proteus", "Nix", "Hydra"


def limit() -> Element:
    """Every body by its radius, those that are round and those that are not, with the size at which one is said to become the other."""
    placed = [(row["radius_km"], 0 if row["body"] in LUMPS else 1, row) for row in LAST_RED if row["body"] not in UNSEEN]
    of = dict(fill=lambda one: ink(one[2]))
    return plot(axis("x", ticks=(10, 100, 1000, 10_000, 100_000), tick_format=lambda km: f"{km:,.0f}" + (" km" if km == 10 else ""), flush=True), rules(y=(0, 1), stroke=RULE),
                dots([one for one in placed if one[1]], radius=3.6, **of), dots([one for one in placed if not one[1]], radius=4, symbol=LUMP, **of),
                rules(x=PULLED_ROUND, stroke=INK, stroke_dasharray=(4, 3)), label("200 km, said to be enough", PULLED_ROUND, 1.72, text_align="left", offset=(7, 0), font_weight=700),
                label("Mimas is round at 198", 198, 1, text_align="right", offset=(-8, -11)), label("Proteus is not, at 208", 208, 0, text_align="left", offset=(8, -12)),
                label("round", 4, 1, text_align="left", background=PAPER, padding=(0, 6, 0, 0), color=ASH), label("lumps", 4, 0, text_align="left", background=PAPER, padding=(0, 6, 0, 0), color=ASH),
                x=scales.log((4, 120_000)), y=(-0.6, 2), height=170, font_size=10)


# A foot that is not nought.

PAIR = [("Venus", NAMED["Venus"]["radius_km"]), ("Earth", NAMED["Earth"]["radius_km"])]
CLIMB = keyframes([(0, 0.0), (1.5, 0.0), (5.5, 6000.0, "quad-in-out"), (9, 6000.0), (10, 0.0, "cubic-in-out")])


def cut(time) -> list[Element]:
    """Two radii as bars from a foot that climbs, what they are drawn as beside what they are, and the same two as dots."""
    foot = computed(lambda: CLIMB((time() + 5.2) % 10))
    up = computed(lambda: (foot(), 6600))
    true = PAIR[1][1] / PAIR[0][1]
    drawn = computed(lambda: (PAIR[1][1] - foot()) / (PAIR[0][1] - foot()))
    read = axis("y", ticks=4, tick_format=",.0f", margin=40)
    return [
        kit.figure(plot(read, bars(PAIR, width=44, fill=INK), axis("x", tick_size=0), x=scales.band(("Venus", "Earth"), padding=0.3), y=up, height=190, font_size=10.5),
                   text(computed(lambda: f"{drawn():.2f} to 1"), font_size=34, font_weight=700, letter_spacing="-0.03em", line_height=1, font_variant_numeric="tabular-nums"),
                   label="Bars", caption=computed(lambda: f"What is drawn, from a foot at {foot():,.0f} km. Earth is {true:.2f} times Venus.")),
        kit.figure(plot(read, rules(x=("Venus", "Earth"), stroke=RULE), dots(PAIR, radius=5, fill=INK), axis("x", tick_size=0), x=scales.band(("Venus", "Earth"), padding=0.3), y=up, height=190, font_size=10.5),
                   text(computed(lambda: f"{true:.2f} to 1"), font_size=34, font_weight=700, letter_spacing="-0.03em", line_height=1, font_variant_numeric="tabular-nums"),
                   label="Dots", caption="A place has no length to be wrong about. It is read off the axis, cut or not."),
    ]


def feet() -> list[Element]:
    """Two radii as bars on a logarithmic axis. How long they are is up to whoever chose where it begins."""
    pair = [("Titan", NAMED["Titan"]["radius_km"]), ("Earth", NAMED["Earth"]["radius_km"])]
    made = []
    for foot in (1, 100, 2000):
        ratio = log10(pair[1][1] / foot) / log10(pair[0][1] / foot)
        made.append(kit.figure(plot(axis("y", ticks=(1, 10, 100, 1000, 10_000) if foot == 1 else (100, 1000, 10_000) if foot == 100 else (2000, 5000, 10_000), tick_format=","), bars(pair, width=30, fill=lambda one: WARM if one[0] == FOLLOWED else INK),
                                    axis("x", tick_size=0), x=scales.band(("Titan", "Earth"), padding=0.2), y=scales.log((foot, 10_000)), height=190, font_size=10.5),
                               text(f"{ratio:.2f} to 1", font_size=22, font_weight=700, letter_spacing="-0.02em", line_height="34px"), label=f"From {foot:,}"))
    return made


def stage(time) -> list[Element]:
    kept = f"{len(TURNS) - len(BACKWARD)} dots for {len(WORLDS)} bodies"
    return [
        kit.section("The room there is", narrowing(), kit.columns(breathing(time), kit.section("Nine names", kit.comparison(*named()), minor=True, note="And their radii. A name that is gone cannot be guessed."), spans=(6, 6)),
                    note="The plot of the head as it narrows: days to go round, by kilometres from what is gone round.", code='axis("x", tick_format=short)'),
        kit.columns(
            kit.section("What is not there", kit.comparison(
                kit.figure(dropped(False), label=kept, caption=f"How many days it takes to turn once. {len(BACKWARD) + len(UNKNOWN)} rows are gone, and nothing says so."),
                kit.figure(dropped(True), label="Accounted for", caption=f"{len(BACKWARD)} turn backward, so their days are below nought. For {len(UNKNOWN)} the table has none, and Hyperion has none to give: it tumbles.")), note="A gap is of two kinds."),
            kit.section("A line that is a rule of thumb", limit(), text("A body large enough pulls itself round. Where that begins hangs on what it is made of, and how warm it has been. Puck and Nereid are left out, as nobody has seen them well.", classes="caption")), spans=(8, 4)),
        kit.section("A limit with a cause", rings(), text("Nearer than this, Saturn pulls the two sides of a body apart harder than its own weight holds it together, if it is as yielding as a fluid and as dense as this ice. The line falls inside ring A. Rings D, C and B lie within it. A little beyond are the edge of A, and Pan, in a gap that it keeps open; then the thin rings F and G, and the moons. A stiffer or a denser body may come nearer.", classes="caption"),
                    note="Saturn seen from over its pole. The moons stand at their distances, and the rings where they are."),
        kit.columns(
            kit.section("A bar's nought is owed", kit.comparison(*cut(time)), note="The foot climbs from 0 to 6,000 km."),
            kit.section("No nought to be had", kit.comparison(*feet()), note=f"On a logarithmic axis. Earth is {NAMED['Earth']['radius_km'] / NAMED['Titan']['radius_km']:.2f} times Titan."), spans=(6, 6)),
    ]
