"""One finish on two outlines: folded chrome, blue gel and a lit bevel, each on a plate and on a word.

A finish is a list of paint steps, and every step follows the outline of
the element it paints. On the left that is a rounded box, with the word
set over it in one flat colour; on the right it is the letters
themselves, by ``border_shape``. The list is the same both times, so its
shadows, folds and lit edges run round the plate or round every letter.
Nothing moves.

EDIT THESE FIRST
  WORD, SIZE — what is set, and how large. Larger letters leave a bevel more room.
  FINISHES — the three lists of steps, and the colour of the letters laid over each.
  FOLD — how far the sheet of chrome leans, which bends the room it reflects.
"""

from functools import partial
from math import cos, radians, sin

from sigil import kit, sketch
from sigil.color import mix, with_alpha
from sigil.compositor import shader
from sigil.elements import Shadow, box, linear_gradient, paint, radial_gradient, row, rule, text
from sigil.text import layout

WORD, SIZE = "CHROME", 76
LEADING = 1.19  # The height of every line, times its size.
TYPE = dict(font_family="Helvetica Neue, Inter, Arial Black, Helvetica", font_size=SIZE, font_weight=700,
            letter_spacing=1.5, line_height=LEADING)
PADDING = 18  # between the word and the edge of its plate
FOLD = 0.58
TINT = "#1e8fff"
SILVER, NAVY = (0.72, 0.75, 0.80), "#16283a"
PALE, FAINT = (0.796, 0.816, 0.847), (0.796, 0.816, 0.847, 0.72)

# A pale ceiling over a dark horizon, a bright strip along it and a lit floor, read where the folds of the sheet lean.
CHROME = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let folds = vec2<f32>(0.72 * sin(6.0 * uv.x + 2.0 * uv.y), sin(7.0 * uv.y - 2.0 * uv.x)) * params.fold;
    let lean = normalize(vec3<f32>(folds, 1.0)).xy;
    let at = uv - 0.16 * vec2<f32>(lean.x, -lean.y);
    let ceiling = mix(vec3<f32>(0.86, 0.88, 0.92), vec3<f32>(0.16, 0.20, 0.26), smoothstep(0.05, 0.50, at.y));
    let ground = mix(vec3<f32>(0.22, 0.26, 0.32), vec3<f32>(0.84, 0.88, 0.93), smoothstep(0.54, 0.98, at.y));
    let strip = exp(-pow((at.y - 0.52) / 0.018, 2.0));
    let panels = smoothstep(0.3, 0.9, 0.5 + 0.5 * cos(18.85 * at.x + 0.6));
    let room = (select(ground, ceiling, at.y < 0.52) + strip * vec3<f32>(0.55, 0.60, 0.66)) * (0.90 + 0.10 * panels);
    return vec4<f32>(clamp(mix(room, vec3<f32>(0.74, 0.78, 0.84), 0.16), vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", background=linear_gradient((0.129, 0.137, 0.157), (0.086, 0.090, 0.106)), color=PALE,
         font_family="'Helvetica Neue', Inter, Helvetica, Arial", line_height=LEADING),
    rule(".stage", padding=(34, 60, 29)),
    rule(".header", gap=6),
    rule(".header.ruled", border_color=FAINT, padding_bottom=8, margin_bottom=8),
    rule(".title", font_size=26, letter_spacing=0.2, line_height=LEADING),
    rule(".subtitle", font_size=12, letter_spacing=0.2, color=FAINT),
    rule(".footer", font_size=11, letter_spacing=0.2, color=FAINT),
    rule(".footer.ruled", border_color=FAINT, padding_top=8),
    rule(".content", gap=24),
    rule(".finish", gap=9),
    rule(".name", font_size=11, letter_spacing=2),
    rule(".specimen", gap=8),
    rule(".words", gap=3),
    rule(".label", font_size=10.5, letter_spacing=1),
    rule(".caption", font_size=10.5, letter_spacing=0.2, color=FAINT),
    # Half of the line lies under the letters' own fill, so 0.65 of it shows round them.
    rule(".word", text_stroke="1.3px #162331", paint_order="stroke"),
]


def sheet(program, **uniforms):
    """What a program shades over the element's own box, seen through its outline.

    Given to ``paint.fill`` or a ``background``, a program is made at the
    size of the whole surface and the element is a window onto it. Shown
    as an image, it is made at the size of the element.
    """
    def step(graphics, placed):
        _, _, width, height = placed.bounds
        with graphics.layer(clip=placed.outline):
            graphics.image(shader(program, **uniforms), 0, 0, width, height)

    return step


def edge(color, x, y, blur):
    """A soft line along the outline, moved by ``x`` and ``y`` and cut to what falls inside.

    An inset ``Shadow``, and so ``paint.bevel``, is cast from one side and
    all but gone at the side it moves toward. A line has a width of its
    own, half of it to each side of the outline, so it shows there as
    well, and a letter is edged all round.
    """
    # Its fade and its move are added, so neither uses up the width; the least fade is a unit, to leave a line at all.
    width = max(blur, 1) + max(abs(x), abs(y))

    def step(graphics, placed):
        with graphics.layer(clip=placed.outline), graphics.layer(blur=blur / 2):
            graphics.translate(x, y)
            graphics.no_fill()
            graphics.stroke(color)
            graphics.stroke_weight(width)
            graphics.path(placed.outline)

    return step


def raised(depth, size, azimuth, highlight, shadow):
    """The edge toward the light in one colour, and over it the edge away from it in another."""
    x, y = depth * cos(radians(azimuth)), depth * sin(radians(azimuth))
    return paint.layer(edge(highlight, -x, -y, size), edge(shadow, x, y, size))


def chrome():
    """A folded sheet that reflects a room, pressed in under its upper edge, with a chiselled rim and a keyline."""
    return [
        paint.shadow(Shadow(0, 6, 10, color="#00000073")),
        sheet(CHROME, fold=FOLD),
        edge("#0010204d", 0, 3, 4),
        raised(2.2, 1.25, 240, "#ffffff80", "#000000a6"),
        paint.stroke("#10141a", alignment="outside"),
    ]


def gel(height):
    """Coloured gel for a plate about ``height`` tall: a halo under it, light from below, a recess and a lit rim."""
    tint = partial(mix, TINT, space="srgb")
    body = linear_gradient((tint("black", 0.82), 0), (tint("black", 0.52), 0.18), (tint("black", 0.22), 0.49),
                           (TINT, 0.68), (tint((0.78, 0.96, 1), 0.52), 0.88), (tint("black", 0.60), 1))
    glow = linear_gradient(("#ffffff00", 0.55), (with_alpha(tint("white", 0.86), 0.64), 0.865),
                           (with_alpha(tint("white", 0.25), 0.154), 1))
    return [
        paint.shadow(Shadow(0, 0.14 * height, 0.22 * height, color=with_alpha(tint("white", 0.15), 0.24))),
        paint.fill(body),
        paint.layer(paint.fill(glow), blend_mode="screen", clip=True),
        paint.fill(radial_gradient("transparent", ("transparent", 0.37), ((0.015, 0.035, 0.08, 0.34), 0.67))),
        paint.stroke(with_alpha(tint("black", 0.55), 0.6), alignment="inside"),
        edge(with_alpha(tint("black", 0.64), 0.315), 0, 0.06 * height, 0.12 * height),
        raised(0.85, 0.6, 245, (0.82, 0.94, 1, 0.85), (0.015, 0.035, 0.09, 0.72)),
    ]


def bevel_and_glow():
    """A flat colour over its own light, spread by a unit, with a soft raised edge."""
    light = (0.45, 0.72, 1)
    return [
        paint.layer(paint.fill(light), paint.stroke(light, 2), blur=8, opacity=0.85),
        paint.fill(SILVER),
        raised(3, 4, 240, "#ffffffa6", "#00000073"),
    ]


FINISHES = {
    "Y2K CHROME": (chrome(), SILVER),
    "AQUA GEL": (gel(SIZE + 2 * PADDING), SILVER),
    "BEVEL + GLOW": (bevel_and_glow(), NAVY),
}


def specimen(label, caption, content):
    return box(box(text(label, classes="label"), text(caption, classes="caption"), classes="words"), content,
               classes="specimen")


def pair(name, finish, ink):
    """One finish worn by a rounded plate under the word, and by the word."""
    word = layout(WORD, **TYPE)
    letters = word.outline()
    return box(
        text(name, classes="name"),
        row(
            specimen("RECTANGLE", "The finish follows the enclosing box.",
                     box(text(WORD, classes="word", color=ink, **TYPE), padding=PADDING, border_radius=6,
                         paint=finish)),
            box(width=1, background=FAINT),
            specimen("GLYPH OUTLINE", "The same finish follows the letters.",
                     # A function's path stands where it was set; a path by itself would be stretched over the box.
                     box(width=word.width, height=word.height, margin=PADDING, paint=finish,
                         border_shape=lambda width, height: letters)),
            gap=26,
        ),
        classes="finish",
    )


@sketch(size=(1180, 820))
class ChromeType:
    def setup(self):
        return kit.stage(
            *(pair(name, finish, ink) for name, (finish, ink) in FINISHES.items()),
            title="One finish, two outlines",
            subtitle="Compare how the same light, bevel and colour follow a rectangle or the contours of a word.",
            footer="An element’s outline is its box. border_shape makes it the shaped letters. The finish stays the "
                   "same.",
            ruled=True, stylesheet=STYLESHEET,
        )
