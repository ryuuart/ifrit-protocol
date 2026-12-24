"""Four track mattes: one content through one matte, kept and removed by its alpha, then by its luma.

The matte tells the two readings apart. Its left half is opaque greys
falling to black, whole to alpha and a ramp to luma. Its right half is
white falling to clear, and luma is taken of the premultiplied colour, so
there the two agree. Every panel stands on a checkerboard, which shows
wherever the content is hidden.

The strip at the foot is Rec. 601's weights: four colours, each beside the
grey that is as light, as a picture and then as a luma matte, where each
pair lets as much through. Nothing moves.

EDIT THESE FIRST
  SPLIT — where the matte's halves meet: at 1 it is all greys, at 0 the alpha and luma panels are the same.
  BANDS — the colours of the strip and their greys. With Rec. 709's 0.2126, 0.7152 and 0.0722 the pairs part.
"""

from sigil import Gradient, Graphics, kit, sketch
from sigil.compositor import shader
from sigil.elements import Tree, box, grid, image, linear_gradient, paint, rule, text
from sigil.fills import checker, stripes
from sigil.masks import mask

PANEL, STRIP = 240, (1020, 64)
SPLIT = 0.5

BANDS = [
    ("R", (1, 0, 0)), (".299", (0.299, 0.299, 0.299)),
    ("G", (0, 1, 0)), (".587", (0.587, 0.587, 0.587)),
    ("B", (0, 0, 1)), (".114", (0.114, 0.114, 0.114)),
    ("W 50%a", (1, 1, 1, 0.5)), ("grey .5", (0.5, 0.5, 0.5)),
]

DIM, FRAME = "#8c99b3", "#3d475c"
RULE = kit.PALETTE.rule

STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.2),
    rule(".stage", padding="40px 40px 24px"),
    rule(".header", padding_bottom=12, margin_bottom=13, border_width=(0, 0, 1, 0), border_color=RULE),
    rule(".footer", padding_top=12, margin_top=13, border_width=(1, 0, 0, 0), border_color=RULE),
    rule(".title", font_weight=400),
    rule(".heading", font_size=11.5, font_weight=400, letter_spacing=1.4, font_family=kit.MONO),
    rule(".content", gap=26),
    rule(".figure", flex_shrink=0),
]

REC_601 = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4<f32>(0.0, 0.0, 0.0, dot(sample(input0, uv).rgb, vec3<f32>(0.299, 0.587, 0.114)));
}
"""


def draw_content(width: float, height: float) -> Tree:
    """A ramp of three colours, corner to corner, under a word."""
    tree = Tree(width, height, align_items="center", justify_content="center", font_family=kit.SANS,
                background=linear_gradient("to bottom right", (1, 0.85, 0.2), (0.95, 0.32, 0.42), (0.35, 0.4, 0.98)))
    tree.render(text("MATTE", font_size=30, color=(1, 1, 1, 0.92)))
    return tree


def draw_matte() -> Graphics:
    """Opaque greys falling to black, beside white falling to clear."""
    canvas = Graphics(PANEL, PANEL)
    canvas.no_stroke()
    canvas.fill(Gradient.linear(0, 0, 0, PANEL, [(0, "white"), (1, "black")]))
    canvas.rect(0, 0, PANEL * SPLIT, PANEL)
    canvas.fill(Gradient.linear(0, 0, 0, PANEL, [(0, "white"), (1, (1, 1, 1, 0))]))
    canvas.rect(PANEL * SPLIT, 0, PANEL * (1 - SPLIT), PANEL)
    return canvas


# What the calls are written with.
content, matte = draw_content(PANEL, PANEL), draw_matte()
luma = shader(REC_601, matte)

GATES = [
    ("ALPHA · KEEP", lambda: mask(content, matte), "The grey half remains fully visible."),
    ("ALPHA · REMOVE", lambda: mask(content, matte, invert=True), "The grey half disappears."),
    ("LUMA · KEEP", lambda: mask(content, luma), "Brightness reduces both halves."),
    ("LUMA · REMOVE", lambda: mask(content, luma, invert=True), "The brightness complement reveals both halves."),
]

bands = stripes(*(color for _, color in BANDS), size=STRIP[0] / len(BANDS), angle="90deg")
banded = mask(draw_content(*STRIP), shader(REC_601, bands))


def panel(drawing, width: float = PANEL, height: float = PANEL):
    """A drawing on the checkerboard, in a hairline."""
    return image(drawing, width=width, height=height, background=checker("#1a1c24", "#282c38"),
                 paint=[paint.box, paint.content, paint.border(FRAME, 1)])


@sketch(size=(1100, 1180))
class MatteLuma:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        self.tree.render(kit.stage(
            box(
                kit.comparison(
                    kit.figure(panel(matte), label="THE MATTE", code="the coverage paint",
                               caption="Left: opaque grey. Right: white with falling alpha."),
                    kit.figure(image(content, width=PANEL, height=PANEL), label="THE CONTENT", code="before the gate",
                               caption="The same colour ramp and lettering feed all four gates."),
                    width=500,
                ),
                kit.section(
                    "TWO READINGS OF ONE MATTE",
                    text("The left half changes colour while staying opaque. The right half changes opacity while "
                         "staying white. This separates alpha coverage from premultiplied brightness.",
                         classes="caption"),
                    text("Keep and remove are complements. Checkerboard means the content is hidden, rather than "
                         "painted black.", classes="caption"),
                    width=360, gap=18,
                ),
                flex_direction="row", gap=20,
            ),
            kit.section(
                "KEEP / REMOVE",
                kit.comparison(kit.figure(panel(call()), label=label, code=kit.source(call), caption=caption)
                               for label, call, caption in GATES),
                note="Alpha pair on the left · luma pair on the right",
            ),
            kit.section("THE COLOUR WEIGHTS",
                        note="The coloured bands and their grey twins must produce the same coverage."),
            box(
                text("Rec. 601 on ENCODED values · each colour paired with its 0.299 R + 0.587 G + 0.114 B grey twin",
                     font_size=13),
                panel(bands, *STRIP),
                grid([text(label, font_size=10, color=DIM, text_align="center") for label, _ in BANDS],
                     grid_template_columns=f"repeat({len(BANDS)}, 1fr)"),
                text("…the same eight bands as a luma matte ↓ each pair reads the SAME", font_size=11, color=DIM,
                     margin_top=6),
                panel(banded, *STRIP),
                gap=6,
            ),
            title="Coverage and brightness are different",
            subtitle="A source, a matte, four gates—and the colour law behind them",
            footer="Luma uses encoded, premultiplied colour: Y′ = 0.299 R′ + 0.587 G′ + 0.114 B′.",
        ))
        return self.tree
