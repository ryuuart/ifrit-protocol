"""Gold foil on paper, and nine other finishes of a printer and a gilder, each a few numbers of one material.

A hot die presses a film of metal off its carrier. It lies a hair under the sheet with a
crisp edge, stays off the valleys of a rough grain, and shows faint streaks where the
carrier was pulled away. Leaf is laid in squares over a raised red ground, and is
creased and soft until a stone has rubbed it to a mirror. A die and its counter push the
sheet itself up or down. Varnish is a film with a gloss of its own. The bronze of an ink
is flakes in a varnish, which never mirror. The paper is what makes any of them seen.

So there is one drawing of a die, one drawing of the grain, and for each property of the
material a drawing in which the die is filled with the amount its finish has there.

EDIT THESE FIRST
  FINISHES: the numbers of each finish. The table on the sheet is read from them.
  card(): what is stamped on the large sheet, and with what.
  GRAIN: how far the peaks of the sheet stand over its valleys, which is where foil breaks.
  lamp_at(), sheet_at(): where the lamp stands, and how the sheet is turned before it.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import atan, cos, degrees, pi, radians, sin, tau
from random import Random

from sigil import Gradient, Graphics, Path, fills, kit, paths, sketch, use_time
from sigil.compositor import layer, shader, stack
from sigil.elements import box, canvas, grid, image, rule, text
from sigil.signals import Readable, computed
from sigil.surface import amount, relief
from sigil.text import layout
from sigil.world import camera, directional_light, environment, lumens, material, plane, rect_light, scene, texture

STOCK, GOLD, BOLE = "#f1eadc", "#ffd679", "#7d2f1c"  # the sheet, the metal, the red clay under leaf
NIGHT = "#15171f"                                    # the ink of the dark half
RANGE = 8                                            # units from the lowest the sheet is pushed to the highest
STEEPEST = 0.3                                       # the most a face leans at its rim, a rise of so many units in one
GRAIN = 0.38                                         # units from the valleys of the sheet to its peaks


@sketch(size=(1440, 2220), capture_at=0.45)
def foil():
    time = use_time()
    return page(computed(lambda: lamp_at(time())), computed(lambda: sheet_at(time())))


def lamp_at(seconds: float) -> float:
    """How far round to the right the lamp before the sheet stands, in radians."""
    return radians(32) * sin(0.4 * seconds)


def sheet_at(seconds: float) -> float:
    """How far to the right the sheet is turned, as a hand turns foil to see it flash."""
    return radians(5.5) * sin(0.9 * seconds)


IMPORTS = """from dataclasses import replace
from math import cos, sin
from sigil import Graphics, kit
from sigil.signals import computed
from sigil.surface import amount, relief
from sigil.world import camera, lumens, plane, rect_light
"""


def gilt(turn):
    die = Graphics(440, 110)
    die.fill("#ffd679")
    die.text("Gold foil", 22, 82, font_family="Didot", font_size=92)
    foil = replace(relief(die, depth=-0.4, shoulder=1, background="#f1eadc"),
                   metallic_texture=amount(die),
                   roughness_texture=amount(die, outside=0.95, inside=0.17))
    lamp = rect_light(computed(lambda: (4 * sin(turn()), 0, 4 * cos(turn()))),
                      width=1.6, height=4,
                      intensity=lumens(900, 4, width=1.6, height=4))
    return kit.studio(plane(4.4, 1.1, material=foil), lamp,
                      camera((0, 0, 4), fov=0.273))


# What a finish is. A drawing for each property is the die, filled with the number here.


def noise(low: float, high: float, **how):
    return fills.turbulence((grey(low), 0.3), (grey(high), 0.7), type="fractalNoise", **how)


def level(units: float) -> str:
    """A height over the sheet, which is a middle grey, as a drawing of heights has it."""
    return grey(0.5 + units / RANGE)


def grey(share: float) -> str:
    light = 255 * min(max(share, 0), 1)
    return f"rgb({light:.2f} {light:.2f} {light:.2f})"


STROKES = 24  # degrees from level that a stone is drawn to and fro at

SKINS = {  # what the face of a film is shaped as, about its middle height
    "flakes": noise(0.32, 0.68, base_frequency=0.9, num_octaves=2, seed=5),  # of bronze, lying every way in the ink
    "pull": noise(0.44, 0.56, base_frequency=(0.09, 0.002), seed=3),         # of the carrier, toward the printer
    "creases": fills.turbulence((grey(0.15), 0), (grey(0.95), 0.5), base_frequency=0.03, num_octaves=4, seed=8),
    "rubbed": noise(0.485, 0.515, base_frequency=(0.006, 0.14), angle=f"{-STROKES}deg", seed=9),  # by the stone, to and fro
}


@dataclass(frozen=True)
class Finish:
    name: str
    color: str | None = None    # of the ink or the metal; none leaves the sheet as it is
    metallic: float = 0.0
    roughness: float = 0.95
    raised: float = 0.0         # units the sheet itself is pushed up, by a die with a round shoulder
    struck: float = 0.0         # units the film lies over the sheet, or under it, with a sharp edge
    bowed: float = 0.0          # how much its face leans away at the rim: a cushion of gesso does, and a pressed sheet a little
    pressed: float = 0.0        # how much of the grain the die has flattened
    reach: float | None = None  # units below the middle of the grain that the film goes down to; an ink goes all the way
    skin: str | None = None
    drawn: float = 0.0          # how far rubbing draws a shine out across its strokes
    coat: float = 0.0           # of clear varnish
    film: tuple[float, float] | None = None  # nanometres of a clear film on the metal, where it is least and most
    leaves: bool = False        # laid by hand in squares over red clay


INK = Finish("Ink", "#1c1b18", roughness=0.8)
BRONZE = Finish("Metallic ink", "#b29866", metallic=0.6, roughness=0.6, skin="flakes")
STAMPED = Finish("Foil", GOLD, metallic=1, roughness=0.17, struck=-0.7, bowed=0.07, pressed=0.92, reach=0.1, skin="pull")
RAISED = replace(STAMPED, name="Foil, raised", raised=3, struck=0, bowed=0.14)
LEAF = Finish("Leaf, matt", GOLD, metallic=1, roughness=0.36, raised=3, bowed=0.16, pressed=1, skin="creases", leaves=True)
BRIGHT = replace(LEAF, name="Leaf, burnished", roughness=0.08, skin="rubbed", drawn=0.7)
VARNISH = Finish("Varnish", "#5c42181c", bowed=0.16, coat=1)  # mostly clear, so it darkens whatever it is laid on
BLIND = Finish("Blind emboss", raised=4, bowed=0.03, pressed=0.93)
SUNK = Finish("Deboss", raised=-4, bowed=-0.03, pressed=0.93)
FILMED = replace(STAMPED, name="Foil with a film", color="#b4bac5", reach=0.17, film=(150, 300))

FINISHES = [INK, BRONZE, STAMPED, RAISED, LEAF, BRIGHT, VARNISH, BLIND, SUNK, FILMED]
CLAY = Finish("Bole", BOLE, roughness=0.5, raised=3, bowed=0.16, pressed=1)


# The die: a sun, cut once. Its middle and its rays are apart, for they may be finished apart.


def heart(x: float, y: float, radius: float) -> Path:
    return Path.circle(x, y, 0.44 * radius)


def around(x: float, y: float, radius: float, turned: float) -> Callable[[float, float], tuple[float, float]]:
    """Places on a ray of the sun: so many of its radii out, and so many aside."""
    across, down = cos(turned), sin(turned)
    return lambda out, aside: (x + radius * (out * across - aside * down), y + radius * (out * down + aside * across))


def rays(x: float, y: float, radius: float) -> Path:
    cut = Path()
    for ray in range(24):
        at = around(x, y, radius, tau * ray / 24)
        if ray % 3 == 0:
            cut.extend(Path.polygon([at(0.52, 0.04), at(1, 0.003), at(1, -0.003), at(0.52, -0.04)]))
        else:
            cut.extend(Path.polygon([at(0.55, 0.01), at(0.82, 0.01), at(0.82, -0.01), at(0.55, -0.01)]))
            cut.extend(Path.circle(*at(0.88, 0), 0.024 * radius))
    return cut


def petals(x: float, y: float, radius: float) -> Path:
    cut = Path()
    for petal in range(24):
        at, leaf = around(x, y, radius, tau * (petal + 0.5) / 24), Path()
        leaf.move_to(*at(0.95, 0))
        leaf.quadratic_curve_to(*at(1.06, 0.105), *at(1.19, 0))
        leaf.quadratic_curve_to(*at(1.06, -0.105), *at(0.95, 0))
        leaf.close()
        cut.extend(leaf)
    return cut


def word(said: str, middle: float, line: float) -> Path:
    letters = layout(said, font_family="Didot", font_size=58, font_weight=700, letter_spacing=14)
    return letters.outline().transformed((1, 0, 0, 1, middle + 7 - letters.width / 2, line - letters.lines[0].baseline))


Stamp = tuple[Path, Finish]


def sun(x: float, y: float, radius: float, finish: Finish, leaf: float, seed: int = 0) -> list[Stamp]:
    """The whole die in one finish. Leaf is laid on its heart alone, for a ray is narrower than a tear."""
    middle = heart(x, y, radius)
    return [*(gilded(middle, finish, leaf, seed) if finish.leaves else [(middle, finish)]), (rays(x, y, radius), finish)]


def gilded(shape: Path, finish: Finish, leaf: float, seed: int) -> list[Stamp]:
    """Leaf over its ground, in squares ``leaf`` wide that lap one another. Where one is torn the red clay is seen."""
    chance, laid, laps = Random(seed), Path(), Path()
    left, top, wide, high = shape.bounds()
    down = top - 0.3 * leaf
    while down < top + high:
        place = left - chance.uniform(0.2, 0.6) * leaf
        while place < left + wide:
            ragged = [(place + step * leaf / 6, down + chance.uniform(-0.5, 0.5)) for step in range(7)]
            ragged += [(place + leaf + chance.uniform(-0.7, 0.7), down + leaf + chance.uniform(-0.6, 0.6)), (place, down + leaf)]
            laid.extend(Path.polygon(ragged))
            step = leaf * chance.uniform(0.9, 1.012)
            if step < leaf:
                laps.extend(Path.rect(place + step, down, leaf - step, leaf))
            place += step
        down += leaf * chance.uniform(0.93, 1.01)
    return [(shape, replace(CLAY, raised=finish.raised, bowed=finish.bowed)), (paths.intersect(shape, laid), finish),
            (paths.intersect(shape, laps), replace(finish, struck=0 if finish.drawn else LAPS.struck, roughness=LAPS.roughness * finish.roughness))]


LAPS = Finish("Where two leaves lie one on the other", struck=0.35, roughness=0.8)


# The sheet: one plane, one material, and the drawings it wears.

# A layer of ``sigil.compositor`` is masked by ``destination-in``, which weakens it by degrees as the mask greys. A film
# holds or it does not, by whether the grain is higher than a floor that each finish has of its own, so that is asked here.
LAID = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let grain = sample(input2, uv).r - 0.5;
    let reach = sample(input3, uv).r;
    // The film holds where the grain stands higher than it reaches down, and one that sinks in holds everywhere.
    let holds = select(smoothstep(-0.03, 0.03, grain * params.grain + reach), 1.0, reach > 0.996);
    let film = sample(input0, uv);
    let under = sample(input1, uv).rgb * (1.0 + params.tone * grain);
    return vec4<f32>(mix(under, film.rgb / max(film.a, 0.001), film.a * holds), 1.0);
}
"""

FACING = """
// A blur mixes what is drawn at the edge of the sheet with the nothing past it.
fn drawn(seen: vec4<f32>) -> f32 { return seen.r / max(seen.a, 0.001) - 0.5; }
fn sharp(uv: vec2<f32>) -> f32 {
    return (sample(input0, uv).r - 0.5) * params.grain * (1.0 - sample(input3, uv).r)
        + drawn(sample(input2, uv)) * params.range + (sample(input4, uv).r - 0.5) * params.skin;
}
fn round(uv: vec2<f32>) -> f32 { return drawn(sample(input1, uv)) * params.range; }
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(12.9898, 78.233))) * 43758.5453); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pixel = 1.0 / frame.resolution;
    let right = vec2<f32>(pixel.x, 0.0);
    let down = vec2<f32>(0.0, pixel.y);
    var climb = vec2<f32>(sharp(uv + right) - sharp(uv - right), sharp(uv + down) - sharp(uv - down)) * 0.5 * frame.pixel_ratio;
    // A round shoulder is asked at several distances, or its 256 levels would be seen as steps in a mirror.
    for (var step = 1.0; step < 5.0; step += 1.0) {
        let far = 0.4 * step * frame.pixel_ratio;
        climb += vec2<f32>(round(uv + far * right) - round(uv - far * right), round(uv + far * down) - round(uv - far * down)) / (3.2 * step);
    }
    // The face of what is bowed leans away from its middle, and no sheet lies quite flat.
    climb -= vec2<f32>(sample(input5, uv).r - 0.5, sample(input6, uv).r - 0.5) * 2.0 * params.steepest;
    let at = uv * frame.resolution / frame.pixel_ratio;
    climb += params.lie * vec2<f32>(sin(at.x / 47.0 + at.y / 120.0 + 0.6) + sin(at.y / 71.0 - at.x / 190.0), sin(at.y / 53.0 - at.x / 88.0 + 2.0));
    let facing = normalize(vec3<f32>(-climb.x, climb.y, 1.0));
    // A level more or less by chance, so that a long gentle slope is not a flight of steps in a mirror.
    let shaken = (vec3<f32>(chance(at), chance(at + 7.3), 0.5) - 0.5) / 255.0;
    return vec4<f32>(facing * 0.5 + vec3<f32>(0.5) + shaken, 1.0);
}
"""


def sheet(stamps: list[Stamp], wide: float, high: float, *, close: float = 1.0, stocks=("cotton",)):
    """What a sheet of paper is made of once it has been under the press, drawn with ``close`` pixels to a unit.

    ``sigil.surface.normal`` makes the way a surface faces from one drawing of heights. Here the heights of a shoulder,
    of a struck edge, of the grain and of a skin are added, each with a depth and an edge of its own, and what is pressed
    weakens the grain alone, which one drawing cannot say.
    """
    def plate(read, under: str | None = None, only=lambda finish: True) -> Graphics:
        pen = Graphics(wide, high)
        pen.no_stroke()
        if under:
            pen.clear(under)
        for shape, finish in stamps:
            if only(finish) and (paint := read(finish)) is not None:
                pen.fill(paint(shape) if callable(paint) else paint)
                pen.path(shape)
        return pen

    def worn(composed):
        return texture(composed, wide, high, density=close)

    def laid(read, under: str, tone: float = 0.0):
        """Ink first, which sinks to the bottom of the grain, then what is pressed on and only reaches so far."""
        return worn(shader(LAID, plate(read, None, lambda finish: finish.reach is not None),
                           plate(read, under, lambda finish: finish.reach is None), grain, reaches, grain=GRAIN, tone=tone))

    def seen(value):
        """Of what a finish leaves bare nothing is drawn, and the sheet keeps what it had."""
        return lambda finish: grey(value(finish)) if finish.color else None

    def faces(raised, struck, bowed, skin, *, grain_height: float):
        return worn(shader(
            FACING, grain, stack(layer(plate(lambda finish: level(raised(finish)), level(0)), blur=0.95)),
            stack(layer(plate(lambda finish: level(struck(finish)), level(0)), blur=0.45)),
            plate(lambda finish: grey(finish.pressed), "black"), plate(skin, grey(0.5)),
            plate(lambda finish: leaning(bowed(finish), 1, 0), grey(0.5)), plate(lambda finish: leaning(bowed(finish), 0, 1), grey(0.5)),
            grain=grain_height, range=float(RANGE), skin=SKIN, steepest=STEEPEST, lie=LIE))

    grain = paper(wide, high, stocks)
    reaches = plate(lambda finish: grey(1 if finish.reach is None else finish.reach), "white")
    films = max((finish.film[1] for _, finish in stamps if finish.film), default=0)
    rubbed, coated = (any(getattr(finish, given) for _, finish in stamps) for given in ("drawn", "coat"))
    return material(
        color_texture=laid(lambda finish: finish.color, STOCK, tone=0.14),
        metallic_texture=laid(seen(lambda finish: finish.metallic), "black"),
        roughness_texture=laid(seen(lambda finish: finish.roughness), grey(0.95)),
        normal_texture=faces(lambda finish: finish.raised, lambda finish: finish.struck, lambda finish: finish.bowed,
                             lambda finish: SKINS[finish.skin] if finish.skin else grey(0.5), grain_height=GRAIN),
        anisotropy=1 if rubbed else 0,
        anisotropy_texture=worn(plate(lambda finish: along(finish.drawn) if finish.drawn else "black", "black")) if rubbed else None,
        clearcoat=1 if coated else 0, clearcoat_roughness=GLOSS,
        clearcoat_texture=worn(plate(lambda finish: grey(finish.coat), "black")) if coated else None,
        clearcoat_normal_texture=faces(lambda finish: 0.8 * finish.coat, lambda finish: 0, lambda finish: finish.bowed * finish.coat,
                                       lambda finish: grey(0.5), grain_height=0.0) if coated else None,
        iridescence=1 if films else 0, iridescence_ior=FILM_INDEX, iridescence_thickness=films or 400,
        iridescence_thickness_texture=worn(plate(lambda finish: wedge(finish.film, films) if finish.film else None, "black")) if films else None)


# What is one number for the whole sheet.
SKIN = 1.0         # units from the lowest to the highest a skin could be
LIE = 0.012        # how much a sheet leans of itself, for none lies flat
GLOSS = 0.05       # how rough the varnish is
FILM_INDEX = 2.3   # how much a clear film bends light: that of the zinc sulphide such a foil is coated with


def leaning(bowed: float, across: int, down: int):
    """A paint that says how far a face leans, from one side of what it fills to the other."""
    def over(shape: Path):
        left, top, wide, high = shape.bounds()
        share = 0.5 * bowed / STEEPEST
        return Gradient.linear(left, top, left + across * wide, top + down * high, [(grey(0.5 - share), 0), (grey(0.5 + share), 1)])

    return over


def along(drawn: float) -> str:
    """The way a shine is drawn out, in red and green, and in blue how far: it runs across the strokes of the stone."""
    way = radians(STROKES + 90)
    return f"rgb({127.5 + 127.5 * cos(way):.1f} {127.5 + 127.5 * sin(way):.1f} {255 * drawn:.1f})"


def wedge(film: tuple[float, float], most: float):
    """A paint for a film that was laid thinner at the upper left of what it covers than at the lower right."""
    def over(shape: Path):
        left, top, wide, high = shape.bounds()
        return Gradient.linear(left, top, left + wide, top + high, [(grey(film[0] / most), 0), (grey(film[1] / most), 1)])

    return over


@dataclass(frozen=True)
class Stock:
    valley: float = 0.0  # a grain is drawn from black to white, and a smooth one keeps near the middle
    peak: float = 1.0
    fibres: float = 1.0
    wires: bool = False  # of the mould a laid sheet was lifted on


STOCKS = {"smooth": Stock(0.44, 0.56, fibres=0), "cotton": Stock(), "laid": Stock(0.1, 0.9, wires=True)}


def paper(wide: float, high: float, stocks) -> Graphics:
    """The heights of a sheet, white at its peaks: a felt of short fibres, some long ones lying in it, and a mould's wires."""
    pen, chance, share = Graphics(wide, high), Random(4), wide / len(stocks)
    for place, stock in enumerate(STOCKS[name] for name in stocks):
        left = share * place
        pen.no_stroke()
        pen.fill(fills.turbulence((grey(stock.valley), 0.2), (grey(stock.peak), 0.8), type="fractalNoise",
                                  base_frequency=(0.62, 0.45), num_octaves=3, seed=2))
        pen.rect(left, 0, share, high)
        if stock.wires:
            pen.fill(fills.stripes(("#00000098", 1.4), ("#ffffff78", 2.2), angle="90deg", softness=1))
            pen.rect(left, 0, share, high)
        pen.no_fill()
        for _ in range(int(0.012 * stock.fibres * share * high)):
            x, y = chance.uniform(left, left + share), chance.uniform(0, high)
            way, bend = chance.gauss(1.4, 0.9), chance.gauss(0, 0.6)
            long = chance.uniform(6, 13) if chance.random() < 0.2 else chance.uniform(1.5, 4)
            pen.stroke("#ffffffa0" if chance.random() < 0.65 else "#00000080")
            pen.stroke_width(chance.uniform(0.3, 0.6))
            pen.bezier(x, y, x + long * cos(way), y + long * sin(way), x + 2 * long * cos(way + bend),
                       y + 2 * long * sin(way + bend), x + 3 * long * cos(way + bend), y + 3 * long * sin(way + bend))
    return pen


# The light: a tall lamp that goes to and fro, one low at the left for the grain, and a room for metal to mirror.


def light(away: float, turn: Readable[float] | float, shadows: bool = False):
    turned = turn if callable(turn) else lambda: turn
    return (
        rect_light(computed(lambda: (away * sin(turned()), 0.1 * away, away * cos(turned()))), (0, 0, 0),
                   width=0.3 * away, height=0.9 * away, intensity=lumens(470, away, width=0.3 * away, height=0.9 * away)),
        directional_light((1, -0.75, -0.62), intensity=3100, angular_size="4deg", shadows=shadows),
    )


def lit(made_of, wide: float, high: float, turn, held, close: float = 1.0):
    """A sheet seen from so far that every part of it is seen, lit and turned alike, so that finishes are compared."""
    across, down = wide * close / 100, high * close / 100
    turned = held if callable(held) else lambda: held
    # A sheet that is turned is seen narrower, so it is a little larger than what is seen.
    sheet_of = plane(across, down, material=made_of, scale=1.013, rotation=computed(lambda: (0, turned(), 0)))
    return scene(sheet_of, *light(60, turn), camera((0, 0, 20), orthographic=down), environment=ROOM, tonemap="neutral",
                 samples=4 if callable(turn) else 16,  # each place looked at is lit, and one that moves is lit in every frame
                 width=wide * close, height=high * close)


def held_up(made_of, wide: float, high: float, turn: Readable[float], held: Readable[float]):
    """A card in the hand, near enough to see each part of it from another side, over the table its shadow falls on."""
    away, margin = 11, 0.49
    return scene(
        plane(wide / 100, high / 100, material=made_of, rotation=computed(lambda: (0.02, held(), 0)), receive_shadow=False),
        plane(24, 18, position=(0, 0, -0.75), material=material("#cfc9bb", roughness=1, specular=0)),
        *light(8.3, turn, shadows=True), camera((0, 0, away), fov=2 * atan((high / 200 + margin) / away)),
        environment=ROOM, tonemap="neutral", width=WELL[0], height=WELL[1])


def room():
    """Behind the one who looks, where a sheet faces: a pale wall over a dark floor, and what stands before it."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#e6e0d4", 0), ("#8a8072", 0.42), ("#4a4137", 0.56), ("#241e18", 1)]))
    pen.rect(0, 0, 1024, 512)
    for middle in (0, 1024):  # the two edges of a panorama are one place, straight behind
        pen.fill(Gradient.linear(0, 170, 0, 340, [("#e6dac4", 0), ("#b3a284", 0.4), ("#7f6d52", 0.62), ("#2e251c", 1)]))
        pen.rect(middle - 100, 140, 200, 210)
        with pen.layer(blur=4):  # windows, each with the dark of its frame
            for left, wide in ((-92, 22), (-50, 24), (8, 32), (66, 22)):
                pen.fill("#3a2e22")
                pen.rect(middle + left - 7, 140, wide + 14, 170)
                pen.fill("#fffaf0")
                pen.rect(middle + left, 140, wide, 170)
    pen.fill("white")
    pen.rect(420, 70, 180, 110)
    return environment(pen, intensity=1150)


ROOM = room()


# What is stamped on the large sheet.

WIDE, HIGH = 900, 590
WELL = (900, 648)  # what is seen of the table it is held over, in units of the page
DARK = 560         # where the ink begins


def card() -> list[Stamp]:
    middle, moon = (281, 246, 166), (731, 246)
    night, orbits, points = Path.rect(DARK, 0, WIDE - DARK, HIGH), Path(), Path()
    for radius in range(20, 460, 26):
        orbits.extend(paths.subtract(Path.circle(*moon, radius + 6.5), Path.circle(*moon, radius - 6.5)))
    for step in range(36):
        points.extend(Path.circle(*around(*middle, tau * step / 36)(0.38, 0), 1.8))
    crescent = paths.subtract(Path.circle(*moon, 96), Path.circle(moon[0] + 37, moon[1] - 14, 78))
    border = paths.union(*(paths.subtract(Path.rect(near, near, WIDE - 2 * near, HIGH - 2 * near),
                                          Path.rect(far, far, WIDE - 2 * far, HIGH - 2 * far)) for near, far in ((22, 27), (33, 34.8))))
    lettered = replace(STAMPED, reach=0.16, bowed=0.12)  # small work is pressed harder, and little of it breaks
    return [
        (night, replace(INK, color=NIGHT)),
        (paths.intersect(orbits, Path.rect(DARK, 44, WIDE - DARK - 44, HIGH - 88)), VARNISH),
        (petals(*middle), BLIND), (border, lettered), (rays(*middle), STAMPED),
        *gilded(heart(*middle), BRIGHT, 62, seed=3), (points, replace(BRIGHT, struck=-1.6)),
        (crescent, FILMED),
        (word("SOL", middle[0], 530), lettered), (word("LUNA", moon[0], 530), replace(lettered, color="#f4f4f6")),
    ]


def strip() -> list[Stamp]:
    """The one die under every finish, each in a column of the table."""
    stamps: list[Stamp] = []
    for place, finish in enumerate(FINISHES):
        middle = CELL * (place + 0.5)
        if finish.coat:  # varnish is laid over the sheet and over ink, for it shows best on what is dark
            stamps.append((Path.rect(middle, 4, 0.5 * CELL - 4, 124), replace(INK, color=NIGHT)))
        stamps += sun(middle, 66, 0.46 * min(CELL, 122), finish, leaf=27, seed=place)
    return stamps


# The page around it: nothing below is needed for the sheet.

CELL = 1210 / len(FINISHES)  # how wide a column of the table is
STILL = radians(17), radians(4)  # where the lamp and the sheet are held for the figures


def signed(units: float) -> str:
    return f"{units:+g}".replace("-", "−")


def nothing_or(value: float) -> str:
    return "–" if value == 0 else f"{value:g}"


# A property, what of the material takes it, how a bare sheet is painted, how much each finish has, how that is painted and said.
ROWS = [
    ("Colour", "color_texture", STOCK, lambda finish: finish.color, str, str),
    ("Metal", "metallic_texture", "black", lambda finish: finish.metallic if finish.color else None, grey, "{:g}".format),
    ("Roughness", "roughness_texture", grey(0.95), lambda finish: finish.roughness if finish.color else None, grey, "{:g}".format),
    ("Reach into the grain", "in the three above", "white", lambda finish: (finish.reach or 1) if finish.color else None, grey,
     lambda reach: "to the bottom" if reach == 1 else f"{reach:g}"),
    ("Grain pressed flat", "normal_texture", "black", lambda finish: finish.pressed, grey, nothing_or),
    ("Struck, sharp", "normal_texture", level(0), lambda finish: finish.struck or None, level, signed),
    ("Raised, round", "normal_texture", level(0), lambda finish: finish.raised or None, level, signed),
    ("Bowed face", "normal_texture", grey(0.5), lambda finish: finish.bowed or None, lambda bowed: leaning(bowed, 1, 0), signed),
    ("Face of the film", "normal_texture", grey(0.5), lambda finish: finish.skin, SKINS.get, str),
    ("Drawn out", "anisotropy_texture", "black", lambda finish: finish.drawn or None, grey, "{:g}".format),
    ("Varnish", "clearcoat_texture", "black", lambda finish: finish.coat or None, grey, "{:g}".format),
    ("Clear film, nm", "iridescence_thickness_texture", "black", lambda finish: finish.film,
     lambda film: wedge(film, film[1]), lambda film: f"{film[0]}–{film[1]}"),
]


def page(turn: Readable[float], held: Readable[float]):
    made = sheet(card(), WIDE, HIGH, close=2)
    return kit.stage(
        kit.columns(
            kit.section("One sheet, stamped, gilded, embossed and varnished", held_up(made, WIDE, HIGH, turn, held),
                        code="plane(9, 5.9, material=sheet(card(), 900, 590))"),
            kit.columns(
                kit.section("The fewest lines", kit.listing(IMPORTS, kit.source(gilt), font_size=8.6, line_height=1.36,
                                                            marked=("relief", "metallic_texture", "roughness_texture", "rect_light")),
                            box(gilt(turn), height=110)),
                kit.section("The lamp", kit.numeral(computed(lambda: f"{round(degrees(turn())) + 0}°"), font_size=92,
                                                    aside=canvas(lambda pen: seen_from_above(pen, turn(), held()), width=250, height=98)),
                            text("from the middle. The sheet is turned to and fro as well. Where the line of "
                                 "sight is mirrored into the lamp, metal and varnish flash; paper hardly changes.", classes="caption"),
                            grid(*(box(passed(degree), text(f"{degree}°".replace("-", "−"), classes="caption"), gap=3) for degree in (-16, 0, 16)),
                                 grid_template_columns="repeat(3, 1fr)", column_gap=10),
                            code="rect_light(computed(…))"),
                spans=(12, 12)),
            spans=(8, 4)),
        kit.section(f"One die, {len(FINISHES)} finishes", table(turn, held), index=1,
                    note="In every row the same die is filled with another amount. That is the drawing the property takes."),
        kit.columns(
            figure(2, "What the sheet does to the foil", 'sheet(…, stocks=("laid",))', ["smooth", "cotton", "laid"], [STAMPED] * 3,
                   "Foil bridges the valleys of the grain. On a rough sheet it breaks there.", stocks=("smooth", "cotton", "laid")),
            figure(3, "How far down the die drives it", "Finish(…, reach=0.03)", ["0.03", "0.07", "0.15"],
                   [replace(STAMPED, reach=reach) for reach in (0.03, 0.07, 0.15)],
                   "A light or a cool die leaves pinholes. A hot one closes them."),
            figure(4, "Leaf, from the clay up", "gilded(…, LEAF, leaf=24)", ["red clay", "laid", "burnished"], [CLAY, LEAF, BRIGHT],
                   "The stone presses the creases out. Points are struck after it.", tooled=True),
        ),
        kit.columns(
            figure(5, "A die and its counter", 'Finish("Deboss", raised=-4, …)', ["4", "−4", "in the press"], [BLIND, SUNK],
                   "Nothing is printed. On a smooth sheet only the shoulder is seen, lit on one side.", stocks=("smooth",),
                   beside=canvas(in_the_press, width=140, height=180)),
            figure(6, "The same metal under a clear film", "film=(200, 200)", ["200 nm", "240 nm", "280 nm"],
                   [replace(FILMED, film=(thick, thick)) for thick in (200, 240, 280)],
                   "Light from both faces of the film meets, and one colour is lost."),
            figure(7, "Foil is not metallic ink", 'metallic=0.6, skin="flakes"', ["ink", "metallic ink", "foil"], [INK, BRONZE, STAMPED],
                   "Flakes lie every way in a varnish: they shine dully, and never mirror."),
        ),
        kit.columns(
            kit.section("What the sheet above wears", kit.comparison(*(kit.figure(image(shows(getattr(made, name)), width="100%"),
                                                                                  code=broken(name)) for name in WORN), columns=len(WORN)), index=8),
            kit.section("What it is not", text(LIMITS, classes="caption"), index=9), spans=(8, 4)),
        title="Gold foil on paper",
        subtitle="A finish is not a picture of gold. It is what the sheet is in that place: metal or not, smooth or rough, high or "
                 "low. The lamp does the rest.",
        stylesheet=STYLESHEET,
    )


LIMITS = ("An emboss is lit as raised and stays flat: it throws no shadow. A foil that is a grating, which parts light by ruled "
          "lines, is not here; a clear film is, and its colours hardly turn with the angle. Rubbing draws out what the leaf mirrors "
          "of the room, and not this lamp, whose light has a face. The grain, the flakes and the creases are noise, not the scan of a sheet.")

WORN = ("color_texture", "metallic_texture", "roughness_texture", "normal_texture", "anisotropy_texture", "clearcoat_texture",
        "clearcoat_normal_texture", "iridescence_thickness_texture")

STYLESHEET = [
    *kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".finishes", display="grid", grid_template_columns=f"150px repeat({len(FINISHES)}, {CELL}px)", font_size=11.5,
         font_variant_numeric="tabular-nums", position="relative"),
    rule(".property", height=29, border_top=(1, "solid", kit.PALETTE.rule), justify_content="center"),
    rule(".amount", padding_left=33, white_space="nowrap"),
    rule(".bare", color=kit.PALETTE.rule),
    rule(".named", font_weight=700, height=24, padding_top=6),
]


def broken(name: str) -> str:
    """A long word of code, which may go to a second line after any of its parts."""
    return name.replace("_", "_\u200b")


def table(turn: Readable[float], held: Readable[float]):
    """The dies on their sheet, and under each what it is filled with for every property."""
    wide = CELL * len(FINISHES)
    cells = []
    for title, word, _, read, _, says in ROWS:
        cells.append(box(text(title, font_weight=500, line_height=1.1), text(word, classes="code", font_size=8.2, letter_spacing=-0.1), classes="property"))
        for finish in FINISHES:
            value = read(finish)
            said = "–" if value is None else says(value)
            cells.append(box(text(said), classes="property amount" + (" bare" if said == "–" else "")))
    return box(
        grid(box(image(artwork(), width=78, height=78),
                 text("The die: a heart, 8 wedges, 16 hairlines and 16 points, cut once.", classes="caption", line_height=1.2),
                 gap=6, padding=(0, 16, 0, 0)),
             box(lit(sheet(strip(), wide, 132, close=2), wide, 132, turn, held), grid_column=f"span {len(FINISHES)}"),
             text(""), *(text(finish.name, classes="named") for finish in FINISHES), *cells, classes="finishes"),
        image(fillings(wide), position="absolute", left=150, top=156, width=wide, height=29 * len(ROWS)),
        text(f"Leaf is laid in squares: where two lap it is {LAPS.struck:g} higher until it is burnished, and {LAPS.roughness:g} times as rough; where one is torn "
             f"the clay is seen. Varnish wets the fibres, so its colour is a faint brown that darkens what is under it. For the whole sheet: grain {GRAIN:g} units from valley to peak, a skin {SKIN:g} from low to high, varnish "
             f"{GLOSS:g} rough, a film that bends light {FILM_INDEX:g} times.", classes="caption", padding_top=8),
        position="relative")


def artwork() -> Graphics:
    pen = Graphics(78, 78)
    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.path(paths.union(heart(39, 39, 38), rays(39, 39, 38)))
    return pen


def fillings(wide: float) -> Graphics:
    pen = Graphics(wide, 29 * len(ROWS))
    pen.no_stroke()
    for down, (_, _, bare, read, paint, _) in enumerate(ROWS):
        for across, finish in enumerate(FINISHES):
            left, top = CELL * across, 29 * down + 4
            pen.fill(bare)
            pen.rect(left, top, 25, 22)
            if (value := read(finish)) is not None:
                die = paths.union(heart(left + 12.5, top + 11, 10.5), rays(left + 12.5, top + 11, 10.5))
                filled = paint(value)
                pen.fill(filled(die) if callable(filled) else filled)
                pen.path(die)
    return pen


def figure(index: int, heading: str, word: str, says: list[str], finishes: list[Finish], note: str, stocks=("cotton",),
           tooled: bool = False, beside=None):
    """A corner of the die, close to, once for each finish on one sheet."""
    close, high = 2.5, 72
    share = 176 / len(says)
    wide, stamps = share * len(finishes), []
    for place, finish in enumerate(finishes):
        at = (share * (place + 0.5), high - 21, 50 if beside else 58)
        cell = Path.rect(share * place + 2, -9, share - 4, at[1] - 8)
        *middle, (beams, _) = sun(*at, finish, leaf=24, seed=place)
        stamps += [*middle, (paths.intersect(beams, cell), finish)]
        if tooled and finish is BRIGHT:
            points = Path()
            for step in range(24):
                points.extend(Path.circle(*around(*at, tau * step / 24)(0.36, 0), 0.75))
            stamps.append((points, replace(BRIGHT, struck=-1.2)))
    shown = lit(sheet(stamps, wide, high, close=close, stocks=stocks), wide, high, *STILL, close)
    return kit.section(heading, grid(shown, beside, grid_template_columns="auto 1fr") if beside else shown,
                       grid(*(text(each, font_weight=500, font_size=12.5) for each in says),
                            grid_template_columns=f"repeat({len(says)}, 1fr)"),
                       text(note, classes="caption"), index=index, code=word)


def in_the_press(pen: Graphics):
    """A sheet between the die that pushes it and the counter that lets it."""
    def profile(lift: float) -> list[tuple[float, float]]:
        def rise(x: float) -> float:
            share = min(max((abs(x - 74) - 34) / 16, 0), 1)
            return 1 - share * share * (3 - 2 * share)

        return [(x, lift - 26 * rise(x)) for x in range(8, 141, 2)]

    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.polygon([*profile(74), (140, 14), (8, 14)])
    pen.polygon([*profile(130), (140, 164), (8, 164)])
    pen.no_fill()
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(5)
    pen.path(Path.polygon(profile(102), closed=False))
    pen.no_stroke()
    pen.fill("white")
    pen.text_style(font_size=10.5, font_weight=500)
    pen.text("counter", 14, 28)
    pen.text("die", 14, 157)
    pen.fill(kit.PALETTE.warm)
    pen.text("sheet", 60, 95)


def seen_from_above(pen: Graphics, turn: float, held: float):
    """The sheet, the eye and the lamp, and where the line of sight goes once it is mirrored."""
    middle, down, long = 130, 12, 62

    def at(turned: float, far: float) -> tuple[float, float]:
        return middle + far * sin(turned), down + far * cos(turned)

    flashes = abs(2 * held - turn) < atan(0.15)
    pen.stroke(kit.PALETTE.sky)
    pen.stroke_width(1)
    pen.line(middle, down, *at(0, long + 10))
    pen.stroke(kit.PALETTE.warm if flashes else kit.PALETTE.rule)
    pen.stroke_width(2 if flashes else 1)
    pen.line(middle, down, *at(2 * held, long))
    pen.stroke(kit.PALETTE.figure)
    pen.stroke_width(3)
    pen.line(*at(held + pi / 2, 44), *at(held - pi / 2, 44))
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(5)
    pen.line(*at(turn - atan(0.15), long), *at(turn + atan(0.15), long))
    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.circle(*at(0, long + 14), 3)
    pen.text_style(font_size=10)
    pen.text("sheet", 190, 15)
    pen.text("eye", middle + 7, 92)
    pen.fill(kit.PALETTE.warm)
    pen.text_align("left" if turn > 0 else "right")
    pen.text("lamp", at(turn, long)[0] + (14 if turn > 0 else -14), at(turn, long)[1] + 4)


def passed(degree: float):
    """Foil and ink with the lamp at one place, on a sheet that is held still."""
    return lit(sheet([*sun(38, 36, 33, STAMPED, 0), *sun(103, 36, 33, INK, 0)], 140, 72, close=2), 140, 72, radians(degree), 0.0)


def shows(drawing) -> Graphics:
    pen = Graphics(138, 138 * HIGH / WIDE)
    pen.scale(138 / WIDE)
    pen.image(drawing.source, 0, 0, WIDE, HIGH)
    return pen
