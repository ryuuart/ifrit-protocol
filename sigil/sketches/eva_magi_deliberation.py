"""The MAGI deliberation plate: three square modules on one ring, two headings, a readout and a verdict, on a curved tube.

Balthasar stands upright at the top; Casper and Melchior are the same module
turned a sixth of the way round to either side, each with its name toward
the middle and its numeral away from it. The plate is laid out once and does
not move. phosphor() lights it and tube() shows it through bent glass, line
by line.

EDIT THESE FIRST
  MODULES: each module's numeral, name, turn and centre.
  HEADINGS, CODE, READOUT, VERDICT: what the plate says.
  phosphor() and tube(): how far the light spreads, how much the glass bends.
"""

from sigil import sketch
from sigil.compositor import Node, shader, stack
from sigil.elements import Element, box, rule, text

SIZE = (1440, 1052)
GROUND, INK = "#020202", "#071615"
ORANGE, RUST, MINT = "#f39a19", "#a94c15", "#59e7a0"
SEA, SEA_LIT = "#2aa98a", "#65e3bc"
RED, RED_LIT, RED_DARK = "#a20915", "#e1262e", "#150103"

MODULES = (
    dict(numeral="2", name="BALTHASAR", turn="0deg", centre=(720, 267), numeral_at="30.6%", name_at="80%"),
    dict(numeral="3", name="CASPER", turn="60deg", centre=(462, 714), numeral_at="79.6%", name_at="31%"),
    dict(numeral="1", name="MELCHIOR", turn="-60deg", centre=(978, 714), numeral_at="79.6%", name_at="31%"),
)
HEADINGS = {"提訴": 145, "決議": 920}                 # each with the left end of its rules
CODE = "CODE : 132"
READOUT = "FILE:MAGI_SYS\nEXTENTION:2048\nEX_MODE:ON\nPRIORITY:A__"
VERDICT = "審議中"

STYLESHEET = (
    rule(":root", width="100%", height="100%", background=GROUND, color=ORANGE),
    rule("*", position="absolute"),
    rule(".centred", translate_x="-50%", translate_y="-50%"),
    rule(".mincho", font_family="'FOT-Matisse Pro EB', 'Noto Serif JP', 'Hiragino Mincho ProN'", font_weight=900,
         text_align="center", translate_y="-50%"),
    rule(".condensed", font_family="'Helvetica Neue', 'Arial Narrow'", font_weight=700, font_stretch=0.75),
    rule(".wordmark", font_family="'Times New Roman', Times", font_weight=700, font_size=81.5),
    rule(".frame", inset=(58, 72), stroke=ORANGE, stroke_width=7),
    rule(".ring", width=556, height=556, border_radius=278, stroke=RUST, stroke_width=5),
    rule(".module", width=336, height=336, background=MINT, color=INK, font_family="Helvetica, Arial",
         stroke=ORANGE, stroke_width=6, outline=(3, "solid", INK), outline_offset=-10.5),
    rule(".numeral", font_size=122, font_weight=700, color=GROUND),
    rule(".name", font_size=43.2),
    rule(".verdict", width=275, height=130, background=RED_DARK, color=RED_LIT,
         stroke=RED, stroke_width=7, outline=(3, "solid", RED_LIT), outline_offset=-15.5),
)


def module(numeral, name, turn, centre, numeral_at, name_at) -> Element:
    """A square panel with a double edge, standing on its centre and turned about it."""
    return box(
        text(numeral, classes="numeral centred", left="50%", top=numeral_at),
        text(name, classes="name centred", left="50%", top=name_at),
        classes="module centred", left=centre[0], top=centre[1], rotate=turn,
    )


def heading(words, left) -> list[Element]:
    """Two characters between two sets of three rules, the middle rule of each heavier and lit."""
    return [
        *(box(left=left, top=top + down, width=375, height=height, background=color)
          for top in (106, 241) for down, height, color in ((0, 2, SEA), (7, 3, SEA_LIT), (15, 2, SEA))),
        text(words, classes="mincho", left=left, top=184, width=375, font_size=113, scale_x=1.3),
    ]


def plate() -> Element:
    return box(
        box(classes="frame"),
        box(classes="ring centred", left=720, top=589),
        (module(**each) for each in MODULES),
        (heading(words, left) for words, left in HEADINGS.items()),
        text(CODE, classes="condensed", left=151, top=274, font_size=62.8),
        text(READOUT, classes="condensed", left=151, top=351, font_size=30.5, line_height="32px"),
        text("MAGI", classes="wordmark centred", left=720, top=535),
        box(text(VERDICT, classes="mincho", top=64, width=275, font_size=66.8, scale_x=1.02),
            classes="verdict", left=995, top=295),
        stylesheet=STYLESHEET,
    )


# The light a drawing gives off: its colour wherever its brightest channel passes a threshold.
BRIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let colour = sample(input0, uv).rgb;
    let lit = smoothstep(0.12, 0.3, max(max(colour.r, colour.g), colour.b));
    return vec4<f32>(colour * lit, lit);
}
"""

# A blurred light made a body again: four times its coverage, its colour kept.
SWELL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = sample(input0, uv);
    return light * min(4.0, 1.0 / max(light.a, 0.0001));
}
"""

# input0 is the drawing, input1 its light close by and input2 its light further off.
EMIT = """
// A thin halo sinks toward its strongest channel, and a dense one keeps its colour.
fn deepened(light: vec4<f32>) -> vec4<f32> {
    let peak = max(max(max(light.r, light.g), light.b), 0.0001);
    return vec4<f32>(pow(light.rgb / peak, vec3<f32>(1.0 + 2.0 * (1.0 - light.a))) * peak, light.a);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let colour = sample(input0, uv).rgb;
    let peak = max(max(colour.r, colour.g), colour.b);
    let core = mix(colour, vec3<f32>(peak), 0.2 * smoothstep(0.12, 0.3, peak));

    let near = deepened(sample(input1, uv));
    let far = deepened(sample(input2, uv));
    var halo = min(near * params.near + far * params.far, vec4<f32>(1.0));
    halo *= min(1.0, params.most / max(halo.a, 0.0001));
    return vec4<f32>(halo.rgb + core * (1.0 - halo.rgb), 1.0);
}
"""

# input0 is the lit plate and input1 the same, blurred: the light the glass itself spreads.
TUBE = """
fn chance(cell: vec2<f32>) -> f32 {
    return fract(sin(dot(cell, vec2<f32>(12.9898, 78.233))) * 43758.5453);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;

    // Where on the flat plate this point of the bent glass looks.
    let away = uv - 0.5;
    let at = 0.5 + away * (1.0 + params.bend * dot(away, away));
    let inward = min(at, 1.0 - at) * size;
    let glass = smoothstep(0.0, 3.0, min(inward.x, inward.y));      // black past its edges

    // Red is thrown a little to one side and blue to the other, and the beam draws in lines.
    let fringe = vec2<f32>(params.fringe / size.x, 0.0);
    let beam = vec3<f32>(sample(input0, at + fringe).r, sample(input0, at).g, sample(input0, at - fringe).b);
    let line = 0.5 + 0.5 * cos(6.2831853 * at.y * size.y / params.pitch);
    let grain = (chance(floor(uv * size)) - 0.5) * 0.012;

    let light = beam * (1.0 - params.lines * line) + sample(input1, at).rgb * params.spill + grain;
    return vec4<f32>(clamp(light, vec3<f32>(0.0), vec3<f32>(1.0)) * glass, 1.0);
}
"""


def phosphor(drawing) -> Node:
    """A drawing that glows: lit cores whitened, and a halo that deepens as it thins."""
    light = shader(SWELL, shader(BRIGHT, drawing).blurred(1.5))
    return shader(EMIT, stack(drawing).blurred(1.1), light.blurred(2.5), light.blurred(5.5),
                  near=0.5, far=0.3, most=0.65)


def tube(picture: Node) -> Node:
    """A picture on a bent screen: drawn in lines `pitch` units apart, fringed, grained, and black past the glass."""
    return shader(TUBE, picture, picture.blurred(1.4), bend=0.0565, fringe=0.15, pitch=3, lines=0.1,
                  spill=0.34)


@sketch(size=SIZE, capture_at=0.0)
class EvaMagiDeliberation:
    def setup(self) -> None:
        self.context.tree.render(plate())

    def draw(self) -> Node:
        return tube(phosphor(self.context.tree))
