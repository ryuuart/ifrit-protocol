"""A pane of glass: what lies behind it, blurred, tinted and lit up, with the room in its face and light in its cut edge.

Take any one of its layers away and it is something else, since each is there
because the one before it is not yet glass:

- A clear hole: whatever is sharp behind it fights the words on it.
- Blurred, by a little: calm, but it is fog.
- Tinted, and tinted again by how bright it is behind: a colour that lights
  up over bright things is a coloured film with light coming through it.
- With the room's windows in it, slanted: the film has a hard, smooth face.
  They are thrown on the screen and not on the pane, so a pane that is
  moved slides under them.
- A dark line round it and a light one just inside: the cut edge from
  without and the light that leaves by it. Now the film is a sheet.
- A white haze under the black words, since the ground may be black too.
- And its shadow has the pane cut out of it, or the glass would be dirty.
"""

from sigil import filters
from sigil.compositor import shader
from sigil.elements import Shadow, rule

from interface_gloss.controls import Dress, slip
from interface_gloss.lights import PIXEL, SHARED, STREAKS, STREAKS_LEAN, laid

TINT = "#8cc8f8"
# How much of the pane is its own tint, how much the tint where it is lit from behind, and how much what lies behind it.
BALANCE = 0.08, 0.43, 0.49
BLUR = 3 * PIXEL
TYPE = dict(font_family="Segoe UI, Frutiger, Avenir Next, Helvetica Neue", font_size=16.5, line_height=1.2, font_weight=500, color="#0a1016")
# The bar at the foot of the screen was of a smoked glass: its own dark tint, and little of what lies behind.
SMOKE, SMOKED = "#0b2236", (0.62, 0.30, 0.22)
HAZE = [Shadow(blur=5, color="#ffffffe6"), Shadow(blur=11, color="#ffffffcc"), Shadow(blur=20, color="#ffffff99")]
LIT, WARM, LEAF = "#58c8f6", "#e8482c", "#2fc94e"

# What a pane shows of what is behind it: `input0` as it is and `input1` blurred.
THROUGH = SHARED.replace("fn shade(", "fn whole(").replace("return coat(uv * params.size - params.margin);", "return vec4(uv, 0.0, 0.0);") + """
fn layer_(index: f32) -> f32 { return clamp(params.laid - index + 1.0, 0.0, 1.0) * step(0.6, abs(params.without - index)); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let clear = sample(input0, uv);
    let soft = sample(input1, uv);
    var behind = mix(clear.rgb / max(clear.a, 0.01), soft.rgb / max(soft.a, 0.01), layer_(2.0));
    let film = params.tint.rgb * (params.balance.x + params.balance.y * grey(behind)) * mix(0.55, 1.0, params.awake) + params.balance.z * behind;
    var color = mix(behind, film * 1.12, layer_(3.0));
    // Where on the screen this is, and which of the windows of the room lie across it.
    let at = params.place + uv * params.size;
    let along = at.x + params.slant * at.y;
    var light = 0.0;
    for (var index = 0u; index < params.streaks_count; index++) {
        let streak = params.streaks[index];
        // One side of each is sharp and the other dies away: the frame of the window is nearer on that side.
        let past = along - streak.x;
        light += smoothstep(0.0, 2.0, past) * smoothstep(streak.y, streak.y * 0.45, past) * mix(1.0, 0.55, past / streak.y);
    }
    color += (1.0 - color) * 0.27 * min(light, 1.3) * layer_(4.0);
    return vec4(color, 1.0);
}
"""

# The two lines and the shadow, which are the pane's edge and not its face.
EDGED = """
fn layer_(index: f32) -> f32 { return clamp(params.laid - index + 1.0, 0.0, 1.0) * step(0.6, abs(params.without - index)); }
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let line = within(e.away + 1.0) - within(e.away);
    // The light that ran along the sheet comes out at the cut, more of it on the sides that face the window.
    let glint = (within(e.away) - within(e.away - 1.0)) * (0.62 + 0.30 * dot(e.out, vec2(-0.6, -0.8)));
    let bevel = smoothstep(9.0, 1.0, e.away) * within(e.away) * 0.13;
    let low = boxed(p - vec2(2.0, 9.0), params.box, params.corners).away;
    let shadow = mix(0.34, 0.62, params.awake) * shaded(low - 2.0, 26.0) * (1.0 - within(e.away + 1.0)) * params.casts;
    return over(over(ink(vec3(1.0), (glint + bevel) * layer_(6.0)), ink(vec3(0.02, 0.05, 0.10), line * 0.80 * layer_(5.0))),
                ink(vec3(0.0, 0.02, 0.05), shadow));
}
"""

# A slab of the same glass on the pane: a button, a tab, a thumb. Its face is a very shallow round, so the ceiling lies in the
# upper half of it and the dark floor in the lower, and the line where they meet is the horizon of the room.
SLAB = """
fn slab(p: vec2<f32>, size: vec2<f32>, corners: vec4<f32>, tint: vec3<f32>, dense: f32, sheen: f32) -> vec4<f32> {
    let e = boxed(p, size, corners);
    let v = p.y / size.y;
    let ceiling = mix(0.78, 0.42, v / params.horizon);
    let floor_ = mix(0.06, 0.34, pow(max(v - params.horizon, 0.0) / (1.0 - params.horizon), 1.6));
    let sky = mix(ceiling, floor_, smoothstep(-0.6, 0.6, (v - params.horizon) * size.y / pixel() * 0.5)) * sheen;
    var made = over(ink(vec3(1.0), sky), ink(tint, dense));
    let rim = within(e.away) - within(e.away - 1.0);
    let inner = within(e.away - 1.0) - within(e.away - 2.0);
    made = over(ink(vec3(1.0), 0.62 * inner), made);
    made = over(ink(tint * 0.22, 0.72 * rim), made);
    return made * within(e.away);
}
"""

SLABBED = SLAB + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let breath = 0.5 + 0.5 * sin(frame.time * 2.1);
    let chosen = params.live * mix(1.0, 0.35 + 0.65 * breath, params.breathes);
    let tint = mix(params.tint.rgb, params.lit.rgb, max(params.over, chosen));
    let dense = mix(mix(params.dense, 0.80, max(0.75 * params.over, chosen * 0.8)), 0.92, params.down);
    let shade_ = mix(vec3(1.0), vec3(0.52, 0.66, 0.78), params.down);
    var made = slab(p, params.box, params.corners, mix(tint * shade_, vec3(0.80, 0.84, 0.88), 0.6 * params.off), dense * (1.0 - 0.5 * params.off),
                    (1.0 - 0.55 * params.down) * (1.0 - 0.35 * params.off));
    let e = boxed(p, params.box, params.corners);
    // Under the pointer it is lit from within: a lamp at its foot, right under the pointer, and its light on the pane round it.
    let glows = select(0.5 * params.box.x, params.near, params.near > 0.0);
    let from_ = (p - vec2(glows, params.box.y * 1.02)) / vec2(0.55 * params.box.y + 0.22 * params.box.x, 0.72 * params.box.y);
    let lamp = exp(-dot(from_, from_) * 1.5) * max(params.over, 0.8 * chosen) * (1.0 - 0.45 * params.down);
    made = over(ink(mix(params.lit.rgb, vec3(1.0), 0.80 * lamp), 0.92 * lamp * within(e.away - 1.0)), made);
    let sunk = params.down * smoothstep(6.0, 0.0, p.y) * within(e.away - 1.0);
    made = over(ink(vec3(0.0, 0.08, 0.16), 0.40 * sunk), made);
    let bloom = shaded(e.away + 1.0, 11.0) * (1.0 - within(e.away)) * max(params.over * params.blooms, chosen * params.breathes);
    // The keyboard's mark is a line of single dots, one pixel on and one off, a little way in.
    let dots = step(0.5, fract((p.x + p.y) / 3.0)) * (within(e.away - 4.0) - within(e.away - 5.5)) * params.focus;
    made = over(ink(vec3(0.0, 0.05, 0.1), 0.8 * dots), made);
    return over(made, ink(params.lit.rgb, 0.85 * bloom));
}
"""

# A tube of coloured light in a channel, and a brighter place that runs along it to say that something goes on.
RUN = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let v = p.y / params.box.y;
    let channel = ink(mix(vec3(0.30, 0.38, 0.46), vec3(0.86, 0.92, 0.97), v), 0.46);
    let filled = params.box.x * params.share;
    let runs = (p.x - fract(params.turn * 0.32) * (filled + 180.0) + 90.0) / 62.0;
    var color = params.leaf.rgb * (0.62 + 0.55 * pow(v, 1.6)) + vec3(0.65, 1.0, 0.6) * 0.55 * exp(-runs * runs) * (0.35 + 0.65 * v);
    color = mix(color, vec3(1.0), select(0.0, mix(0.66, 0.36, v / 0.46), v < 0.46));
    let end = clamp((filled - p.x) / pixel() + 0.5, 0.0, 1.0);
    let line = within(e.away) - within(e.away - 1.0);
    return over(ink(vec3(0.05, 0.12, 0.18), 0.55 * line), over(ink(color, end), channel)) * within(e.away);
}
"""

# A hole in the pane with something white laid in it: its edge is the pane's edge again, the other way about.
HOLED = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let light = within(e.away + 1.0) - within(e.away);
    let line = within(e.away) - within(e.away - 1.0);
    let lip = smoothstep(params.deep, 0.0, p.y) * 0.16;
    let blue = mix(vec3(0.30, 0.38, 0.46), vec3(0.22, 0.60, 0.86), params.focus);
    let glow = shaded(e.away + 1.0, 9.0) * (1.0 - within(e.away)) * params.focus;
    let face = ink(params.ground.rgb * (1.0 - lip), params.solid * within(e.away));
    return over(over(ink(blue, 0.78 * line), face), over(ink(vec3(1.0), 0.6 * light), ink(vec3(0.35, 0.80, 1.0), 0.8 * glow)));
}
"""


def through(place, size, *, awake=1.0, laid=9.0, without=-1.0, blur=BLUR, tint=TINT, balance=BALANCE):
    """The filter of a pane that stands at a place of the screen."""
    def filtered(below):
        return shader(THROUGH, below, filters.blur(below, blur), place=tuple(map(float, place)), size=tuple(map(float, size)), margin=0.0,
                      box=tuple(map(float, size)), corners=(0.0,) * 4, tint=tint, balance=balance, awake=float(awake), streaks=STREAKS,
                      slant=STREAKS_LEAN, laid=float(laid), without=float(without))
    return filtered


def edged(corners=(10.0, 10.0, 10.0, 10.0), *, awake=1.0, layers=9.0, without=-1.0, casts=1.0, margin=40):
    return laid(EDGED, margin=margin, corners=corners, awake=awake, laid=layers, without=without, casts=float(casts))


def slabbed(tint="#dcebf6", *, lit=LIT, dense=0.34, corners=4.5, horizon=0.48, breathes=0.0, blooms=0.0, margin=12):
    """A slab of glass, which is lit where the pointer is on it."""
    return laid(SLABBED, margin=margin, corners=corners, tint=tint, lit=lit, dense=float(dense), horizon=float(horizon), breathes=float(breathes),
                blooms=float(blooms))


def holed(ground="#ffffff", solid=1.0, deep=4.0, corners=1.0):
    return laid(HOLED, margin=12, corners=corners, ground=ground, solid=float(solid), deep=float(deep))


def marked(role):
    from interface_gloss.gel import marked as drawn
    return drawn(role)


def gripped(pen, placed):
    """Three ridges across the thumb of a scroll bar, for the finger that is not there: each a dark line and a light one."""
    width, height = placed.place[2:4]
    pen.no_stroke()
    for place in (-6, 0, 6):
        for color, down in ("#1c3a52b0", 0), ("#ffffffd0", 1.5):
            pen.fill(color)
            pen.rect(0.28 * width, height / 2 + place + down - 1, 0.44 * width, 1.5)


def dress(awake=lambda placed: 1.0) -> Dress:
    return Dress(type=TYPE, mark=marked, knob=(16, 28), box=20, track=(24, 20), finishes={
        "window": [edged(awake=awake)],
        "button": [slabbed(breathes=1)],
        "tick": [slabbed("#ffffff", dense=0.8, corners=2.0)],
        "choice": [slabbed("#ffffff", dense=0.8, corners=10.0)],
        "thumb": [slabbed("#e4eef6", dense=0.75, corners=3.0)],
        "groove": [holed("#9db4c4", solid=0.55, deep=5, corners=3.0)],
        "rail": [holed("#dbe6ee", solid=0.62, deep=0.1, corners=2.0)],
        "scroll": [slabbed("#c9dcea", dense=0.85, corners=3.0), gripped],
        "progress": [laid(RUN, margin=2, corners=4.0, leaf=LEAF, turn=lambda placed: placed.own["turn"])],
        "tab": [slabbed(corners=(5.0, 5.0, 0.0, 0.0), dense=0.30)],
        "field": [holed("#ffffff", solid=0.93)],
        "page": [holed("#ffffff", deep=0.1)],
        "least": [slabbed("#a9cbe2", dense=0.30, corners=(0.0, 0.0, 0.0, 5.0), blooms=1)],
        "most": [slabbed("#a9cbe2", dense=0.30, corners=0.0, blooms=1)],
        "shut": [slabbed("#e0785f", lit=WARM, dense=0.72, corners=(0.0, 0.0, 5.0, 0.0), blooms=1)],
        "tip": [slip("#ffffff", "#dfe3f0", "#6c6c74", 4)],
    })


STYLESHEET = [
    rule(".word", font_size=16.5),
    rule(".hazed", text_shadow=HAZE),
    rule(".off", color="#5b6a76"),
    rule(".control", transition="over 0.28s, down 0.06s, live 0.3s"),
]
