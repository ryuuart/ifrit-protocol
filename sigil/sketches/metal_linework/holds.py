"""The ways a line is held: a section drawn in ink, and the same section swept and lit."""

from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, kit, solids
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import group, material, model, texture

from metal_linework.light import FLAT
from metal_linework.lines import STRANDS, bowed, crowned, cut_ends, edged, etched, swept, wire
from metal_linework.lines import lacquered as lacquered_over
from metal_linework.platings import DRAWN, girth_of, lacquered, plain, worked

WARM = kit.PALETTE.warm
SILVER, COPPER, GROUND = "silver", "copper", "ground"
METAL = SILVER, COPPER, "niello"
ROLLED = DRAWN | {"rough": 0.26, "drawn_out": 0.5}
COAT = lacquered_over(2.4, 0.8)
LAMINATE = [(4, -1.6), (4, 0), (-4, 0), (-4, -1.6)]


def grooved(*groove):
    return [(4, -1.6), (4, 0), *groove, *((-across, up) for across, up in reversed(groove) if across), (-4, 0), (-4, -1.6)]


def filled(*groove):
    half = [(across - 0.03, up) for across, up in groove]
    return half + [(-across, up) for across, up in reversed(half) if across > 0] + half[:1]


LET_IN, CUT = ((1.1, 0), (1.3, -0.7)), ((1.1, 0), (0, -1.1))


def solder_foot(side: int):
    return [(side * across, up) for across, up in ((0.25, 0), (0.62, 0.17), (0.93, 0.42), (1.06, 0.62), (1.16, 0.36), (1.4, 0.13), (1.9, 0))]


def glass_beside(side: int):
    return [(side * across, up) for across, up in ((3.6, 0), (3.6, 1.05), (2, 1.05), (1, 1.12), (0.5, 1.32), (0.24, 1.72), (0.24, 0))]


def flush(half: float, inlay: str, into: str, seed: float, wide=8.0, long=11.0, up=0.006, slant=0.64):
    """The face of two metals that were ground down together: one set of scratches runs over both, by which inlay is told from a join."""
    face = lambda read: texture(shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = (uv - 0.5) * vec2(params.wide, params.long);
    let within = smoothstep(params.half + 0.02, params.half - 0.02, abs(at.x));
    let seam = smoothstep(0.05, 0.0, abs(abs(at.x) - params.half));
    let turned = vec2(cos(params.slant) * at.x + sin(params.slant) * at.y, cos(params.slant) * at.y - sin(params.slant) * at.x) + params.seed;
    let scratch = noise(turned * vec2(0.3, 9.0)) * 0.5 + noise(turned * vec2(0.9, 21.0)) * 0.5;
    %s
}
""" % read, wide=wide, long=long, half=half, seed=seed, slant=slant, inlay=inlay, into=into), wide, long, density=28)
    level = crowned(solids.extrude(Path.rect(-wide / 2, -long / 2, wide, long), 0.002, parts="front"), wide, long, 0.10, 0.34)
    return model(level, rotation=FLAT, position=(0, up, 0), material=material(
        metallic=1, color_texture=face("return vec4(mix(params.into.rgb, params.inlay.rgb, within) * (1.0 - 0.7 * seam), 1.0);"),
        roughness_texture=face("return vec4(vec3(0.27 + 0.08 * scratch), 1.0);"),
        normal_texture=texture(normal(face("return vec4(vec3(scratch), 1.0);").source, depth=0.006), wide, long, density=28)))


class Held(NamedTuple):
    name: str
    code: str
    parts: list                                 # what it is of, and its section: ink, solder, glass or the ground
    said: str
    measure: tuple                              # from where to where, and what it is called, in red
    strand: str = ""
    ground: str = "laminate"
    finish: dict = ROLLED
    ground_flush: tuple = ()                    # half the width of what is let in, its colour and that of what it is let into


HOLDS = [
    Held("Etched strip", '"etched"', [(SILVER, etched(2.4, 0.8)), (GROUND, LAMINATE)],
         "Leaning walls and a flat top, which mirrors one thing all over.", ((0.96, 0.8), (1.2, 0), "0.24"), finish={}),
    Held("Half round", '"half round"', [(SILVER, bowed(2.4, 1.2)), (GROUND, LAMINATE)],
         "Some part of it faces most lamps: a line of light all along.", ((0, 0), (0, 1.2), "1.2"), finish=DRAWN),
    Held("Round, soldered", '"round"', [(SILVER, wire(2.4)), ("solder", solder_foot(1)), ("solder", solder_foot(-1)), (GROUND, LAMINATE)],
         "The same line, and a fillet that closes the gap under it.", ((1.06, 0.62), (1.9, 0), "0.62"), finish=DRAWN),
    Held("Two wires, twisted", '"twisted"', [(SILVER, [(x + 0.6, y) for x, y in wire(1.2)]), (SILVER, [(x - 0.6, y) for x, y in wire(1.2)]),
                                             (GROUND, LAMINATE)], "A row of slanting beads of light, one to every half turn.",
         ((-1.2, 1.5), (1.2, 1.5), "2.4"), "twisted"),
    Held("Beaded wire", '"beaded"', [(SILVER, wire(2.4)), (GROUND, LAMINATE)], "Every grain has the same small picture of the lamp.",
         ((-1.2, 2.6), (1.2, 2.6), "2.4"), "beaded"),
    Held("Let in flush", "a groove, filled", [(SILVER, filled(*LET_IN)), (GROUND, grooved(*LET_IN))],
         "No edge, only a seam and another colour. The groove is wider below, which holds it.", ((1.1, 0), (1.3, -0.7), "0.2"), ground="iron",
         ground_flush=(1.1, "#dcd8d0", "#5a4c44")),
    Held("Niello", "a V, filled black", [("niello", filled(*CUT)), (GROUND, grooved(*CUT))],
         "A cut run full of sulphide and ground level: half a metal, blue-grey where it shines.", ((0, 0), (0, -1.1), "1.1"), ground="silver",
         ground_flush=(1.1, "#56607a", "#d2cec6")),
    Held("Cloison and glass", '"on edge"', [(SILVER, [(0.2, 0), (0.2, 1.9), (-0.2, 1.9), (-0.2, 0)]), ("glass", glass_beside(1)),
                                            ("ruby", glass_beside(-1)), (GROUND, LAMINATE)],
         "A hair of bright metal, with the glass drawn up its sides.", ((1, 1.05), (1, 1.72), "0.67"), ground="silver"),
    Held("Under solder mask", '"lacquered"', [("mask", COAT), (COPPER, etched(2.4, 0.8)), (GROUND, LAMINATE)],
         "Lacquer runs thin on the shoulders, and there the copper glows.", ((-0.96, 0.8), (-1.8, 1.5), "thin")),
]
OF = {
    "laminate": lambda: material("#a8905a", roughness=0.7), "iron": lambda: material("#3b2f29", metallic=0.6, roughness=0.55),
    "silver": lambda: material("#c9c5bd", metallic=1, roughness=0.42), "solder": lambda: plain("Tin", 0.1),
    "niello": lambda: material("#24272d", metallic=0.4, roughness=0.36), "glass": lambda: material("#174a9c", metallic=0.5, roughness=0.38, clearcoat=1, clearcoat_roughness=0.05),
    "ruby": lambda: material("#9c1424", metallic=0.5, roughness=0.38, clearcoat=1, clearcoat_roughness=0.05), "mask": lambda: lacquered(
        SPAN.length(), girth_of(COAT), float(edged(COAT).far[np.argmax(edged(COAT).at[:, 0] < 1.0)])),
}
SPAN = Path.line(0, -5.5, 0, 5.5)


def held_body(each: Held):
    """The parts of it as bodies. Of the copper under a mask only the cut faces are seen, a hair before those of the mask."""
    things = []
    for of, section in each.parts:
        if of == COPPER:
            things.append(group(*cut_ends(SPAN, section, plain("Copper", 0.35)), scale=(1, 1, 1.004)))
        elif of != SILVER:
            made = OF[each.ground if of == GROUND else of]()
            ends = material("#0d5236", roughness=0.4) if of == "mask" else made
            things += [model(swept(SPAN, section), material=made), *cut_ends(SPAN, section, ends)]
        elif not each.strand:
            made = worked("Silver", SPAN.length(), girth_of(section), age=0, **each.finish)
            things += [model(swept(SPAN, section), material=made), *cut_ends(SPAN, section, plain("Silver", 0.3))]
    if each.strand:
        things.append(STRANDS[each.strand](SPAN, 2.4, plain("Silver"), sawn=plain("Silver", 0.5)))
    if each.name == "Etched strip":            # its top, which is brushed along and is not quite true
        things.append(flush(9, "#dcd8d0", "#dcd8d0", 3, wide=1.86, up=0.803, slant=1.57))
    if each.ground_flush:
        things.append(flush(*each.ground_flush, seed=len(each.name)))
    return group(*things, rotation=(0, -0.5, 0))


def hatched(pen: Graphics, outline: Path, gap: float):
    with pen.layer(clip=outline):
        pen.stroke_width(0.05)
        for across in np.arange(-8, 8, gap):
            pen.line(across, 3, across + 6, -3)


def section_drawing(parts: list, measure: tuple | None = None, span=9.0, below=1.9):
    """A section at a true scale: metal solid, solder dotted, what is under it hatched, and in red the measure that matters."""
    def draw(pen: Graphics):
        scale = pen.width / span
        pen.translate(pen.width / 2, pen.height - below * scale)
        pen.scale(scale)
        for of, section in reversed(parts):
            outline = Path.polygon([(across, -up) for across, up in section])
            pen.no_stroke()
            pen.fill(kit.PALETTE.figure if of in METAL else
                     {"mask": "#2f9a6650", "glass": "#c9d2df", "ruby": "#e2c5c5"}.get(of, "#00000000"))
            pen.path(outline)
            pen.no_fill()
            pen.stroke(kit.PALETTE.figure)
            if of == GROUND:
                hatched(pen, outline, 0.42)
            if of == "solder":
                with pen.layer(clip=outline):
                    pen.no_stroke()
                    pen.fill(kit.PALETTE.figure)
                    x, y, wide, high = outline.bounds()
                    for row, up in enumerate(np.arange(y, y + high + 0.1, 0.15)):
                        for across in np.arange(x + 0.075 * (row % 2), x + wide + 0.1, 0.15):
                            pen.circle(across, up, 0.035)
                pen.no_fill()
                pen.stroke(kit.PALETTE.figure)
            pen.stroke_width(0.06)
            pen.path(outline)
        if measure:
            (x0, y0), (x1, y1), words = measure
            pen.stroke(WARM)
            pen.stroke_width(0.11)
            pen.line(x0, -y0, x1, -y1)
            pen.no_stroke()
            pen.fill(WARM)
            for x, y in ((x0, y0), (x1, y1)):
                pen.circle(x, -y, 0.13)
            pen.text_style(font_family=kit.SANS, font_size=0.78, font_weight=700)
            pen.text(words, max(x0, x1) + 0.3, -max(y0, y1) - 0.12)
    return draw
