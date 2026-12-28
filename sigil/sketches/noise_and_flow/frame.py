"""What stands round a chart: its border and the scales on it, its compass, its title and the table of its tide."""

from functools import cache
from math import cos, pi, radians, tau

import numpy as np

from sigil import Graphics, Path, text

from .field import HEIGHT, HOURS, LATITUDE, MILE, RANGE, SEED, SURVEYED, VARIATION, WIDTH, YEARLY
from .lettering import Box
from .pen import ENGRAVED, INK, filled, stroked, words
from .plan import GAUGE, ROSE, TITLE, called
from .survey import FRAME, passages, straits
from .symbols import MAGENTA, PAPER, WATER_INK
from .tides import LEVELS, from_high_water, rise, safe

MINUTE = MILE * cos(radians(LATITUDE))          # units to a minute of longitude: the meridians draw together as they go north
MIDDLE = HEIGHT / 2                             # where the latitude of the sheet runs
WEST = 8 * 60                                   # minutes of longitude at the left of the border
MARGIN = "#f1ecdf"
BAND = 6.0


def down_at(minutes: float) -> float:
    """How far down the page so many minutes north of the middle latitude are."""
    return MIDDLE - minutes * MILE


def across_at(minutes: float) -> float:
    return FRAME + (minutes - WEST) * MINUTE


def degrees_and_minutes(minutes: float) -> str:
    whole, rest = divmod(round(minutes), 60)
    return f"{whole}°" if rest == 0 else f"{rest}′"


def graticule(pen: Graphics) -> None:
    """The parallels and the meridians, twenty minutes and half a degree apart."""
    stroked(pen, INK, 0.45, cap="butt")
    pen.line(FRAME, MIDDLE, WIDTH - FRAME, MIDDLE)
    for minutes in (WEST + 30, WEST + 60):
        pen.line(across_at(minutes), FRAME, across_at(minutes), HEIGHT - FRAME)


def border(pen: Graphics) -> None:
    """The scales of the sheet: a minute of latitude is a mile and is measured at the sides, and one of longitude, at the head and the foot, is shorter."""
    filled(pen, MARGIN, "evenodd")
    pen.path(Path.polygons([[(0, 0), (WIDTH, 0), (WIDTH, HEIGHT), (0, HEIGHT)],
                            [(FRAME, FRAME), (WIDTH - FRAME, FRAME), (WIDTH - FRAME, HEIGHT - FRAME), (FRAME, HEIGHT - FRAME)]]))
    filled(pen, INK)
    for minutes in range(-20, 20, 2):
        for x in (FRAME - BAND, WIDTH - FRAME + BAND / 2):
            pen.rect(x, down_at(minutes + 1), BAND / 2, MILE)
            pen.rect(x + BAND / 2, down_at(minutes + 2), BAND / 2, MILE)
    last = WEST + int((WIDTH - 2 * FRAME) / MINUTE)
    for minutes in range(WEST, last):
        for y in (FRAME - BAND, HEIGHT - FRAME + BAND / 2):
            pen.rect(across_at(minutes), y + BAND / 2 * (minutes % 2), MINUTE, BAND / 2)
    stroked(pen, INK, 0.6, cap="butt")
    ticks = [(FRAME - BAND - 4, y, FRAME - BAND, y) for y in map(down_at, range(-20, 21, 5))] + [(WIDTH - FRAME + BAND, y, WIDTH - FRAME + BAND + 4, y) for y in map(down_at, range(-20, 21, 5))]
    ticks += [(x, FRAME - BAND - 4, x, FRAME - BAND) for x in map(across_at, range(WEST, last + 1, 5))] + [(x, HEIGHT - FRAME + BAND, x, HEIGHT - FRAME + BAND + 4) for x in map(across_at, range(WEST, last + 1, 5))]
    pen.lines(np.array(ticks))
    for minutes in range(WEST + 10, last, 10):
        for y in (FRAME - BAND - 6.5, HEIGHT - FRAME + BAND + 12.5):
            words(pen, degrees_and_minutes(minutes) + (" E" if minutes % 60 == 0 else ""), across_at(minutes), y, 9.5 if minutes % 60 else 12, INK, 400 if minutes % 60 else 600, "center", ENGRAVED)
    for minutes in range(-10, 11, 10):
        for x in (FRAME - BAND - 6.5, WIDTH - FRAME + BAND + 12.5):
            with pen.state():
                pen.translate(x, down_at(minutes))
                pen.rotate(-pi / 2)
                words(pen, degrees_and_minutes(LATITUDE * 60 + minutes) + (" N" if minutes == 0 else ""), 0, 0, 9.5 if minutes else 12, INK, 400 if minutes else 600, "center", ENGRAVED)
    stroked(pen, INK, 0.7, cap="butt")
    pen.rect(FRAME, FRAME, WIDTH - 2 * FRAME, HEIGHT - 2 * FRAME)
    pen.rect(FRAME - BAND, FRAME - BAND, WIDTH - 2 * FRAME + 2 * BAND, HEIGHT - 2 * FRAME + 2 * BAND)
    stroked(pen, INK, 1.8)
    pen.rect(3, 3, WIDTH - 6, HEIGHT - 6)


def ring(pen: Graphics, reach: float, size: float, long: float) -> None:
    """A ring of a compass: a stroke for a degree, longer at five and at ten, and a figure at every thirty."""
    turns = np.arange(360)
    tall = np.where(turns % 10 == 0, long, np.where(turns % 5 == 0, 0.72 * long, 0.45 * long))
    out = np.column_stack([np.sin(np.radians(turns)), -np.cos(np.radians(turns))])
    stroked(pen, MAGENTA, 0.4, cap="butt")
    pen.lines(np.column_stack([out * (reach - tall)[:, None], out * reach]))
    stroked(pen, MAGENTA, 0.7)
    pen.circle(0, 0, reach)
    for turn in range(0, 360, 30):
        with pen.state():
            pen.rotate(radians(turn))
            words(pen, turn, 0, -(reach - long) + size * 0.86, size, MAGENTA, 400, "center", ENGRAVED)


def rose(pen: Graphics, x: float, y: float) -> None:
    """The compass: true north by the ring outside, where a magnet points by the one inside, and a star of eight points in the middle."""
    with pen.state():
        pen.translate(x, y)
        ring(pen, ROSE, 7.0, 5.0)
        with pen.state():
            pen.rotate(radians(VARIATION))
            ring(pen, ROSE * 0.70, 5.8, 3.8)
            stroked(pen, MAGENTA, 0.8)
            pen.line(0, 0, 0, -ROSE * 0.70)
        for count, turned, long, wide in ((8, 0.5, 0.36, 0.05), (4, 0.5, 0.40, 0.07), (4, 0.0, 0.47, 0.085)):
            for each in range(count):
                with pen.state():
                    pen.rotate(tau * (each + turned) / count)
                    waist = wide * ROSE
                    for hand, ink in ((1, INK), (-1, PAPER)):
                        filled(pen, ink)
                        pen.polygon([(0, 0), (waist, hand * waist), (long * ROSE, 0)])
                        stroked(pen, INK, 0.45)
                        pen.polygon([(0, 0), (waist, hand * waist), (long * ROSE, 0)])
        filled(pen, INK)
        pen.polygon([(-4, -ROSE - 3), (0, -ROSE - 12), (4, -ROSE - 3), (0, -ROSE - 5)])
        said = text.layout(f"Magnetic north {abs(VARIATION):.0f}° {'west' if VARIATION < 0 else 'east'} in {SURVEYED}, going east {YEARLY:.0f}′ a year", font_family=ENGRAVED, font_size=7.5, font_style="italic")
        filled(pen, MAGENTA)
        pen.text_on_path(said, Path.circle(0, 0, ROSE + 9.5), "25%", text_anchor="middle", side="auto")


@cache
def said() -> list[tuple]:
    """The lines of the title: the words, the height of the letter and its weight, how it stands, how far apart, and how far down the page."""
    narrow = passages()[0]
    one, other = (called()[each].title() for each in straits()[0].islands)
    lines = [("THE ARCHIPELAGO OF", 8.5, 400, "normal", 2.2, 14), ("ONE NUMBER", 27, 600, "normal", 4.4, 26),
             (f"surveyed in {SURVEYED} from the one number, seed {SEED}, in five octaves", 9.5, 400, "italic", 0.2, 17), (None, 0, 0, "", 0, 9),
             ("SOUNDINGS IN METRES", 9, 600, "normal", 1.4, 16), ("under low water at springs, the tenths small and lowered. A figure in brackets stands beside its place", 8.5, 400, "italic", 0.1, 11.5),
             ("Heights in metres over high water at springs. A figure with a line under it dries by so much", 8.5, 400, "italic", 0.0, 11.5),
             ("Every figure is cut to its safe side: a depth down, a height that dries up, a rate up, a bearing off the danger", 8.5, 400, "italic", 0.0, 11.5),
             ("M mud   fS fine sand   S sand   G gravel   R rock.   All bearings are true and from seaward", 8.5, 400, "italic", 0.0, 11.5),
             (f"A plane chart, true at {LATITUDE:.0f}° N: a mile is a minute of the side scales, and not of the head or the foot", 8.5, 400, "italic", 0.0, 11.5),
             (f"CAUTION.  Between {one} and {other} the stream runs at {safe(narrow.flood, 'rate'):.0f} knots over {safe(narrow.depth, 'depth'):.0f} metres at the most. The way", 8.5, 400, "normal", 0.0, 17),
             ("through goes round by the north.  No stream is given over ground that dries.", 8.5, 400, "normal", 0.0, 11)]
    foot, found = TITLE[1], []
    for *each, down in lines:
        foot += down
        found.append((*each, foot))
    return found


def title_lines() -> list[Box]:
    """The room that each line of the title takes, for the lines of the chart to stop at."""
    middle, found = TITLE[0] + TITLE[2] / 2, []
    for each, size, weight, style, spacing, foot in said():
        wide = 80 if each is None else text.layout(each, font_family=ENGRAVED, font_size=size, font_weight=weight, font_style=style, letter_spacing=spacing).width
        found.append((middle, foot - 0.3 * size, wide + 18, size + 13, 0.0))
    return [*found, (middle + 8, said()[-1][-1] + 17, 6 * MILE + 70, 20.0, 0.0)]


def title(pen: Graphics) -> None:
    """What a chart says of itself: what it is of, who surveyed it, what its figures are in and over what, how it is laid out, and what to beware of."""
    middle = TITLE[0] + TITLE[2] / 2
    for each, size, weight, style, spacing, foot in said():
        if each is None:
            stroked(pen, INK, 0.7)
            pen.line(middle - 34, foot, middle + 34, foot)
        else:
            words(pen, each, middle + spacing / 2, foot, size, INK, weight, "center", ENGRAVED, font_style=style, letter_spacing=spacing)
    foot, start = said()[-1][-1] + 11, middle - 3 * MILE
    for part, (begin, end) in enumerate(((0, 0.5), (0.5, 1), (1, 2), (2, 3), (3, 4), (4, 6))):
        stroked(pen, INK, 0.6, cap="butt")
        pen.fill(INK if part % 2 == 0 else MARGIN)
        pen.rect(start + begin * MILE, foot, (end - begin) * MILE, 3.6)
    for miles in (0, 1, 2, 3, 4, 6):
        words(pen, miles, start + miles * MILE, foot + 12, 8, INK, 400, "center", ENGRAVED)
    words(pen, "sea miles", start + 6 * MILE + 7, foot + 12, 8, INK, 400, "left", ENGRAVED, font_style="italic")


GAUGE_LEFT, GAUGE_TOP = 12.0, 26.0              # units: where the curve of the tide stands in its panel
HOUR, METRE = 9.4, 14.0                         # units to an hour and to a metre of it


def on_gauge(after: float, high: float) -> tuple[float, float]:
    left, top, _, _ = GAUGE
    return left + GAUGE_LEFT + (after + HOURS / 2) * HOUR, top + GAUGE_TOP + (RANGE - high) * METRE


def gauge(pen: Graphics) -> None:
    """The tide of the sheet: its height by the hours from high water, at springs and at neaps."""
    left, top, wide, high = GAUGE
    filled(pen, MARGIN)
    pen.rect(left, top, wide, high)
    stroked(pen, INK, 1.2)
    pen.rect(left, top, wide, high)
    words(pen, "THE TIDE", left + 10, top + 15, 8.5, INK, 600, "left", ENGRAVED, letter_spacing=1.2)
    words(pen, "metres over the datum", left + wide - 9, top + 15, 8, INK, 400, "right", ENGRAVED, font_style="italic")
    stroked(pen, "#b9b2a1", 0.5, cap="butt")
    for _, level in LEVELS:
        pen.line(*on_gauge(-HOURS / 2, level), *on_gauge(HOURS / 2, level))
    for _, level in LEVELS:
        words(pen, f"{level:.1f}", left + wide - 9, on_gauge(0, level)[1] + 2.6, 8, INK, 400, "right", ENGRAVED)
    hours = np.linspace(0, HOURS, 97)
    for share, dash in ((1.0, ()), (0.5, (3, 2))):
        stroked(pen, WATER_INK, 1.1 if not dash else 0.8, dash)
        line = sorted((from_high_water(each), rise(each, share)) for each in hours)
        pen.polygon([on_gauge(*each) for each in line], closed=False)
    for name, after, level, align in (("springs", 1.9, 3.05, "left"), ("neaps", 4.6, 1.38, "left")):
        words(pen, name, *on_gauge(after, level), 7.5, WATER_INK, 400, align, ENGRAVED, font_style="italic")
    for after in range(-6, 7, 3):
        x, y = on_gauge(after, 0)
        stroked(pen, INK, 0.6)
        pen.line(x, y, x, y + 3)
        words(pen, "HW" if after == 0 else f"{after:+d}".replace("-", "−"), x, y + 11, 8, INK, 400, "center", ENGRAVED)
