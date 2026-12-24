"""Lain's NAVI late at night: the windows of a Copland OS desktop behind the curved glass of a tube in a dark room.

A terminal scrolls the listing of a program a line at a time while a
command is typed under it, beside a map of the Wired and a mail that should
not have come. The cursor goes between them at the pace of someone
thinking. A dialog opens onto the Wired and fills its bar, PRESENT DAY,
PRESENT TIME stand in the layers, a face comes up behind voices in
Japanese, and a notice says that a mail has come. After 26 seconds the
desktop is as it was, and the evening begins again.

What stands still is one picture, which blooms where it is bright and
carries the grain of the signal. What moves lies over it, and over both lie
the stripes and scan lines of the tube, bowed as its face is, and the glass.

Beside this file, `content.json` holds every word on the screen, the nodes
of the Wired and where the cursor is when.

EDIT THESE FIRST
  lain_navi/content.json: every word, and when it is there. `voices` come through the layers, from `start` to `end`.
  DIALOG, FACE, NOTICE: when each of the three is there, in seconds of the evening.
  EVERY_LINE: how long the listing rests on a line.
  SCREEN, CORNER: the face of the tube inside its bezel, and how round its corners are.
  GUNS, GRAIN: how far the light of a gun strays to its sides, in units, and how noisy the signal is.
"""

import json
from functools import partial
from math import radians, sin
from pathlib import Path

from sigil import motion, shapes, sketch
from sigil.compositor import shader
from sigil.elements import box, canvas, row, rule, text, var
from sigil.signals import computed, signal

CONTENT = json.loads((Path(__file__).with_suffix("") / "content.json").read_text(encoding="utf-8"))

WIDTH, HEIGHT = 1016, 720
SCREEN, CORNER = (40, 34, 936, 648), 38  # left, top, width and height
EVENING = 26  # seconds, and the rest of these are in seconds of it
DIALOG, FACE, NOTICE = (6.4, 12.6), (13.6, 20.2), (19.0, 23.6)
LINE, EVERY_LINE = 19, 0.42
GUNS, GRAIN = 0.9, 0.03
EYE = "#2a3f6e"

STYLESHEET = [
    # workaround: Avenir Next Condensed is set in its italic at a weight of 400, so its medium stands for its regular.
    rule(":root", background="#050818", color="#d2e2ea", font_size=14, font_weight=500, letter_spacing=0.6,
         font_family="Avenir Next Condensed, Hiragino Sans, sans-serif", variables=dict(
             dim="#8ea6b8", phosphor="#5fe0b0", wired="#9cc4ff", edge="#a8c8dc8c", chrome_ink="#0c1626")),
    rule(".layer", position="absolute", inset=0),
    rule(".window", position="absolute", background="#14223a9e", stroke=var("edge")),
    rule(".chrome", height=20, padding=(0, 6, 0, 8), align_items="center", background="#c4d4e0e6", font_size=12,
         font_weight=600, letter_spacing=1.8, color=var("chrome_ink")),
    rule(".button", width=10, height=10, margin_left=4, stroke=var("chrome_ink")),
    rule(".pane", position="relative", flex_grow=1, padding=10, gap=3),
    rule(".mono", font_size=13, font_weight=300, letter_spacing=0, color=var("phosphor"),
         font_family="JetBrains Mono, JetBrainsMono Nerd Font, Andale Mono, Menlo, monospace"),
    rule(".menu", font_size=13, letter_spacing=1.2),
    rule(".label", font_size=11, letter_spacing=1.4, color=var("dim")),
    rule(".japanese", font_weight=300, font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, sans-serif"),
    rule(".prose", position="absolute", font_family="Hiragino Mincho ProN, YuMincho, serif", font_size=30,
         font_weight=300, letter_spacing=2, color="#1a2442"),
    rule(".lockup", font_family="Times New Roman, Times, serif", font_style="italic", font_weight=700,
         color="#2c3d5c"),
    rule(".announce", font_weight=200, letter_spacing=22, color=var("wired")),
    rule(".whisper", font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, sans-serif", font_weight=300,
         letter_spacing=4, color=var("wired")),
    rule(".lyric", font_family="Times New Roman, Times, serif", font_weight=400, letter_spacing=1, color="#b6c4d0"),
]

# The tube.

BRIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let color = sample(input0, uv).rgb;
    return vec4<f32>(color * smoothstep(0.42, 0.72, max(color.r, max(color.g, color.b))), 1.0);
}
"""

# What is lit spills over, seen here near, further and far: red goes furthest and blue least.
HALO = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let near = sample(input0, uv).rgb * vec3<f32>(0.34, 0.40, 0.55);
    let further = sample(input1, uv).rgb * vec3<f32>(0.30, 0.40, 0.30);
    let far = sample(input2, uv).rgb * vec3<f32>(0.36, 0.20, 0.15);
    return vec4<f32>(0.42 * (near + further + far), 1.0);
}
"""

# Two fifths of what a gun draws strays to its two sides, evenly from green's, but more to the left from red's and to
# the right from blue's, so that an edge is a little soft and carries a trace of colour. Every point is a little off.
BEAM = """
fn lit(uv: vec2<f32>) -> vec3<f32> {
    return min(sample(input0, uv).rgb + sample(input1, uv).rgb, vec3<f32>(1.0));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let aside = vec2<f32>(params.guns * frame.pixel_ratio / frame.resolution.x, 0.0);
    let before = lit(uv - aside);
    let after = lit(uv + aside);
    let strayed = mix(lit(uv), (before + after) / 2.0, 0.4) + vec3<f32>(0.1, 0.0, -0.1) * (after - before);
    let point = floor(uv * frame.resolution / frame.pixel_ratio);
    let grain = fract(sin(dot(point, vec2<f32>(12.9898, 78.233))) * 43758.5453) - 0.5;
    return vec4<f32>(clamp(strayed + params.grain * grain, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# Red, green and blue stripes side by side, dark between scan lines, all read where the curved face puts them.
MASK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let middle = params.screen.xy + params.screen.zw / 2.0;
    let face = (uv * frame.resolution / frame.pixel_ratio - middle) / (params.screen.zw / 2.0);
    let seen = (face * (1.0 + 0.06 * dot(face, face)) + 1.0) * params.screen.zw / 2.0;
    let line = 1.0 - 0.30 * smoothstep(0.35, 1.0, abs(fract(seen.y / 3.0) * 2.0 - 1.0));
    let stripe = (seen.x + params.screen.x) / 3.0 - vec3<f32>(1.0, 3.0, 5.0) / 6.0;
    let grille = 0.84 + 0.16 * cos(6.2832 * stripe);
    let falloff = 1.0 - 0.55 * smoothstep(0.45, 1.35, length(face * vec2<f32>(0.92, 1.0)));
    return vec4<f32>(grille * line * falloff, 1.0);
}
"""

# The bezel, and on the face what a dark room gives back: a lamp, a window's blinds, and whoever sits before it.
GLASS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.pixel_ratio;
    let size = params.screen.zw;
    let share = (at - params.screen.xy) / size;
    let past = abs(at - params.screen.xy - size / 2.0) - size / 2.0 + params.corner;
    let edge = length(max(past, vec2<f32>(0.0))) + min(max(past.x, past.y), 0.0) - params.corner;
    if edge > 0.0 {
        let lip = 0.16 * exp(-edge / 2.5) + 0.03 * exp(-edge / 14.0);
        let lit = 0.025 * (1.0 - smoothstep(0.0, size.y + 2.0 * params.screen.y, at.y));
        return vec4<f32>(vec3<f32>(0.050, 0.052, 0.062) + lit + lip, 1.0);
    }
    let rim = 0.8 * smoothstep(-30.0, 0.0, edge);
    let head = length((share - vec2<f32>(0.53, 0.70)) * size / vec2<f32>(108.0, 128.0));
    let shoulders = length((share - vec2<f32>(0.53, 1.10)) * size / vec2<f32>(330.0, 190.0));
    let viewer = max(1.0 - smoothstep(0.80, 1.15, head), 1.0 - smoothstep(0.80, 1.10, shoulders));
    let sheen = (share * 2.0 - 1.0 - vec2<f32>(-0.55, -0.75)) * vec2<f32>(0.9, 2.4);
    let blinds = step(0.5, fract(46.0 * share.y))
        * smoothstep(0.70, 0.74, share.x) * (1.0 - smoothstep(0.88, 0.92, share.x))
        * smoothstep(0.05, 0.10, share.y) * (1.0 - smoothstep(0.38, 0.46, share.y));
    let light = (0.10 * exp(-2.2 * dot(sheen, sheen)) + 0.022 * blinds) * (1.0 - 0.8 * viewer) * (1.0 - rim);
    let dark = max(rim, 0.30 * viewer);
    return vec4<f32>(vec3<f32>(0.78, 0.86, 1.0) * light, light + dark * (1.0 - light));
}
"""


def tube(drawing):
    bright = shader(BRIGHT, drawing)
    halo = shader(HALO, *(bright.blurred(reach) for reach in (1.6, 3.5, 5.7)))
    return shader(BEAM, drawing, halo, guns=GUNS, grain=GRAIN)


def glow(color, reach):
    return f"drop-shadow(0 0 {reach}px {color})"


# The desktop, which stands still.


def at(left, top, width, height, *shown, **declared):
    return box(*shown, position="absolute", left=left, top=top, width=width, height=height, **declared)


def window(title, left, top, width, height, *shown):
    """A strip of steel with a title and two buttons over a pane of cool glass."""
    return box(row(text(title, flex_grow=1), box(classes="button"), box(classes="button"), classes="chrome"),
               box(*shown, classes="pane"),
               classes="window", left=left, top=top, width=width, height=height)


def eye(graphics):
    """The Copland eye: two lids, four satellites and a stem, on a pedestal of light."""
    x, y, radius = 740, 470, 104
    graphics.no_fill()
    graphics.stroke(EYE)
    graphics.stroke_width(14)
    graphics.arc(x + 0.62 * radius, y, radius / 2, 0.78 * radius, radians(-90), radians(90))
    graphics.arc(x - 0.62 * radius, y, radius / 2, 0.78 * radius, radians(90), radians(270))
    graphics.line(x, y + 0.95 * radius, x, y + 1.5 * radius)
    graphics.no_stroke()
    graphics.fill(EYE)
    for across in (-0.92, 0.92):
        for down in (-0.92, 0.92):
            graphics.circle(x + across * radius, y + down * radius, 0.15 * radius)


def wallpaper():
    return box(
        at(*SCREEN, background=[f"repeating-linear-gradient({way}, #1a2a5259 0 1px, transparent 0 40px)"
                                for way in ("to right", "to bottom")]),
        box((text(line, classes="prose", left=20 + 26 * sin(1.7 * index), top=54 + 44 * index)
             for index, line in enumerate(CONTENT["prose"])), classes="layer", blur=0.8),
        box(at(593, 323, 294, 294, background="radial-gradient(closest-side, #1c2c5acc, #1c2c5a00)"),
            canvas(eye, classes="layer"), classes="layer", blur=5),
        at(590, 590, 340, 70, text("Copland OS Enterprise", font_size=30),
           text("Produced By Tachibana Lab", font_size=13, letter_spacing=0.8), classes="lockup",
           align_items="flex-end"),
        classes="layer", background="radial-gradient(closest-side at 56% 44%, #0d1638, #070b22 87%, #03040e 145%)",
    )


def menu_bar():
    return row(map(text, CONTENT["menu"]), box(flex_grow=1), text("Layer:07", classes="label"), text("23:42"),
               classes="menu", position="absolute", left=40, top=38, width=936, height=22, padding=(0, 48), gap=22,
               align_items="center", background="#9fb3c429")


def icons():
    return at(58, 84, 56, 300, gap=22, align_items="center", *(
        box(box(width=30, height=30, background="#9fb3c41f", stroke=var("edge")), text(name, classes="label"),
            gap=5, align_items="center") for name in CONTENT["icons"]))


def wired():
    """The Wired as the NAVI draws it: named nodes, each hung a little under the end of its links."""
    nodes, links = CONTENT["wired"]["nodes"], CONTENT["wired"]["links"]

    def wires(graphics):
        graphics.stroke("#7fa8d880")
        graphics.lines([(*nodes[start][1:], *nodes[end][1:]) for start, end in links])

    return window("Wired / Protocol 7 — node map", 530, 80, 410, 250, canvas(wires, classes="layer"), (
        row(box(width=8, height=8, border_radius=4, background=var("wired")), text(name, classes="label"),
            position="absolute", left=x - 4, top=y - 4, gap=6, align_items="center") for name, x, y in nodes))


def mail():
    return window("mail — 1 of 1", 470, 356, 440, 226,
                  (text(line, classes="label") for line in CONTENT["mail"]["header"]), box(height=10),
                  (text(line, classes="japanese", font_size=17) for line in CONTENT["mail"]["body"]))


def desktop():
    return box(wallpaper(), menu_bar(), icons(), window("NAVI :: Layer 04 — gcc -S _3D.c", 128, 84, 420, 424),
               wired(), mail(), classes="layer", filter=tube)


# What moves, each a function of the evening's time.


def shown(evening, span, rise, fall, low=0, high=1):
    """From ``low`` up to ``high`` as a span of the evening begins, and down again once it is over."""
    start, end = span
    return computed(lambda: motion.lerp(low, high, motion.envelope(
        evening() - start, end - start, attack=rise, release=fall, easing="sine-in-out")))


def listing(line):
    """The listing twice over behind the terminal's pane, so that it goes round without a seam."""
    return at(
        140, 116, 400, 350,
        text("\n".join(CONTENT["listing"] * 2), classes="mono", width=720, line_height=f"{LINE}px",
             filter=glow("#5fe0b080", 3), translate_y=computed(lambda: -LINE * line())),
        overflow="hidden")


def prompt(evening):
    command = CONTENT["command"]
    typed = computed(lambda: command["words"][:max(0, int((evening() - command["at"]) * command["per_second"]))])
    return row(text("lain@navi ~ %", color=var("dim"), margin_right=8), text(typed),
               box(width=7, height=14, background=var("phosphor"),
                   opacity=computed(lambda: motion.square(evening(), 0, 1, period=1.06))),
               classes="mono", position="absolute", left=140, top=474, align_items="center")


def voice(evening, words, start, end, x, y, size, role):
    """What the Wired says through the layers, centred on a point."""
    return at(x - WIDTH / 2, y - HEIGHT / 2, WIDTH, HEIGHT, text(words, classes=role, font_size=size),
              align_items="center", justify_content="center", filter=glow("#6f9cff8c", 9),
              opacity=shown(evening, (start, end), 1.6, 1.8, high=0.8))


def face(evening):
    """A face too large and too faint, whose signal wavers about twice a second."""
    socket = dict(background="#02040cb3", border_shape=shapes.ellipse())
    present = shown(evening, FACE, 2.2, 2.4, high=0.9)
    return at(
        170, 120, 340, 440,
        at(61, 22, 218, 312, background="radial-gradient(closest-side, #8fb0f08c, #6d8fd838 70%, #6d8fd800)"),
        at(80, 172, 84, 30, **socket), at(176, 172, 84, 30, **socket),
        (at(x - 8, 179, 16, 16, border_radius=8, background="#b8dcff") for x in (122, 218)),
        at(136, 318, 68, 4, background="#02040c99"),
        blur=4, opacity=computed(
            lambda: present() * motion.noise(evening(), 0.68, 1, frequency=2, seed=7, num_octaves=2)),
    )


def dialog(evening):
    """The dialog zooms open, fills its bar while the connection is made, and closes."""
    start, end = DIALOG
    bar = dict(position="absolute", left=10, top=118, width=400, height=8)
    return at(
        300, 250, 420, 150,
        box(window("Wired — Protocol 7", 0, 0, 420, 150, text("接続しています", classes="japanese", font_size=18),
                   text("CONNECTING TO THE WIRED", classes="label")),
            box(stroke=var("edge"), **bar), classes="layer", filter=glow("#8fb8e04d", 10)),
        box(background=var("wired"), transform_origin="left", **bar, scale_x=computed(
            lambda: motion.tween(evening(), 0, 1, end - start - 1.5, delay=start + 0.6, easing="sine-in-out"))),
        opacity=shown(evening, DIALOG, 0.45, 0.4), scale=shown(evening, DIALOG, 0.45, 0.4, low=0.88),
    )


def notice(evening):
    return at(726, 60, 236, 70,
              window("NAVI", 0, 0, 236, 70, text("新着メール 1通 — 1 new message", classes="japanese", font_size=13)),
              filter=glow("#8fb8e04d", 8), opacity=shown(evening, NOTICE, 0.4, 0.4),
              scale=shown(evening, NOTICE, 0.4, 0.4, low=0.9))


def cursor(evening):
    """An arrow whose tip goes from one stop to the next, at rest at each."""
    place = motion.keyframes(CONTENT["cursor"], partial(motion.smoothstep, 0, 1))
    arrow = shapes.polygon([(0, 0), (0, 17), (4.5, 13.2), (7.6, 20), (10.2, 18.9), (7.2, 12.3), (12.4, 12.3)])
    return at(0, 0, 12.4, 20, border_shape=arrow, background="#f2f7ff", stroke="#050818",
              filter=glow("#bcd8ff99", 4), translate_x=computed(lambda: place(evening())[0]),
              translate_y=computed(lambda: place(evening())[1]))


def hum(evening):
    """A band of light that rolls down the face four times an evening."""
    return at(40, -160, 936, 160, background="linear-gradient(#bfd8ff00, #bfd8ff0d 70%, #bfd8ff00)",
              translate_y=computed(lambda: (HEIGHT + 160) * motion.loop(evening(), EVENING / 4)))


def glass():
    """The mask multiplied over all of it, the glass and its bezel, and in the bezel a name and a lamp."""
    return [
        box(classes="layer", background=shader(MASK, screen=SCREEN), mix_blend_mode="multiply"),
        box(classes="layer", background=shader(GLASS, screen=SCREEN, corner=CORNER)),
        row(text("NAVI", classes="label", letter_spacing=6, color="#3a404c"),
            at(930, 16, 6, 6, border_radius=3, background="#6dffa8", filter=glow("#3dff90cc", 4)),
            position="absolute", inset="682px 0 0", align_items="center", justify_content="center"),
    ]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=11, tags=("Interfaces/Film",))
class LainNavi:
    def setup(self):
        self.evening, self.line = signal(0.0), signal(0)
        evening = self.evening
        return box(
            desktop(), listing(self.line), prompt(evening), (voice(evening, **said) for said in CONTENT["voices"]),
            face(evening), dialog(evening), notice(evening), cursor(evening), hum(evening), glass(),
            stylesheet=STYLESHEET,
        )

    def update(self):
        time = self.context.clock.time
        self.evening.set(time % EVENING)
        self.line.set(int(time / EVERY_LINE) % len(CONTENT["listing"]))
