"""The head: how long each body takes to go round against how far off it is, from even scales to logarithmic ones and back.

The scale is `symlog` all the way. Its constant is how far from nought it stays even: far more than the farthest body and the whole plot is
even, far less than the nearest and it is logarithmic. So one number goes from one to the other, and every step between is a scale too.
"""

from math import exp, pi
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, kit, scales, use_frame
from sigil.color import with_alpha
from sigil.elements import Element, text
from sigil.motion import keyframes, smoothstep
from sigil.plot import Field, axis, dimension, dots, label, plot, rules
from sigil.signals import computed, signal

from plots.worlds import ASH, FAINT, FOLLOWED, INK, NAMED, PAPER, ROUND, RULE, SUN_KG, WORLDS, family, ink, tens

LOOP = 16.0                                     # seconds from one beginning to the next
WAY = keyframes([(2.5, 0.0), (5.5, 1.0, "cubic-in-out"), (15.0, 1.0), (LOOP, 0.0, "cubic-in-out")])     # from even, 0, to logarithmic, 1
EVEN, LOGARITHMIC = 5.0, -5.0                   # the powers of ten the constant goes between
ACROSS, UP = (0.007, 16_000), (0.2, 420_000)    # millions of kilometres, and days
GRAVITY = 6.6743e-11

DISTANCES = {0.01: "10 thousand km", 0.1: "100 thousand", 1: "1 million", 10: "10 million", 100: "100 million", 1000: "1 billion", 10_000: "10 billion"}
BILLIONS = {thousand * 1000: f"{thousand} billion km" for thousand in range(3, 16, 3)}
DAYS = 1, 10, 100, 1000, 10_000, 100_000
YEARS = {365.25: "1 year", 3652.5: "10", 36_525: "100"}

# Where a name stands about its dot, where that is not at the right of it, and by how much it is moved from there.
SIDES = {name: ("left", 0, 0) for name in ("Titan", "Tethys", "Rhea", "Umbriel", "Oberon", "Proteus", "Puck", "Pan")} | {"Miranda": ("left", 0, -3)}
# Where the name of a line stands about its end, and to which side of there.
ENDS = {"Sun": ("right", -7, 3), "Neptune": ("right", -7, 3), "Earth": ("right", 24, -6), "Pluto": ("right", -7, 3), "Uranus": ("right", -7, 1), "Jupiter": ("left", 8, 2)}


class Fit(NamedTuple):
    """One centre by what goes round it: how many, how steep a line through them is, how high, and what the centre weighs by it."""

    about: str
    count: int
    slope: float | None
    days: float                                 # what one a million kilometres off would take, by a line of slope 3/2 through the middle of them
    weighed: float
    measured: float


def far(row: dict) -> float:
    return row["distance_km"] / 1e6


def fitted(about: str) -> Fit:
    """What goes round one centre, with a line through it. How high the line is weighs the centre: M = 4π² a³ / G T²."""
    rows = family(about)
    distance, period = np.log([far(row) for row in rows]), np.log([row["period_d"] for row in rows])
    days = exp(float(np.mean(period - 1.5 * distance)))
    return Fit(about, len(rows), float(np.polyfit(distance, period, 1)[0]) if len(rows) > 1 else None, days,
               4 * pi ** 2 * 1e27 / (GRAVITY * (days * 86_400) ** 2), SUN_KG if about == "Sun" else NAMED[about]["mass_kg"])


FITS = {about: fitted(about) for about in ROUND}
def by_itself(row: dict) -> float:
    """What a body says that the one it goes round weighs, by how far off it is and how long it takes."""
    return 4 * pi ** 2 * (row["distance_km"] * 1e3) ** 3 / (GRAVITY * (row["period_d"] * 86_400) ** 2)


FARS, PERIODS = np.array([far(row) for row in WORLDS]), np.array([row["period_d"] for row in WORLDS])


def bent(domain: tuple[float, float], share: float) -> scales.Scale:
    """The scale at a share of the way from even to logarithmic."""
    return scales.symlog(domain, constant=10 ** (EVEN + (LOGARITHMIC - EVEN) * share))


def cleared(pen: Graphics, words: str, x: float, y: float, color: str, alpha: float):
    """Words with paper round their letters, so that a line that passes behind them is cut."""
    pen.no_fill()
    pen.stroke(with_alpha(PAPER, alpha))
    pen.stroke_width(3)
    pen.text(words, x, y)
    pen.no_stroke()
    pen.fill(with_alpha(color, alpha))
    pen.text(words, x, y)


def head(time) -> tuple[Element, Element]:
    """The plot, and the line under it that says what the pointer has found."""
    share = computed(lambda: WAY(time() % LOOP))
    found, where = signal(FOLLOWED), {}

    def there() -> float:
        """How much of what is only true on logarithmic scales is there: it comes once every body stands still."""
        return smoothstep(5.4, 6.6, time() % LOOP) * smoothstep(0.96, 1.0, share())

    def trails(pen: Graphics, field: Field):
        """The way each body has come from where it stood on even scales."""
        where["field"] = field
        ways = np.array([(field.x.replace(constant=scale)(FARS), field.y.replace(constant=scale)(PERIODS))
                         for scale in 10 ** np.linspace(EVEN, EVEN + (LOGARITHMIC - EVEN) * share(), 48)])
        pen.no_fill()
        pen.stroke_width(0.7)
        for place, row in enumerate(WORLDS):
            pen.stroke(with_alpha(ink(row, FAINT), 0.9 if row["body"] == FOLLOWED else 0.5))
            pen.polygon(ways[:, :, place], closed=False)

    def lines(pen: Graphics, field: Field):
        """A line of slope 3/2 through each family, a little past both ends of it, with its name at the far one."""
        shown = there()
        if not shown:
            return
        for about, fit in FITS.items():
            rows = family(about)
            near, end = far(rows[0]) / 1.25, far(rows[-1]) * (1.25 if len(rows) > 1 else 1.6)
            if len(rows) == 1:
                near /= 1.3
            end = near * (end / near) ** shown
            (left, low), (right, high) = field.at(near, fit.days * near ** 1.5), field.at(end, fit.days * end ** 1.5)
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1)
            pen.line(left, low, right, high)
            align, across, down = ENDS.get(about, ("left", 6, -6))
            pen.text_align(align, "alphabetic")
            pen.text_style(font_size=12, font_weight=700)
            cleared(pen, f"round {'the ' if about == 'Sun' else ''}{about}", right + across, high + down, INK, shown)

    def names(pen: Graphics, field: Field):
        """Every name beside its dot. On even scales only those far out have room for one."""
        arrived, first = smoothstep(0.86, 1.0, share()), 1 - smoothstep(0.0, 0.3, share())
        for row in WORLDS:
            alpha = max(arrived, first if far(row) > 700 else 0)
            if not alpha:
                continue
            x, y = field.at(far(row), row["period_d"])
            side, across, down = SIDES.get(row["body"], ("right", 0, 0)) if arrived else ("right", 0, 0)
            chosen = row["body"] == found()
            pen.text_style(font_size=10, font_weight=700 if chosen or row["body"] == FOLLOWED else 400)
            pen.text_align("left" if side == "right" else "right", "middle")
            place = x + (across + 6 if side == "right" else across - 6 - 3 * chosen), y + down
            cleared(pen, row["body"], *place, ink(row), alpha)
            if chosen:
                pen.no_fill()
                pen.stroke(ink(row))
                pen.stroke_width(1.2)
                pen.circle(x, y, 6.5)

    def weighing():
        """From the line Titan is on up to Neptune's. How far apart the two are is how much lighter Neptune is."""
        if there() < 0.5:
            return None
        off, saturn, neptune = 2.9, FITS["Saturn"], FITS["Neptune"]
        low, high = (fit.days * off ** 1.5 for fit in (saturn, neptune))
        return [dimension(None, (off, low), (off, high), color=INK),
                label(f"{high / low:.2f} times as long,\n{saturn.weighed / neptune.weighed:.1f} times as light a planet", off, high, text_align="right", text_baseline="bottom",
                      offset=(-10, 2), font_size=10.5)]

    def shown(ticks: dict, low: float, high: float, **said):
        """An axis whose numbers come and go: there is one set for even scales and one for logarithmic ones."""
        alpha = smoothstep(low, high, share()) if high > low else 1 - smoothstep(high, low, share())
        color = with_alpha(ASH, alpha)
        return axis(ticks=tuple(ticks), tick_format=ticks.get, color=color, stroke=color, line=False, **said) if alpha else None

    chart = plot(
        rules(x=tuple(DISTANCES), y=DAYS, stroke=RULE),
        computed(lambda: shown(dict(DISTANCES), 0.75, 0.95, of="x", margin=34)), computed(lambda: shown(BILLIONS, 0.3, 0.0, of="x", margin=34)),
        computed(lambda: shown({days: f"{days:,}" + (" day" if days == 1 else " days" if days == 10 else "") for days in DAYS}, 0.75, 0.95, of="y", margin=58)),
        computed(lambda: shown({days: f"{days:,}" for days in range(100_000, 400_001, 100_000)}, 0.3, 0.0, of="y", margin=58)),
        computed(lambda: shown(YEARS, 0.75, 0.95, of="y", anchor="right", margin=44)),
        trails, lines,
        dots(WORLDS, x=far, y="period_d", radius=3.2, fill=ink), names, computed(weighing),
        x=computed(lambda: bent(ACROSS, share())), y=computed(lambda: bent(UP, share())), height=700, font_size=10.5)

    @use_frame
    def point(frame: Frame):
        """The body nearest the pointer, or the one that is followed."""
        field, (x, y) = where.get("field"), chart.to_local(frame.pointer.x, frame.pointer.y)
        if field is None or not (frame.pointer.inside and field.left <= x <= field.right and field.top <= y <= field.bottom):
            found.set(FOLLOWED)
            return
        found.set(min(WORLDS, key=lambda row: np.hypot(*np.subtract(field.at(far(row), row["period_d"]), (x, y))))["body"])

    def told() -> str:
        row = NAMED[found()]
        return (f"{row['body']}: {row['distance_km']:,.0f} km from {'the ' if row['about'] == 'Sun' else ''}{row['about']}, round it in {row['period_d']:,g} days. "
                f"By that alone, {'the ' if row['about'] == 'Sun' else ''}{row['about']} weighs {tens(by_itself(row))} kg.")

    return chart, text(computed(told), classes="label")


def weighed() -> Element:
    """The eight centres, weighed by how high their lines are, beside what the table and the Sun's own figure say."""
    def figure(kilograms: float) -> str:
        share = kilograms / 1e24
        return f"{float(f'{share:.4g}'):,.0f}" if share >= 1000 else f"{share:#.4g}"

    return kit.table([(fit.about, fit.count, "" if fit.slope is None else f"{fit.slope:.3f}", figure(fit.weighed), figure(fit.measured), f"{fit.weighed / fit.measured:.3f}")
                      for fit in FITS.values()], heads=("round", "bodies", "slope", "weighed, 10²⁴ kg", "measured", "ratio"))


def misfits() -> Element:
    """What each body alone says its centre weighs, in times what that weighs. One upright is all of them agreeing."""
    placed = [(by_itself(row) / FITS[row["about"]].measured, row["about"], row) for row in sorted(WORLDS, key=lambda row: row["body"] == FOLLOWED)]
    return plot(
        axis("x", ticks=(1, 1.05, 1.1, 1.15), tick_format="{:.2f}", line=False), axis("y", line=False, tick_size=0, tick_padding=10), rules(x=1, stroke=INK), rules(y=ROUND, stroke=RULE),
        dots(placed, radius=3.2, fill=lambda one: ink(one[2])),
        [label(name, by_itself(NAMED[name]) / FITS[NAMED[name]["about"]].measured, NAMED[name]["about"], text_align=align, offset=(7 if align == "left" else -7, -7))
         for name, align in (("Moon", "left"), ("Neptune", "left"), ("Europa", "left"), ("Charon", "right"), ("Hydra", "right"), ("Nix", "right"))],
        x=(0.985, 1.19), y=scales.band(ROUND[::-1], padding=0.1), height=226, font_size=10.5)


def steps() -> list[Element]:
    """The same plot at five constants. The rules are the powers of ten."""
    made = []
    for constant in (100_000, 300, 10, 0.1, 0.0001):
        made.append(kit.figure(plot(
            rules(x=tuple(DISTANCES), y=DAYS, stroke=RULE), dots(WORLDS, x=far, y="period_d", radius=1.8, fill=ink),
            x=scales.symlog(ACROSS, constant=constant), y=scales.symlog(UP, constant=constant), height=180),
            code=f"scales.symlog(…, constant={constant:,g})"))
    return made


def stage(time) -> list[Element]:
    chart, said = head(time)
    return [
        kit.columns(
            kit.section("How long it takes, by how far it is", chart, said, note="In days and in kilometres. A line behind a dot is the way it came, out of the corner that even scales keep it in."),
            kit.section("How steep each line is", kit.numeral("3/2", caption="Days go as distance to this power, round whatever it is. How high a line lies is what that weighs."), weighed(),
                        kit.section("What does not fit", misfits(), text("Each body's own word for what its centre weighs, in times what is measured. Charon is an eighth of Pluto, and the law weighs both.", classes="caption"), minor=True)),
            spans=(8, 4)),
        kit.section("One number from even to logarithmic", kit.comparison(*steps()), minor=True, note="How far from nought the scale stays even. The rules are the powers of ten.", code="x=scales.symlog(DISTANCE, constant=…), y=scales.symlog(DAYS, constant=…)"),
    ]
