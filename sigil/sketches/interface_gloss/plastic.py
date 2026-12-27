"""Moulded plastic, coloured right through: nothing is seen in it, and what is seen on it is one lamp and its own round.

The pigment sends back the same colour wherever it is lit, so all there is
to draw is how the surface turns: pale along the top edge where it turns to
the lamp, even over the broad face, dark at the foot. A round that wide has
no sharp mirror in it, only one thin gloss where it turns fastest.

The frame of the window is a picture. It is worked out once, 64 units wide
and as many high, and cut in nine: the corners are laid as they are, the
sides are drawn out along themselves, and so the roll of the title bar is as
high on a wide window as on a narrow one. That was what a processor could
do for every window at every move: copy, and draw out a row of pixels.
"""

from functools import cache
from itertools import product

import numpy as np

from sigil import Path, io
from sigil.color import rgba
from sigil.elements import Shadow, rule
from sigil.fills import region

from interface_gloss.controls import Dress, slip
from interface_gloss.lights import AMBIENT, UPPER_LEFT, laid

BLUE, PALE, CREAM, WHITE = "#1f5fe0", "#7f9ddf", "#ece8d8", "#fdfdfb"
GREEN, RED, OLIVE, WARM = "#3fb83a", "#e2502c", "#5a8f2c", "#f5a52a"
COOL, LINE = "#8fb6ee", "#1d3f78"
TYPE = dict(font_family="Tahoma, Verdana", font_size=16, line_height=1.2, color="#0a0a0a")
TITLE = dict(font_family="Trebuchet MS", font_weight=700, font_size=18.5, color="white", text_shadow=Shadow(1.5, 1.5, 1, color="#0a2a78"))

SIDE, DENSITY = 64, 2                           # the picture of the frame, and how many of its pixels make a unit
CUTS = 12, 12, 44, 8                            # how much of it is corner, at the left, the right, the top and the foot
BAR, ROUND, EDGE = 40, 12, 5                    # how high the title bar is, how round its corners, and how wide the frame


@cache
def frame(pigment: str = BLUE):
    """The picture of an empty window: the lamp on a moulded bar and three moulded edges, round a hole."""
    y, x = (np.mgrid[:SIDE * DENSITY, :SIDE * DENSITY] + 0.5) / DENSITY
    # How far in from an outline with two round corners, and which way is out.
    across, up = np.abs(x - SIDE / 2) - SIDE / 2, -y
    corner = (across > -ROUND) & (y < ROUND)
    reach = np.hypot(across + ROUND, up + ROUND)
    away = np.where(corner, ROUND - reach, np.minimum.reduce([-across, y, SIDE - y]))
    # How the surface leans: out over the outer edge, up at the head of the bar, a little in along it, and down at its foot.
    side = np.exp(-away / 1.5)
    out_x = np.where(corner, np.sign(x - SIDE / 2) * (across + ROUND) / np.maximum(reach, 1e-6), np.where(-across < y, np.sign(x - SIDE / 2), 0))
    lean_x = 0.8 * side * out_x
    lean_y = np.where(y < BAR, -1.5 * np.exp(-y / 3.2) + 0.40 * np.cos(np.pi * y / BAR) + 1.1 * np.exp(-(BAR - y) / 3.2), 0.7 * np.exp(-(SIDE - y) / 1.6))
    slope = np.stack([lean_x, lean_y, np.ones_like(x)], -1)
    slope /= np.linalg.norm(slope, axis=-1, keepdims=True)
    lamp = np.array([*UPPER_LEFT, 1.1])
    lamp /= np.linalg.norm(lamp)
    light = AMBIENT + (1 - AMBIENT) * np.clip(slope @ lamp, 0, 1) / lamp[2]
    half = lamp + (0, 0, 1)
    gloss = np.clip(slope @ (half / np.linalg.norm(half)), 0, 1) ** 60
    color = np.array(rgba(pigment)[:3]) * light[..., None] * 1.06 + 0.42 * gloss[..., None]
    color *= 1 - 0.55 * np.clip(1.3 - away, 0, 1)[..., None]
    cover = np.clip(away * DENSITY + 0.5, 0, 1)
    hole = (x > EDGE) & (x < SIDE - EDGE) & (y > BAR) & (y < SIDE - EDGE)
    color[hole] = rgba(CREAM)[:3]
    picture = np.dstack([np.clip(color, 0, 1), cover])
    return io.image((picture * 255 + 0.5).astype(np.uint8))


def pieces(width: float, height: float):
    """The nine parts: where each is cut from the picture, in pixels, and where it is laid, in units."""
    left, right, top, foot = CUTS
    across = (0, left, 0, left), (left, SIDE - left - right, left, width - left - right), (SIDE - right, right, width - right, right)
    down = (0, top, 0, top), (top, SIDE - top - foot, top, height - top - foot), (SIDE - foot, foot, height - foot, foot)
    for (u, wide, x, w), (v, high, y, h) in product(across, down):
        yield (u * DENSITY, v * DENSITY, wide * DENSITY, high * DENSITY), (x, y, w, h)


def framed(awake):
    """The picture, laid over the window in its nine parts. A window that sleeps has a second picture, of paler stuff."""
    def step(pen, placed):
        picture = frame(BLUE if awake(placed) else PALE)
        for cut, laid_ in pieces(*placed.place[2:4]):
            pen.image(region(picture, *cut), *laid_)

    return step


MOULD = """
fn mould(p: vec2<f32>, size: vec2<f32>, corners: vec4<f32>, pigment: vec3<f32>, roll: f32, high: f32) -> vec4<f32> {
    let e = boxed(p, size, corners);
    let over_ = 1.0 - clamp(e.away / roll, 0.0, 1.0);
    let broad = (p / size * 2.0 - 1.0) * vec2(0.05, 0.16);          // the face is a shallow round of its own
    let n = normalize(vec3(e.out * over_ * over_ * high + broad, 1.0));
    let lamp = normalize(vec3(params.toward, 1.1));
    let light = params.ambient + (1.0 - params.ambient) * max(dot(n, lamp), 0.0) / lamp.z;
    let gloss = pow(max(dot(n, normalize(lamp + vec3(0.0, 0.0, 1.0))), 0.0), 70.0);
    return ink(pigment * light + 0.16 * gloss * over_, within(e.away));
}
// A line along the outline, one inside another.
fn ring(e: Edge, from_: f32, to_: f32) -> f32 { return within(e.away - from_) - within(e.away - to_); }
"""

KEY = MOULD + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let pressed = params.down;
    var made = mould(p, params.box, params.corners, params.pigment.rgb * (1.0 - 0.13 * pressed), params.roll, mix(params.high, -0.7 * params.high, pressed));
    // Lit under the pointer, and lit while it is the one that Return would press: a band inside the line, warm and cool.
    let lower = smoothstep(-0.6, 1.0, e.out.y) * 0.5 + 0.5;
    made = over(ink(params.warm.rgb, ring(e, 1.0, 4.2) * params.over * (1.0 - pressed) * mix(0.62, 0.95, lower)), made);
    made = over(ink(params.cool.rgb, ring(e, 1.0, 4.2) * params.live * params.rings * (1.0 - params.over) * mix(0.70, 1.0, lower)), made);
    let dots = step(0.5, fract((p.x + p.y) / 3.0)) * ring(e, 5.0, 6.5) * params.focus;
    made = over(ink(vec3(0.05), 0.85 * dots), made);
    made = mix(made, ink(vec3(0.945, 0.935, 0.89), within(e.away)), 0.75 * params.off);
    made = over(ink(mix(params.line.rgb, vec3(0.74, 0.73, 0.68), params.off), ring(e, 0.0, 1.5) * params.lined), made);
    // It stands on the sheet: a line of shade at its right and its foot.
    let low = boxed(p - vec2(1.2), params.box, params.corners).away;
    return over(made, ink(vec3(0.25, 0.22, 0.12), 0.22 * within(low) * (1.0 - params.off)));
}
"""

# A tick's box is pressed into the sheet: its upper left wall is turned from the lamp and shades it.
DISHED = MOULD + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let floor_ = mix(vec3(0.80, 0.81, 0.79), vec3(1.0), smoothstep(0.0, params.shade_, p.x + p.y));
    var made = ink(mix(floor_, vec3(0.80, 0.80, 0.77), params.down), within(e.away));
    made = over(ink(params.warm.rgb, ring(e, 1.5, 4.5) * params.over * 0.85), made);
    return over(ink(mix(params.line.rgb, vec3(0.2, 0.5, 0.95), params.focus), ring(e, 0.0, 1.5)), made);
}
"""

# Blocks of green, for a program that says how far it is a block at a time.
BLOCKS = MOULD + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let shade_ = 0.24 * smoothstep(5.0, 0.0, p.y) + 0.10 * smoothstep(4.0, 0.0, p.x);
    var made = ink(vec3(1.0 - shade_), within(e.away));
    let pitch = 11.5;
    let index = floor((p.x - 4.0) / pitch);
    let q = vec2(fract((p.x - 4.0) / pitch) * pitch, p.y - 3.5);
    let last = floor((params.box.x - 8.0) / pitch * params.share);
    let size = vec2(pitch - 2.5, params.box.y - 7.0);
    let v = q.y / size.y;
    // Each is a half round that lies along the bar.
    let block = mould(q, size, vec4(1.0), params.pigment.rgb * (1.0 + 0.55 * exp(-pow((v - 0.20) * 5.0, 2.0)) + 0.18 * v), 3.0, 0.4);
    made = over(block * step(0.0, index) * step(index, last - 0.5), made);
    return over(ink(vec3(0.42), ring(e, 0.0, 1.5)), made);
}
"""

# A tab of the sheet: the one in front is higher, and carries the warm line at its head.
LEAF = MOULD + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let lift = mix(3.0, 0.0, params.live);
    let q = p - vec2(0.0, lift);
    let size = params.box - vec2(0.0, lift);
    let e = boxed(q, size, params.corners);
    var made = mould(q, size, params.corners, mix(vec3(0.93, 0.92, 0.88), vec3(0.985, 0.985, 0.97), params.live), 5.0, 0.35);
    let strip = max(params.live, params.over) * smoothstep(4.6, 3.6, q.y) * within(e.away);
    made = over(ink(params.warm.rgb, strip), made);
    let line = ring(e, 0.0, 1.5) * mix(1.0, step(q.y, size.y - 2.0), params.live);
    return over(ink(vec3(0.57, 0.61, 0.64), line), made);
}
"""


def moulded(pigment=CREAM, *, corners=4.5, roll=6.0, high=0.75, line=LINE, lined=1.0, rings=1.0):
    return laid(KEY, margin=4, corners=corners, pigment=pigment, roll=float(roll), high=float(high), line=line, lined=float(lined), rings=float(rings),
                warm=WARM, cool=COOL, toward=UPPER_LEFT, ambient=AMBIENT)


def dished(corners=1.0, line=LINE, shade=30.0):
    return laid(DISHED, shade_=float(shade), margin=2, corners=corners, warm=WARM, line=line, toward=UPPER_LEFT, ambient=AMBIENT)


def cast(awake):
    """The shadow the window throws: alone of all that is here it was the desktop's and not the picture's."""
    return laid("""fn coat(p: vec2<f32>) -> vec4<f32> {
        let low = boxed(p - vec2(5.0, 7.0), params.box, params.corners).away;
        return ink(vec3(0.0, 0.02, 0.06), mix(0.32, 0.55, params.awake) * shaded(low - 2.0, 18.0));
    }""", margin=34, corners=(12.0, 12.0, 0.0, 0.0), awake=awake)


def marked(role):
    def step(pen, placed):
        live = float(placed.own.get("live") or 0)
        if live < 0.02:
            return
        width, height = placed.place[2:4]
        with pen.layer(opacity=live):
            if role == "tick":
                pen.no_fill()
                pen.stroke("#1f9a1f")
                pen.stroke_width(3)
                pen.path(Path.polygon([(0.24 * width, 0.46 * height), (0.42 * width, 0.68 * height), (0.77 * width, 0.27 * height)], closed=False))
            else:
                pen.no_stroke()
                pen.fill("#2aa52a")
                pen.circle(width / 2, height / 2, 0.22 * width)
                pen.fill("#c4f0bd")
                pen.circle(0.44 * width, 0.44 * height, 0.08 * width)
    return step


def gripped(pen, placed):
    width, height = placed.place[2:4]
    pen.no_stroke()
    for place in (-6, -2, 2, 6):
        for color, down in ("#ffffff", 0), ("#7f9ad0", 1):
            pen.fill(color)
            pen.rect(0.30 * width + down, height / 2 + place + down, 0.36 * width, 1)


def footed(pen, placed):
    """The green foot of a slider's thumb, which points at where it stands."""
    width, height = placed.place[2:4]
    pen.no_stroke()
    pen.fill("#35b02f")
    pen.rect(1.5, height - 5, width - 3, 3.5, 1)
    pen.rect(1.5, 1.5, width - 3, 2.5, 1)


def dress(awake=lambda placed: 1.0) -> Dress:
    return Dress(mark=marked, knob=(16, 30), box=20, track=(24, 22), finishes={
        "window": [cast(awake), framed(awake)],
        "button": [moulded()],
        "tick": [dished()],
        "choice": [dished(corners=10.0)],
        "thumb": [moulded("#f4f2ea", corners=3.0, line="#778892"), footed],
        "groove": [dished(corners=3.0, line="#9d9c92", shade=8)],
        "rail": [laid("fn coat(p: vec2<f32>) -> vec4<f32> { return ink(mix(vec3(0.92, 0.92, 0.89), vec3(0.99), p.x / params.box.x), 1.0); }", corners=0.0)],
        "scroll": [moulded("#c3d3fb", corners=4.0, roll=5, high=0.5, line="#9ab0e2"), gripped],
        "progress": [laid(BLOCKS, corners=4.0, pigment=GREEN, toward=UPPER_LEFT, ambient=AMBIENT)],
        "tab": [laid(LEAF, corners=(4.0, 4.0, 0.0, 0.0), warm=WARM, toward=UPPER_LEFT, ambient=AMBIENT)],
        "field": [dished(line="#7f9db9", shade=5)],
        "tip": [slip("#ffffe1", "#ffffe1", "#111111", 0)],
        "shut": [moulded(lambda placed: RED if awake(placed) else "#d59a8c", corners=5.0, roll=8, high=0.9, line="#ffffff")],
        "least": [moulded(lambda placed: "#3b78ee" if awake(placed) else "#8fabe6", corners=5.0, roll=8, high=0.9, line="#ffffff")],
    })


STYLESHEET = [
    rule(".word", font_size=16),
    rule(".off", color="#a3a08e"),
    rule(".control", transition="over 0.0s, down 0.0s, live 0.0s"),
]
