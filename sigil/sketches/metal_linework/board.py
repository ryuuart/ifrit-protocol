"""A circuit board, 84 by 56, whose lines are told by name."""

from collections.abc import Sequence

import numpy as np

from sigil import Graphics, Path, kit, paths, route, shapes, solids
from sigil.compositor import shader
from sigil.surface import normal
from sigil.text import layout
from sigil.world import Material, cuboid, group, lathe, material, model, texture

from metal_linework.light import FLAT
from metal_linework.lines import crowned
from metal_linework.platings import Route, plain, wrought
from metal_linework.solder import joint

LONG, DEEP, THICK = 84, 56, 1.6
STANDS = 1.4                                    # on two battens, so that what comes through it clears the table
BUS = [route.through([(7, 6 + 1.6 * at), (30 - 0.663 * at, 6 + 1.6 * at), (47 - 0.663 * at, 23 + 1.6 * at), (70.2 + 3.4 * (at % 3), 23 + 1.6 * at)],
                     corner_radius=2) for at in range(8)]
PINS = [(44 + 5.08 * at, 6.4) for at in range(6)]
VIAS = [(71 + 3.4 * (at % 3), 23 + 1.6 * at) for at in range(8)]
TENTED = 2, 5                                   # vias that the lacquer closes
WINDOW = 7, 28.4, 23.6, 23.4                    # bare laminate round the coil
HOLES = (79.6, 4.4, 1.7), (4.4, 51.6, 1.7)


def joined(*lines: Path) -> Path:
    whole = Path()
    for each in lines:
        whole.extend(each)
    return whole


def meander() -> Path:
    """A line made longer: eight runs up and down, each 2.2 from the last."""
    runs = [(48.4 + 2.2 * run, 13 + 6 * ((run + end) % 2)) for run in range(8) for end in (1, 0)]
    return route.through([PINS[0], (44, 19), *runs, (69.4, 13), PINS[-1]], corner_radius=1.05)


def coil() -> Path:
    line = shapes.spiral(4, inner_radius=0.18, radius=9.4, x=18.5, y=40, start=0)
    line.line_to(27.9, 49.6)
    return line


def teared(pad: float, width: float, reach=2.4):
    """A thin line widens where it meets a pad: copper drawn to a narrow point is where it breaks."""
    return lambda far, long: 1 + (pad / width - 1) * np.clip(1 - np.minimum(far, long - far) / reach, 0, 1) ** 2


COPPER = 0.35                                    # one thickness all over, as a board has: heavy copper, ten ounces to the square foot
RUN = route.through([(40.4, 49.5), (57, 49.5), (67, 40), (75.5, 40)], corner_radius=6)
HISTORY = {"joints": (RUN.length(),), "heated": 1, "tin": 1, "spread": 9, "reach": 1.1, "age": 0.75}
BOARD = {name: each._replace(told={"thick": COPPER} | each.told) for name, each in {
    "Bus": Route(joined(*BUS), 0.75, "etched", "Under mask"),
    "Fingers": Route(joined(*(Path.line(0.7, 6 + 1.6 * at, 7.2, 6 + 1.6 * at) for at in range(8))), 1.15, "etched", "Gold"),
    "Meander": Route(meander(), 0.95, "etched", "Copper", {"age": 0.3, "reach": 0.35, "swell": teared(2.6, 0.95), "tapered": False, "step": 0.3}),
    "Coil": Route(coil(), 1.25, "etched", "Silver", {"age": 0.4, "reach": 0.4}),
    "Run": Route(RUN, 6, "etched", "Copper", HISTORY),
}.items()}


def printed() -> Graphics:
    """Lacquer, a window in it, and what is said in white ink."""
    pen = Graphics(LONG, DEEP)
    pen.clear("#0d4630")
    pen.no_stroke()
    pen.fill("#b79b62")
    pen.rect(*WINDOW, 0.6)
    pen.fill("#ecebe4")
    for words, x, y, size in (("P1", 8.4, 2.6, 1.8), ("J1", 73, 11, 1.8), ("L1", 32, 39, 1.8), ("L2", 71.4, 15, 1.8), ("W1  30 A", 41, 43.4, 1.8),
                              ("10 mm", 73, 53.8, 1.6), ("METAL LINEWORK  REV C", 7, 26.2, 1.6)):
        pen.path(layout(words, font_family=kit.SANS, font_weight=700, font_size=size, letter_spacing=0.06 * size).outline()
                 .transformed((1, 0, 0, 1, x, y)))
    pen.rect(62, 53.2, 10, 0.25)
    for at in range(11):
        pen.rect(62 + at - 0.06, 53.2 - (0.9 if at % 5 == 0 else 0.5), 0.12, 0.9)
    return pen


WEAVE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(84.0, 56.0) / 0.7;
    let thread = select(at.x, at.y, (floor(at.x) + floor(at.y)) % 2.0 == 0.0);
    return vec4(vec3(0.5 + 0.07 * sin(3.14159 * fract(thread)) + 0.3 * sample(input0, uv).r), 1.0);
}
"""


def tube(x: float, y: float, radius: float, plating: str = "Copper", deep=1.6):
    """A plated hole: a rim on the board and a wall down through it."""
    hole = 0.55 * radius
    return lathe([(0.96 * hole, -deep), (hole, 0), (1.1 * hole, 0.2), (1.35 * hole, 0.42), (0.94 * radius, 0.42), (radius, 0.33),
                  (radius + 0.05, 0), (0.96 * hole, -deep)], position=(x, 0, y), material=plain(plating, 0.18))


def board(lines: dict[str, Route] = BOARD, ground: Material | None = None, riding: Sequence = ()):
    """The lines, what they join, and under them a slab with holes through it."""
    coated = Graphics(LONG, DEEP)
    coated.clear("white")
    coated.no_stroke()
    coated.fill("black")
    coated.rect(*WINDOW, 0.6)
    worn = lambda drawing: texture(drawing, LONG, DEEP, density=10)
    face = ground or material(color_texture=worn(printed()), roughness=0.55, specular=0.4, clearcoat_texture=worn(coated), clearcoat=0.5, clearcoat_roughness=0.38,
                              normal_texture=worn(normal(shader(WEAVE, coated), depth=0.1)))
    drilled = [Path.circle(*each) for each in HOLES] + [Path.circle(*place, 0.5) for at, place in enumerate(VIAS) if at not in TENTED]
    outline = paths.subtract(Path.rounded_rect(0, 0, LONG, DEEP, 3), *drilled).transformed((1, 0, 0, 1, -LONG / 2, -DEEP / 2))
    slab = [model(made_of(solids.extrude(outline, THICK, parts=parts)), position=(LONG / 2, -THICK / 2, DEEP / 2), rotation=FLAT, material=made)
            for parts, made, made_of in (("front", face, lambda mesh: crowned(mesh, LONG, DEEP, 0.10, 0.12)), (("sides", "back"), ground or material("#b9a468", roughness=0.6), lambda mesh: mesh))]
    dome = material("#1f7a54", roughness=0.4, clearcoat=1, clearcoat_roughness=0.06)
    battens = [cuboid(3, STANDS, DEEP - 8, radius=0.2, position=(x, -THICK - STANDS / 2, DEEP / 2), material=material("#2a2724", roughness=0.8))
               for x in (13, LONG - 13)]
    return group(
        *riding, *battens, *slab, *(wrought(each, cut=name == "Fingers") for name, each in lines.items()),
        *(lathe([(0, 0.3), (0.5, 0.26), (0.95, 0.1), (1.1, 0)], position=(x, 0, y), material=dome) if at in TENTED else tube(x, y, 0.95)
          for at, (x, y) in enumerate(VIAS)),
        *(joint(x, y) for x, y in PINS), joint(75.5, 40, pin=1.4, wets=24, volume=30, tall=5.4, pad=3.9, up=0.45),
        tube(18.5, 40, 1.9, "Silver"), tube(27.9, 49.6, 1.3, "Silver"), tube(38, 49.5, 3.1),
        *(lathe([(radius, -THICK), (radius, 0.1), (radius + 0.1, 0.22), (radius + 1.4, 0.22), (radius + 1.5, 0), (radius, -THICK)],
                position=(x, 0, y), material=plain("Tin", 0.2)) for x, y, radius in HOLES),
        position=(-LONG / 2, THICK + STANDS, -DEEP / 2))
