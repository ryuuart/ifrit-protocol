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
  card(): what is stamped on the large sheet, and with what. GRAIN: how rough the stock is.
  lamp_at(): where the lamp stands as it goes to and fro.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import atan, cos, degrees, pi, radians, sin, tau
from random import Random

from sigil import Gradient, Graphics, Path, fills, kit, paths, sketch, use_time
from sigil.compositor import layer, shader, stack
from sigil.elements import box, grid, image, rule, text
from sigil.signals import Readable, computed
from sigil.surface import amount, height, normal, relief
from sigil.world import camera, directional_light, environment, lumens, material, plane, rect_light, scene, texture

STOCK, GOLD, BOLE = "#efe8da", "#fcc862", "#7d2f1c"  # the sheet, the metal, the red clay under leaf
RANGE = 12                                           # units from the lowest the sheet is pushed to the highest
GRAIN = 0.85                                         # how far the peaks of the sheet stand over its valleys, in units


@sketch(size=(1440, 2076), capture_at=8.8)
def foil():
    time = use_time()
    turn = computed(lambda: lamp_at(time()))
    return page(turn)


def gilt():
    die = Graphics(440, 120)
    die.fill("#fcc862")
    die.text("Gold foil", 22, 88, font_family="Didot", font_size=92)
    foil = replace(relief(die, depth=-1, shoulder=2, background="#efe8da"),
                   metallic_texture=amount(die),
                   roughness_texture=amount(die, outside=0.95, inside=0.17))
    return plane(4.4, 1.2, material=foil)


def lamp_at(seconds: float) -> float:
    """How far round to the right the lamp before the sheet stands, in radians."""
    return radians(42) * sin(0.4 * seconds)


# What a finish is. A drawing for each property is the die, filled with the number here.


def noise(low: float, high: float, **how):
    return fills.turbulence((grey(low), 0.3), (grey(high), 0.7), type="fractalNoise", **how)


def level(units: float) -> str:
    """A height over the sheet, which is a middle grey, as a drawing of heights has it."""
    return grey(0.5 + units / RANGE)


def grey(share: float) -> str:
    light = 255 * min(max(share, 0), 1)
    return f"rgb({light:.2f} {light:.2f} {light:.2f})"


SKINS = {  # what the face of a film is shaped as, about its middle height
    "flakes": noise(0.2, 0.8, base_frequency=1.3, seed=5),          # of bronze, lying every way in the ink
    "pull": noise(0.4, 0.6, base_frequency=(0.13, 0.008), num_octaves=2, seed=3),  # of the carrier, toward the printer
    "creases": fills.turbulence((grey(0.15), 0), (grey(0.95), 0.5), base_frequency=0.03, num_octaves=4, seed=8),
    "rubbed": noise(0.47, 0.53, base_frequency=(0.009, 0.12), angle="-24deg", seed=9),  # by the stone, to and fro
}


@dataclass(frozen=True)
class Finish:
    name: str
    color: str | None = None    # of the ink or the metal; none leaves the sheet as it is
    metallic: float = 0.0
    roughness: float = 0.95
    raised: float = 0.0         # units the sheet itself is pushed up, by a die with a round shoulder
    struck: float = 0.0         # units the film lies over the sheet, or under it, with a sharp edge
    pressed: float = 0.0        # how much of the grain the die has flattened
    reach: float = 1.0          # how far down into the grain the film goes: 1 is to the bottom of every valley
    skin: str | None = None
    coat: float = 0.0           # of clear varnish
    film: tuple[float, float] | None = None  # nanometres of a clear film on the metal, where it is least and most


STAMPED = Finish("Foil", GOLD, metallic=1, roughness=0.17, struck=-1.5, pressed=0.75, reach=0.84, skin="pull")
LEAF = Finish("Leaf, matt", GOLD, metallic=1, roughness=0.36, raised=4, pressed=1, skin="creases")

FINISHES = [
    Finish("Ink", "#1c1b18", roughness=0.8),
    Finish("Metallic ink", "#b3924f", metallic=0.75, roughness=0.56, skin="flakes"),
    STAMPED,
    replace(STAMPED, name="Foil, raised", raised=5, struck=0),
    LEAF,
    replace(LEAF, name="Leaf, burnished", roughness=0.08, skin="rubbed"),
    Finish("Varnish", "#d6cab3", coat=1),
    Finish("Blind emboss", raised=5, pressed=0.6),
    Finish("Deboss", raised=-5, pressed=0.6),
    replace(STAMPED, name="Foil with a film", color="#d5d8e0", film=(260, 640)),
]
INK, BRONZE, _, RAISED, _, BRIGHT, VARNISH, BLIND, _, FILMED = FINISHES
CLAY = replace(BRIGHT, name="Bole", color=BOLE, metallic=0, roughness=0.5, skin=None)


# The die: a sun, cut once. Its middle and its rays are apart, for they may be finished apart.


def heart(x: float, y: float, radius: float) -> Path:
    return Path.circle(x, y, 0.44 * radius)


def rays(x: float, y: float, radius: float, turned: float = 0.0) -> Path:
    cut = Path()
    for ray in range(24):
        across, down = cos(turned + tau * ray / 24), sin(turned + tau * ray / 24)

        def at(out: float, aside: float) -> tuple[float, float]:
            return x + radius * (out * across - aside * down), y + radius * (out * down + aside * across)

        if ray % 3 == 0:
            cut.extend(Path.polygon([at(0.52, 0.036), at(1, 0.003), at(1, -0.003), at(0.52, -0.036)]))
        else:
            cut.extend(Path.polygon([at(0.55, 0.008), at(0.82, 0.008), at(0.82, -0.008), at(0.55, -0.008)]))
            cut.extend(Path.circle(*at(0.88, 0), 0.021 * radius))
    return cut


def die(x: float, y: float, radius: float) -> Path:
    return paths.union(heart(x, y, radius), rays(x, y, radius))


Stamp = tuple[Path | Callable[[Graphics], None], Finish]


def gilded(shape: Path, finish: Finish, leaf: float, seed: int) -> list[Stamp]:
    """Leaf over its ground, in squares ``leaf`` wide that lap one another. Where one is torn the red clay is seen."""
    chance, laid, laps = Random(seed), Path(), Path()
    left, top, wide, high = shape.bounds()
    row = top - 0.3 * leaf
    while row < top + high:
        place = left - chance.uniform(0.2, 0.6) * leaf
        while place < left + wide:
            ragged = [(place + step * leaf / 6, row + chance.uniform(-0.5, 0.5)) for step in range(7)]
            ragged += [(place + leaf + chance.uniform(-0.7, 0.7), row + leaf + chance.uniform(-0.6, 0.6)), (place, row + leaf)]
            laid.extend(Path.polygon(ragged))
            step = leaf * chance.uniform(0.9, 1.012)
            if step < leaf:
                laps.extend(Path.rect(place + step, row, leaf - step, leaf))
            place += step
        row += leaf * chance.uniform(0.93, 1.01)
    lying = 0.45 if finish.skin == "creases" else 0.0
    return [(shape, replace(CLAY, raised=finish.raised)), (paths.intersect(shape, laid), finish),
            (paths.intersect(shape, laps), replace(finish, struck=lying, roughness=0.85 * finish.roughness))]


# The sheet: one plane, one material, and the drawings it wears.

# A layer of ``sigil.compositor`` is masked by ``destination-in``, which weakens it by degrees as the mask greys. A film
# holds or it does not, by whether the grain is higher than a floor that each finish has of its own, so that is asked here.
LAID = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // The film holds where the grain stands higher than it reaches down.
    let floor = 1.0 - sample(input3, uv).r;
    let holds = select(smoothstep(floor - 0.04, floor + 0.04, sample(input2, uv).r), 1.0, floor < 0.004);
    let film = sample(input0, uv);
    let under = sample(input1, uv);
    return vec4<f32>(mix(under.rgb, film.rgb / max(film.a, 0.001), film.a * holds), 1.0);
}
"""

FACING = """
// A blur mixes what is drawn at the edge of the sheet with the nothing past it.
fn drawn(seen: vec4<f32>) -> f32 { return seen.r / max(seen.a, 0.001); }
fn sharp(uv: vec2<f32>) -> f32 {
    return (sample(input0, uv).r - 0.5) * params.grain * (1.0 - sample(input3, uv).r)
        + (drawn(sample(input2, uv)) - 0.5) * params.range + (sample(input4, uv).r - 0.5) * params.skin;
}
fn round(uv: vec2<f32>) -> f32 { return drawn(sample(input1, uv)) * params.range; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let right = vec2<f32>(1.0 / frame.resolution.x, 0.0);
    let down = vec2<f32>(0.0, 1.0 / frame.resolution.y);
    var climb = vec2<f32>(sharp(uv + right) - sharp(uv - right), sharp(uv + down) - sharp(uv - down)) / 2.0;
    // A round shoulder is asked at several distances, or its 256 levels would be seen as steps in a mirror.
    for (var far = 1.0; far < 5.0; far += 1.0) {
        climb += vec2<f32>(round(uv + far * right) - round(uv - far * right), round(uv + far * down) - round(uv - far * down)) / (8.0 * far);
    }
    let facing = normalize(vec3<f32>(-climb.x, climb.y, 1.0 / frame.pixel_ratio));
    return vec4<f32>(facing * 0.5 + vec3<f32>(0.5), 1.0);
}
"""


def sheet(stamps: list[Stamp], wide: float, high: float, *, close: float = 1.0, stocks=("cotton",)):
    """What a sheet of paper is made of once it has been under the press, ``close`` times as large as life.

    ``sigil.surface.normal`` makes the way a surface faces from one drawing of heights. Here four are added, each with a
    depth of its own, for in one drawing of 256 levels the grain would be two of them beside an emboss.
    """
    def plate(read, under: str | None = None, only=lambda finish: True) -> Graphics:
        pen = Graphics(wide, high)
        pen.no_stroke()
        if under:
            pen.clear(under)
        for shape, finish in stamps:
            if only(finish) and (paint := read(finish)) is not None:
                pen.fill(paint)
                shape(pen) if callable(shape) else pen.path(shape)
        return pen

    def worn(composed):
        return texture(composed, wide, high, density=close)

    def laid(read, under: str):
        """Ink first, which sinks to the bottom of the grain, then what is pressed on and only reaches so far."""
        return worn(shader(LAID, plate(read, None, lambda finish: finish.reach < 1),
                           plate(read, under, lambda finish: finish.reach == 1), grain, reaches))

    def seen(value):
        """Of what a finish leaves bare nothing is drawn, and the sheet keeps what it had."""
        return lambda finish: grey(value(finish)) if finish.color else None

    grain = paper(wide, high, stocks)
    reaches = plate(lambda finish: grey(finish.reach), "white")
    facing = shader(FACING, grain,
                    stack(layer(plate(lambda finish: level(finish.raised), level(0)), blur=1.7)),
                    stack(layer(plate(lambda finish: level(finish.struck), level(0)), blur=0.6)),
                    plate(lambda finish: grey(finish.pressed), "black"),
                    plate(lambda finish: SKINS[finish.skin] if finish.skin else grey(0.5), grey(0.5)),
                    grain=GRAIN, range=float(RANGE), skin=1.5)
    varnish = plate(lambda finish: grey(finish.coat), "black")
    films = max((finish.film[1] for _, finish in stamps if finish.film), default=0)
    uneven = plate(lambda finish: noise(finish.film[0] / films, finish.film[1] / films, base_frequency=0.012, seed=6)
                   if finish.film else None, "black")
    return material(
        color_texture=laid(lambda finish: finish.color, STOCK),
        metallic_texture=laid(seen(lambda finish: finish.metallic), "black"),
        roughness_texture=laid(seen(lambda finish: finish.roughness), grey(0.95)),
        normal_texture=worn(facing),
        clearcoat_texture=worn(varnish), clearcoat_roughness=0.07,
        clearcoat_normal_texture=worn(normal(height(varnish, mode="luminance", shoulder=2.4), depth=1.2)),
        iridescence=1 if films else 0, iridescence_ior=1.8, iridescence_thickness=films or 400,
        iridescence_thickness_texture=worn(uneven) if films else None)


def paper(wide: float, high: float, stocks) -> Graphics:
    """The heights of a sheet, white at its peaks: felted fibres, and in a laid sheet the wires of the mould."""
    pen, chance, share = Graphics(wide, high), Random(4), wide / len(stocks)
    for place, stock in enumerate(stocks):
        left = share * place
        valley, peak = (0.42, 0.58) if stock == "smooth" else (0.0, 1.0)
        pen.no_stroke()
        pen.fill(fills.turbulence((grey(valley), 0.22), (grey(peak), 0.78), type="fractalNoise",
                                  base_frequency=(0.3, 0.21), num_octaves=2, seed=2))
        pen.rect(left, 0, share, high)
        if stock == "laid":
            pen.fill(fills.stripes(("#000000a0", 1.6), ("#ffffff80", 2.4), angle="90deg", softness=1.2))
            pen.rect(left, 0, share, high)
        pen.no_fill()
        for _ in range(0 if stock == "smooth" else int(0.02 * share * high)):
            x, y = chance.uniform(left, left + share), chance.uniform(0, high)
            way, bend, long = chance.gauss(1.4, 0.7), chance.gauss(0, 0.5), chance.uniform(1.5, 5)
            pen.stroke("#ffffff48" if chance.random() < 0.6 else "#00000040")
            pen.stroke_width(chance.uniform(0.35, 0.8))
            pen.bezier(x, y, x + long * cos(way), y + long * sin(way), x + 2 * long * cos(way + bend),
                       y + 2 * long * sin(way + bend), x + 3 * long * cos(way + bend), y + 3 * long * sin(way + bend))
    return pen


# The light: a tall lamp that goes to and fro, one low at the left for the grain, and a room for metal to mirror.


def light(across: float, turn: Readable[float] | float):
    turned = turn if callable(turn) else lambda: turn
    return (
        rect_light(computed(lambda: (across * sin(turned()), 0.14 * across, across * cos(turned()))), (0, 0, 0),
                   width=0.24 * across, height=0.9 * across,
                   intensity=lumens(720, across, width=0.24 * across, height=0.9 * across)),
        directional_light((1, -0.75, -0.62), intensity=2900, angular_size="3deg"),
    )


def lit(made_of, wide: float, high: float, turn: Readable[float] | float, close: float = 1.0):
    """A sheet and its light, seen straight on by a camera near enough to see each part of it from another side."""
    across, down = wide * close / 100, high * close / 100
    away = 0.92 * across
    return scene(plane(across, down, material=made_of), *light(across, turn), camera((0, 0, away), fov=2 * atan(down / 2 / away)),
                 environment=ROOM, tonemap="neutral", width=wide * close, height=high * close)


def room():
    """Behind the one who looks, where a sheet faces: a pale wall over a dark floor, and what stands before it."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#dcd5c8", 0), ("#6f665a", 0.42), ("#3c342b", 0.55), ("#1f1a15", 1)]))
    pen.rect(0, 0, 1024, 512)
    for middle in (0, 1024):  # the two edges of a panorama are one place, straight behind
        pen.fill(Gradient.linear(0, 180, 0, 330, [("#e5d8c2", 0), ("#9d8d75", 0.42), ("#66573f", 0.62), ("#2b2219", 1)]))
        pen.rect(middle - 90, 150, 180, 190)
        with pen.layer(blur=4):  # windows, each with the dark of its frame
            for left, wide in ((-70, 12), (-39, 15), (6, 24), (54, 12)):
                pen.fill("#2a2018")
                pen.rect(middle + left - 6, 150, wide + 12, 150)
                pen.fill("#fffaf0")
                pen.rect(middle + left, 150, wide, 150)
    pen.fill("white")
    pen.rect(420, 70, 180, 110)
    return environment(pen, intensity=900)


ROOM = room()


# What is stamped on the large sheet.

WIDE, HIGH = 900, 590
NIGHT = 560  # where the ink begins


def card() -> list[Stamp]:
    sun, moon = (281, 252, 188), (731, 252)
    seen = Path.rect(NIGHT, 0, WIDE - NIGHT, HIGH)
    petals, orbits, points = Path(), Path(), Path()
    for step in range(24):
        turned = tau * (step + 0.5) / 24
        petals.extend(Path.circle(sun[0] + 212 * cos(turned), sun[1] + 212 * sin(turned), 8 if step % 2 else 4.5))
    for radius in range(20, 460, 26):
        orbits.extend(paths.subtract(Path.circle(*moon, radius + 6.5), Path.circle(*moon, radius - 6.5)))
    for step in range(40):
        points.extend(Path.circle(sun[0] + 70 * cos(tau * step / 40), sun[1] + 70 * sin(tau * step / 40), 1.7))
    crescent = paths.subtract(Path.circle(*moon, 94), Path.circle(moon[0] + 37, moon[1] - 14, 78))
    border = paths.union(*(paths.subtract(Path.rect(near, near, WIDE - 2 * near, HIGH - 2 * near),
                                          Path.rect(far, far, WIDE - 2 * far, HIGH - 2 * far)) for near, far in ((22, 26), (32, 33.3))))
    return [
        (seen, replace(INK, color="#15171f")),
        (paths.intersect(orbits, Path.rect(NIGHT, 42, WIDE - NIGHT - 42, HIGH - 84)), replace(VARNISH, color="#0f1118")),
        (petals, BLIND), (border, STAMPED), (rays(*sun), STAMPED),
        *gilded(heart(*sun), BRIGHT, 62, seed=3), (points, replace(BRIGHT, struck=-1.6)),
        (crescent, FILMED),
        (word("SOL", sun[0], 530), STAMPED), (word("LUNA", moon[0], 530), replace(STAMPED, color="#f4f4f6")),
    ]


def word(said: str, middle: float, line: float):
    def set_in_type(pen: Graphics):
        pen.text_style(font_family="Didot", font_size=54, font_weight=700, letter_spacing=14)
        pen.text_align("center")
        pen.text(said, middle + 7, line)

    return set_in_type


def strip() -> list[Stamp]:
    """The one die under every finish, each in a column of the table."""
    stamps: list[Stamp] = []
    for place, finish in enumerate(FINISHES):
        at = (CELL * (place + 0.5), 66, 56)
        if finish in (LEAF, BRIGHT):
            stamps += [*gilded(heart(*at), finish, 27, seed=place), (rays(*at), finish)]
        else:
            stamps.append((die(*at), finish))
    return stamps


# The page around it: nothing below is needed for the sheet.

CELL = 121  # how wide a column of the table is


def signed(units: float) -> str:
    return f"{units:+g}".replace("-", "−")


ROWS = [  # a property, what of the material takes it, what it is where the sheet is bare, and how much each finish has
    ("Colour", "color_texture", None, lambda finish: finish.color, str),
    ("Metal", "metallic_texture", 0, lambda finish: finish.metallic if finish.color else None, "{:g}".format),
    ("Roughness", "roughness_texture", 0.95, lambda finish: finish.roughness if finish.color else None, "{:g}".format),
    ("Reach into the grain", "in the three above", 1, lambda finish: finish.reach if finish.color else None, "{:g}".format),
    ("Grain pressed flat", "normal_texture", 0, lambda finish: finish.pressed, "{:g}".format),
    ("Struck, sharp", "normal_texture", 0, lambda finish: finish.struck, signed),
    ("Raised, round", "normal_texture", 0, lambda finish: finish.raised, signed),
    ("Face of the film", "normal_texture", None, lambda finish: finish.skin, str),
    ("Varnish", "clearcoat_texture", 0, lambda finish: finish.coat, "{:g}".format),
    ("Clear film, nm", "iridescence_thickness…", None, lambda finish: finish.film, lambda film: f"{film[0]}–{film[1]}"),
]


def page(turn: Readable[float]):
    made = sheet(card(), WIDE, HIGH)
    return kit.stage(
        kit.columns(
            kit.section("One sheet, stamped, gilded, embossed and varnished", lit(made, WIDE, HIGH, turn),
                        code="plane(9, 5.9, material=sheet(card(), 900, 590))"),
            kit.columns(
                kit.section("The fewest lines", kit.listing(kit.source(gilt), marked=("relief", "metallic_texture", "roughness_texture"),
                                                            font_size=9.6),
                            scene(gilt(), *light(4.4, radians(60)), camera((0, 0, 4), fov=2 * atan(0.6 / 4)), environment=ROOM, tonemap="neutral",
                                  width=440, height=120)),
                kit.section("The lamp", kit.numeral(computed(lambda: f"{degrees(turn()):.0f}°"), font_size=120),
                            text("from the middle, more than 0 to the right. As it passes, metal and varnish flash; the paper hardly "
                                 "changes. The lamp for the grain stands still, low at the upper left. "
                                 "Figures 2 to 7 keep this one at −24°, the word above at 60°.", classes="caption"),
                            grid(*(box(passed(degree), text(f"{degree}°".replace("-", "−"), classes="caption"), gap=3) for degree in (-30, 0, 30)),
                                 grid_template_columns="repeat(3, 1fr)", column_gap=10),
                            code="rect_light(computed(…))"),
                spans=(12, 12)),
            spans=(8, 4)),
        kit.section("One die, ten finishes", table(turn), index=1,
                    note="In every row the same die is filled with another amount. That is the drawing the property takes."),
        kit.columns(
            figure(2, "What the sheet does to the foil", 'sheet(…, stocks=("laid",))', ["smooth", "cotton", "laid"], [STAMPED] * 3,
                   "Foil bridges the valleys of the grain. On a rough sheet it breaks there.", stocks=("smooth", "cotton", "laid")),
            figure(3, "How far down the die drives it", "Finish(…, reach=0.66)", ["0.66", "0.84", "0.96"],
                   [replace(STAMPED, reach=reach) for reach in (0.66, 0.84, 0.96)],
                   "A light or a cool die leaves pinholes. A hot one closes them."),
            figure(4, "Leaf, from the clay up", "gilded(…, LEAF, leaf=24)", ["red clay", "laid", "burnished", "tooled"], [CLAY, LEAF, BRIGHT, None],
                   "The stone presses the creases out. Points are struck after it."),
        ),
        kit.columns(
            figure(5, "A die and its counter", 'Finish("Deboss", raised=-5, …)', ["5", "−5", "5, in foil"], [BLIND, FINISHES[8], RAISED],
                   "Nothing is printed on the first two. Only the shoulder is seen."),
            figure(6, "The same metal under a clear film", "film=(300, 300)", ["300 nm", "420 nm", "560 nm"],
                   [replace(FILMED, film=(thick, thick)) for thick in (300, 420, 560)],
                   "Light from both faces of the film meets, and one colour is lost."),
            figure(7, "Foil is not metallic ink", 'metallic=0.75, skin="flakes"', ["ink", "metallic ink", "foil"], [INK, BRONZE, STAMPED],
                   "Flakes lie every way in a varnish: they glitter dully, and never mirror."),
        ),
        kit.columns(
            kit.section("What the sheet above wears", kit.comparison(*(kit.figure(image(shows(drawing), width="100%"), code=name.replace("thickness_texture", "…"))
                                                                       for name, drawing in worn_by(made)), columns=6), index=8),
            kit.section("What it is not", text(LIMITS, classes="caption"), index=9), spans=(8, 4)),
        title="Gold foil on paper",
        subtitle="A finish is not a picture of gold. It is what the sheet is in that place: metal or not, smooth or rough, high or "
                 "low. The lamp does the rest.",
        stylesheet=STYLESHEET,
    )


LIMITS = ("The sheet is lit as raised and stays flat: an emboss throws no shadow. A foil that is a grating, which parts light by "
          "ruled lines, is not here; a film is. The shine of rubbed gold is not drawn out along the strokes under this lamp, whose "
          "light has a face. The grain, the flakes and the creases are noise, not the scan of a sheet.")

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


def table(turn: Readable[float]):
    """The dies on their sheet, and under each what it is filled with for every property."""
    wide = CELL * len(FINISHES)
    cells = []
    for title, word, _, read, says in ROWS:
        cells.append(box(text(title, font_weight=500, line_height=1.1), text(word, classes="code", font_size=9.5), classes="property"))
        for finish in FINISHES:
            value = read(finish)
            none = value is None or (value == 0 and title not in ("Metal", "Grain pressed flat"))
            cells.append(box(text("–" if none else says(value)), classes="property amount" + (" bare" if none else "")))
    return box(
        grid(box(image(artwork(), width=78, height=78),
                 text("The die: a heart, 8 wedges, 16 hairlines and 16 points, cut once.", classes="caption", line_height=1.2),
                 gap=6, padding=(0, 16, 0, 0)),
             box(lit(sheet(strip(), wide, 132), wide, 132, turn), grid_column=f"span {len(FINISHES)}"),
             text(""), *(text(finish.name, classes="named") for finish in FINISHES), *cells, classes="finishes"),
        image(fillings(wide), position="absolute", left=150, top=156, width=wide, height=29 * len(ROWS)),
        position="relative")


def artwork() -> Graphics:
    pen = Graphics(78, 78)
    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.path(die(39, 39, 38))
    return pen


def fillings(wide: float) -> Graphics:
    pen = Graphics(wide, 29 * len(ROWS))
    pen.no_stroke()
    for down, (_, _, bare, read, _) in enumerate(ROWS):
        def paint(value):
            if isinstance(value, str):
                return SKINS.get(value, value)
            if isinstance(value, tuple):
                return noise(value[0] / value[1], 1, base_frequency=0.05)
            return grey(0.5 + value / RANGE if down in (5, 6) else value)

        for across, finish in enumerate(FINISHES):
            left, top = CELL * across, 29 * down + 4
            pen.fill(STOCK if down == 0 else paint(0 if bare is None and down == 9 else 0.5 if bare is None else bare))
            pen.rect(left, top, 25, 22)
            if (value := read(finish)) is not None:
                pen.fill(paint(value))
                pen.path(die(left + 12.5, top + 11, 10.5))
    return pen


def figure(index: int, heading: str, word: str, says: list[str], finishes: list[Finish | None], note: str, stocks=("cotton",)):
    """A corner of the die, close to, once for each finish on one sheet."""
    close, wide, high = 2.5, 176, 72
    share, stamps = wide / len(says), []
    for place, finish in enumerate(finishes):
        at = (share * (place + 0.5), high - 3, 0.95 * share)
        cell = Path.rect(share * place + 1.5, -9, share - 3, high + 18)
        middle, beams = paths.intersect(heart(*at), cell), paths.intersect(rays(*at), cell)
        of = finish or BRIGHT
        if of in (CLAY, LEAF, BRIGHT):
            stamps += [(middle, CLAY), (beams, CLAY)] if of is CLAY else [*gilded(middle, of, 24, seed=place), (beams, of)]
        else:
            stamps += [(middle, of), (beams, of)]
        if finish is None:
            points = Path()
            for step in range(13):
                around = pi * step / 12
                points.extend(Path.circle(at[0] + 0.33 * at[2] * cos(around), at[1] - 0.33 * at[2] * sin(around), 0.9))
            stamps.append((paths.intersect(points, cell), replace(BRIGHT, struck=-1.4)))
    return kit.section(heading, lit(sheet(stamps, wide, high, close=close, stocks=stocks), wide, high, radians(-24), close),
                       grid(*(text(each, font_weight=500, font_size=12.5) for each in says),
                            grid_template_columns=f"repeat({len(says)}, 1fr)"),
                       text(note, classes="caption"), index=index, code=word)


def passed(degree: float):
    """Ink and foil with the lamp at one place."""
    stamps = [(die(middle, 42, 25), finish) for middle, finish in ((25, STAMPED), (70, INK), (115, STAMPED))]
    return lit(sheet(stamps, 140, 84), 140, 84, radians(degree))


def worn_by(made):
    return [(name, getattr(made, name)) for name in (
        "color_texture", "metallic_texture", "roughness_texture", "normal_texture", "clearcoat_texture", "iridescence_thickness_texture")]


def shows(drawing) -> Graphics:
    pen = Graphics(138, 138 * HIGH / WIDE)
    pen.scale(138 / WIDE)
    pen.image(drawing.source, 0, 0, WIDE, HIGH)
    return pen
