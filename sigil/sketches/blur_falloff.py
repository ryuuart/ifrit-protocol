"""One picture blurred four ways: a blur whose deviation is read from a map.

Every result holds the same picture and the same largest deviation, and
the narrow strip above it shows where that blur is applied: black is
sharp, white is blurred. The first map is white all over, the second dark
along a line, the third dark at the centre. The fourth is the second
again, with a largest deviation that breathes.

EDIT THESE FIRST
  DEVIATION — the blur where a map is white, in units.
  DEPTH, LENS — the maps, each a fill laid against whatever box wears it.
  BREATHS — how many times a second the last result goes soft and sharp.
"""

from sigil import Graphics, Transform, fills, kit, motion, sketch
from sigil.compositor import layer, shader, stack
from sigil.elements import Tree, box, image, linear_gradient, radial_gradient, row, rule, text
from sigil.filters import blur

SIDE = 240
DEVIATION = 14
ROOM = 3 * DEVIATION  # what a blur spreads past the picture's edge
BREATHS = 0.18

DEPTH = linear_gradient("white", ("black", 0.42), "white")
LENS = radial_gradient("black", "white", size="closest-side")

STYLESHEET = [
    kit.STYLESHEET,
    rule(".stage", padding=(40, 40, 24)),
    rule(".title", font_weight=400),
    rule(".heading", font_size=11.5, font_weight=400, font_family=kit.MONO, letter_spacing=1.4),
]

#: ``input0`` is the picture, ``input1`` and ``input2`` the picture under half the blur and all of it, and ``input3``
#: the map, whose edge goes on over the room round it.
BLUR_BY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = sample(input3, clamp(uv, vec2<f32>(params.edge), vec2<f32>(1.0 - params.edge))).r;
    let level = 2.0 * clamp(light * params.share, 0.0, 1.0);
    let soft = mix(sample(input0, uv), sample(input1, uv), min(level, 1.0));
    return mix(soft, sample(input2, uv), max(level - 1.0, 0.0));
}
"""


def draw_subject() -> Graphics:
    """Fine rules, which a blur destroys visibly, under three discs."""
    graphics = Graphics(SIDE, SIDE)
    graphics.no_stroke()
    graphics.fill(fills.stripes("#293147", "#9eb3db", size=3.5))
    graphics.rect(0, 0, SIDE, SIDE)
    for x, y, radius, color in ((64, 68, 38, "#fa7057"), (122, 122, 26, "#6bdbb8"), (166, 180, 48, "#f5d15c")):
        graphics.fill(color)
        graphics.circle(x, y, 2 * radius)
    return graphics


def with_room(fill) -> Tree:
    """A map as large as the picture, with the room round it that the blur spreads into."""
    tree = Tree(SIDE + 2 * ROOM, SIDE + 2 * ROOM, padding=ROOM)
    tree.render(box(background=fill, flex_grow=1))
    return tree


subject = draw_subject()
picture = stack(layer(subject, transform=Transform.translate(ROOM, ROOM)))
depth, lens = with_room(DEPTH), with_room(LENS)


def blur_by(picture, map, deviation):
    """The picture blurred by ``deviation`` where the map is white, by none where it is black."""
    return shader(BLUR_BY, picture, blur(picture, DEVIATION / 2), blur(picture, DEVIATION), map,
                  share=deviation / DEVIATION, edge=(ROOM + 0.5) / (SIDE + 2 * ROOM))


FALLOFFS = [
    ("UNIFORM", "white", lambda rack: blur(picture, 14), "Every position receives the same blur."),
    ("DEPTH OF FIELD", DEPTH, lambda rack: blur_by(picture, depth, 14),
     "The dark horizon stays sharp; distance from it increases blur."),
    ("LENS EDGE", LENS, lambda rack: blur_by(picture, lens, 14), "The centre stays sharp while the edge softens."),
    ("RACK FOCUS", DEPTH, lambda rack: blur_by(picture, depth, rack),
     "The depth map stays fixed. Its maximum blur breathes with time."),
]


@sketch(size=(1100, 960), capture_at=2.78)
class BlurFalloff:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        rack = motion.sine(self.context.clock.time, 0, DEVIATION, frequency=BREATHS, phase=-0.25)
        self.tree.render(kit.stage(
            row(
                kit.section("THE SOURCE", image(subject)),
                kit.section(
                    "READ THE MAP",
                    text("The stripes reveal lost detail. Every output uses this same picture and a maximum sigma of "
                         "14 pixels. The narrow map above each result shows where that blur is applied.",
                         classes="caption"),
                    box(height=42, background=linear_gradient("to right", "black", "white")),
                    row((text(words, classes="caption", width=320)
                         for words in ("BLACK  ·  sigma 0", "WHITE  ·  sigma 14")), gap=20),
                    note="Dark means sharp; light means blurred.", width=660, gap=18,
                ),
                gap=40, align_items="start",
            ),
            kit.section(
                "FOUR FALLOFFS",
                kit.comparison(
                    kit.figure(box(height=74, background=fill, margin_bottom=4),
                               image(call(rack), width=SIDE + 2 * ROOM, height=SIDE + 2 * ROOM, margin=-ROOM),
                               label=label, code=kit.source(call), caption=caption)
                    for label, fill, call, caption in FALLOFFS),
                note="Map above · resulting image below", gap=28,
            ),
            title="Where does the blur fall?",
            subtitle="One source, four spatial controls",
            footer="The last result is live: only the share of the blur changes, and the picture under it is drawn once.",
        ))
        return self.tree
