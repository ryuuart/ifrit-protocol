"""Coloured translucent plastic: a tinted shell with its works behind it, lit from behind and through its own edge.

The dye is in the plastic, so how deep the colour is goes by how much of the
plastic the light has come through: pale where the wall is thin, saturated
where it is thick, and never merely darker. The wall is thickest to the eye
where the shell turns away at its shoulder.

The inside is frosted. What touches it is sharp, what stands off from it is
blurred, by as much as it stands off. The outside is polished, so the marks
of the window on it are small and hard. That is the whole look: hard light
over soft shapes.

Light that got into the wall runs along it and leaves at the rim, so the
edge is the brightest line of the thing.
"""

from functools import cache
from math import cos, sin, tau

import numpy as np

import sigil
from sigil import Graphics, Path
from sigil.elements import Shadow, rule

from interface_gloss.controls import Dress, slip
from interface_gloss.lights import laid, stands

DYE = "#ff8a2a"
WORKS, BOARD, TRACE, CHIP, STEEL = "#fffaf0", "#5aa87c", "#d9c25a", "#24262a", "#b9bdc2"
FAR, NEAR = 8.0, 1.3                            # how far the board stands off from the shell, and the ribs, as the blur of each
WIDTH, HEIGHT = 400, 480
CORNERS = 66.0, 168.0, 66.0, 66.0               # one shoulder is fat
TYPE = dict(font_family="Arial Rounded MT Bold, Arial Rounded, SF Pro Rounded", font_size=15.5, line_height=1.2, color="#4a1c04")


def board(pen: Graphics):
    """What stands furthest off: the board with its traces and its chips, and the cone of the speaker."""
    pen.no_stroke()
    pen.fill(BOARD)
    # It has a corner taken out of it for the speaker.
    pen.path(Path.polygon([(30, 60), (226, 60), (226, 206), (346, 206), (346, 424), (30, 424)]))
    pen.no_fill()
    pen.stroke(TRACE)
    pen.stroke_width(3)
    for place in range(9):
        start = 52 + 22 * place
        pen.path(Path.polygon([(start, 70), (start, 150 + 9 * place), (start + 30 - 5 * place, 190 + 9 * place), (start + 30 - 5 * place, 350)], closed=False))
    pen.no_stroke()
    for x, y, w, h in (60, 96, 74, 74), (166, 88, 46, 62), (150, 210, 88, 40), (62, 262, 60, 60), (238, 330, 84, 56):
        pen.fill(CHIP)
        pen.rect(x, y, w, h, 3)
        pen.fill("#e7e7e4")
        for leg in np.arange(x + 5, x + w - 4, 9):
            pen.rect(leg, y - 5, 4, 5)
            pen.rect(leg, y + h, 4, 5)
    for radius, color in (62, "#6d7075"), (52, "#1c1d20"), (40, "#33353a"), (17, "#7b7f85"):
        pen.fill(color)
        pen.circle(312, 128, radius)


def ribs(pen: Graphics):
    """What is moulded on the shell's own inside: ribs that stiffen it, and the posts its screws go into."""
    pen.no_fill()
    pen.stroke("#7d4a22")
    for place, y in enumerate(range(24, 470, 17)):
        pen.stroke_width(2.4)
        pen.line(14, y, 26 + 5 * (place % 2), y)
        pen.line(374 - 5 * (place % 2), y, 386, y)
    pen.stroke_width(4)
    pen.line(284, 206, 284, 470)
    pen.no_stroke()
    for x, y in (44, 42), (44, 438), (356, 438), (262, 40):
        pen.fill("#8a5a34")
        pen.circle(x, y, 15)
        pen.fill(STEEL)
        pen.circle(x, y, 10)
        pen.fill("#4a4d52")
        with pen.state():
            pen.translate(x, y)
            pen.rotate(0.05 * x)
            pen.rect(-8, -1.3, 16, 2.6)
            pen.rect(-1.3, -8, 2.6, 16)


@cache
def works(off: bool):
    """The works as a picture: as they are seen through the frosted wall, or, not ``off``, as if they touched it."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.fill(WORKS)
    pen.rect(0, 0, WIDTH, HEIGHT)
    for part, blur in (board, FAR), (ribs, NEAR):
        with pen.layer(blur=blur if off else 0.4):
            part(pen)
    return sigil.render_cpu(pen.finish(), WIDTH, HEIGHT)


SEEN = """
// The works behind a place of the shell: `input0` stands off from the frosted wall, and `input1` lies on it.
fn works(at: vec2<f32>, touching: f32) -> vec3<f32> {
    let there = clamp(at / params.whole, vec2(0.0), vec2(1.0));
    let seen = mix(sample(input0, there).rgb, sample(input1, there).rgb, touching);
    // The frost scatters light of its own over what stands off, which is why the works are only shades until they touch.
    return mix(seen, vec3(1.0, 0.98, 0.94), mix(0.60, 0.34, touching));
}
fn dyed(behind: vec3<f32>, path: f32) -> vec3<f32> { return behind * pow(params.dye.rgb, vec3(path)); }
"""

HOUSING = SEEN + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    // The wall turns away over a shoulder as wide as this, and there one looks along it.
    let shoulder = 34.0;
    let turned = 1.0 - clamp(e.away / shoulder, 0.0, 1.0);
    let leans = turned * turned * 0.96;
    let up = sqrt(1.0 - leans * leans);
    let path = 0.52 + 0.34 / max(up, 0.20) - 0.22 * (p.y / params.box.y);      // and a lamp stands low behind it
    // Seen through the shoulder everything behind is drawn in toward the middle.
    let behind = works(p - e.out * 16.0 * leans, 0.0) * mix(1.0, 0.93, leans);
    var color = dyed(behind * 1.03, path);
    // Light that ran along the wall leaves by the rim, and it has the dye's colour, thinned by white.
    color = mix(color, mix(params.dye.rgb, vec3(1.0, 0.95, 0.82), 0.62), 0.85 * exp(-e.away / 2.6));
    color *= 1.0 - 0.45 * smoothstep(1.4, 0.2, e.away);
    // The window, over the left shoulder: a hard-edged patch, where the shell leans toward it by about half.
    let toward = vec2(-0.44, -0.90);
    let faces = dot(e.out, toward);
    let patch_ = smoothstep(0.80, 0.86, faces) * smoothstep(0.30, 0.34, leans) * smoothstep(0.66, 0.62, leans);
    let bar = smoothstep(0.5, 1.2, abs(e.away - 13.4));
    color = mix(color, vec3(1.0), 0.86 * patch_ * bar);
    // The other light of the room is weak and comes from the floor, along the foot.
    color = mix(color, vec3(1.0, 0.92, 0.8), 0.34 * smoothstep(0.55, 0.95, e.out.y) * smoothstep(0.42, 0.50, leans) * smoothstep(0.80, 0.72, leans));
    // Its shadow is lit through: dark near by, and coloured further off.
    let low = boxed(p - vec2(3.0, 16.0), params.box, params.corners).away;
    let dark = ink(vec3(0.03, 0.02, 0.0), 0.30 * shaded(low, 26.0));
    let stained = ink(params.dye.rgb * vec3(0.95, 0.55, 0.3), mix(0.24, 0.50, params.awake) * shaded(low - 4.0, 44.0));
    return over(ink(color, within(e.away)), over(dark, stained));
}
"""

# A key is a thicker lens of the same plastic. There is air between it and the works; held down it shuts the air out, and what is
# behind it comes up sharp and dark, as print does under a wet finger.
LENS = SEEN + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let thick = 0.5 * min(params.box.x, params.box.y);
    let leans = 1.0 - clamp(e.away / thick, 0.0, 1.0);
    let up = sqrt(max(1.0 - leans * leans, 0.0));
    let down = params.down;
    // The lens draws what is behind it together: it is seen smaller, and the wrong way about at the rim.
    let through = works(params.at + p - e.out * leans * leans * thick * 0.8, down);
    let breath = 0.5 + 0.5 * sin(frame.time * 2.9);
    let bulb = max(params.live * mix(1.0, 0.45 + 0.55 * breath, params.breathes), 0.55 * params.over * (1.0 - down));
    let path = 0.45 + 0.75 * up + 0.10 * down - 0.35 * bulb - 0.4 * params.off;
    let lit = mix(through, vec3(1.0), 0.62 * bulb + 0.55 * params.off) * (1.0 + 0.5 * bulb * up) * (1.0 - 0.08 * down);
    var color = dyed(mix(lit, vec3(1.0), 0.18), path);
    let fall = e.out.y * leans;
    color += params.dye.rgb * vec3(1.0, 0.9, 0.7) * 0.42 * exp((fall - 1.0) * 3.4) * (1.0 - 0.6 * down);
    // The same window, small in a small round, and hard.
    let inset = min(0.30 * thick, 5.0);
    let window = vec2(params.box.x - 2.0 * inset, 0.62 * thick);
    let mark = within(boxed(p - vec2(inset, 0.16 * thick), window, vec4(0.31 * thick)).away) * mix(1.0, 0.66, clamp(p.y / thick, 0.0, 1.0));
    color = mix(color, vec3(1.0), 0.80 * mark * mix(1.0, 0.45, down) * (1.0 - 0.4 * params.off));
    color *= 1.0 - 0.48 * smoothstep(1.7, 0.2, e.away);
    let gap = shaded(boxed(p - vec2(0.0, 1.0 + 1.5 * (1.0 - down)), params.box, params.corners).away + 1.5, 6.0) * mix(0.55, 0.28, down);
    let ring = smoothstep(4.6, 3.6, -e.away) * params.focus;
    let under = over(ink(vec3(1.0, 0.98, 0.9), 0.92 * ring), ink(params.dye.rgb * vec3(0.42, 0.18, 0.08), gap));
    return over(ink(color, within(e.away)), under);
}
"""

# A slot milled through the shell: at its walls the plastic is cut, and light comes out of the cut.
SLOT = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let shade_ = 0.5 * shaded(-boxed(p - vec2(0.0, 3.0), params.box, params.corners).away, 5.0);
    let run = select(0.0, 1.0, p.x < params.share * params.box.x) * params.fills;
    let body = mix(params.ground.rgb, params.dye.rgb * (0.75 + 0.5 * p.y / params.box.y), run);
    let rim = (within(e.away + 1.8) - within(e.away));
    let edge = mix(params.dye.rgb, vec3(1.0, 0.94, 0.8), 0.55 + 0.35 * e.out.y);
    return over(ink(body * (1.0 - shade_), within(e.away)), ink(mix(edge, vec3(1.0), params.focus), rim * 0.95));
}
"""


def housing(awake):
    return laid(HOUSING, works(True), works(False), margin=64, corners=CORNERS, dye=DYE, whole=(WIDTH, HEIGHT), awake=awake)


def lensed(home, *, corners=None, breathes=1.0, dye=DYE):
    """A key. ``home`` answers where the corner of the shell is, from which the works behind the key are found."""
    def at(placed):
        (x, y), (left, top) = stands(placed), home()
        return x - left, y - top
    return laid(LENS, works(True), works(False), margin=8, corners=corners, dye=dye, whole=(WIDTH, HEIGHT), at=at, breathes=float(breathes))


def slot(ground="#3a1604", corners=None, fills=0.0):
    return laid(SLOT, margin=3, corners=corners, ground=ground, dye=DYE, fills=float(fills))


def marked(role):
    """A tick and a dot, printed on the inside of the lens in white."""
    def step(pen, placed):
        live = float(placed.own.get("live") or 0)
        if live < 0.02:
            return
        width, height = placed.place[2:4]
        with pen.layer(opacity=live):
            if role == "tick":
                pen.no_fill()
                pen.stroke("#571f02")
                pen.stroke_width(3)
                pen.stroke_linecap("round")
                pen.path(Path.polygon([(0.27 * width, 0.52 * height), (0.44 * width, 0.70 * height), (0.76 * width, 0.30 * height)], closed=False))
            else:
                pen.no_stroke()
                pen.fill("#571f02")
                pen.circle(width / 2, height / 2, 0.17 * width)
    return step


def grille(pen: Graphics, x: float, y: float, radius: float):
    """The holes over the speaker, in rings of six more each time, as a drill's table is turned."""
    pen.no_stroke()
    for ring in range(1, int(radius / 9)):
        for hole in range(6 * ring):
            angle = tau * hole / (6 * ring)
            px, py = x + 9 * ring * cos(angle), y + 9 * ring * sin(angle)
            pen.fill("#ffd9a8c0")
            pen.circle(px, py + 1, 2.7)
            pen.fill("#3a1604e0")
            pen.circle(px, py, 2.6)


def dress(home, awake=lambda placed: 1.0) -> Dress:
    return Dress(mark=marked, height=32, knob=(26, 26), box=22, track=(18, 14), finishes={
        "window": [housing(awake)],
        "button": [lensed(home)],
        "tick": [lensed(home, corners=6.0, breathes=0)],
        "choice": [lensed(home, breathes=0)],
        "thumb": [lensed(home, breathes=0)],
        "groove": [slot()],
        "rail": [slot()],
        "scroll": [lensed(home, breathes=0)],
        "progress": [slot(fills=1)],
        "tab": [lensed(home, breathes=0)],
        "field": [slot("#fff7ea", 9.0)],
        "tip": [slip("#fff3df", "#ffd9a8", "#ffb469", 9)],
    })


STYLESHEET = [
    rule(".word", font_size=14.5, text_shadow=Shadow(0, 1, color="#ffd9a890")),
    rule(".off", color="#a8693c"),
    rule(".control", transition="over 0.15s, down 0.08s, live 0.2s"),
]
