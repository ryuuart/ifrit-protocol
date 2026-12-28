"""What is read off the chart: how fast the narrows run, what goes through each strait, and the stream at four places by the hour."""

from math import floor

import numpy as np

from sigil import Graphics, kit
from sigil.elements import Element
from sigil.signals import Readable, computed

from .field import FLOW, HOURS, MILE
from .pen import DOT, FAINT, INK, RED, filled, pictured, stroked
from .plan import called
from .sea import sea
from .survey import diamonds, lettered, straits
from .tides import HIGH_WATER, from_high_water, set_and_rate, told


def in_the_narrows(hour: float) -> float:
    """The fastest water in the narrows between the two largest islands of the south, in knots."""
    here, narrows = sea(), straits()[0]
    line = here.across(narrows)[0]
    return float(np.hypot(*here.velocity(line, hour).T).max()) / MILE


def through_the_straits(hour: float) -> list[tuple]:
    here, rows = sea(), []
    for each in straits():
        one, other = each.islands
        first, second = (here.island_number(island, hour) * FLOW for island in each.islands)
        wide = float(np.hypot(*(each.ends[1] - each.ends[0]))) / MILE
        measured = [abs(here.through(each, hour, bow)) for bow in (0.0, 0.5, -0.4)]
        rows.append((f"{lettered(one)} to {lettered(other)}", f"{wide:.1f}", f"{first:.0f}", f"{second:.0f}", f"{abs(first - second):.0f}", *(f"{found:.0f}" for found in measured)))
    return rows


def round_of(place: tuple[float, float], hour: Readable[float]) -> Element:
    """The tip of the stream's arrow at a place through one tide, with a dot at every hour from high water, the first of them open, and the arrow as it is now."""
    here = sea()
    tips = np.array([here.velocity(np.array([place]), each)[0] for each in np.linspace(0, HOURS, 97)]) / MILE
    reach = float(np.abs(tips).max())

    def draw(pen: Graphics) -> None:
        middle = np.array([pen.width / 2, pen.height / 2])
        size = 0.42 * pen.height / max(reach, 0.15)
        stroked(pen, FAINT, 0.7)
        for ring in (np.arange(1, 7) * (0.1 if reach < 1 else 2)):
            if ring <= 1.2 * max(reach, 0.15):
                pen.circle(*middle, ring * size)
        pen.line(middle[0], 0, middle[0], pen.height)
        pen.line(0, middle[1], pen.width, middle[1])
        stroked(pen, INK, 1.1)
        pen.polygon(middle + tips * size)
        filled(pen, INK)
        hourly = middle + np.array([here.velocity(np.array([place]), HIGH_WATER + each)[0] for each in range(12)]) / MILE * size
        pen.instances(DOT, hourly[1:], scale=1.9)
        stroked(pen, INK, 1.3)
        pen.circle(*hourly[0], 3.2)
        way = here.velocity(np.array([place]), hour())[0] / MILE * size
        stroked(pen, RED, 2)
        pen.line(*middle, *(middle + way))
        filled(pen, RED)
        pen.circle(*(middle + way), 3.6)
    return pictured(draw, 96)


def tide_table(hour: Readable[float]) -> Element:
    """What each diamond stands for: where the stream goes and how fast, hour by hour from high water, with the row of this hour in red."""
    known = [set_and_rate(place) for place in diamonds()]
    rows = []
    for index, after in enumerate(range(-6, 7)):
        cells = [f"{after:+d}".replace("-", "\u2212") if after else "HW"]
        for each in known:
            _, true, springs, neaps = each[index]
            cells += ["slack" if springs < 0.05 else f"{true:03.0f}°", f"{springs:.1f}", f"{neaps:.1f}"]
        rows.append(tuple(cells))
    return kit.figure(kit.table(rows, heads=("hour", *(word for name in "ABCD" for word in (f"{name}  sets", "springs", "neaps"))), marked=computed(lambda: round(from_high_water(hour())) + 6),
                                grid_template_columns="1fr repeat(12, auto)", font_size=10.5, line_height="8px"),
                      label="What the four diamonds stand for", code="set_and_rate(place)",
                      caption="Where the stream goes, by the compass, and how fast in knots, for each hour from high water. Neaps have half of the tide in them and all of the steady stream, so between the two a rate is read by eye. The row of this hour is red.")


def rounds(hour: Readable[float]) -> Element:
    """The round of the tide at each diamond."""
    names = (("A", "In the narrows"), ("B", "In the stream"), ("C", "In an eddy"), ("D", "At slack"))
    said = ("Along the strait or not at all. A ring is two knots.", "It never turns back. A ring is a tenth.", "The eddy is still in its middle, so the tide is most of it.", "No stream but the tide's: its round is about nothing.")
    return kit.comparison(*(kit.figure(round_of(place, hour), index=number, label=name, caption=words_of) for place, (number, name), words_of in zip(diamonds(), names, said)), gap=12)


def readings(hour: Readable[float]) -> Element:
    """The one very large figure, the numbers of the islands beside what is measured between them."""
    quarter = computed(lambda: floor(4 * hour()) / 4)
    peak = max(in_the_narrows(each) for each in np.linspace(0, HOURS, 49))
    least = min(in_the_narrows(each) for each in np.linspace(0, HOURS, 49))
    steady = float(np.hypot(*sea().grid.at(sea().ways[0], sea().across(straits()[0])[0]).T).max()) / MILE
    one, other = (called()[island].title() for island in straits()[0].islands)
    return kit.columns(
        kit.numeral(computed(lambda: f"{in_the_narrows(quarter()):.1f}"), unit="kn",
                    caption=computed(lambda: f"is the fastest water between {one} and {other}, by diamond A, {told(quarter())}. The steady stream alone goes at {steady:.1f} there. With the tide it goes from {least:.1f} to {peak:.1f}.")),
        kit.figure(kit.table(computed(lambda: through_the_straits(quarter())), heads=("strait", "miles", "one has", "other has", "difference", "measured", "bowed", "other way"),
                             grid_template_columns="1fr repeat(7, auto)"),
                   label="What an island's number is for",
                   caption="Every coast is one level line of the stream's number, or water would run through the land. The difference between two islands' numbers is then all that passes between them, "
                           "in thousands of cubic metres a second. It is measured by adding up speed and depth along a line across, and along two bowed ones: "
                           "whichever way it is crossed, as much goes through. What is left over is the grid."),
        spans=(4, 8))
