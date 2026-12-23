"""What changes a shader's output: one table of twelve values, varied through its frame, its data and its program.

Every picture is worked out by a WGSL body from the same values: a
gain, a tint and a table of twelve heights. The upper row holds the
program and the table and changes only what the frame says: how many
pixels the dividers take a unit to be, or how far along the world the
picture stands. The lower row changes one part of the material at a
time: the table and its tint, then the body, then a body that never
reads the table. Nothing moves.

EDIT THESE FIRST
  SPECTRUM, RAMP — the two tables, twelve values from 0 to 1.
  BARS, DOTS, FLAT — the three bodies that read them.
"""

from math import sin

from sigil import kit, sketch
from sigil.compositor import shader
from sigil.elements import Tree, image, rule

COUNT = 12
SPECTRUM = [0.25 + 0.7 * abs(sin(0.9 * index)) for index in range(COUNT)]
RAMP = [0.15 + 0.8 * index / COUNT for index in range(COUNT)]
CYAN, AMBER = (0.42, 0.80, 0.92), (0.96, 0.68, 0.34)

# A uniform holds four numbers at most, so the table is three of them and is read back by its index.
TABLE = """
const COUNT = 12.0;
const DARK = vec3(0.09, 0.10, 0.13);
const LIGHT = vec3(0.92, 0.93, 0.97);

fn height(index: u32) -> f32 {
    let table = array(params.first, params.second, params.third);
    return table[index / 4u][index % 4u] * params.gain;
}
"""

BARS = TABLE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.scale;
    let along = fract(uv.x + params.world_x / size.x);
    let bar = step(1.0 - height(u32(along * COUNT)), uv.y);
    let cell = size.x / COUNT;
    let to_edge = abs((uv.x * size.x) % cell - cell * 0.5);
    let hairline = step(cell * 0.5 - 1.0 / params.content_scale, to_edge);
    return vec4(mix(mix(DARK, params.tint, bar), LIGHT, hairline * 0.85), 1.0);
}
"""

DOTS = TABLE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.scale;
    let cell = size.x / COUNT;
    var color = DARK;
    for (var index = 0u; index < u32(COUNT); index++) {
        let center = vec2((f32(index) + 0.5) * cell, size.y * (0.93 - height(index) * 0.86));
        let away = distance(uv * size, center);
        color = mix(color, params.tint, 1.0 - smoothstep(cell * 0.32 - 2.0, cell * 0.32, away));
    }
    return vec4(mix(color, LIGHT, step(size.y - 1.5 / params.content_scale, uv.y * size.y)), 1.0);
}
"""

FLAT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(mix(vec3(0.09, 0.10, 0.13), params.tint, uv.y), 1.0);
}
"""

SHEET = [
    kit.SHEET,
    rule(":root", line_height=1.2),
    rule(".title", weight=400),
    rule(".subtitle", size=12),
    rule(".content", gap=26),
    rule(".section", gap=26),
    rule(".heading", size=11.5, weight=400, family=kit.MONO, letter_spacing=1.4),
    rule(".comparison", gap=24),
    rule(".well", border_radius=0, height=182, align_items="stretch"),
]


def material(body=BARS, table=SPECTRUM, tint=CYAN, content_scale=1, world_x=0):
    """A body over the one layout of values every body here is given."""
    return shader(body, gain=0.9, tint=tint, first=table[:4], second=table[4:8], third=table[8:],
                  content_scale=content_scale, world_x=world_x)


def example(label, code, caption, **changed):
    return kit.figure(kit.well(image(material(**changed), width="100%", height="100%")), label=label, code=code, caption=caption)


# A divider a third of a unit wide falls between the pixels of a surface with one to a unit.
@sketch(size=(1100, 810), scale=2)
class FrameInputs:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.section("01  SAME MATERIAL, DIFFERENT FRAME", kit.comparison(
                example("REFERENCE", "content_scale=1",
                        "One-pixel dividers; the live table supplies twelve heights."),
                example("DENSITY", "content_scale=3",
                        "Only scale changes. The divider is now one third of a layout unit.", content_scale=3),
                example("PLACEMENT", "world_x=142",
                        "Only the world transform changes. Its translation shifts the phase.", world_x=142),
            )),
            kit.section("02  CHANGE ONE PART OF THE MATERIAL", kit.comparison(
                example("CHANGE THE DATA", "table=RAMP, tint=AMBER",
                        "The same bar recipe reads a different twelve-value buffer.", table=RAMP, tint=AMBER),
                example("CHANGE THE PROGRAM", "body=DOTS",
                        "The original data and tint carry over to a body that draws discs.", body=DOTS),
                example("LEAVE VALUES UNUSED", "body=FLAT",
                        "This body reads the tint. The bound table contributes no pixels.", body=FLAT),
            )),
            title="What changes a shader's output?",
            subtitle="A twelve-value table and one parameter layout, varied through frame inputs, data bindings "
                     "and recipe bodies.",
            footer="The table is held beside the bodies. Its values change and the program that reads them stays.",
            ruled=True,
        ))
        return self.tree
