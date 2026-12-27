"""Small pieces of the same metal, each made to show one thing: a corner after every operation, a cut in any finish, a gap, a screw."""

from __future__ import annotations

from math import atan, cos, pi, sin

from sigil import curves, paths, shapes, solids
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import group, material, model, plane, texture
from .finishes import BORE, EDGE, FACE, WALL, Done, done, worn
from .forms import (
    FACING, block, bottom, countersink, dark, dished, extruded, knurled, paint, plate, reached, round_hole, screw, turned, words,
)
from .instrument import METER, RANGE, SKIRT, TALL, WINDOW_CORNER, Making, knob


def corner(steps: str, *, edge: float = 0.8, rounded: bool = False, wide: float = 46, high: float = 32, letter: str = "4", fine: float = 5):
    """A corner of the case as it is after some operations: solid, then with a pocket and a hole in it, an edge, a letter."""
    made, outline = done(steps), block(wide, high, 5)
    slot, hole = (6.5, 5.5, 25.0, 9.0), (-15.0, -9.0)
    if "pocket" in made:
        x, y, w, h = slot
        opened = paths.subtract(outline, block(w, h, 2.5, x, y), round_hole(*hole, 2.95))
    else:
        opened = outline
    figure = reached(words(letter, -13.5, 11, 13, weight=600)) if "engrave" in made else None
    floor = [] if opened is outline else [
        model(extruded(block(w + 1, h + 1, 2.5, x, y), 0.1, parts="front"), position=(0, 0, -4), material=worn(made.skins[BORE])),
        group(countersink(made.skins[EDGE]) if EDGE in made.skins else bottom(3, -6), position=(hole[0], -hole[1], 0))]
    return group(plate(opened, 14, made, edge=edge, rounded=rounded, engraved=figure, filled="#e9e6dc", deep=0.45, fine=fine, back=True), *floor)


# A cut, in whatever finish.

def flat(made: Done):
    return plate(block(21, 21, 1.5), 6, made, edge=1.4, back=True)


def boss(made: Done):
    face, edge = made.skins[FACE], made.skins.get(EDGE, made.skins[FACE])
    return group(turned([(0, -6), (10.5, -6), (10.5, 1.5)], made.skins[WALL]), turned([(10.5, 1.5), (9.2, 2.8)], edge), turned(dished(9.2, 2.8, 0.6), face))


def band(made: Done):
    face, edge = made.skins[FACE], made.skins.get(EDGE, made.skins[FACE])
    return group(group(knurled(10.5, -7, 9, face, pitch=1.3, deep=0.5), turned([(0, -8.2), (10, -8.2), (10, -7), (0, -7)], face),
                       turned([(0, 2), (10, 2), (10, 3)], face), turned([(10, 3), (9, 4)], edge), turned(dished(9, 4, 0.3), face)),
                 rotation=(-0.45, 0, 0))


def pocketed(made: Done):
    opened = paths.subtract(block(21, 21, 1.5), block(14, 14, 3))
    return group(plate(opened, 6, made, edge=0.6, back=True),
                 model(extruded(block(15, 15, 3), 0.1, parts="front"), position=(0, 0, -4), material=worn(made.skins[FACE], 15, 15)))


def lettered(made: Done):
    cut = done(" ".join((*made.steps, "engrave fill")))
    pale = any(step in made for step in ("black", "red", "polish"))
    return plate(block(21, 21, 1.5), 6, cut, edge=0.6, engraved=reached(words("4", 0, 6.6, 13.2, weight=600), 0.8), deep=0.8,
                 filled="#e9e6dc" if pale else "#101011", back=True)


def nut(made: Done):
    outline = paths.subtract(shapes.regular_polygon(6, radius=12), round_hole(0, 0, 6.2))
    thread = [(6.2 if at % 2 else 5.5, 2.4 - 0.55 * at) for at in range(16)]
    return group(group(plate(outline, 9, made, edge=1, back=True), model(solids.lathe(thread[::-1], segments=96), rotation=FACING, material=worn(made.skins[EDGE])),
                       position=(0, 0, 3)), rotation=(0, 0, 0.2))


def edged(width: float, rounded: bool = False):
    """A plain plate with its edge taken off by so much."""
    return plate(block(20, 20, 2.5), 7, done("mill blast black chamfer" if width else "mill blast black"), edge=width, rounded=rounded, back=True)


WIPED = 0.2                                     # how far under the face the paint of a sample lies


def legend(kind: str, said: str = "dB"):
    """The same letters on a brushed plate: printed, cut, or cut and filled, its paint wiped a little hollow."""
    outline, drawn = block(20, 13, 1), reached(words(said, 0, 3.6, 7.2, weight=600), 0.8)
    steps = "mill brush clear chamfer" + {"printed": "", "cut": " engrave"}.get(kind, " engrave fill")
    parts = [plate(outline, 6, done(steps), edge=0.5, engraved=None if kind == "printed" else drawn, deep=0.8, wiped=WIPED, back=True)]
    if kind == "printed":
        parts.append(model(extruded(drawn, 0.04), position=(0, 0, 0.02), material=paint()))
    return group(*parts)


def lining(radius: float, top: float):
    """The dark of a gap, on a wall of it, from as far down as light at 45 degrees comes in. Nothing here shades its neighbour from the room, so it is laid by hand."""
    return model(solids.lathe([(radius, -6), (radius, top)], segments=200), rotation=FACING,
                 material=material("#040405", roughness=1, specular=0, double_sided=True))


def fitted(gap: float, aside: float = 0.0):
    """A button level in the hole it was made for, ``gap`` wide all round, or ``aside`` from its middle. No more is taken off an edge than
    keeps it from cutting a finger, so what is dark between them is as wide as the gap."""
    silver, black = done("turn clear"), done("mill brush clear")
    around = paths.subtract(block(17.6, 17.6, 1.2), round_hole(0, 0, 7 + gap))
    head = group(turned([(0, -7), (7, -7), (7, -0.1)], silver.skins[WALL]), turned([(7, -0.1), (6.9, 0)], silver.skins[WALL]),
                 turned(dished(6.9, 0, 0.35), silver.skins[FACE]), lining(7.03, -gap - aside), position=(aside, 0, 0))
    return group(lining(6.97 + gap, -gap - aside), plate(around, 7, black, back=True), head, plane(17, 17, position=(0, 0, -6), material=dark()))


def bezel():
    """The rim of the window a meter is seen through, as the panel has it."""
    return group(plate(paths.subtract(block(77, 51, 5), block(METER.wide - 0.4, METER.high - 0.4, WINDOW_CORNER)), 3, done("mill brush clear chamfer"), edge=0.4),
                 model(extruded(block(76, 50, 5), 9, parts="sides"), position=(0, 0, -7), material=material("#1b1b1c", roughness=0.7)))


def held(proud: float):
    """A screw in its cone, its head so far over a face that is dyed, as the back of the instrument is. Bare metal shows no shade: it has the
    light of what it mirrors, and a shade takes that of the lamp alone."""
    return group(plate(paths.subtract(block(9.4, 9.4, 0.8), round_hole(0, 0, 2.95)), 6, done("mill blast black"), back=True),
                 countersink(done("turn").skins[FACE]), screw(done("turn").skins[FACE], proud=proud, turn=0.35))


def cornered(tool: float):
    """A window with its corners as round as the tool that cut it."""
    return group(plate(paths.subtract(block(26, 24, 1.5), block(18, 16, tool)), 7, done("mill brush clear chamfer"), edge=0.4, back=True),
                 plane(19, 17, position=(0, 0, -5), material=material("#efe6cf", roughness=0.9)))


KNURLS = {
    "Straight": {"pitch": 1.3, "deep": 0.5, "straight": True},
    "Diamond, fine": {"pitch": 0.8, "deep": 0.3},
    "Diamond, coarse": {"pitch": 1.6, "deep": 0.6},
    "Diamond, sharp": {"pitch": 1.6, "deep": 0.8, "flat": 0.03},
    "Steep": {"pitch": 1.2, "deep": 0.45, "lead": 1.9},
}


def drum(**said):
    """A turned drum with a band of knurl, upright."""
    metal = done("turn clear chamfer")
    return group(turned([(0, 0), (12, 0), (12, 3), (11.4, 3)], metal.skins[WALL]), knurled(12.4, 3, 15, metal.skins[WALL], **said),
                 turned([(11.4, 18), (12, 18), (12, 20)], metal.skins[WALL]), turned([(12, 20), (11, 21)], metal.skins[EDGE]),
                 turned(dished(11, 21, 0.4), metal.skins[FACE]))


def drawn_on(pitch: float = 1.6, deep: float = 0.6):
    """A smooth drum that has the same knurl as a drawing of which way each place faces, so that its outline stays a circle."""
    metal, round_, tall = done("turn clear chamfer"), 2 * pi * 12.2, 15.0
    count = round(round_ / pitch)
    relief = shader(f"""
fn shade(uv: vec2<f32>) -> vec4<f32> {{
    let at = vec2(uv.x * {count}.0, uv.y * {tall / pitch});
    let one = abs(fract(at.x + at.y) - 0.5) * 2.0;
    let other = abs(fract(at.x - at.y) - 0.5) * 2.0;
    return vec4(vec3(min(min(one, other) * 1.3, 1.0)), 1.0);
}}
""", size=(round_, tall))
    skin = metal.skins[WALL]
    band = model(solids.lathe([(12.2, 3), (12.2, 18)], segments=200), rotation=FACING,
                 material=material(skin.color, metallic=1, roughness=skin.roughness,
                                   normal_texture=texture(normal(relief, depth=deep), round_, tall, density=24)))
    return group(turned([(0, 0), (12, 0), (12, 3), (11.4, 3)], metal.skins[WALL]), band,
                 turned([(11.4, 18), (12, 18), (12, 20)], metal.skins[WALL]), turned([(12, 20), (11, 21)], metal.skins[EDGE]),
                 turned(dished(11, 21, 0.4), metal.skins[FACE]))


# What lies beside the instrument.

def offcut():
    """What was sawn off the bar the case was made of: one face milled and marked out for a knob that was never cut."""
    lines = [shapes.xywh(-30, -0.09, 60, 0.18), shapes.xywh(-10.09, -17, 0.18, 34), paths.subtract(round_hole(-10, 0, 10.09), round_hole(-10, 0, 9.91)),
             *(block(0.2, 3, 0, 14 + 2 * at, 0) for at in range(7)), reached(words("Ø20", 14, -4, 3), 0.2)]
    return group(plate(block(62, 36, 0), 24, done("saw mill chamfer engrave"), edge=0.3, engraved=paths.union(*lines), deep=0.08, back=True),
                 rotation=(-pi / 2, 0, 0), position=(0, 24, 0))


def spare(making: Making):
    """A knob on its side, turned to show the way in for the shaft and the hole for the screw that grips it."""
    radius = RANGE[2]
    bore = group(turned([(3.1, 2), (3.1, -2.2), (3.6, -2.7), (14, -2.7), (14.4, -2.3), (14.4, 2), (3.1, 2)], done("turn").skins[FACE]),
                 group(bottom(3.15, 0), position=(0, 0, -2.2), rotation=(0, pi, 0)))
    # It lies on the rim of its skirt and the far end of its knurl.
    lean = atan(SKIRT / (TALL - 3.4))
    return group(group(knob(radius, TALL, making), bore), rotation=(lean, 0, 0), position=(0, (radius + SKIRT) * cos(lean) + 0.35 * sin(lean), 0))


def key(size: float = 2.5, long: float = 58, short: float = 17):
    """A key for the screws: a bar with six sides, bent at a right angle."""
    bend = 5
    line = [(0, 0, short), (0, 0, bend), *((bend * (1 - cos(at * pi / 12)), 0, bend * (1 - sin(at * pi / 12))) for at in range(1, 6)), (bend, 0, 0), (long, 0, 0)]
    return model(curves.sweep(curves.curve(line, tension=0.6), shapes.regular_polygon(6, radius=size * 0.577)), position=(0, size / 2, 0),
                 material=material("#3a3b3e", metallic=1, roughness=0.36))


def loose():
    """A screw lying on the table: it rests on the rim of its head and the end of its thread."""
    lean = 0.14
    return group(group(screw(done("turn").skins[FACE], long=10, turn=0.4), rotation=(0, pi / 2, 0)), position=(0, 2.92, 0), rotation=(0, 0, -lean))
