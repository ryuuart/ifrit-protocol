"""The head of the sheet: the dial through a day, its ring unrolled under it, and what the sun is doing."""

from math import asin, atan2, cos, degrees, radians, sin

from sigil import kit
from sigil.elements import Element, box, row, span, text
from sigil.signals import Computed, computed

from shaders import facts
from shaders.dial import RING, dial

WIDE, HIGH = 1360, 720
FIRST, LAST = 5.5, 18.5      # what of a day is shown
START, PACE = 8.3, 0.5      # the hour it begins at, and how many go by in a second
PIXEL = 424, 566             # the one that is followed through the program, in units from the corner


def hour_of(time) -> Computed:
    """What o'clock it is by the sun of the sketch, round and round between the first hour shown and the last."""
    return computed(lambda: FIRST + (START - FIRST + PACE * time()) % (LAST - FIRST))


def sun_at(hour: float, latitude: float = facts.LATITUDE, season: float = facts.SEASON) -> tuple[float, float]:
    """How high the sun stands and how far west of south, in degrees."""
    turned, place, north = radians(15 * (hour - 12)), radians(latitude), radians(season)
    west = cos(north) * sin(turned)
    south = sin(place) * cos(north) * cos(turned) - cos(place) * sin(north)
    return degrees(asin(sin(place) * sin(north) + cos(place) * cos(north) * cos(turned))), degrees(atan2(west, south))


def clocked(hour: float) -> str:
    """An hour as a clock says it: 16.4 is 16:24."""
    minutes = round(hour * 60)
    return f"{minutes // 60}:{minutes % 60:02d}"


def hero(hour: Computed) -> Element:
    height = computed(lambda: f"{sun_at(hour())[0]:.0f}°")
    side = computed(lambda: f"{abs(sun_at(hour())[1]):.0f}° {'west' if hour() > 12 else 'east'} of south")
    dial()      # Its lettering is a picture that is taken once, and a computed may not take one.
    picture = box(
        box(position="absolute", left=PIXEL[0] - 11, top=PIXEL[1] - 11, width=22, height=22, border_radius=11,
            border=(2, "solid", kit.PALETTE.warm)),
        background=computed(lambda: dial(hour=hour())), width=WIDE, height=HIGH, position="relative")
    ring = box(background=computed(lambda: dial(RING, hour=hour(), first=FIRST, last=LAST, dark=kit.PALETTE.sky,
                                                pale=kit.PALETTE.cell, ink=kit.PALETTE.figure)), width=WIDE, height=34)
    names = [((each - FIRST) / (LAST - FIRST), f"{each}") for each in range(6, 19)]
    return box(
        picture, ring,
        kit.timeline(names, at=computed(lambda: (hour() - FIRST) / (LAST - FIRST)), margin_top=3),
        row(text("The dial’s ring of hours laid out straight, with the shadow that falls on it. The red mark is the hour given to the program, "
                 "and the outer edge of the shadow stays on it all day. The pixel in the red ring above is followed below, as it is at "
                 f"{clocked(facts.HOUR)}.", classes="caption", width=900),
            text(span(computed(lambda: clocked(hour())), color=kit.PALETTE.warm, font_weight=700), " by the sun, which stands ",
                 height, " high, ", side, classes="caption", font_variant_numeric="tabular-nums"),
            justify_content="space-between"),
        gap=6)
