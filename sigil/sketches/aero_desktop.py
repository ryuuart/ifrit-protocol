"""A Windows 7 desktop at night: a pane of glass that blurs and tints the aurora behind it.

The wallpaper hangs four curtains of light over a sky of square stars. The
frame of the window and the taskbar are glass: each blurs what lies beneath
it a little, so that shapes still show, lays a sky blue over it and lets a
slanted reflection cross it. Two thin lines, dark outside and light inside,
are the edge of the pane, and a second pair rings the hole its page fills.

The window opens in a fifth of a second and its close button lights up red.
From then on the aurora drifts and the glow round the start button breathes.

EDIT THESE FIRST
  SKY: the colour of the glass.
  BLUR: how much the glass softens what is beneath it.
  AURORA: the curtains, the fine rays in them and the stars.
  window_glass(): the blue, the light at the top, the reflection and the lit corners, a layer at a time.
"""

from math import sin

from sigil import Gradient, motion, sketch
from sigil.color import with_alpha
from sigil.compositor import shader
from sigil.elements import Shadow, Stroke, box, image, linear_gradient, radial_gradient, row, rule, text

SKY = "#74b8fc"
BLUR = "blur(3px)"

FAVORITES = "★ Favorites", "Desktop", "Downloads"
LIBRARIES = "▣ Libraries", "Documents", "Pictures"
FILES = "colorization_formula.txt", "blurdeviation_30.reg", "sky_74B8FC_balances_8_43_49.theme"

# The faces after Arial hold the marks: the arrow, the star and the square.
FACES = "Helvetica, Arial, Lucida Grande, Hiragino Sans, Apple SD Gothic Neo"

STYLESHEET = [
    rule(":root", font_family=FACES, font_size=12, line_height="12px", color="white"),
    rule(".free", position="absolute"),
    rule(".glass", position="absolute", backdrop_filter=BLUR),
    rule(".centred", align_items="center", justify_content="center"),
    rule(".heading", height=22, color="#404040"),
    rule(".place", height=20, padding_left=18, color="#6b6b6b"),
    rule(".file", height=24, padding_left=10, color="#595959"),
]

AURORA = """
fn curtain(across: f32) -> f32 { return exp(-across * across); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let across = 0.62 * uv.x - 0.78 * uv.y;
    let drift = 0.09 * params.time;
    let bend = 0.045 * sin(5.1 * uv.x + 2.0 * drift) + 0.030 * sin(7.3 * uv.y - 1.4 * drift);
    let high = 1.0 - smoothstep(0.10, 0.72, uv.y);

    // The night, with a little teal along the horizon.
    var color = mix(vec3<f32>(0.006, 0.014, 0.042), vec3<f32>(0.014, 0.052, 0.096), uv.y);
    color += vec3<f32>(0.02, 0.10, 0.12) * smoothstep(0.55, 1.05, uv.y);

    // Four curtains, brightest high in the sky: green, violet, teal and green again.
    let green = curtain(8.5 * (across - 0.05 + bend));
    let violet = curtain(7.0 * (across + 0.30 - 0.7 * bend));
    let teal = curtain(11.0 * (across - 0.46 + 1.3 * bend));
    let second = curtain(13.0 * (across - 0.24 - 1.1 * bend));
    let hung = 0.12 + 0.88 * high;
    color += mix(vec3<f32>(0.05, 0.48, 0.24), vec3<f32>(0.07, 0.40, 0.46), uv.x) * green * 0.72 * hung;
    color += vec3<f32>(0.34, 0.24, 0.68) * violet * 0.46 * (0.20 + 0.80 * high);
    color += vec3<f32>(0.06, 0.34, 0.38) * teal * 0.48 * hung;
    color += vec3<f32>(0.10, 0.52, 0.30) * second * 0.42 * hung;

    // Fine rays in the first two, which are what the glass has to soften.
    let rays = 0.5 + 0.5 * sin(150.0 * across + 40.0 * bend + 0.4 * params.time);
    let slower = 0.5 + 0.5 * sin(95.0 * across - 0.25 * params.time + 1.7);
    color += vec3<f32>(0.35, 0.90, 0.65) * pow(rays, 5.0) * green * 0.60 * high;
    color += vec3<f32>(0.55, 0.50, 0.95) * pow(slower, 7.0) * violet * 0.44 * high;

    // One in three hundred squares of three units is a star.
    let square = floor(uv * frame.resolution / frame.pixel_ratio / 3.0);
    var mixed = fract(0.1031 * square.xyx);
    mixed += dot(mixed, mixed.yzx + 33.33);
    let chance = fract((mixed.x + mixed.y) * mixed.z);
    let star = step(0.9967, chance) * (0.22 + 0.78 * fract(91.7 * chance)) * (1.0 - 0.70 * uv.y);
    return vec4<f32>(clamp(color + vec3<f32>(0.80, 0.88, 1.0) * star, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


SHADOW = """
// The distance to a window that stands forty units in from the edges, with round corners, and falls five lower.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let corner = abs((uv - 0.5) * size - vec2<f32>(0.0, 5.0)) - 0.5 * size + 47.0;
    let distance = length(max(corner, vec2<f32>(0.0))) + min(max(corner.x, corner.y), 0.0) - 7.0;
    let dark = 0.55 * exp(-pow(max(distance, 0.0) / 12.0, 1.6)) * smoothstep(-3.0, 3.0, distance);
    return vec4<f32>(0.0, 0.0, 0.0, dark);
}
"""


def white(alpha):
    return with_alpha("white", alpha)


def black(alpha):
    return with_alpha("black", alpha)


# The desktop.


def icon(label, glyph, top):
    return box(
        box(glyph, position="relative", width=44, height=44),
        text(label, font_size=11.5, color=white(0.95), text_shadow=Shadow(blur=3.2, color=black(0.85))),
        classes="free", left=24, top=top, width=92, padding_top=2, gap=6, align_items="center",
    )


def recycle_bin():
    glass = linear_gradient("to right", (0.75, 0.88, 0.97, 0.55), (0.45, 0.62, 0.80, 0.35), (0.75, 0.88, 0.97, 0.55))
    return [
        box(classes="free", inset=(10, 8, 4), border_radius=(3, 3, 6, 6), background=glass,
            stroke=(0.85, 0.93, 1, 0.8)),
        box(classes="free", inset=(6, 5, 32), border_radius=2, background=(0.60, 0.76, 0.90, 0.7),
            stroke=(0.90, 0.96, 1, 0.8)),
    ]


def folder():
    return [
        box(classes="free", inset=(6, 4, 8, 2), border_radius=(2, 2, 3, 3), stroke=(0.45, 0.32, 0.08, 0.7),
            background=linear_gradient("#ffe08c", "#db9e33")),
        box(classes="free", inset=(2, 22, 34, 2), border_radius=(2, 2, 0, 0), background="#edbd57"),
    ]


# The window.


def window_glass():
    """What lies on the blur, the first on top: two lit corners, a slanted reflection, light at the top and the blue."""
    def reflection(width, height):
        return Gradient.linear(0, 0.85 * height, width, 0.15 * height, [
            (0.40, white(0)), (0.52, white(0.20)), (0.66, white(0.03)), (0.78, white(0.12)), (0.88, white(0))])

    corners = [radial_gradient(white(0.35), (white(0), "34px"), shape="circle", at=at)
               for at in ("left top", "right top")]
    light = linear_gradient(((0.62, 0.82, 1, 0.24), 0), ((0.55, 0.78, 1, 0.11), 0.10),
                            ((0.45, 0.72, 0.99, 0.03), 0.30), ((0.45, 0.72, 0.99, 0.07), 1))
    return dict(background=[*corners, reflection, light, with_alpha(SKY, 0.19)],
                background_blend_mode=["normal", "normal", "screen", "normal", "normal"])


def caption_button(width, *glyph, **declared):
    glass = linear_gradient((white(0.28), 0), (white(0.10), 0.45), (white(0.04), 0.50), (white(0.12), 1))
    edge, light = Shadow(spread=1, color=white(0.30), inset=True), Shadow(0, 2, color=white(0.22), inset=True)
    return box(*glyph, classes="centred", position="relative", width=width, height=19, background=glass,
               box_shadow=[edge, light], **declared)


def caption_buttons():
    lit = radial_gradient(((1, 0.769, 0.706, 0.95), 0), ((0.902, 0.431, 0.353, 0.90), "9.9px"),
                          ((0.745, 0.098, 0.078, 0.85), "19.7px"), ((0.60, 0.05, 0.04, 0), "28.2px"),
                          shape="circle", at="50% 42%")
    cross = [box(classes="free", width=11, height=2, border_radius=1, background=white(0.97), rotate=turn)
             for turn in ("45deg", "-45deg")]
    seam = box(width=1, height=19, background=black(0.35))
    return row(
        caption_button(29, box(width=9, height=3, margin_top=8, border_radius=0.5, background=white(0.95)),
                       border_radius=(0, 0, 0, 4)),
        seam,
        caption_button(27, box(width=9, height=9, stroke=white(0.95), stroke_width=1.2)),
        seam,
        caption_button(47, box(classes="free", inset=0, border_radius=(0, 0, 4, 0), background=lit,
                               transition="opacity 100ms quad-out 450ms", starting_style=dict(opacity=0)),
                       cross, border_radius=(0, 0, 4, 0)),
        margin_top=1,
    )


def caption():
    title = text("Aurora Borealis — Aero Glass", font_size=12.5, color="#0d0d0d", flex_grow=1, margin=(8, 0, 0, 6),
                 text_shadow=[Shadow(blur=4.4, color=white(0.9)), Shadow(blur=9, color=white(0.5))])
    mark = box(width=16, height=16, margin_top=8, border_radius=3, stroke=white(0.6),
               background=linear_gradient("#8cccff", "#1a61bf"))
    return row(mark, title, caption_buttons(), classes="free", inset=(0, 8, "auto", 14), align_items="flex-start")


def page():
    def places(heading, *names):
        return box(text(heading, classes="heading"), (text(name, classes="place") for name in names))

    chosen = text("aurora_over_tromso.jpg", height=22, padding=(4, 10), margin_bottom=10, border_radius=2,
                  color="#262626", background=linear_gradient("#dbebfa", "#bdd9f5"), stroke="#85b3e0")
    return box(
        row(text("Organize ▾"), text("Share with ▾"), text("Burn"), height=35, padding=(9, 14), gap=20,
            color="#474747", background=linear_gradient("#eff4fa", "#dde7f2"), border_bottom="1px solid #b5c2d1"),
        row(box(places(*FAVORITES), places(*LIBRARIES), width=151, padding=(13, 0, 0, 12), gap=8,
                background="#f6f8fb", border_right="1px solid #e0e6ed"),
            box(chosen, (text(name, classes="file") for name in FILES), flex_grow=1, padding=(15, 12, 0, 11)),
            flex_grow=1),
        flex_grow=1, background="white",
        stroke=Stroke(white(0.45), alignment="outside"), outline=(1, "solid", black(0.35)), outline_offset=1,
    )


def window():
    opening = dict(transition="scale 220ms quad-out, opacity 180ms quad-out",
                   starting_style=dict(scale=0.96, opacity=0))
    # The shadow is hollow where the window stands, or the glass would show it, and falls lower than the window.
    return [
        image(shader(SHADOW), classes="free", left=110, top=44, width=680, height=520, **opening),
        box(page(), caption(),
            classes="glass", left=150, top=84, width=600, height=440, padding=(31, 9, 9), border_radius=(6, 6, 0, 0),
            **window_glass(), **opening,
            stroke=[Stroke(black(0.65), alignment="outside"), Stroke(white(0.55), alignment="inside")]),
    ]


# The taskbar.


def start_button(glow):
    flag = [box(classes="free", inset=inset, border_radius=1.5, background=color) for inset, color in [
        ((0, 8.5, 7.5, 0), "#e84f38"), ((0, 0, 7.5, 8.5), "#80c23d"),
        ((7.5, 8.5, 0, 0), "#38a1de"), ((7.5, 0, 0, 8.5), "#fabd1a")]]
    halo = radial_gradient((0.35, 0.75, 1, 0.35), (0.35, 0.75, 1, 0), size="closest-side")
    ball = radial_gradient(("#163a5f", 0), ("#0b2340", "15px"), ("#04101e", "21px"), shape="circle", at="50% 42%")
    lens = linear_gradient(white(0.55), white(0.04))
    return box(
        box(classes="free", inset=-8, background=halo, opacity=glow),
        box(box(flag, classes="free", left=9, top=10, width=16, height=14, rotate="-8deg"),
            box(classes="free", inset=(1.5, 4, 17.7), border_radius=(12.2, 12.2, 6.8, 6.8), background=lens),
            classes="free", inset=0, border_radius=17, overflow="hidden", background=ball,
            stroke=(0.55, 0.78, 1, 0.55), stroke_width=1.2),
        position="relative", width=34, height=34,
    )


def taskbar(glow):
    running = box(
        box(width=16, height=13, margin_bottom=1, border_radius=2, background=linear_gradient("#ffde8c", "#e6ab40"),
            stroke=(0.55, 0.40, 0.10, 0.8)),
        classes="centred", width=54, height=32, border_radius=3, stroke=white(0.35),
        background=linear_gradient(white(0.26), white(0.08), white(0.16)),
    )
    # A glint low in the bar: the light goes through grey on its way to the dark at the foot.
    glint = [((1 - share, 1 - share, 1 - share, 0.18 * share), 0.55 + 0.45 * share) for share in (0, 0.25, 0.5, 0.75, 1)]
    light = linear_gradient((white(0.22), 0), (white(0.05), 0.08), *glint)
    return row(
        start_button(glow), running, box(flex_grow=1),
        box(text("4:20 PM", color=white(0.92)), text("11/8/2006", font_size=10, color=white(0.65)),
            align_items="flex-end", align_self="flex-start", margin_top=13, gap=1),
        classes="glass", inset=("auto", 0, 0), height=40, padding=(0, 10, 0, 14), gap=14, align_items="center",
        background=[light, with_alpha(SKY, 0.16), (0.02, 0.05, 0.10, 0.52)],
        box_shadow=Shadow(0, 1, color=white(0.30), inset=True),
    )


@sketch(size=(900, 640), pixel_ratio=2, capture_at=6, tags=("Materials/Compositing", "Interfaces/Desktop"))
class AeroDesktop:
    def setup(self):
        self.icons = icon("Recycle Bin", recycle_bin(), 22), icon("Nightscapes", folder(), 116)
        self.window = window()

    def draw(self):
        time = self.context.clock.time
        # The aurora moves on four times a second and the glow eight times, too little at once to be seen as steps.
        aurora = shader(AURORA, time=motion.hold(time, frequency=4))
        glow = 0.55 + 0.25 * sin(1.4 * motion.hold(time, frequency=8))
        return box(image(aurora, classes="free", inset=0), self.icons, self.window, taskbar(glow),
                   stylesheet=STYLESHEET)
