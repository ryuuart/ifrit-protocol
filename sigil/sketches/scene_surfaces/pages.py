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
SHEET = 2880, 1440                              # pixels of the whole world, which every map is cut out of


def world(draw: Callable[[Graphics], None]):
    """What is drawn in white in degrees, 0, 0 the middle and south down, on black, as pixels."""
    pen = Graphics(360, 180)
    pen.clear("black")
    pen.translate(180, 90)
    pen.no_stroke()
    pen.fill("white")
    draw(pen)
    return render_cpu(pen.finish(), 360, 180, SHEET[0] / 360, reference=False)


@cache
def land():
    """White where there is ground."""
    outlines = [np.asarray(outline) * (1, -1) for feature in json.loads(LAND.read_text(encoding="utf-8"))["features"]
                for outline in feature["geometry"]["coordinates"]]

    return world(lambda pen: pen.path(Path.polygons(outlines)))


@cache
def names():
    """The cities, white on black, each name on the side of its dot where there is room."""
    left = {"London", "Reykjavík", "Ushuaia", "New York", "Cape Town"}

    def draw(pen: Graphics):
        pen.text_style(font_family=kit.SANS, font_size=4.6, font_weight=700)
        for city in CITIES:
            pen.circle(city.longitude, -city.latitude, 0.75)
            pen.text_align("right" if city.name in left else "left", "middle")
            pen.text(city.name, city.longitude + (-1.9 if city.name in left else 1.9), -city.latitude)
    return world(draw)


def grey(image) -> np.ndarray:
    return np.frombuffer(image.rgba8(), np.uint8).reshape(image.height, image.width, 4)[..., 0] / 255


LIT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = vec2(uv.x * 360.0 - 180.0, mix(params.span.x, params.span.y, uv.y));
    let sheet = vec2(uv.x, 0.5 - at.y / 180.0);
    let turn = radians(at.x - params.sun.x);
    let here = radians(at.y);
    let sun = radians(params.sun.y);
    let high = degrees(asin(sin(here) * sin(sun) + cos(here) * cos(sun) * cos(turn)));
    let ground = sample(input0, sheet).r;
    let mark = sample(input1, sheet).r;
    let day = smoothstep(-18.0, 1.0, high);
    let strong = 0.72 + 0.28 * smoothstep(0.0, 60.0, high);
    let dark = mix(params.inks[0].rgb, params.inks[1].rgb, ground);
    let bright = mix(params.inks[2].rgb, params.inks[3].rgb * strong, ground);
    var color = mix(dark, bright, day * day);
    let line = min(abs(fract(at.x / 30.0 + 0.5) - 0.5), abs(fract(at.y / 30.0 + 0.5) - 0.5)) * 30.0;
    color = mix(color, vec3(0.62, 0.68, 0.76), 0.22 * (1.0 - smoothstep(0.10, 0.32, line)));
    let edge = abs(high) / max(fwidth(high), 0.02);
    color = mix(color, params.inks[4].rgb, 0.9 * (1.0 - smoothstep(1.2, 2.6, edge * params.edge)));
    color = mix(color, mix(params.inks[3].rgb, params.inks[5].rgb, smoothstep(0.42, 0.43, dot(color, vec3(0.3, 0.6, 0.1)))), mark);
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


def mapped(north: float, south: float) -> Callable:
    """How a map from one latitude to another is made: a program that lights the land for the hour."""
    def made(page: Page, day: Day, hour):
        def lit(at: float):
            return texture(shader(LIT, land(), names(), sun=(day.overhead(at), day.north), span=(north, south), inks=INKS,
                                  edge=1.0), page.width, page.height)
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


def glow(day: Day, hour: float, across: slice = slice(None), north: float = 90, south: float = -90) -> np.ndarray:
    """The light of a part of the map, as three linear channels."""
    longitudes = (np.arange(CELLS[0]) + 0.5) * 360 / CELLS[0] - 180
    latitudes = 90 - (np.arange(CELLS[1]) + 0.5) * 180 / CELLS[1]
    kept = (latitudes < north) & (latitudes > south)
    high = day.height(latitudes[kept, None], longitudes[None, across], hour)
    light = np.clip((high + 18) / 19, 0, 1)
    light = (light * light * (3 - 2 * light))[..., None] ** 2
    share = ground()[kept][:, across][..., None]
    night_water, night_land, water, dry = map(linear, INKS[:4])
    dark, bright = night_water + (night_land - night_water) * share, water + (dry - water) * share
    return (dark + (bright - dark) * light).reshape(-1, 3).mean(axis=0)


# Pages drawn with a pen.

def set_in(pen: Graphics, size: float, weight: int = 500, align: str = "left", baseline: str = "alphabetic"):
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text_align(align, baseline)


def hours(place: City):
    """A day from midnight to midnight as the height of the sun over one place, whose two ends meet."""
    def draw(pen: Graphics, day: Day, now: float):
        wide, high = pen.width, pen.height
        level, steep = 0.60 * high, 0.0165 * high
        pen.clear(DEEP)
        pen.no_stroke()
        at = np.linspace(0, 24, 289)
        sun = level - steep * day.height(place.latitude, place.longitude, at)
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
            pen.fill(PALE if day.is_up(place, hour + place.ahead) else DIM)
            set_in(pen, 0.13 * high, 700)
            pen.text(f"{hour:02}", wide * hour / 24 + 0.04 * high, 0.93 * high)
            pen.rect(wide * hour / 24, level, 0.007 * high, 0.07 * high)
        set_in(pen, 0.17 * high, 700)
        pen.fill(PALE)
        pen.text(place.name, 0.10 * high, 0.24 * high)
        set_in(pen, 0.13 * high, 500)
        pen.fill(DIM)
        pen.text(f"sun up {span(day.length(place))}", 0.10 * high, 0.41 * high)
        here = wide * now / 24
        pen.fill(RED)
        pen.rect(here - 0.012 * high, 0, 0.024 * high, high)
        pen.circle(here, np.interp(now, at, sun), 0.055 * high)
        set_in(pen, 0.17 * high, 700, "right" if now > 20 else "left")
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
        times = [clock(rises + city.ahead), clock(rises + length + city.ahead)] if length else ["—", "—"]
        for words, x in zip([*times, "none" if not length else span(length)], columns):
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
        local, length = now + place.ahead, day.length(place)
        up = day.rises(place) + place.ahead

        def way(hour: float) -> float:
            return tau * hour / 24 + pi / 2

        pen.no_stroke()
        pen.fill("#1b263b")
        pen.circle(x, y, radius)
        pen.fill(PALE)
        pen.path(shapes.sector(start=way(up), end=way(up + length), radius=radius).transformed((1, 0, 0, 1, x, y)))
        for hour in range(24):
            light = up < hour < up + length
            pen.stroke(DEEP if light else DIM)
            pen.stroke_width(0.006 * wide)
            inner = radius * (0.93 if hour % 3 else 0.88)
            pen.line(x + inner * cos(way(hour)), y + inner * sin(way(hour)), x + radius * cos(way(hour)), y + radius * sin(way(hour)))
            if hour % 3 == 0:
                pen.no_stroke()
                pen.fill(DEEP if light else PALE)
                set_in(pen, 0.075 * wide, 700, "center", "middle")
                pen.text(f"{hour}", x + 0.76 * radius * cos(way(hour)), y + 0.76 * radius * sin(way(hour)))
        pen.stroke(RED)
        pen.stroke_width(0.018 * wide)
        pen.line(x - 0.12 * radius * cos(way(local)), y - 0.12 * radius * sin(way(local)),
                 x + 0.97 * radius * cos(way(local)), y + 0.97 * radius * sin(way(local)))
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
            for row, (name, words) in enumerate((("Sun up", clock(up)), ("Sun down", clock(up + length)), ("Day", span(length)),
                                                 ("Night", span(24 - length)))):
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
        length, up = day.length(city), day.rises(city) + city.ahead
        pen.fill("#141410")
        set_in(pen, 0.52 * high, 700, "left", "middle")
        pen.text(city.name, 0.35 * high, 0.53 * high)
        set_in(pen, 0.30 * high, 500, "right")
        pen.text(f"{clock(up)} – {clock(up + length)}" if length else "no sun today", wide - 0.55 * high, 0.46 * high)
        left, room = wide - 2.75 * high, 2.2 * high
        pen.rect(left, 0.62 * high, room, 0.16 * high)
        if length:
            pen.fill("#e9e3d6")
            pen.rect(left + room * (up % 24) / 24, 0.645 * high, room * length / 24, 0.11 * high)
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
WALL = Page("Map", 1440, 560, mapped(84, -56))  # a unit is a quarter of a degree, both ways
WHOLE = Page("Map", 1440, 720, mapped(90, -90))
HOURS = drawn("Hours", 1200, 300, hours(LONDON))
BOARD = drawn("Board", 900, 580, board)
DIAL = drawn("Dial", 560, 560, dial(REYKJAVIK))
