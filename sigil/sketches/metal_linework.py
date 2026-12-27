"""Any line wears any plating, and takes its brushing and its raised edge from the band that the line covers.

A line is a path, a width and the name of a plating. A plating is one
material: how much of a metal, how rough, how far it is brushed and which way.
Neither knows the other. Where they meet, every line is drawn once for each
word a material says, in the grey of that word's number, and of the drawings
one material is made for the whole board. The brushing follows the outlines of
what was drawn and the edge rises from them, so a highlight lies where the line
runs across the light and turns with it round every bend.

The board has five lines in three platings, under a light that swings from side
to side, and a pulse that runs along one of them. Beneath it, the drawings that
one line comes to, every line in every plating with the light held still, each
measured from its own pixels, and then one word changed at a time: of the line,
of the plating and of the board.

EDIT THESE FIRST, a word or a number each
  ROUTES: a path, a width and the name of a plating. Change the name. An entry more is a line more on the board and a row more in
    the crossing. The path may be of any maker: corners, a spiral, a curve through points, the outline of a letter.
    A width of several numbers swells, and one of 0 fills the path. ``ends`` is what stands where it begins and where it stops,
    "bead", "via" or nothing. ``cap`` and ``join`` are the pen's. How round a bend is, is said in the path, by ``corner_radius``.
  PLATINGS: one ``material`` each. ``anisotropy`` is how far it is brushed, 0 for polished, and ``anisotropy_rotation="90deg"``
    brushes it across the line. An entry more is a column more. The words that a line can carry are in CARRIED.
  DEPTH, SHOULDER: how far a line stands over the board, under 0 for one let into it, and how wide its edge is.
  SCRATCHES: how deep the brush went, 0 for none that can be seen. GROUND: the board, any material that is one colour.
  PULSE, GLOW, TAIL: the line that the pulse rides, its colour, and how much of the line it covers. None is no pulse.
  PANELS: what stands round the board, each once. One with a ``lux`` is a lamp as well. SWING, LOOP: how far it all turns to
    each side, in degrees, and the seconds of a round.
  EYE, EXPOSURE, BLOOM: how the picture is taken.
"""

from collections.abc import Callable, Iterable
from dataclasses import replace
from math import cos, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Image, Path, Session, brush, curves, kit, route, shapes, sketch, solids, use_time
from sigil.color import mix
from sigil.compositor import shader
from sigil.elements import box, canvas, image, rule, text
from sigil.plot import line
from sigil.signals import computed
from sigil.surface import brushed, height, normal
from sigil.text import layout
from sigil.world import (
    Material, camera, cuboid, directional_light, environment, group, instances, lathe, lumens, material, model, plane, point_light, scene,
    texture,
)

SIZE = 1600, 1000                               # the board, in units that are the scene's too
PLATINGS = {
    "Silver": material("#dedcd6", metallic=1, roughness=0.3, anisotropy=0.9),
    "Copper": material("#e58a5c", metallic=1, roughness=0.3, anisotropy=0.9),
    "Gold": material("#efc25e", metallic=1, roughness=0.3, anisotropy=0.9, anisotropy_rotation="90deg"),
    "Nickel": material("#c8c5ba", metallic=1, roughness=0.22),
    "Steel": material("#a3a9b2", metallic=1, roughness=0.45, anisotropy=0.6),
    "Enamel": material("#1f5a9c", roughness=0.6, clearcoat=1, clearcoat_roughness=0.05),
}


class Route(NamedTuple):
    path: Path
    width: float | tuple[float, ...]            # 0 fills the path
    plating: str | Material
    ends: tuple[str, str] = ("", "")
    cap: str = "round"
    join: str = "round"


def bus(corner_radius=30) -> Path:
    """Four lines that keep 40 apart, the slanting part too."""
    lines = Path()
    for each in range(4):
        top, turn = 300 + 40 * each, 620 - 40 * (2 ** 0.5 - 1) * each
        lines.extend(route.through([(150, top), (turn, top), (turn + 300, top + 300), (1160 + 60 * (each % 2), top + 300)],
                                   corner_radius=corner_radius))
    return lines


def meander(corner_radius=24) -> Path:
    """A line made longer: eight runs down and up, each 48 from the last."""
    runs = [(1040 + 48 * run, 140 + 122 * ((run + end) % 2)) for run in range(8) for end in (0, 1)]
    return route.through([(160, 140), *runs, (1500, 140)], corner_radius=corner_radius)


def coil() -> Path:
    """Three turns and a quarter, which leave it level at the foot."""
    line = shapes.spiral(3.25, inner_radius=0.24, radius=134, x=430, y=640, start=0)
    line.line_to(210, 774)
    return line


def lettered(words: str, size: float, letter_spacing: float = 0) -> Path:
    return layout(words, font_family=kit.SANS, font_weight=700, font_size=size, letter_spacing=letter_spacing * size).outline()


def letter(character: str, x: float, y: float, size: float) -> Path:
    """The outline of a letter with that place in its middle, and of the holes in it."""
    drawn = lettered(character, size)
    left, top, width, high = drawn.bounds()
    return drawn.transformed((1, 0, 0, 1, x - left - width / 2, y - top - high / 2))


ROUTES = {
    "Bus": Route(bus(), 14, "Silver", ends=("bead", "via")),
    "Meander": Route(meander(), 16, "Copper", ends=("bead", "via")),
    "Coil": Route(coil(), 11, "Copper", ends=("via", "bead")),
    "Run": Route(route.through([(130, 880), (1000, 880), (1090, 790), (1460, 790)], corner_radius=60), 46, "Copper", ends=("bead", "via")),
    "Letter": Route(letter("&", 1405, 480, 370), 17, "Gold"),
}


def dots(*places: tuple[float, float]) -> Path:
    """Lines that go nowhere."""
    return Path.lines([(*place, *place) for place in places])


LOOSE = [Route(dots((1040, 420), (1100, 480), (760, 210), (860, 250)), 12, "Silver", ends=("via", "")),
         Route(dots((1410, 880), (1510, 880)), 12, "Copper", ends=("via", ""))]

THICK = 22                                      # the board
GROUND = material("#36403d", roughness=0.8)
TABLE = material("#1b1d20", roughness=0.6)
INK = material("#d9d6cc", roughness=0.85)
DRILLED = material("#050505", roughness=0.9)
DEPTH, SHOULDER, SCRATCHES = 3.2, 5, 1.0
PULSE, GLOW, TAIL = "Bus", "#9fd8ff", 0.12


class Panel(NamedTuple):
    around: float                               # degrees to the right of what is straight behind the board
    up: float
    wide: float                                 # degrees, as it is seen from the board
    high: float
    color: str
    lux: float = 0


PANELS = [
    Panel(0, 21, 30, 14, "#fff1de", 2.2),
    Panel(-75, 34, 40, 36, "#484c55"),
    Panel(100, 34, 12, 56, "#a9b8d2"),
    Panel(0, 72, 360, 36, "#34373c"),           # the ceiling
]
MORNING = [Panel(-62, 48, 24, 24, "#d3e0fa", 1.8), *PANELS[1:]]
SWING, LOOP = 52, 12.0
SHOWN = "Letter"                                # the line whose drawings are shown
EYE = {"position": (0, 1560, 1460), "target": (0, 0, -8), "fov": "25deg"}
NEAR = {"target": (262, 0, 325), "fov": "6.6deg"}
EXPOSURE, NEARER, BLOOM = 1.15, 1.6, 0.12       # NEARER is the exposure of a small picture

HIGH = 700                                      # how high the large picture is, and a small one
SMALL = 151
CLOTH, WINDOW = (470, 350), (410, 290)          # a small board, and the middle of it that a small picture shows
HELD = 0                                        # how far the light has swung in every small picture, which is still


# Where a line and a plating meet.

CARRIED = "metallic", "roughness", "clearcoat", "clearcoat_roughness"      # with a colour, a relief and the two words of brushing


def grey(amount: float) -> str:
    return f"rgb({255 * amount} {255 * amount} {255 * amount})"


def shining(made: Material) -> Material:
    """A material that is brushed the way its texture runs. A scratch draws a light out across itself, so its shine is turned from that
    way, which is where ``material`` has it, by a right angle."""
    return replace(made, anisotropy_rotation=made.anisotropy_rotation + pi / 2)


def metal(each: Route) -> Material:
    return PLATINGS[each.plating] if isinstance(each.plating, str) else each.plating


def around(each: Route) -> float:
    """The radius of what stands at the end of a line."""
    return 10 + 0.6 * np.max(each.width)


def ends_of(each: Route) -> list[tuple[tuple[float, float], str]]:
    places = (line.points() for line in each.path.subpaths())
    return [(place, kind) for line in places for place, kind in zip((line[0], line[-1]), each.ends) if kind]


def printed(routes: dict[str, Route]) -> list[Route]:
    """What is written on the board in ink: its title, and over a bead of every line its name, its width and its plating."""
    def written(words: str, x: float, y: float, size: float) -> Route:
        return Route(lettered(words, size, 0.12).transformed((1, 0, 0, 1, x, y)), 0, INK)

    said = [written("METAL LINEWORK", 250, 956, 26)]
    for name, each in routes.items():
        ends = sorted(ends_of(each), key=lambda end: end[1] != "bead")
        x, y = ends[0][0] if ends else each.path.bounds()[:2]
        apart = around(each) if ends else 0
        said.append(written(f"{name} {each.width} {each.plating}".upper(), x - apart, y - apart - 34, 15))
    return said


def drawn(routes: list[Route], size, ground: Material, ink: Callable[[Material], str]) -> Graphics:
    """Every line in the colour that ``ink`` answers for its plating, over the one it answers for the ground."""
    pen = Graphics(*size)
    pen.clear(ink(ground))
    for each in routes:
        color = ink(metal(each))
        if each.width == 0 or isinstance(each.width, tuple):
            pen.no_stroke()
            pen.fill(color)
            pen.path(brush.ribbon(each.path, each.width) if each.width else each.path)
        else:
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(each.width)
            pen.stroke_linecap(each.cap)
            pen.stroke_linejoin(each.join)
            pen.path(each.path)
        pen.no_stroke()
        for place, kind in ends_of(each):
            pen.fill(color)
            pen.circle(*place, around(each))
            if kind == "via":
                pen.fill(ink(DRILLED))
                pen.circle(*place, around(each) / 2)
    return pen


# The way of the brush, in red and green, turned by an angle.
ACROSS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = sample(input0, uv);
    let turn = sample(input1, uv).r * 3.14159265;
    let way = along.rg * 2.0 - 1.0;
    return vec4(vec2(way.x * cos(turn) - way.y * sin(turn), way.x * sin(turn) + way.y * cos(turn)) * 0.5 + 0.5, along.b, 1.0);
}
"""
# A scratch at a place is what chance has on the way there: noise, summed along the way of the brush to both sides.
SCRATCHED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let here = sample(input0, uv);
    var sum = noise(uv * size * 0.8);
    for (var side = -1.0; side < 2.0; side += 2.0) {
        var at = uv * size;
        var way = (here.rg * 2.0 - 1.0) * vec2(side, -side);
        for (var step = 0; step < 16; step++) {
            at += way * 1.7;
            let next = (sample(input0, at / size).rg * 2.0 - 1.0) * vec2(1.0, -1.0);
            way = next * select(-1.0, 1.0, dot(next, way) > 0.0);
            sum += noise(at * 0.8);
        }
    }
    return vec4(vec3(clamp(0.5 + (sum / 33.0 - 0.5) * 3.0 * params.deep * here.b, 0.0, 1.0)), 1.0);
}
"""
ROUGHENED = """
fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(sample(input0, uv).r * (0.5 + sample(input1, uv).r)), 1.0); }
"""
# Glass cloth where there is no line, each thread over one and under the next, and scratches where there is one.
RAISED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.pixel_ratio / 9.0;
    let thread = select(at.x, at.y, (floor(at.x) + floor(at.y)) % 2.0 == 0.0);
    let line = sample(input0, uv).r;
    let cloth = 0.10 * sin(3.14159265 * fract(thread)) * smoothstep(0.3, 0.2, line);
    return vec4(vec3(0.06 + 0.8 * line + cloth + 0.14 * (sample(input1, uv).r - 0.5)), 1.0);
}
"""


def maps(routes: list[Route], size=SIZE, ground=GROUND, depth=DEPTH, scratches=SCRATCHES) -> dict:
    """The drawings that lines in their platings come to, by the word of a material that takes each."""
    def told(ink: Callable[[Material], float]) -> Graphics:
        return drawn(routes, size, ground, lambda made: grey(ink(made)))

    said = {word: told(lambda made: getattr(made, word) or 0) for word in CARRIED}
    half = max(np.max(each.width) for each in routes) / 2       # so that the middle of the widest line finds its outlines
    way = shader(ACROSS, brushed(told(lambda made: made.anisotropy or 0), shoulder=half, mode="luminance"),
                 told(lambda made: made.anisotropy_rotation / pi % 1))
    marks = shader(SCRATCHED, way, deep=scratches)
    stands = height(told(lambda made: 0.2 if made is ground else 0 if made is DRILLED else 1), shoulder=SHOULDER, mode="luminance")
    return {"color": drawn(routes, size, ground, lambda made: made.color), **said,
            "roughness": shader(ROUGHENED, said["roughness"], marks), "anisotropy": way,
            "normal": normal(shader(RAISED, stands, marks), depth=depth), "clearcoat_normal": normal(stands, depth=depth)}


def board(routes: Iterable[Route], size=SIZE, density=1.0, **said):
    """Lines on a board, as one surface, with a ring on every via and a bead on every joint, each in the plating of its line."""
    routes = [*routes]
    worn = shining(material(**{f"{word}_texture": texture(drawing, *size, density=density)
                               for word, drawing in maps(routes, size, **said).items()}))
    standing = [group(FORMS[kind](around(each), metal(each)), position=laid(place, size))
                for each in routes for place, kind in ends_of(each)]
    return group(plane(*size, rotation=(-pi / 2, 0, 0), material=worn), *standing,
                 cuboid(size[0], THICK, size[1], position=(0, -THICK / 2 - 0.5, 0), material=said.get("ground", GROUND)),
                 plane(9000, 9000, position=(0, -THICK, 0), rotation=(-pi / 2, 0, 0), material=TABLE))


def laid(place: tuple[float, float], size=SIZE, up: float = 0) -> tuple[float, float, float]:
    """A place on the board, in the scene."""
    return place[0] - size[0] / 2, up, place[1] - size[1] / 2


def ring(radius: float, made: Material):
    """A tube of metal through the board, its rim rounded. A lathe leaves it brushed round."""
    hole, tall = radius / 2, radius / 2
    return lathe([(hole, -2), (hole, 0.7 * tall), (1.1 * hole, 0.94 * tall), (1.5 * hole, tall), (1.9 * hole, 0.94 * tall),
                  (radius, 0.7 * tall), (radius, -2)], material=shining(made))


def bead(radius: float, made: Material):
    """It was melted, so no brush has been over it."""
    return model(solids.superellipsoid((0.84 * radius, 0.6 * radius, 0.84 * radius), 2),
                 material=replace(made, anisotropy=0, roughness=0.16))


FORMS = {"via": ring, "bead": bead}


# The light, and what there is to mirror.

def room(panels: list[Panel]) -> Graphics:
    pen = Graphics(1024, 512)
    pen.clear("#0c0d10")
    pen.no_stroke()
    for each in panels:
        pen.fill(each.color)
        wide, high = 1024 * each.wide / 360, 512 * each.high / 180
        x, y = 1024 * ((0.5 + each.around / 360) % 1) - wide / 2, 512 * (0.5 - each.up / 180) - high / 2
        for whole in (-1024, 0, 1024):
            pen.rect(x + whole, y, wide, high, 3)
    return pen


def lamp(panel: Panel):
    side, up = radians(panel.around), radians(panel.up)
    return directional_light((-sin(side) * cos(up), -sin(up), cos(side) * cos(up)), color=panel.color, intensity=panel.lux, shadows=True,
                             angular_size="3deg")


def lit(*things, turn=radians(HELD), panels=PANELS, **said):
    """Things among the panels, which have all turned by one angle. Those that are lamps light them too."""
    return scene(*things, group(*(lamp(each) for each in panels if each.lux), rotation=(0, turn, 0)),
                 **{"environment": environment(room(panels), intensity=1.5, diffuse=0.7, rotation=turn), "exposure": 998 * EXPOSURE,
                    "tonemap": "neutral", "background": "#0b0c0d"} | said)


def pulse(each: Route, head):
    """Beads of light along the last of the way that a line has been run, thinner toward the tail, and the light they give the rest."""
    first = each.path.subpaths()[0]
    rail = curves.curve([laid(place, up=3) for place in first.points()], tension=1, closed=first.is_closed())
    along = computed(lambda: curves.along(rail, 90, start=f"{100 * max(0, head() - TAIL)}%", end=f"{100 * head()}%"))
    thick = 0.3 * np.max(each.width) * np.linspace(0.12, 1, 90) ** 0.7
    beads = instances(model(solids.superellipsoid((1.4, 0.8, 1), 2), material=material("black", emissive=GLOW, emissive_strength=9)),
                      computed(lambda: [place.position for place in along()]),
                      rotation=computed(lambda: [place.rotation for place in along()]), scale=thick, cast_shadow=False)
    near = point_light(computed(lambda: tuple(np.add(along()[-1].position, (0, 26, 0)))), color=GLOW, intensity=lumens(5, 60), range=320)
    return group(beads, near)


# A small board from straight above, a unit of it to a unit of the scene.

def line_places(path: Path, apart: float = 2.0) -> np.ndarray:
    """Places along a line, evenly, one part of it after another."""
    return np.array([path.point_at_length(far)[:2] for far in np.arange(0, path.length(), apart)])


def windowed(each: Route) -> Route:
    """A line moved until the window shows as much of it as it can, with nothing at its ends."""
    places = line_places(each.path, 8)
    seen = (np.abs(places[:, None] - places) < 0.45 * np.array(WINDOW)).all(-1)
    inside = places[seen[seen.sum(1).argmax()]]
    x, y = np.array(CLOTH) / 2 - (inside.min(0) + inside.max(0)) / 2
    return each._replace(path=each.path.transformed((1, 0, 0, 1, x, y)), ends=("", ""))


def close(*routes: Route, **said):
    """Lines on a small board, which are where the window shows them."""
    return lit(board(routes, CLOTH), camera((0, 500, 0), (0, 0, 0), up=(0, 0, -1), orthographic=WINDOW[1]),
               **{"exposure": 998 * NEARER} | said)


def measured(routes: list[Route]) -> list[tuple[np.ndarray, np.ndarray]]:
    """Places along the middle of each line, and the colour that each has in the picture that ``close`` answers of it."""
    wide, high = WINDOW

    @sketch(size=(wide, high * len(routes)))
    def sheet():
        return box(*(close(each, width=wide, height=high) for each in routes))

    picture = Session(sheet).frame(0).draw("device", pixel_ratio=1).image()
    pixels = np.frombuffer(picture.rgba8(), np.uint8).reshape(len(routes), high, wide, 4)[..., :3].astype(float)
    found = []
    for each, shot in zip(routes, pixels):
        places = line_places(each.path) - (np.array(CLOTH) - WINDOW) / 2
        places = places[((places > 3) & (places < np.array(WINDOW) - 4)).all(1)]
        x, y = places.astype(int).T
        found.append((places - np.array(WINDOW) / 2, sum(shot[y + down, x + across] for down in (-2, 0, 2) for across in (-2, 0, 2)) / 9))
    return found


def light(colors: np.ndarray) -> np.ndarray:
    """How much light a run of colours is, as a part of white."""
    return (colors / 255) ** 2.2 @ (0.2126, 0.7152, 0.0722)


def unrolled(colors: np.ndarray):
    """A line laid out straight, as it was read, over how much of it is at least half as bright as its brightest part."""
    amounts = light(colors)
    share = (amounts > 0.5 * np.percentile(amounts, 98)).mean()
    straight = np.column_stack([colors, np.full(len(colors), 255)]).astype(np.uint8)
    return image(Image.from_rgba8(len(colors), 1, straight.tobytes()), width="100%", height=7), \
        text("the same all along" if share > 0.95 else f"lit for {share:.0%} of its way", classes="caption")


# Every way at once.

def by_the_way(platings: dict[str, Material]) -> dict[str, list[tuple[float, float]]]:
    """How bright each plating is by the way its line runs, read from a ring, which runs every way: at 0 it lies across the light."""
    x, y = np.array(CLOTH) / 2
    ways = np.arange(-90, 91, 5)
    found = {}
    rings = [Route(shapes.circle(x=x, y=y, radius=100), 30, each) for each in platings.values()]
    for name, (places, colors) in zip(platings, measured(rings)):
        way = (np.degrees(np.arctan2(places[:, 1], places[:, 0])) % 180) - 90
        apart = np.abs((way - ways[:, None] + 90) % 180 - 90)
        found[name] = [(float(at), float(light(colors)[near].mean())) for at, near in zip(ways, apart < 4)]
    return found


def summed_up(name: str, read: list[tuple[float, float]]) -> tuple:
    """A row of the table: where a plating is brightest, how far to each side it stays half as bright, and how much it changes."""
    ways, amounts = np.array(read).T
    most, least = amounts.max(), amounts.min()
    half = 5 * (amounts[:-1] > most / 2).sum() / 2
    even = most < 1.5 * least
    return name, "any way" if even else "across it" if abs(ways[amounts.argmax()]) < 45 else "along it", \
        "" if even else f"±{half:.0f}°", f"{most / least:.1f}"


# What is said of it.

def spelled(made: Material) -> str:
    """The words of a plating that differ from a plain material's."""
    plain = material()
    words = [f'"{made.color}"', *(f"{word}={getattr(made, word):g}" for word in (*CARRIED[:2], "anisotropy", *CARRIED[2:])
                                 if getattr(made, word) != getattr(plain, word))]
    return ", ".join(words + [f'anisotropy_rotation="{made.anisotropy_rotation * 180 / pi:.0f}deg"'] * bool(made.anisotropy_rotation))


def drawing_of(drawing):
    """The part of a small board's drawing that the window shows."""
    def show(pen: Graphics):
        pen.scale(pen.width / WINDOW[0])
        pen.image(drawing, (WINDOW[0] - CLOTH[0]) / 2, (WINDOW[1] - CLOTH[1]) / 2, *CLOTH)
    return box(canvas(show, width="100%", height=SMALL), height=SMALL, overflow="hidden")


def bent(place: int, corner_radius: float) -> Path:
    """One of three lines that go to the right and then down, each inside the last."""
    return route.through([(50, 70 + 78 * place), (400 - 80 * place, 70 + 78 * place), (400 - 80 * place, 400)], corner_radius=corner_radius)


def level(down: float) -> Path:
    return route.through([(110, down), (360, down)])


# What the pen is told of a line: a name, the words, what comes of it and the lines.
PEN = [
    ("Ends", 'cap="butt" | "round" | "square"', "The brush follows the outline round each.",
     [Route(level(95 + 80 * at), 44, "Silver", cap=cap) for at, cap in enumerate(("butt", "round", "square"))]),
    ("Corners", 'join="miter" | "round" | "bevel"', "Two ways of the brush meet in one line.",
     [Route(bent(at, 0), 38, "Silver", join=join) for at, join in enumerate(("miter", "round", "bevel"))]),
    ("Bends", "corner_radius=110 | 40 | 0", "A wide bend turns the light slowly.",
     [Route(bent(at, corner_radius), 32, "Silver") for at, corner_radius in enumerate((110, 40, 0))]),
    ("Widths", "width=1 | 2 | 4 | 8 | 16 | 32", "All edge under 10, and a flat top over it.",
     [Route(level(68 + 38 * at + 2 ** at / 3), 2 ** at, "Silver") for at in range(6)]),
    ("A width that changes", "width=(3, 46, 3)", "The brush spreads with it.",
     [Route(shapes.curve([(60, 230), (150, 90), (300, 250), (410, 120)]), (3, 46, 3), "Silver")]),
    ("A line over itself", "shapes.lissajous(3, 2)", "Where it crosses, the two are one band.",
     [Route(shapes.lissajous(3, 2, radius=118, x=235, y=175), 17, "Silver")]),
]
TOLD = [
    ("Not brushed", {"anisotropy": 0}, "What light there is lies on the edges."),
    ("Brushed across", {"anisotropy_rotation": "90deg"}, "Lit where it was dark."),
    ("No metal", {"metallic": 0}, "Its own colour, scattered."),
    ("Smoother", {"roughness": 0.12}, "The light is gathered."),
    ("As rough as can be", {"roughness": 1}, "The light is lost all round."),
]


def between(made: Material, other: Material, share: float) -> Material:
    """As much of the way from one plating to another."""
    numbers = {word: getattr(made, word) + share * (getattr(other, word) - getattr(made, word))
               for word in ("metallic", "roughness", "anisotropy")}
    return replace(made, color=mix(made.color, other.color, share), **numbers)


def changed(label: str, code: str, caption: str, routes: dict | None = None, panels=PANELS, near=False, **said):
    """The board made again with something other than it has, all of it or, ``near``, where the run bends."""
    made = lit(board([*(ROUTES | (routes or {})).values(), *LOOSE], density=1.2 if near else 0.4, **said),
               camera(**EYE | (NEAR if near else {}), near=40, far=9000), panels=panels, turn=radians(18), height=178)
    return kit.figure(made, label=label, code=code, caption=caption)


@sketch(size=(1440, 3646 + 184 * (len(ROUTES) - 4)), capture_at=5.3, pixel_ratio=2)
def metal_linework():
    time = use_time()
    swung = computed(lambda: SWING * sin(tau * time() / LOOP))
    head = computed(lambda: TAIL + (1 - TAIL) * (time() / LOOP % 1))
    riding = [pulse(ROUTES[PULSE], head)] if PULSE else []
    space = lit(board([*ROUTES.values(), *LOOSE, *printed(ROUTES)]), *riding, camera(**EYE, near=40, far=9000),
                turn=computed(lambda: radians(swung())), bloom=BLOOM, position="absolute", inset=0)

    seen = {name: windowed(each) for name, each in ROUTES.items()}
    pairs = [each._replace(plating=name) for each in seen.values() for name in PLATINGS]
    cells = [box(close(each, height=142), *unrolled(colors), gap=4) for each, (_, colors) in zip(pairs, measured(pairs))]
    across = len(PLATINGS)
    ring_read = by_the_way(PLATINGS)

    shown = seen[SHOWN]
    drawings = maps([shown], CLOTH)
    parts = [("color", "The plating's own over the board's."), ("metallic", "White is metal."),
             ("roughness", "Its number, more or less in every scratch."),
             ("anisotropy", "Which way the brush went, as a colour."),
             ("normal", "Which way it faces: edge, scratch, cloth.")]
    coiled = seen["Coil"]
    copper = PLATINGS["Copper"]
    bus_of = lambda **words: {"Bus": ROUTES["Bus"]._replace(**words)}
    return kit.stage(
        box(space, classes="room", height=HIGH),
        kit.section(f"What the {SHOWN.lower()} in {shown.plating.lower()} comes to", kit.comparison(
            *(kit.figure(drawing_of(drawings[word]), label=word.capitalize(), code=f"{word}_texture", caption=said)
              for word, said in parts),
            kit.figure(close(shown, height=SMALL), label="All five", code="material(...)", caption="One surface, under the light.")),
            note="A line is drawn once for each word its plating says, in the grey of that number. What the band adds, its edge and the way of "
                 "the brush, is found from the drawing."),
        kit.section("Every line in every plating", box(
            text(""), *(box(text(name, classes="label"), text(spelled(made), classes="code")) for name, made in PLATINGS.items()),
            *(part for at, (name, each) in enumerate(ROUTES.items()) for part in (
                box(text(name, classes="label"),
                    text(f"{each.width} wide,\n{each.path.length():,.0f} long,\n{each.plating} above", classes="caption")),
                *cells[across * at:across * (at + 1)])),
            classes="crossing", grid_template_columns=f"88px repeat({across}, minmax(0, 1fr))"),
            note="From straight above, the light held straight behind. Under each is the middle of the line laid out straight, as it was read "
                 "from the picture."),
        kit.columns(
            kit.section("The light, now", kit.numeral(
                computed(lambda: f"{abs(swung()):.0f}"), "°", caption=computed(lambda:
                    f"to the {'left' if swung() > 0 else 'right'} of straight behind the board. Seen from above, a brushed line is lit where it lies "
                    f"across that: where it rises {abs(swung()):.0f}° to the {'right' if swung() > 0 else 'left'}.")),
                kit.table([summed_up(name, read) for name, read in ring_read.items()],
                          heads=("Read from a ring", "Lit where it lies", "Half as bright", "Most to least"))),
            kit.section("A ring runs every way at once", kit.well(kit.chart(
                {name: line(read, stroke=PLATINGS[name].color, stroke_width=2) for name, read in ring_read.items()},
                x=(-90, 90), x_ticks={-90: "along the light", -45: "45°", 0: "across the light", 45: "45°", 90: "along it"},
                y_tick_format=".0%", at=swung),
                dark=True, place="stretch", padding=16, height=330),
                note="How bright each plating is, as a part of white, by the way its line runs. The mark is a level line under the light "
                     "as it stands now."),
            spans=(5, 7)),
        kit.section("The line is told another word", kit.comparison(
            *(kit.figure(close(*lines, height=SMALL), label=label, code=code, caption=caption) for label, code, caption, lines in PEN)),
            note="Silver every time."),
        kit.section("The plating is told another word", kit.comparison(
            *(kit.figure(close(coiled._replace(plating=replace(copper, **words)), height=SMALL), label=label,
                         code=", ".join(f"{word}={value!r}" for word, value in words.items()), caption=caption)
              for label, words, caption in TOLD),
            kit.figure(close(coiled._replace(plating=between(copper, PLATINGS["Silver"], 0.5)), height=SMALL), label="Half another metal",
                       code='between(copper, silver, 0.5)', caption="Each number half way, the colour too.")),
            note="Copper on the coil every time, and one word of it changed."),
        kit.section("The board is told another word",
            kit.comparison(
                changed("Another plating", 'Bus: "Copper"', "One name in one row.", bus_of(plating="Copper")),
                changed("Another line", 'Coil: letter("8", 430, 640, 340)', "The same copper, by its outlines.",
                        {"Coil": ROUTES["Coil"]._replace(path=letter("8", 430, 640, 340), ends=("", ""))}),
                changed("Another width", "Run: (8, 90, 8)", "The pads follow the widest of it.",
                        {"Run": ROUTES["Run"]._replace(width=(8, 90, 8))}),
                changed("Sharp corners", "corner_radius=0", "The light steps where it went round.",
                        bus_of(path=bus(0)) | {"Meander": ROUTES["Meander"]._replace(path=meander(0))})),
            kit.comparison(
                changed("Let in", "DEPTH = -3.2", "The near edge is lit, not the far.", near=True, depth=-DEPTH),
                changed("No scratches", "SCRATCHES = 0", "The shine is drawn out still.", near=True, scratches=0),
                changed("Another board", 'GROUND = material("#d8d3c6")', "Every plating is as it was.",
                        ground=material("#d8d3c6", roughness=0.8)),
                changed("Another light", "PANELS = MORNING", "Its lamp and what is mirrored are one list.", panels=MORNING)),
            note="The whole of it, made again by the same call."),
        title="Any line, any plating",
        subtitle="A plating is said once and a line is said once. The band that the line covers tells the metal which way it was brushed.",
        footer="A shine that is drawn out is of the lamp and the panels. A line does not mirror the ring that stands on it.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", flex_shrink=0, overflow="hidden"),
            rule(".crossing", display="grid", gap=(12, 8)),
            rule(".code", font_size=9.5), rule(".caption", font_size=11),
        ])
