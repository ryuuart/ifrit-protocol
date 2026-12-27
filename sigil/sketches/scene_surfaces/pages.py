"""The pages: each a drawing of one day at one hour, at a size of its own in units, and with no word of what will wear it.

A page is called with an hour, or with a signal of one, and answers what
sigil.world.texture and an element both take. All of them read one Day, so
another date is another map, another board and another tape.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cache
from math import cos, pi, sin, tau
from pathlib import Path as File
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, kit, render_cpu, shapes
from sigil.compositor import shader
from sigil.elements import Tree, box, canvas
from sigil.fills import tile
from sigil.signals import computed
from sigil.world import texture

from scene_surfaces.day import CITIES, City, Day, clock, span

LAND = File(__file__).resolve().parent.parent / "armillary" / "ne_110m_land.geojson"
PALE, DIM, DEEP, RED = "#f1ece1", "#8a93a6", "#0a0e16", "#ff2f3c"


class Extent(NamedTuple):
    """A piece of the world, in degrees, and how many pixels a degree has where it is drawn."""

    west: float = -180
    east: float = 180
    north: float = 90
    south: float = -90
    fine: float = 8


WORLD = Extent()                                # what every map is cut out of, but for one that is looked at closely


def drawn_in(extent: Extent, draw: Callable[[Graphics], None]):
    """What is drawn in degrees, 0, 0 the middle of the world and south down, on black, as pixels of a piece of it."""
    size = extent.east - extent.west, extent.north - extent.south
    pen = Graphics(*size)
    pen.clear("black")
    pen.translate(-extent.west, extent.north)
    pen.no_stroke()
    draw(pen)
    return render_cpu(pen.finish(), *size, extent.fine, reference=False)


@cache
def land(extent: Extent = WORLD):
    """White where there is ground."""
    outlines = [np.asarray(outline) * (1, -1) for feature in json.loads(LAND.read_text(encoding="utf-8"))["features"]
                for outline in feature["geometry"]["coordinates"]]

    def draw(pen: Graphics):
        pen.fill("white")
        pen.path(Path.polygons(outlines))
    return drawn_in(extent, draw)


LEFT = {"London", "Reykjavík", "Ushuaia", "New York", "Cape Town"}      # the names that stand to the left of their dots


@cache
def names(extent: Extent = WORLD):
    """The cities, each name on the side of its dot where there is room: red is the name, green a rim round it, and blue which city it is."""
    def draw(pen: Graphics):
        pen.text_style(font_family=kit.SANS, font_size=4.6, font_weight=700)
        for number, city in enumerate(CITIES):
            left, long = city.name in LEFT, 1.9 + 3.1 * len(city.name)
            which = 16 * number + 8
            pen.fill(f"rgb(0 0 {which})")
            pen.rect(city.longitude - (long if left else 1.6), -city.latitude - 3, long + 1.6, 6)
            for ink, rim in ((f"rgb(0 255 {which})", 0.75), (f"rgb(255 255 {which})", 0)):
                pen.fill(ink)
                pen.stroke(ink)
                pen.stroke_width(2 * rim)
                pen.stroke_linejoin("round")
                if not rim:
                    pen.no_stroke()
                pen.circle(city.longitude, -city.latitude, 0.75)
                pen.text_align("right" if left else "left", "middle")
                pen.text(city.name, city.longitude + (-1.9 if left else 1.9), -city.latitude)
    return drawn_in(extent, draw)


def grey(image) -> np.ndarray:
    return np.frombuffer(image.rgba8(), np.uint8).reshape(image.height, image.width, 4)[..., 0] / 255


LIT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = vec2(mix(params.shown.x, params.shown.y, uv.x), mix(params.shown.z, params.shown.w, uv.y));
    let sheet = (at - params.sheet.xz) / (params.sheet.yw - params.sheet.xz);
    let turn = radians(at.x - params.sun.x);
    let here = radians(at.y);
    let sun = radians(params.sun.y);
    let high = degrees(asin(sin(here) * sin(sun) + cos(here) * cos(sun) * cos(turn)));
    let ground = sample(input0, sheet).r;
    let mark = sample(input1, sheet).rgb;
    let day = smoothstep(-18.0, 1.0, high);
    let strong = 0.72 + 0.28 * smoothstep(0.0, 60.0, high);
    let dark = mix(params.inks[0].rgb, params.inks[1].rgb, ground);
    let bright = mix(params.inks[2].rgb, params.inks[3].rgb * strong, ground);
    var color = mix(dark, bright, day * day);
    let line = min(abs(fract(at.x / 30.0 + 0.5) - 0.5), abs(fract(at.y / 30.0 + 0.5) - 0.5)) * 30.0;
    color = mix(color, vec3(0.62, 0.68, 0.76), 0.22 * (1.0 - smoothstep(0.10, 0.32, line)));
    let edge = abs(high) / max(fwidth(high), 0.02);
    color = mix(color, params.inks[4].rgb, 0.9 * (1.0 - smoothstep(1.2, 2.6, edge * params.edge)));
    let city = clamp(i32(mark.b * 255.0 / 16.0), 0, 11);
    let day_there = params.lit[city / 4][city % 4];
    let rim = mix(params.inks[0].rgb, params.inks[3].rgb, day_there);
    color = mix(color, rim, 0.55 * mark.g * (1.0 - mark.r));
    color = mix(color, mix(params.inks[3].rgb, params.inks[5].rgb, day_there), mark.r);
    var off = abs(at - params.sun.xy);
    off.x = min(off.x, 360.0 - off.x);
    color = mix(color, params.inks[4].rgb, 1.0 - smoothstep(3.0, 3.3, length(off)));
    return vec4(color, 1.0);
}
"""
INKS = ["#0b1220", "#26324a", "#5f7796", PALE, RED, "#10131a"]   # night over water and land, day over both, the line of now, and type on what is light


@dataclass(frozen=True)
class Page:
    """A page by its name and its size, and how it is drawn. ``replace(page, width=...)`` is it at another size."""

    name: str
    width: float
    height: float
    made: Callable                              # from the page, the day and an hour, or a signal of one, to a texture
    draw: Callable | None = None                # what draws it with a pen, where a pen does

    @property
    def proportion(self) -> float:
        return self.width / self.height

    def at(self, day: Day, hour):
        """The page as a texture: of an hour that is a number it stands still, and of a signal it follows."""
        return self.made(self, day, hour)

    def on_paper(self, day: Day, hour: float) -> Graphics:
        """The page as strokes and letters and not yet as a picture, for another drawing to take in at any size."""
        pen = Graphics(self.width, self.height)
        self.draw(pen, day, hour)
        return pen

    def mean(self, day: Day, hour: float, parts: int = 1) -> np.ndarray:
        """The light of the page in so many parts from left to right, each as three linear channels."""
        image = render_cpu(self.on_paper(day, hour).finish(), self.width, self.height, 0.5, reference=False)
        pixels = np.frombuffer(image.rgba8(), np.uint8).reshape(image.height, image.width, 4)[..., :3] / 255
        return np.array([(((part + 0.055) / 1.055) ** 2.4).mean(axis=(0, 1)) for part in np.array_split(pixels, parts, axis=1)])

    def sized(self, width: float, height: float) -> "Page":
        return replace(self, width=width, height=height)


def drawn(name: str, width: float, height: float, draw: Callable[[Graphics, Day, float], None]) -> Page:
    """A page that a function draws with a pen."""
    def made(page: Page, day: Day, hour):
        reads = hour if callable(hour) else lambda: hour
        sheet = Tree(page.width, page.height)
        sheet.render(box(canvas(lambda pen: draw(pen, day, reads()), width="100%", height="100%"), width="100%", height="100%"))
        return texture(sheet)
    return Page(name, width, height, made, draw)


def lit_by_day(day: Day, hour: float) -> list[tuple[float, ...]]:
    """For each city 1 where its name lies on what is light and is set in ink, and 0 where it lies on what is dark, by fours."""
    def bright(city: City) -> float:
        beside = city.longitude + (-1 if city.name in LEFT else 1) * (1.9 + 1.4 * len(city.name))
        return float(np.dot(tone(day, hour, np.array(city.latitude), np.array(beside)), (0.2126, 0.7152, 0.0722)) > 0.13)
    inks = [bright(city) for city in CITIES]
    return [tuple(inks[at:at + 4]) for at in range(0, len(inks), 4)]


def mapped(shown: Extent, sheet: Extent = WORLD) -> Callable:
    """How a map of a piece of the world is made: a program that lights the land for the hour, out of a drawing of at least that piece."""
    def made(page: Page, day: Day, hour):
        def lit(at: float):
            return texture(shader(LIT, land(sheet), names(sheet), sun=(day.overhead(at), day.north), shown=shown[:4], sheet=sheet[:4], inks=INKS,
                                  lit=lit_by_day(day, at), edge=1.0), page.width, page.height)
        return computed(lambda: lit(hour())) if callable(hour) else lit(hour)
    return made


# What a map gives off, for the lamps: the same mixture as the program's, on a coarse grid.

CELLS = 72, 36


@cache
def ground() -> np.ndarray:
    fine = grey(land())
    down, across = fine.shape[0] // CELLS[1], fine.shape[1] // CELLS[0]
    return fine.reshape(CELLS[1], down, CELLS[0], across).mean(axis=(1, 3))


def linear(color: str) -> np.ndarray:
    parts = np.array([int(color[at:at + 2], 16) for at in (1, 3, 5)]) / 255
    return ((parts + 0.055) / 1.055) ** 2.4


def tone(day: Day, hour: float, latitudes, longitudes) -> np.ndarray:
    """The light of the map at some places, as three linear channels."""
    high = day.height(latitudes, longitudes, hour)
    light = np.clip((high + 18) / 19, 0, 1)
    light = (light * light * (3 - 2 * light))[..., None] ** 2
    row = np.clip((90 - np.asarray(latitudes)) * CELLS[1] / 180, 0, CELLS[1] - 1).astype(int)
    column = np.clip((np.asarray(longitudes) + 180) * CELLS[0] / 360, 0, CELLS[0] - 1).astype(int)
    share = ground()[row, column][..., None]
    night_water, night_land, water, dry = map(linear, INKS[:4])
    dark, bright = night_water + (night_land - night_water) * share, water + (dry - water) * share
    return dark + (bright - dark) * light


def glow(day: Day, hour: float, across: slice = slice(None), north: float = 90, south: float = -90) -> np.ndarray:
    """The light of a part of the map, as three linear channels."""
    longitudes = (np.arange(CELLS[0]) + 0.5) * 360 / CELLS[0] - 180
    latitudes = 90 - (np.arange(CELLS[1]) + 0.5) * 180 / CELLS[1]
    kept = (latitudes < north) & (latitudes > south)
    return tone(day, hour, *np.broadcast_arrays(latitudes[kept, None], longitudes[None, across])).reshape(-1, 3).mean(axis=0)


# Pages drawn with a pen.

def set_in(pen: Graphics, size: float, weight: int = 500, align: str = "left", baseline: str = "alphabetic"):
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text_align(align, baseline)


def hours(place: City):
    """A day from midnight to midnight as the height of the sun over one place, whose two ends meet."""
    def draw(pen: Graphics, day: Day, now: float):
        wide, high = pen.width, pen.height
        at, level = np.linspace(0, 24, 289), 0.60 * high
        pen.clear(DEEP)
        pen.no_stroke()
        height = day.height(place.latitude, place.longitude, at)
        sun = level - min(0.0165, 0.44 / max(1, height.max())) * high * height      # a high sun is drawn less steep, so that its top is on the page
        x = wide * at / 24
        up = (day.rises(place), day.rises(place) + day.length(place))
        pen.fill("#5f7796")
        pen.rect(wide * up[0] / 24, 0, wide * (up[1] - up[0]) / 24, level)
        with pen.layer(clip=Path.rect(0, 0, wide, level)):
            pen.fill(PALE)
            pen.polygon([(0, high), *zip(x, sun), (wide, high)])
        with pen.layer(clip=Path.rect(0, level, wide, high - level)):
            pen.fill("#1b263b")
            pen.polygon([(0, 0), *zip(x, sun), (wide, 0)])
        pen.fill(DIM)
        pen.rect(0, level - 0.004 * high, wide, 0.008 * high)
        step = 1 if wide / high > 6 else 2
        for hour in range(0, 24, step):
            pen.fill(PALE if day.is_up(place, hour) else DIM)
            set_in(pen, 0.13 * high, 700)
            pen.text(f"{hour:02}", wide * hour / 24 + 0.04 * high, 0.93 * high)
            pen.rect(wide * hour / 24, level, 0.007 * high, 0.07 * high)
        set_in(pen, 0.17 * high, 700)
        pen.fill(PALE)
        pen.text(place.name, 0.10 * high, 0.24 * high)
        set_in(pen, 0.13 * high, 500)
        pen.fill("#c3c5cc")
        pen.text(f"sun up {day.lasts(place)}", 0.10 * high, 0.41 * high)
        here = wide * now / 24
        pen.fill(RED)
        pen.rect(here - 0.012 * high, 0, 0.024 * high, high)
        pen.circle(here, np.interp(now, at, sun), 0.055 * high)
        set_in(pen, 0.17 * high, 700, "right" if now > 20 else "left")
        pen.rect(here - (0.56 * high if now > 20 else 0), 0.08 * high, 0.56 * high, 0.22 * high)
        pen.fill("#ffffff")
        pen.text(clock(now), here + (-0.06 if now > 20 else 0.06) * high, 0.24 * high)
    return draw


def board(pen: Graphics, day: Day, now: float):
    """Twelve cities by how long their day is. One the sun is up in is bright. A tall board says less in larger type."""
    wide, high = pen.width, pen.height
    tall = high > wide
    edge = 0.055 * wide if tall else 0.035 * wide
    head = 0.105 * high if tall else 0.16 * high
    line = (high - head - 0.6 * edge) / len(CITIES)
    size = 0.46 * line if tall else 0.62 * line
    pen.clear(DEEP)
    pen.no_stroke()
    pen.fill(PALE)
    set_in(pen, 0.062 * wide if tall else 0.36 * head, 700)
    pen.text(f"{day.date.day} {day.date:%B}", edge, 0.55 * head)
    pen.fill(RED)
    set_in(pen, 0.062 * wide if tall else 0.36 * head, 700, "right")
    pen.text(clock(now), wide - edge, 0.55 * head)
    columns = (0.66, 0.945) if tall else (0.325, 0.425, 0.545)
    pen.fill(DIM)
    set_in(pen, 0.55 * size, 500, "right")
    for name, x in zip(("sun up", "down") if tall else ("sun up", "down", "day"), columns):
        pen.text(name, x * wide, 0.93 * head)
    set_in(pen, 0.55 * size, 500)
    pen.text("the shortest first" if tall else "city, the shortest day first", edge, 0.93 * head)
    start, room = 0.575 * wide, 0.39 * wide
    for row, city in enumerate(sorted(CITIES, key=day.length)):
        base = head + line * (row + 0.72)
        light = day.is_up(city, now)
        pen.fill("#222b3c")
        pen.rect(edge, head + line * row, wide - 2 * edge, max(1, 0.03 * line))
        pen.fill(PALE if light else DIM)
        set_in(pen, size, 700 if light else 500)
        pen.text(city.name, edge, base)
        length, rises = day.length(city), day.rises(city)
        set_in(pen, size, 500, "right")
        for words, x in zip([*day.times(city), day.lasts(city)], columns):
            pen.text(words, x * wide, base)
        if not tall:
            middle = head + line * (row + 0.5)
            pen.fill("#1b263b")
            pen.rect(start, middle - 0.17 * line, room, 0.34 * line)
            pen.fill(PALE if light else "#7486a3")
            for turn in (-24, 0, 24):
                left, right = max(0, rises + turn), min(24, rises + length + turn)
                if right > left:
                    pen.rect(start + room * left / 24, middle - 0.17 * line, room * (right - left) / 24, 0.34 * line)
    if not tall:
        pen.fill(RED)
        pen.rect(start + room * now / 24 - 0.0015 * wide, head, 0.003 * wide, high - head - 0.6 * edge)


def dial(place: City):
    """A clock that goes round once a day, noon at the top, whose night is a dark sector. A tall one has the hours in words below."""
    def draw(pen: Graphics, day: Day, now: float):
        wide, high = pen.width, pen.height
        tall = high > 1.3 * wide
        pen.clear(DEEP)
        x, y, radius = wide / 2, (0.56 * wide if tall else high / 2), 0.43 * min(wide, high)
        local, length = now + day.ahead(place), day.length(place)
        up = day.rises(place) + day.ahead(place)

        def way(hour: float) -> float:
            return tau * hour / 24 + pi / 2

        pen.no_stroke()

        def face(ground: str, figures: str, marks: str):
            """The whole clock in one set of colours. The day and the night each cut their part out of one, and a figure on the edge is half in each."""
            pen.fill(ground)
            pen.circle(x, y, radius)
            for hour in range(24):
                pen.stroke(marks)
                pen.stroke_width(0.006 * wide)
                inner = radius * (0.93 if hour % 3 else 0.88)
                pen.line(x + inner * cos(way(hour)), y + inner * sin(way(hour)), x + radius * cos(way(hour)), y + radius * sin(way(hour)))
                pen.no_stroke()
                if hour % 3 == 0:
                    pen.fill(figures)
                    set_in(pen, 0.075 * wide, 700, "center", "middle")
                    pen.text(f"{hour}", x + 0.76 * radius * cos(way(hour)), y + 0.76 * radius * sin(way(hour)))

        face("#1b263b", PALE, DIM)
        with pen.layer(clip=shapes.sector(start=way(up), end=way(up + length), radius=radius).transformed((1, 0, 0, 1, x, y))):
            face(PALE, DEEP, DEEP)
        pen.stroke(RED)
        pen.stroke_width(0.018 * wide)
        for near, far in ((-0.12, 0.60), (0.92, 1.0)):      # the hand stops short of the figures, and a mark on the rim goes on
            pen.line(x + near * radius * cos(way(local)), y + near * radius * sin(way(local)),
                     x + far * radius * cos(way(local)), y + far * radius * sin(way(local)))
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(x, y, 0.03 * wide)
        if tall:
            left, line = 0.07 * wide, 0.105 * wide
            base = 1.24 * wide
            pen.fill(PALE)
            set_in(pen, 0.17 * wide, 700)
            pen.text(place.name, left, base)
            pen.fill(RED)
            set_in(pen, 0.17 * wide, 700)
            pen.text(clock(local), left, base + 0.19 * wide)
            for row, (name, words) in enumerate((*zip(("Sun up", "Sun down"), day.times(place)), ("Day", day.lasts(place)),
                                                 ("Night", span(24 - length) if length < 24 else "none"))):
                foot = base + 0.35 * wide + line * row
                if foot > high - 0.04 * wide:
                    break
                pen.fill("#222b3c")
                pen.rect(left, foot - 0.75 * line, wide - 2 * left, 0.005 * wide)
                pen.fill(DIM)
                set_in(pen, 0.066 * wide)
                pen.text(name, left, foot)
                pen.fill(PALE)
                set_in(pen, 0.066 * wide, 700, "right")
                pen.text(words, wide - left, foot)
    return draw


def ticket(city: City):
    """One city's day as print, ink on paper, for a tape."""
    def draw(pen: Graphics, day: Day, now: float):
        wide, high = pen.width, pen.height
        pen.clear("#e9e3d6")
        pen.no_stroke()
        length, up = day.length(city), day.rises(city) + day.ahead(city)
        pen.fill("#141410")
        set_in(pen, 0.52 * high, 700, "left", "middle")
        pen.text(city.name, 0.35 * high, 0.53 * high)
        set_in(pen, 0.30 * high, 500, "right")
        pen.text(" – ".join(day.times(city)) if 0 < length < 24 else "no sun today" if not length else "no sunset today", wide - 0.55 * high, 0.46 * high)
        left, room = wide - 2.75 * high, 2.2 * high
        pen.rect(left, 0.62 * high, room, 0.16 * high)
        pen.fill("#e9e3d6")
        for turn in (-24, 0, 24):
            start, end = max(0, up + turn), min(24, up + length + turn)
            if end > start:
                pen.rect(left + room * start / 24, 0.645 * high, room * (end - start) / 24, 0.11 * high)
        pen.fill("#e4002b")
        pen.rect(wide - 0.05 * high, 0, 0.05 * high, high)
    return draw


def tape(cities: list[City], day: Day):
    """The tickets of some cities end to end: how a run of cards that differ is printed."""
    pen = Graphics(TICKET.width * len(cities), TICKET.height)
    for place, city in enumerate(cities):
        one = Graphics(TICKET.width, TICKET.height)
        ticket(city)(one, day, 0)
        with pen.state():
            pen.translate(TICKET.width * place, 0)
            pen.draw(one)
    return texture(pen)


def again(page, count: int):
    """A card printed over and over along a band. The run is one picture, so a long one is drawn more coarsely to have room."""
    long = count * page.width
    return texture(tile(page.source), long, page.height, density=min(1, 6000 / long))


# A square grid with a circle in each square, for what a body does to a page to be read off it.

def ruled(columns: int, rows: int, unit: float = 40, ink: str = "#141410", paper: str = "#f1ece1", marked=None):
    pen = Graphics(columns * unit, rows * unit)
    pen.clear(paper)
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(0.05 * unit)
    pen.lines([(x * unit, 0, x * unit, rows * unit) for x in range(columns + 1)]
              + [(0, y * unit, columns * unit, y * unit) for y in range(rows + 1)])
    pen.stroke_width(0.075 * unit)
    for column in range(columns):
        for row in range(rows):
            if marked and marked(column, row):
                pen.fill("#e4002b")
            pen.circle((column + 0.5) * unit, (row + 0.5) * unit, 0.36 * unit)
            pen.no_fill()
    return texture(pen)


REYKJAVIK, LONDON = CITIES[1], CITIES[2]
TICKET = drawn("Tape", 880, 128, ticket(REYKJAVIK))
SPAN = Extent(north=80, south=-60)               # what the wall shows: a unit of its page is a quarter of a degree, both ways
WALL = Page("Map", 1440, 560, mapped(SPAN))
WHOLE = Page("Map", 1440, 720, mapped(WORLD))
HOURS = drawn("Hours", 1200, 300, hours(LONDON))
BOARD = drawn("Board", 900, 580, board)
DIAL = drawn("Dial", 560, 560, dial(REYKJAVIK))
