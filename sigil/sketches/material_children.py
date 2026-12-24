"""A drawing given to another: a chart of numbers looked up in tables of colour, and brass laid over stone by a mask.

Above, one chart holds the numbers 0 to 15 and no picture. A program reads
a number from it and the colour from a table, so another table is another
picture; the last panel changes its table as it runs. Below, two worked-out
surfaces are laid one over the other. How much of the brass shows is how
light a mask is there, and a mask is only a drawing: one ramp is inverted,
stretched and read as a height, and the way a bevel faces is one as well.
The answer is a surface again, so it goes under a third.

EDIT THESE FIRST
  SHADE      — how far the fourth panel moves along its table; the numbers it moves past 15 all show the last colour.
  SWAP_EVERY — the seconds the last panel keeps a table.
  LOW, HIGH  — the part of the ramp that the brass comes in over, once it is stretched.
  SHOULDER   — how wide the plate's edge is rounded, for the mask that reads which way it faces.
"""

from math import radians

from sigil import Gradient, Graphics, kit, shapes, sketch
from sigil.compositor import layer, shader, stack
from sigil.elements import box, image, row, rule, text
from sigil.filters import invert
from sigil.masks import mask
from sigil.signals import computed, signal
from sigil.surface import height, normal

SHADE = 6
SWAP_EVERY = 0.8
LOW, HIGH = 0.32, 0.70
SHOULDER = 18

PANEL = 188
CELL = WIDTH, HEIGHT = 240, 186
MARGIN = 18  # between a cell and the plate in it
PLATE = shapes.rounded(shapes.xywh(MARGIN, MARGIN, WIDTH - 2 * MARGIN, HEIGHT - 2 * MARGIN,
                                   corner_radius=30, corner_shape="bevel"), 8)

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".header", gap=8),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=11),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".content", gap=28),
    rule(".half", width=500),
    rule(".lookup", outline=(1, "solid", "#333d52"), outline_offset=-0.5),
]

# Both are read at the middle of an entry, a square of one unit, since a place between two entries mixes them.
LOOKUP = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let index = round(sample(input0, (floor(uv * 4.0) + 0.5) / size).r * 255.0);
    return sample(input1, vec2(min(index + params.shade, 15.0) + 0.5, 0.5) / size);
}
"""

NOISE = """
fn hash(at: vec2<f32>) -> f32 {
    return fract(sin(dot(at, vec2(127.1, 311.7))) * 43758.5453);
}
fn value_noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = smoothstep(vec2(0.0), vec2(1.0), fract(at));
    return mix(mix(hash(cell), hash(cell + vec2(1.0, 0.0)), part.x),
               mix(hash(cell + vec2(0.0, 1.0)), hash(cell + vec2(1.0, 1.0)), part.x), part.y);
}
fn octaves(at: vec2<f32>) -> f32 {
    return value_noise(at) * 0.55 + value_noise(at * 2.13) * 0.3 + value_noise(at * 4.41) * 0.15;
}
fn grained(color: vec3<f32>, noise: f32, contrast: f32) -> vec3<f32> {
    return color * (1.0 + (noise - 0.5) * 2.0 * contrast);
}
// A disc in some of the squares of a lattice: how much of it covers this place, and a chance of its own.
fn fleck(at: vec2<f32>, size: f32, density: f32) -> vec2<f32> {
    let cell = floor(at / size);
    let radius = size * (0.12 + 0.18 * hash(cell + 7.0));
    let jitter = vec2(hash(cell + 17.0), hash(cell + 31.0)) - 0.5;
    let away = distance(at, (cell + 0.5) * size + jitter * (size - 2.0 * radius));
    let cover = 1.0 - smoothstep(radius - 0.75, radius + 0.75, away);
    return vec2(cover * step(hash(cell), density), hash(cell + 3.0));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(clamp(surface(uv * frame.resolution / frame.pixel_ratio), vec3(0.0), vec3(1.0)), 1.0);
}
"""

# Two tones by turns along a slanted bed, veined, with light and dark flecks.
STONE = NOISE + """
fn surface(at: vec2<f32>) -> vec3<f32> {
    let along = fract(dot(at, vec2(cos(params.angle), sin(params.angle))) / params.bed);
    let vein = mix(params.light, params.dark, 1.0 - abs(2.0 * along - 1.0));
    let spot = fleck(at, 8.0, 0.4);
    let tone = select(params.dark * 0.55, min(params.light * 1.45, vec3(1.0)), spot.y > 0.5);
    return mix(grained(vein, octaves(at * 0.055), 0.35), tone, spot.x * 0.3);
}
"""

# One light across a sheet, from its shadow through its body to its highlight, with a fine tooth and some patina.
BRASS = NOISE + """
fn surface(at: vec2<f32>) -> vec3<f32> {
    let run = params.stop - params.start;
    let along = params.level + (clamp(dot(at - params.start, run) / dot(run, run), 0.0, 1.0) - 0.5) * params.sheen;
    let body = vec3(0.63, 0.53, 0.26);
    let lit = mix(mix(vec3(0.36, 0.27, 0.18), body, min(along * 2.0, 1.0)), vec3(1.0, 0.86, 0.55),
                  max(along * 2.0 - 1.0, 0.0));
    return mix(grained(lit, octaves(at * 0.9), 0.08), vec3(0.18, 0.35, 0.27), fleck(at, 26.0, 0.12).x * 0.09);
}
"""

BOARD = NOISE + """
fn surface(at: vec2<f32>) -> vec3<f32> {
    return grained(grained(params.paint, octaves(at * 0.045), 0.08), octaves(at * 0.006 + 11.0), 0.05);
}
"""

# What a drawing's colour comes to along an axis, stretched so that `low` is black and `high` is white. A normal
# map holds each direction from -1 to 1 as 0 to 1, which `spread` undoes.
READ = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let held = sample(input0, uv).rgb;
    let along = dot(held * (1.0 + params.spread) - params.spread, params.axis);
    return vec4(vec3(clamp((along - params.low) / (params.high - params.low), 0.0, 1.0)), 1.0);
}
"""


def table(colors, columns=16):
    """The colours in reading order, each a square of one unit."""
    graphics = Graphics(columns, len(colors) / columns)
    graphics.no_stroke()
    for index, color in enumerate(colors):
        down, across = divmod(index, columns)
        graphics.fill(color)
        graphics.rect(across, down, columns - across, 1)
    return graphics


CHART = table([(index / 255, 0, 0) for index in range(16)], columns=4)
GREY = table([(index / 15,) * 3 for index in range(16)])
FIRE = table(["#100005", "#2a0410", "#450a16", "#62111a", "#7f1a1c", "#9c261b", "#b8351a", "#d04718",
              "#e25c17", "#ee7419", "#f58f26", "#f9a840", "#fcc063", "#fdd68e", "#fee8bd", "#ffffff"])
ICE = table(["#03060f", "#071228", "#0b1f42", "#102c5c", "#143a76", "#17498f", "#1a59a7", "#1f6bbc",
             "#2a7fcd", "#3d93da", "#56a7e4", "#74baec", "#96cdf2", "#badff7", "#dceffb", "#ffffff"])
TABLES = GREY, FIRE, ICE


def lookup(colors, shade=0):
    """The chart in the colours of a table, its numbers moved on by ``shade`` and held at the last."""
    return shader(LOOKUP, CHART, colors, shade=shade)


def over(base, top, by=None, **laid):
    """``top`` over ``base`` as far as ``by`` is light, or all of it; ``laid`` is what a layer takes."""
    return stack(base, layer(top if by is None else mask(top, by, mode="luminance", size=CELL), **laid))


def fit(drawing, low, high):
    """How red a drawing is, stretched."""
    return shader(READ, drawing, axis=(1, 0, 0), spread=0, low=low, high=high)


def rise(heights, low, high):
    """How far up a surface stands, from a map of its places whose green is up."""
    return shader(READ, heights, axis=(0, 1, 0), spread=0, low=low, high=high)


def slope(normals, low, high):
    """How far a surface faces up, from its normal map."""
    return shader(READ, normals, axis=(0, 1, 0), spread=1, low=low, high=high)


def depth(surface):
    """How many layers lie over the lowest surface of a stack of stacks."""
    layers = getattr(surface, "layers", ())
    return 1 + depth(layers[0].node) if layers else 0


def draw_ramp():
    """Black to white, from corner to corner of the plate's box."""
    graphics = Graphics(*CELL)
    graphics.no_stroke()
    graphics.translate(MARGIN, MARGIN)
    graphics.scale(WIDTH - 2 * MARGIN, HEIGHT - 2 * MARGIN)
    graphics.fill(Gradient.linear(0, 0, 1, 1, [("black", 0), ("white", 1)]))
    graphics.rect(0, 0, 1, 1)
    return graphics


def draw_plate(paint):
    """The plate, filled with a colour or a surface."""
    graphics = Graphics(*CELL)
    graphics.no_stroke()
    graphics.fill(paint)
    graphics.path(PLATE)
    return graphics


# What the calls are written with.
stone = shader(STONE, light=(0.62, 0.63, 0.66), dark=(0.34, 0.35, 0.39), angle=radians(18), bed=44)
brass = shader(BRASS, start=(MARGIN, MARGIN), stop=(WIDTH - MARGIN, HEIGHT - MARGIN), level=0.55, sheen=0.45)
board = shader(BOARD, paint=(0.10, 0.11, 0.13))
ramp = draw_ramp()
facing = normal(height(draw_plate("white"), shoulder=SHOULDER), depth=1.55 * SHOULDER)
mixed = over(stone, brass, ramp)
twice = over(mixed, board, opacity=0.35, blend_mode="multiply")


def looked_up(label, code, caption, colors, picture):
    """A panel of the chart over the table it was read through."""
    return kit.figure(
        box(image(picture, width=PANEL, height=PANEL, classes="lookup"), image(colors, width=PANEL, height=14), gap=6),
        label=label, code=code, caption=caption)


def cell(label, code, caption, surface):
    return kit.figure(kit.well(image(draw_plate(surface))), label=label, code=code, caption=caption)


def read_by(label, call, caption):
    """Brass over stone by the mask that ``call`` answers."""
    return cell(label, kit.source(call), caption, over(stone, brass, call()))


@sketch(size=(1100, 1500), capture_at=1.0, tags=("Materials/Compositing", "Materials/Shaders"))
class MaterialChildren:
    def setup(self):
        self.turn = signal(0)
        current = computed(lambda: TABLES[self.turn() % len(TABLES)])
        return kit.stage(
            kit.section("A SHADER'S CHILD", kit.comparison(
                looked_up("GREY", "lookup(GREY)", "Indices 0–15 through a grey ramp.", GREY, lookup(GREY)),
                looked_up("FIRE", "lookup(FIRE)", "The same indices through the fire table.", FIRE, lookup(FIRE)),
                looked_up("ICE", "lookup(ICE)", "The same indices through the ice table.", ICE, lookup(ICE)),
                looked_up(f"SHADE +{SHADE}", f"lookup(ICE, shade={SHADE})",
                          "Six added to the index, clamped at entry 15.", ICE, lookup(ICE, shade=SHADE)),
                looked_up("LIVE TABLE", "the table update() swaps", f"The table changes every {SWAP_EVERY} seconds.",
                          current, computed(lambda: lookup(current()))),
            ), note="The chart stores indices; the strip under each result is the table it was read through."),
            row(
                kit.section("THE TWO SURFACES", kit.comparison(
                    cell("BASE · STONE", "shader(STONE, …)", "Stone supplies the base.", stone),
                    cell("TOP · BRASS", "shader(BRASS, …)", "Brass supplies the top.", brass),
                ), classes="half"),
                kit.section("HOW MUCH TOP IS VISIBLE?", kit.comparison(
                    cell("A CONSTANT", "over(stone, brass, opacity=0.35)", "Uniform 35% brass across the plate.",
                         over(stone, brass, opacity=0.35)),
                    cell("A SAMPLED RAMP", "over(stone, brass, ramp)", "The diagonal ramp sets local coverage.", mixed),
                ), classes="half"),
                gap=20,
            ),
            kit.section("READ AND REMAP THE MASK", kit.comparison(
                read_by("INVERT", lambda: invert(ramp), "Flip the same ramp’s answer."),
                read_by("FIT A RANGE", lambda: fit(ramp, LOW, HIGH),
                        f"Only the input range {LOW:.2f}–{HIGH:.2f} spans the transition."),
                read_by("READ AS HEIGHT", lambda: rise(ramp, LOW, HIGH),
                        "Read the ramp as height, without decoding a tangent normal."),
                read_by("READ A NORMAL", lambda: slope(facing, 0.05, 0.55),
                        "The bevel normal decides which shoulder faces up."),
            ), note="The surface pair stays fixed. Only the interpretation of the source changes."),
            row(
                kit.section("CHANGE THE COMPOSITING LAW", kit.comparison(
                    cell("ADDITIVE BLEND", 'over(…, blend_mode="plus-lighter")',
                         "Add brass rather than mixing towards it.",
                         over(stone, brass, ramp, blend_mode="plus-lighter")),
                    cell("A STACK OVER A STACK", "over(mixed, board, …)",
                         "Multiply another masked layer over the existing stack.", twice),
                ), classes="half"),
                kit.section(
                    "ONE VALUE, THREE CHILDREN",
                    text("A masked stack holds a base, a top and a mask. Applying the operation again creates another "
                         "layer; reading its lowest layer walks back through that structure.", classes="caption"),
                    text(f"The final specimen has stack depth {depth(twice)}.", classes="caption"),
                    classes="half", gap=18,
                ),
                gap=20,
            ),
            title="A material in another material's slot",
            subtitle="A palette looked up through a shader's child, then a surface over another surface: the inputs, "
                     "the mask, the blend",
            footer="A mask is a material read as a scalar. Its source, fit and inversion remain explicit.",
            ruled=True, stylesheet=STYLESHEET,
        )

    def update(self):
        self.turn.set(int(self.context.clock.time / SWAP_EVERY))
