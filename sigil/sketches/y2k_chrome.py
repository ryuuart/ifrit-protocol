"""A web portal of the year 2000 in its window: folded chrome, brushed aluminium, smoked glass and pills of gel.

The window stands on a brushed desktop. Its name is set in chrome on a
plate of smoked glass, over a line of glowing type and three pills of
coloured gel. Under them the flat, bright pill of the period stands beside
the deep one, with the same label. A gel orb, a key of polished metal and a
status line close the page.

For its first half second the page arrives: the name and the pills rise and
all of it fades in. From then on only the words of the status line move.

EDIT THESE FIRST
  NEWS, SPEED: what the status line says, and how many units a second it runs.
  BLUE, RED, GREEN: the colours of the gel, from which all the others in a pill are mixed.
  metal(): how deep the folds of the chrome are, and how dull its polish.
  gel(): a pill, a step at a time from the light under it to its lit edge.
"""

from functools import partial
from math import cos, radians, sin

from sigil import Gradient, Graphics, Path, fills, filters, kit, shapes, sketch
from sigil.color import mix, with_alpha
from sigil.compositor import shader
from sigil.elements import Shadow, box, conic_gradient, linear_gradient, paint, row, rule, text
from sigil.text import layout

NEWS = "· WELCOME TO SIGILNET 2000 · Y2K COMPLIANT · BEST VIEWED AT 800×600 · SIGN THE GUESTBOOK · NO FRAMES"
SPEED = 70
BLUE, RED, GREEN = "#1e8fff", "#e03a3a", "#2aa84f"
RUBY, AZURE = "#da493f", "#087feb"

STYLESHEET = [
    rule(":root", font_family="Helvetica, Arial", font_size=12, color=(1, 1, 1, 0.98)),
    rule(".window", position="absolute", inset=(16, 20), overflow="hidden", border_radius=6),
    rule(".bar", align_items="center", flex_shrink=0),
    rule(".centred", align_items="center", justify_content="center"),
    rule(".label", font_size=16, letter_spacing=1),
    rule(".caption", font_size=10, letter_spacing=0.8, color="#afc0de"),
    rule(".note", font_size=10, letter_spacing=0.4, color="#8da0c4"),
    rule(".glint", position="absolute", background="white", border_shape=shapes.star(4, inner=0.1)),
    rule(".fades", transition="opacity 500ms quad-out", starting_style=dict(opacity=0)),
    rule(".rises", transition="opacity 400ms quad-out, translate_y 550ms quint-out",
         starting_style=dict(opacity=0, translate_y=14)),
]


# What an edge is painted with.


def edge(color, x=0, y=0, blur=0, width=None):
    """A soft line along the outline, moved by ``x`` and ``y`` and cut to what falls inside."""
    width = width or max(blur, 1) + max(abs(x), abs(y))

    def step(graphics, placed):
        with graphics.layer(clip=placed.outline), graphics.layer(blur=blur / 2):
            graphics.translate(x, y)
            graphics.no_fill()
            graphics.stroke(color)
            graphics.stroke_weight(width)
            graphics.path(placed.outline)

    return step


def raised(depth, size, highlight, shadow, azimuth=240):
    """The edge toward the light in one colour, and over it the edge away from it in another."""
    x, y = depth * cos(radians(azimuth)), depth * sin(radians(azimuth))
    return paint.layer(edge(highlight, -x, -y, size), edge(shadow, x, y, size))


def below(color, y, blur):
    """The outline's whole shadow, lower by ``y``, which shows through what is painted over it."""
    def step(graphics, placed):
        with graphics.layer(blur=blur / 2):
            graphics.translate(0, y)
            graphics.no_stroke()
            graphics.fill(color)
            graphics.path(placed.outline)

    return step


# Chrome, aluminium and glass.

# A pale ceiling over a dark horizon, a bright strip along it and a lit floor, read where the folds of the sheet lean.
STUDIO = """
fn shade(at: vec2<f32>) -> vec4<f32> {
    var uv = 0.5 + (at - 0.5) * params.reach;
    let folds = vec2<f32>(0.72 * sin(6.0 * uv.x + 2.0 * uv.y), sin(7.0 * uv.y - 2.0 * uv.x)) * params.fold;
    let lean = normalize(vec3<f32>(folds, 1.0)).xy;
    uv -= 0.16 * vec2<f32>(lean.x, -lean.y);
    let ceiling = mix(vec3<f32>(0.86, 0.88, 0.92), vec3<f32>(0.16, 0.20, 0.26), smoothstep(0.05, 0.50, uv.y));
    let ground = mix(vec3<f32>(0.22, 0.26, 0.32), vec3<f32>(0.84, 0.88, 0.93), smoothstep(0.54, 0.98, uv.y));
    let strip = exp(-pow((uv.y - 0.52) / 0.018, 2.0));
    let panels = smoothstep(0.3, 0.9, 0.5 + 0.5 * cos(18.85 * uv.x + 0.6));
    let room = (select(ground, ceiling, uv.y < 0.52) + strip * vec3<f32>(0.55, 0.60, 0.66)) * (0.90 + 0.10 * panels);
    let color = clamp(mix(room, vec3<f32>(0.74, 0.78, 0.84), params.haze), vec3<f32>(0.0), vec3<f32>(1.0));
    return vec4<f32>(color, 1.0);
}
"""


def metal(fold, haze=0.16, rim=0):
    """A folded sheet that reflects a studio, over the whole outline or, with a ``rim``, that wide just outside it."""
    covered = paint.stroke("black", rim, alignment="outside") if rim else paint.fill("black")
    past = rim + 1  # The reflection runs on past the box, for a rim and for letters that swell over their line.

    def step(graphics, placed):
        _, _, width, height = placed.bounds
        reach = 1 + 2 * past / width, 1 + 2 * past / height
        with graphics.layer():
            covered(graphics, placed)
            with graphics.layer(blend_mode="source-in"):
                graphics.image(shader(STUDIO, fold=fold, haze=haze, reach=reach),
                               -past, -past, width + 2 * past, height + 2 * past)

    return step


def crown(width, height):
    """Bands of light down a housing, leaning by the same share of a box of any shape."""
    across, down = 0.18 / width, 1 / height
    length = (across**2 + down**2) * (1 + 0.18**2)
    return Gradient.linear(0, 0, across / length, down / length,
                           [(0, "#e9eff3"), (0.34, "#afbbc5"), (0.64, "#d5dee4"), (1, "#788793")])


BRUSHING = fills.turbulence(("#00000024", 0.2), ("#ffffff24", 0.8), type="fractalNoise",
                            base_frequency=(0.025 / 8, 0.025 * 8), num_octaves=2, seed=24)
BRUSHED = dict(background=[BRUSHING, crown], background_blend_mode=("soft-light", "normal"))

GLASS = [
    paint.fill(linear_gradient("#263d58", ("#102035", 0.25), ("#060d1b", 0.54), "#1b3552")),
    edge("#000000c7", 0, 3, 6),
    raised(1.3, 0.65, (0.65, 0.82, 1, 0.65), (0.01, 0.025, 0.055)),
    paint.stroke("#06101d", 1.1, alignment="outside"),
]


# Gel.


def lens(left, top, bottom, alpha, end):
    """A white light that fades down a rounded band across the upper half, each length a share of the box."""
    def band(width, height):
        tall = (bottom - top) * height
        return Path.rounded_rect(left * width, top * height, (1 - 2 * left) * width, tall, tall / 2)

    light = linear_gradient(((1, 1, 1, alpha), top), ("#ffffff00", top + end * (bottom - top)))
    return paint.layer(paint.fill(light, band), clip=True)


def vignette(x, y, radius, *stops):
    """Colours outward from a point to an ellipse of the box's proportions, each number a share of the box."""
    def step(graphics, placed):
        _, _, width, height = placed.bounds
        with graphics.layer(clip=placed.outline):
            graphics.scale(width, height)
            graphics.no_stroke()
            graphics.fill(Gradient.radial(x, y, radius, stops))
            graphics.rect(0, 0, 1, 1)

    return step


def gel(color, height, glow=0.64, halo=0.24):
    """Coloured gel for a box so tall: a halo under it, light from below, a recess under its top and a lit rim."""
    tint = partial(mix, color, space="srgb")
    body = linear_gradient((tint("black", 0.82), 0), (tint("black", 0.52), 0.18), (tint("black", 0.22), 0.49),
                           (color, 0.68), (tint((0.78, 0.96, 1), 0.52), 0.88), (tint("black", 0.60), 1))
    light = linear_gradient(("#ffffff00", 0.55), (with_alpha(tint("white", 0.86), glow), 0.865),
                            (with_alpha(tint("white", 0.25), 0.24 * glow), 1))
    return [
        paint.shadow(Shadow(0, 0.14 * height, 0.22 * height, color=with_alpha(tint("white", 0.15), halo))),
        paint.fill(body),
        paint.layer(paint.fill(light), blend_mode="screen", clip=True),
        vignette(0.5, 0.5, 0.474, (0.55, "#04091400"), (1, (0.015, 0.035, 0.08, 0.34))),
        edge(with_alpha(tint("black", 0.55), 0.6), width=2),
        edge(with_alpha(tint("black", 0.64), 0.315), 0, 0.06 * height, 0.12 * height),
        raised(0.85, 0.6, (0.82, 0.94, 1, 0.85), (0.015, 0.035, 0.09, 0.72), azimuth=245),
    ]


def pill(words, finish, ground):
    """A label on a pill, each letter over a hard shadow in the pill's own colour, darkened."""
    return row(text(words, classes="label", text_shadow=Shadow(0, 1.2, color=with_alpha(ground, 0.5))),
               classes="centred", width=158, height=42, border_radius=21, paint=finish)


# Cover read as light: all of it where the cover is ``center``, easing to none ``reach`` to either side of that.
CONTOUR = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let peak = max(0.0, 1.0 - abs(sample(input0, uv).a - params.center) / params.reach);
    let alpha = params.color.a * peak * peak * (3.0 - 2.0 * peak);
    return vec4<f32>(params.color.rgb * alpha, alpha);
}
"""


def satin(color, y, blur, center, reach):
    """A band of light that follows the outline inside it, as on satin, moved down by ``y``."""
    room = 3 * blur  # so that the softened outline comes to nothing before the drawing ends

    def step(graphics, placed):
        _, _, width, height = placed.bounds
        cover = Graphics(width + 2 * room, height + 2 * room)
        cover.no_stroke()
        cover.fill("white")
        cover.translate(room, room + y)
        cover.path(placed.outline)
        band = shader(CONTOUR, filters.blur(cover, blur), color=color, center=center, reach=reach)
        with graphics.layer(clip=placed.outline):
            graphics.image(band, -room, -room, cover.width, cover.height)

    return step


def gel_pill(words, color):
    return pill(words, [*gel(color, 42), lens(0.028, 0.045, 0.48, 0.9, 0.92)], mix(color, "black", 0.7, space="srgb"))


def flat_pill(words):
    """The pill as style sheets drew it: one ramp, a glow along its foot, a white highlight and a grey-blue rim."""
    body = linear_gradient("#1c5b9bd1", ("#6cbfffe6", 0.9), "#7ecbff")
    glow = linear_gradient(("#b0e5ff00", 0.55), ("#b0e5ffd9", 0.905))
    # The four sides of the rim meet half way round each end, where the outline runs at 45 degrees.
    rim = conic_gradient(("#8ba2c1", "157deg"), ("#5890bf", "157deg"), ("#5890bf", "180deg"), ("#4f93ca", "180deg"),
                         ("#4f93ca", "337deg"), ("#768fa5", "337deg"), start="-78.5deg")
    return pill(words, [
        below("#428cf080", 10, 16),
        paint.fill(body),
        paint.layer(paint.fill(glow, lambda width, height: Path.rounded_rect(2, 23.1, width - 4, 16.9, 8.45)),
                    blend_mode="screen"),
        paint.stroke(rim, 1.5),
        lens(0.05, 0.04, 0.52, 0.72, 1),
    ], (0.043, 0.139, 0.237))


# The page.


def wordmark():
    """The name as an element whose outline is its letters, so that chrome, bevel and keyline follow each of them."""
    word = layout("MILLENNIUM", font_family="Helvetica Neue, Arial", font_size=54, font_weight=700, letter_spacing=3,
                  text_box_trim="trim-both", text_box_edge="cap alphabetic")
    letters = word.outline()
    # A function's path stands where it was set; a path by itself would be stretched over the box.
    return box(width=word.width, height=word.height, border_shape=lambda width, height: letters, paint=[
        paint.shadow(Shadow(0, 3, 2.5, color="#000000e6")),
        metal(0.58),
        raised(1.5, 0.7, (1, 1, 1, 0.9), (0.02, 0.04, 0.08, 0.9)),
        paint.stroke((0.01, 0.025, 0.05, 0.9), 0.65, alignment="outside"),
    ])


def nameplate():
    """The name on smoked glass, with three glints on the metal lip of the glass."""
    return box(
        row(wordmark(), classes="centred", height=96, padding=(0, 34), border_radius=10,
            paint=[*GLASS, metal(0.30, rim=2.5)]),
        box(classes="glint", width=24, height=24, left=-12, top=36),
        box(classes="glint", width=18, height=18, right=-9, top=39, rotate="18deg", opacity=0.9),
        box(classes="glint", width=13, height=13, right=110, top=-6, rotate="12deg", opacity=0.85),
        classes="rises", position="relative", align_self="center",
    )


def specimen(shown, caption):
    return box(shown, text(caption, classes="caption"), align_items="center", gap=6)


def orb():
    """A ball of gel on a rim of metal, with a band of satin light along the inside of its foot."""
    return box(width=84, height=84, border_radius=42, paint=[
        *gel(AZURE, 84, glow=0.95), metal(0.28, rim=1.25), lens(0.16, 0.045, 0.50, 0.9, 0.92),
        satin((0.85, 0.95, 1, 0.18), y=-3.36, blur=5.88, center=0.48, reach=0.15),
    ])


def window_key(mark, finish, color="#101a25"):
    return row(text(mark, font_size=10, color=color), classes="centred", width=14, height=13, border_radius=2,
               paint=[*finish, paint.stroke((0.07, 0.12, 0.19, 0.8), 0.7)])


def title_bar():
    steel = [metal(0.22, haze=0.48), raised(0.75, 0.4, "#ffffffa6", "#00000073")]
    return row(
        text("SIGILNET 2000 — hyperportal v4.2", letter_spacing=0.4, color="#172431",
             text_shadow=Shadow(0, 0.65, color="#ffffffa6"), flex_grow=1),
        window_key("−", steel), window_key("□", steel), window_key("×", gel(RUBY, 13, halo=0), "white"),
        classes="bar", height=34, padding=(0, 12), gap=5, **BRUSHED,
        paint=[paint.box, raised(1.5, 0.7, (1, 1, 1, 0.85), (0.04, 0.08, 0.13, 0.8))],
    )


def footer():
    key = row(text("ENTER SITE >>", font_size=13, letter_spacing=0.5, color="#091420"), classes="centred",
              width=150, height=34, border_radius=4, paint=[
                  paint.shadow(Shadow(0, 6, 10, color="#00000073")),
                  metal(0.25, haze=0.52),
                  raised(2.2, 1.25, "#ffffff80", "#000000a6"),
                  paint.stroke("#10141a", alignment="outside"),
              ])
    return row(
        orb(),
        box(text("now streaming @ 56k", letter_spacing=0.6, color="#c8d6ee"),
            text("© 2000 sigilnet industries — best viewed at 800×600", classes="note"),
            margin=(0, 0, 4, 14), gap=3, flex_grow=1),
        box(key, text("[ no frames · spacer.gif free ]", classes="note"), align_items="flex-end", gap=5,
            margin_bottom=2),
        classes="fades", align_items="flex-end",
    )


def page():
    """What stands between the two bars: the name, its line, the pills, the pair to compare and the footer."""
    return box(
        box(flex_grow=0.55),
        nameplate(),
        text("· t h e   f u t u r e   i s   c h r o m e ·", font_size=14, letter_spacing=2.5, color="#7fd0ff",
             align_self="center", margin_top=12, classes="fades", transition="opacity 400ms quad-out", filter=[
                 partial(filters.glow, radius=4, color="#fffffff2"),
                 partial(filters.glow, radius=14, color=(0.36, 0.80, 1, 0.9)),
             ]),
        row(gel_pill("ENTER  PORTAL", BLUE), gel_pill("HOT  LINKS", RED), gel_pill("GUESTBOOK", GREEN),
            classes="rises", starting_style=dict(opacity=0, translate_y=12), justify_content="center", gap=22,
            margin_top=18),
        row(specimen(flat_pill("AQUA  2000"), "CLASSIC AQUA"), specimen(gel_pill("AQUA  2000", BLUE), "OPTICAL GEL"),
            classes="fades", align_self="center", gap=38, margin_top=16, padding=(12, 24), border_radius=8,
            paint=GLASS),
        box(flex_grow=1),
        box(classes="fades", height=2, margin=(0, 4, 10),
            background=linear_gradient(("#8f969d", 0.5), ("white", 0.5))),
        footer(),
        flex_grow=1, padding=(12, 28),
    )


def status_bar(time):
    return row(
        kit.ticker(text(NEWS, font_size=11, letter_spacing=1, color="#39424c", flex_shrink=0),
                   scrolled=SPEED * time, gap=40, flex_grow=1, width=0),
        text("56K", font_size=10, letter_spacing=1, color="#6a737d"),
        classes="bar", height=22, padding=(0, 1, 0, 10), gap=16,
        box_shadow=Shadow(0, 1, color="white", inset=True), **BRUSHED,
    )


def ground():
    """The window's own ground, midnight blue under fine slanted lines and darker toward its edges, and its shadow."""
    lines = fills.stripes((with_alpha("#6e8cd8", 0.10), 1), ("transparent", 4), angle="135deg")
    return box(classes="window", box_shadow=Shadow(0, 7, 18, color="#00000061"),
               background=linear_gradient("#16204a", ("#0b1030", "307px"), ("#050817", "640px")), paint=[
        paint.box,
        paint.layer(paint.fill(lines), blend_mode="plus-lighter"),
        vignette(0.5, 0.42, 0.51, (0, (0.36, 0.52, 0.92, 0.16)), (0.55, "#00000000"), (1, "#00000073")),
    ])


@sketch(size=(900, 640), pixel_ratio=2, capture_at=6, tags=("Materials/Compositing", "Interfaces/Desktop"))
class Y2kChrome:
    def setup(self):
        self.ground, self.title_bar, self.page = ground(), title_bar(), page()

    def draw(self):
        return box(
            self.ground,
            box(self.title_bar, self.page, status_bar(self.context.clock.time), classes="window",
                stroke="#70777e"),
            stylesheet=STYLESHEET, **BRUSHED,
        )
