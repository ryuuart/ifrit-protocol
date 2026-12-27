"""A bound cover in millimetres: where its lines lie, what each step of the finisher lays, and what the leather is told.

The whole cover is one drawing in three colours that stand for three causes:
gold laid under a hot tool, the hot tool alone, and paint inside a strap. Four
maps are mixed of that one drawing, the colour, the metal, the roughness and
the height, so whatever is added to it is gilt, sunk and smooth at once.
"""

from dataclasses import replace
from math import atan2, cos, pi, radians, sin
from typing import NamedTuple

from sigil import Graphics, Path, brush, paths, shapes
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import material, texture
from stroke_atlas.layers import CUT, Line, Marks, lay, wave

WIDE, HIGH, THICK = 135, 215, 3.2                   # the board, in millimetres
MIDDLE = WIDE / 2, HIGH / 2


class Inks(NamedTuple):
    """What each cause is drawn in. None is not drawn."""
    ground: object
    gold: object
    blind: object
    paint: object


CAUSES = Inks(ground="#000000", gold="#ff0000", blind="#00ff00", paint="#0000ff")


# The tools. Each is in millimetres.

FILLET_BLIND = Line(2.6, CUT), Line(3.4), Line(4.4, CUT), Line(5.2)
#: Three lines unevenly spaced: the middle one is heavy, and stands nearer the outer than the inner.
FILLET_FRENCH = Line(0.28, across=0.95), Line(0.5, across=0.2), Line(0.28, across=-1.0)
FILLET_DOUBLE = Line(0.5, CUT), Line(1.02)
STRAP, EDGE = 2.9, 0.42                             # how broad a strap is, and the gold line on either side of it


def frame(inset: float, radius: float = 0) -> Path:
    return shapes.xywh(inset, inset, WIDE - 2 * inset, HIGH - 2 * inset, corner_radius=radius)


LEAF = Path.from_svg("M0 0C0.5 -1.0 1.6 -1.5 2.9 -1.2C2.4 -0.2 1.3 0.3 0 0Z")
BUD = Path.circle(0, -1.45, 0.34)
#: A roll cut with a stem that swings, a leaf at either side of it in turn, and a berry.
ROLL_EVERY = 11.0


def roll(ink) -> list:
    leaves = [LEAF.transformed((1, 0, 0, 1, -ROLL_EVERY / 4, 0.95)),
              LEAF.transformed((1, 0, 0, -1, ROLL_EVERY / 4, -0.95))]
    berries = [Path.circle(-ROLL_EVERY / 4 + 1.2, -1.0, 0.36), Path.circle(ROLL_EVERY / 4 + 1.2, 1.0, 0.36)]
    pair = Path()
    for part in (*leaves, *berries):
        pair.extend(part)
    return [Marks(pair, ROLL_EVERY, clear=2.6, paint=ink), Line(0.34, ink, across=wave(1.25, ROLL_EVERY))]


BLIND_AT, FRENCH_AT, ROLL_AT, DOUBLE_AT, STRAP_AT = 4.6, 8.6, 12.4, 16.2, 25


def leaf_tool(length: float) -> tuple[Path, Path]:
    """A leaf in three lobes, pointing up from its stem: its outline, and the lines it is filled with."""
    lobe = Path.from_svg("M0 0C-0.34 -0.16 -0.4 -0.62 0 -1C0.4 -0.62 0.34 -0.16 0 0Z")
    parts = [lobe.transformed((length, 0, 0, length, 0, 0))]
    for side in (-1, 1):
        for turn, reach, down in ((radians(58) * side, 0.66, -0.06), (radians(112) * side, 0.42, 0.02)):
            size = length * reach
            across, along = size * cos(turn), size * sin(turn)
            parts.append(lobe.transformed((across, along, -along, across, 0, down * length)))
    # The lobes meet round a small hole at the stem, and the tool has none.
    outline = max(paths.union(*parts).subpaths(), key=Path.length)
    return outline, brush.hatch(outline, length / 13, angle="90deg")


class Tool(NamedTuple):
    x: float
    y: float
    turn: float
    length: float


CORNER_LEAVES = [Tool(MIDDLE[0] + side * (MIDDLE[0] - DOUBLE_AT - 6.6), MIDDLE[1] + end * (MIDDLE[1] - DOUBLE_AT - 6.6),
                      atan2(side, -end), 5.6) for side in (-1, 1) for end in (-1, 1)]


def lobed(half_wide: float, half_high: float, radius: float) -> Path:
    """An outline of eight lobes about the middle, the points between them rounded as a gouge would leave them."""
    x, y = MIDDLE
    around = [(cos(turn * pi / 4), sin(turn * pi / 4)) for turn in range(8)]
    lobes = [Path.circle(x + (half_wide - radius) * across, y + (half_high - radius) * down, radius) for across, down in around]
    return shapes.rounded(paths.union(Path.ellipse(x, y, half_wide - radius, half_high - radius), *lobes), 1.6)


def straps() -> list[Path]:
    """A frame with rounded corners, two lozenges and a lobed cell in the middle, and a loop wherever one stands beside another."""
    x, y = MIDDLE
    half_wide, half_high, apart = 25, 14.5, 5.5         # of the cell, and from a strap to the one it is looped to
    left, top, foot = STRAP_AT, STRAP_AT, y - half_high
    middle = (top + foot) / 2
    upper = shapes.rounded(Path.polygon([(x, top + apart), (WIDE - left - apart, middle), (x, foot - apart),
                                         (left + apart, middle)]), 4)
    loops = [Path.ellipse(x, top + apart / 2, 9.4, 7.6), Path.ellipse(x, foot - apart / 2, 7, 8.6),
             Path.ellipse(left + apart / 2, middle, 7.6, 9.4), Path.ellipse(WIDE - left - apart / 2, middle, 7.6, 9.4)]
    sides = [Path.ellipse(x + side * (x - left + half_wide) / 2, y, (x - left - half_wide) / 2 + 5, 7.6) for side in (-1, 1)]
    mirrored = [each.transformed((1, 0, 0, -1, 0, HIGH)) for each in (upper, *loops)]
    return [frame(STRAP_AT, 15), upper, mirrored[0], lobed(half_wide, half_high, 6.4), *loops, *mirrored[1:], *sides]


STRANDS = straps()
CROSSINGS = paths.crossings(*STRANDS, width=STRAP)


def lined(pen: Graphics, ink, width: float):
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(width)


def tinted(stroke, ink) -> list:
    """A fillet in one ink, but for what it leaves out."""
    return [each if each.paint == CUT else replace(each, paint=ink) for each in stroke]


# The order they are laid in.

def marked(pen: Graphics, inks: Inks):
    """The lines of the plan, scored through paper with a bone folder."""
    lined(pen, inks.blind, 0.3)
    for inset in (BLIND_AT, FRENCH_AT, ROLL_AT, DOUBLE_AT):
        pen.path(frame(inset))
    for strand in STRANDS:
        pen.path(strand)
    pen.line(MIDDLE[0], 0, MIDDLE[0], HIGH)
    pen.line(0, MIDDLE[1], WIDE, MIDDLE[1])


def blind(pen: Graphics, inks: Inks):
    lay(pen, frame(BLIND_AT), tinted(FILLET_BLIND, inks.blind))


def gilt(pen: Graphics, inks: Inks):
    lay(pen, frame(FRENCH_AT), tinted(FILLET_FRENCH, inks.gold))
    lay(pen, frame(DOUBLE_AT), tinted(FILLET_DOUBLE, inks.gold))


def strapped(pen: Graphics, inks: Inks):
    with pen.state():
        pen.stroke_linejoin("miter")
        paths.weave(pen, STRANDS, [(inks.paint, STRAP - 2 * EDGE), (inks.gold, STRAP)])


def rolled(pen: Graphics, inks: Inks):
    lay(pen, frame(ROLL_AT), roll(inks.gold))
    square = Path.polygon([(-1.7, 0), (0, -1.7), (1.7, 0), (0, 1.7)])
    lay(pen, frame(ROLL_AT), [Marks(Path.circle(0, 0, 0.6), at="corners", paint=inks.gold),
                              Marks(square, at="corners", paint=inks.gold, outline=0.34)])
    for tool in CORNER_LEAVES:
        azured(pen, tool, inks.gold)


def azured(pen: Graphics, tool: Tool, ink):
    outline, lines = leaf_tool(tool.length)
    with pen.state():
        pen.translate(tool.x, tool.y)
        pen.rotate(tool.turn)
        lined(pen, ink, 0.3)
        pen.path(outline)
        lined(pen, ink, 0.17)
        pen.path(lines)
        pen.no_stroke()
        pen.fill(ink)
        pen.circle(0, 0.09 * tool.length, 0.11 * tool.length)


def small(pen: Graphics, inks: Inks):
    pen.no_stroke()
    pen.fill(inks.gold)
    for x, y in SEEDS:
        pen.circle(x, y, 0.3)
    for tool in LEAVES:
        azured(pen, tool, inks.gold)
    pen.no_stroke()
    pen.fill(inks.gold)
    pen.text_align("center", "middle")
    pen.text_style("'Trajan Pro 3', 'Trajan Pro', Cinzel, Optima, 'Times New Roman', serif", 5, letter_spacing=0.8)
    for line, words in enumerate(TITLE):
        pen.text(words, MIDDLE[0] + 0.4, MIDDLE[1] + (line - (len(TITLE) - 1) / 2) * 6.2)


TITLE = "ATLAS", "LINEARVM"


def clear(x: float, y: float) -> float:
    """How far a place is from the nearest strap's edge."""
    return min(strand.nearest(x, y)[3] for strand in STRANDS) - STRAP / 2


def side_leaves() -> list[Tool]:
    """A leaf in each cell between the frame and a lozenge, and four about the middle of either lozenge."""
    x, y = MIDDLE
    made = []
    for side in (-1, 1):
        for end in (-1, 1):
            made.append(Tool(x + side * 26, y + end * 65, atan2(side, -end), 8.5))
            made.append(Tool(x + side * 24.5, y + end * 24, atan2(side, end), 6.5))
    down = (HIGH / 2 - 14.5 - STRAP_AT) / 2 + 14.5
    for end in (-1, 1):
        for turn in range(4):
            made.append(Tool(x + 2.4 * sin(turn * pi / 2), y + end * down - 2.4 * cos(turn * pi / 2), turn * pi / 2, 7.5))
    return made


LEAVES = side_leaves()


def seeds() -> list[tuple[float, float]]:
    """A dot at every place of a lattice that is clear of the straps and the tools, inside the two lozenges."""
    found, step = [], 3.1
    lozenges = STRANDS[1:3]
    for row in range(-70, 71):
        for column in range(-40, 41):
            if (row + column) % 2:
                continue
            x, y = MIDDLE[0] + column * step / 2, MIDDLE[1] + row * step / 2
            if sum(each.contains(x, y) for each in lozenges) != 1 or STRANDS[3].contains(x, y):
                continue
            if clear(x, y) > 1.0 and all((x - tool.x) ** 2 + (y - tool.y) ** 2 > (tool.length + 0.9) ** 2 for tool in LEAVES):
                found.append((x, y))
    return found


SEEDS = seeds()
STEPS = [marked, blind, gilt, strapped, rolled, small]


def tooled(pen: Graphics, inks: Inks = CAUSES, steps=STEPS[1:]):
    if inks.ground:
        pen.no_stroke()
        pen.fill(inks.ground)
        pen.rect(0, 0, WIDE, HIGH)
    for step in steps:
        with pen.state():
            step(pen, inks)


# What the leather is told. Of the one drawing come four maps.

LEATHER = """
fn grain(at: vec2<f32>) -> f32 {
    var nearest = 9.0;
    var second = 9.0;
    let bent = at + 0.5 * vec2(noise(at * 0.7), noise(at * 0.7 + 31.0));
    for (var index = 0; index < 9; index++) {
        let cell = floor(bent) + vec2(f32(index % 3), f32(index / 3)) - 1.0;
        let away = distance(bent, cell + 0.1 + 0.8 * vec2(chance(cell), chance(cell + 17.0)));
        if (away < nearest) { second = nearest; nearest = away; } else if (away < second) { second = away; }
    }
    return smoothstep(0.0, 0.7, second - nearest) * (0.8 + 0.2 * noise(at * 5.0));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = params.corner + uv * params.size;
    let cause = sample(input0, uv).rgb;
    let left = clamp(1.0 - cause.r - cause.g - cause.b, 0.0, 1.0);
    let pebbles = grain(at / params.pebble);
    let hide = params.leather.rgb * mix(1.0 - params.creased, 1.0, pebbles) * (0.86 + 0.28 * noise(at / 19.0));
    let worn = params.gold.rgb * (1.0 + params.rubbed * (noise(at * 3.0) - 0.5));
    return vec4(hide * left + worn * cause.r + params.blind.rgb * cause.g + params.paint.rgb * cause.b, 1.0);
}
"""


def grey(amount: float) -> str:
    return f"rgb({255 * amount} {255 * amount} {255 * amount})"


def told(drawing: Graphics, window, leather, gold, blind, paint, creased: float = 0.0, rubbed: float = 0.0,
         pebble: float = 0.4):
    """One map: what is said of bare leather, of gold, of a blind line and of paint, each where the drawing has it.

    ``creased`` is how much less the leather says in the creases between its
    pebbles, and ``rubbed`` how unevenly the gold does, which is never said of
    its height: a tool leaves it flat.
    """
    left, top, wide, high = window
    said = {name: value if isinstance(value, str) else grey(value)
            for name, value in {"leather": leather, "gold": gold, "blind": blind, "paint": paint}.items()}
    return shader(LEATHER, drawing, corner=(left, top), size=(wide, high), creased=creased, rubbed=rubbed, pebble=pebble,
                  **said)


def leathered(window: tuple[float, float, float, float], unit: float, density: float = 2):
    """The leather of a part of the cover, ``unit`` units of its maps to a millimetre."""
    left, top, wide, high = window
    size = wide * unit, high * unit
    pen = Graphics(*size)
    pen.scale(unit)
    pen.translate(-left, -top)
    tooled(pen)

    def worn(*said, **more):
        return texture(told(pen, window, *said, **more), *size, density=density)

    heights = told(pen, window, 1.0, 0.28, 0.3, 0.62, creased=0.3)
    return material(
        color_texture=worn("#5a2c20", "#f6c878", "#26110c", "#8c1c20", creased=0.36, rubbed=0.2),
        metallic_texture=worn(0.0, 1.0, 0.0, 0.0),
        roughness_texture=worn(0.62, 0.3, 0.36, 0.42, rubbed=0.5),
        normal_texture=texture(normal(heights.blurred(0.045 * unit), depth=0.55 * unit), *size, density=density))
