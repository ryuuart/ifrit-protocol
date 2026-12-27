"""Candy gel over pinstripes: clear resin, poured in drops on a ribbed white sheet, under one ceiling panel.

A drop is a round of resin. What is seen in it is two things at once: the
page under it, through the tint, and the panel above it, in its skin.

- The tint is darkest where the light has gone through the most of it, and
  that is the middle.
- The light that comes in at the top is bent by the round and gathers at
  the other side: the foot is the brightest place, and a drop lights its own
  foot. It falls away fast, since the drop is no perfect lens.
- The panel has an edge, so its image in the skin has one too. That is the
  hard horizon across the middle. Without it the light has no shape, and
  the drop is a soft thing.
- At the rim one looks along the resin and not through it, and it is dark.
- What light comes out under it has the drop's own colour, so its shadow has.
"""

from sigil import Path
from sigil.color import rgba
from sigil.elements import rule

from interface_gloss.controls import Dress, slip
from interface_gloss.lights import PANEL_ABOVE, laid

# What the resin lets through of white light, at one unit of its depth.
CLEAR, BLUE, GRAPHITE = "#d9dde3", "#4aa0f4", "#8f9aa8"
RED, AMBER, GREEN = "#f2564c", "#f5b52f", "#57c23f"
SHEET, RIB = "#f7f7f7", "#eceded"               # the ribbed face of the machine, and what the sheet under the drops is drawn after
TYPE = dict(font_family="Lucida Grande, Lucida Sans", font_size=16.5, line_height=1.2, color="#0b0b0c")

GEL = """
struct Drop { color: vec3<f32>, cover: f32, shadow: vec4<f32> }

// A layer's weight: how far the drop has come in the pouring, and whether this one is left out.
fn layer_(index: f32) -> f32 {
    return clamp(params.poured - index + 1.0, 0.0, 1.0) * step(0.5, abs(params.without - index));
}

fn drop_(p: vec2<f32>, size: vec2<f32>, corners: vec4<f32>, clear: vec3<f32>) -> Drop {
    let e = boxed(p, size, corners);
    let thick = 0.5 * min(size.x, size.y);
    // How the skin leans: not at all on the ridge, and all the way at the rim. A square drop is a cushion.
    let square_ = (p - 0.5 * size) / (0.5 * size);
    var leans = e.out * (1.0 - clamp(e.away / thick, 0.0, 1.0));
    if (params.cushion > 0.0) { leans = square_ * pow(abs(square_), vec2(1.6)); leans /= max(1.0, length(leans)); }
    let up = sqrt(max(1.0 - dot(leans, leans), 0.0));
    // Down is away from the lamp.
    let away_ = vec2(-params.toward.x, -params.toward.y);
    let fall = dot(leans, away_);

    // 2, the depth of the tint. 3, the light that is gathered at the foot, over a wide place and a narrow one.
    let gathered = exp((fall - 1.0) * 2.6) * layer_(3.0) * (1.0 - 0.4 * params.down);
    let path = mix(0.75, 0.30 + 1.25 * up, layer_(2.0)) + 0.55 * params.down;
    let depth = max(path * (1.0 - 0.92 * gathered), 0.03);
    var color = pow(clear, vec3(depth * params.strength)) * (1.0 + 0.16 * gathered - 0.10 * layer_(2.0) * (1.0 - gathered));

    // 4 and 5, the panel in the skin: how far the skin leans toward it and past its sides, and how sharp its edge is there.
    let aside = abs(dot(leans, vec2(-away_.y, away_.x)));
    let middle = vec2(0.0, 0.5 * (params.panel.y + params.panel.z));
    let past = abs(vec2(aside, -fall) - middle) - vec2(params.panel.x, middle.y - params.panel.y) + params.panel.w;
    let outside = length(max(past, vec2(0.0))) + min(max(past.x, past.y), 0.0) - params.panel.w;
    let hard = clamp(0.5 - outside * thick / pixel(), 0.0, 1.0);
    let soft = smoothstep(0.35, -0.95, fall) * smoothstep(0.35, -0.5, outside);
    let bright = mix(0.26, 0.96, pow(clamp(-fall, 0.0, 1.0), 0.8));
    color = mix(color, vec3(1.0), mix(soft * 0.8, hard * bright, layer_(5.0)) * layer_(4.0) * (1.0 - 0.25 * params.down));

    // 6, the rim: along the resin and not through it. It is darkest at the top, where no light has been gathered.
    let rim = exp(-e.away / (0.055 * thick + 0.35)) * layer_(6.0);
    color = mix(color, pow(clear, vec3(3.4)) * 0.42, rim * (0.86 - 0.40 * smoothstep(-0.2, 1.0, fall)));

    // 7, the shadow: near the drop what it stops, and further off what it lets through.
    let low = boxed(p + away_ * -0.13 * thick, size, corners);
    let far = boxed(p + away_ * -0.30 * thick, size, corners);
    let tinted = ink(pow(clear, vec3(1.7)), 0.55 * shaded(low.away, 0.42 * thick) + 0.25 * shaded(far.away, 0.9 * thick));
    let dark = ink(pow(clear, vec3(3.0)) * 0.3, 0.42 * shaded(low.away + 0.05 * thick, 0.16 * thick));
    return Drop(color, within(e.away), over(dark, tinted) * layer_(7.0));
}
"""

POURED = GEL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    // A clear drop is coloured by being pressed or by being the one that is chosen, and the chosen one breathes.
    let breath = 0.5 + 0.5 * sin(frame.time * params.breathes);
    let lit = max(params.live * params.awake * mix(1.0, 0.66 + 0.34 * breath, step(0.01, params.breathes)), params.down);
    let clear = mix(mix(params.clear.rgb, params.tint.rgb, lit), vec3(0.93), 0.72 * params.off);
    // One that is cut from a longer drop goes on past the cut, to its left and its right.
    var drop = drop_(p + vec2(params.goes_on.x, 0.0), params.box + vec2(params.goes_on.x + params.goes_on.y, 0.0), params.corners, clear);
    let cut = step(select(-1e3, 0.0, params.goes_on.x > 0.0), p.x) * step(p.x, params.box.x + select(1e3, 0.0, params.goes_on.y > 0.0));
    // The light that comes out under it knows nothing of the cut: past it one colour goes over into the next.
    let blends = select(1.0, smoothstep(-9.0, 9.0, p.x), params.goes_on.x > 0.0) * select(1.0, smoothstep(-9.0, 9.0, params.box.x - p.x), params.goes_on.y > 0.0);
    let outside_ = 1.0 - drop.cover * step(0.5, params.goes_on.x + params.goes_on.y);
    let seam = 1.0 - 0.45 * smoothstep(1.0, 0.0, select(9.0, p.x, params.goes_on.x > 0.0));
    drop.color *= seam;
    drop.cover *= cut;
    var under = drop.shadow * (1.0 - 0.8 * params.off) * blends * outside_;
    // The keyboard's ring is light on the page round the drop.
    let ring = -boxed(p, params.box, params.corners).away;
    under = over(ink(vec3(0.33, 0.62, 0.95), 0.80 * params.focus * smoothstep(5.0, 3.2, ring)), under);
    return over(ink(drop.color, drop.cover), under);
}
"""

# A channel in the sheet: lit from above, so its upper lip shades it and its lower one is bright.
HOLLOW = """
fn hollow(p: vec2<f32>, size: vec2<f32>, corners: vec4<f32>, ground: vec3<f32>, deep: f32) -> vec4<f32> {
    let e = boxed(p, size, corners);
    let lip = boxed(p - vec2(0.0, 0.42 * deep), size, corners);
    let shade_ = 0.42 * shaded(-lip.away + 0.2 * deep, deep) + 0.10 * shaded(-e.away, 0.7 * deep);
    let line = smoothstep(1.4, 0.4, e.away) * mix(0.55, 0.22, smoothstep(-0.7, 0.9, e.out.y));
    let under = boxed(p - vec2(0.0, 1.2), size, corners);
    let lit = ink(vec3(1.0), 0.9 * within(under.away));
    return over(ink(ground * (1.0 - shade_) * (1.0 - line), within(e.away)), lit);
}
"""

HOLLOWED = HOLLOW + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    var ground = params.ground.rgb;
    var color = hollow(p, params.box, params.corners, ground, params.deep);
    let ring = -boxed(p, params.box, params.corners).away;
    return over(color, ink(vec3(0.33, 0.62, 0.95), 0.80 * params.focus * smoothstep(5.0, 3.2, ring)));
}
"""

# A bar that has no end to show is a cylinder with a stripe wound round it, and it turns. Seen from the side a turn of the
# stripe is as far along as its angle, and the angle of a place is the arcsine of how far up it is: so the stripes bend and
# crowd at the top and the foot. The same panel lies in its skin.
TURNED = GEL + HOLLOW + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let trough = hollow(p, params.box, params.corners, vec3(0.97), 6.0);
    let size = vec2(params.box.x * params.share, params.box.y);
    let radius = 0.5 * size.y;
    let angle = asin(clamp((p.y - radius) / radius, -1.0, 1.0));
    let pitch = 2.0 * params.box.y;
    let along = fract((p.x + angle * radius * 0.95) / pitch - params.turn);
    let soft = 0.7 * pixel() / pitch + 0.02;
    let stripe = smoothstep(0.0, soft, along) - smoothstep(0.5, 0.5 + soft, along);
    let clear = mix(params.tint.rgb, vec3(0.80, 0.90, 0.98), 0.86 * stripe);
    let drop = drop_(p + vec2(params.box.y, 0.0), size + vec2(2.0 * params.box.y, 0.0), vec4(0.0), mix(params.clear.rgb, clear, params.awake));
    let end = clamp((size.x - p.x) / pixel() + 0.5, 0.0, 1.0) * within(boxed(p, params.box, params.corners).away);
    return over(ink(drop.color * (1.0 - 0.4 * smoothstep(1.5, 0.0, size.x - p.x)), drop.cover * end), trough);
}
"""

# The window: ribs two pixels wide on a white sheet, a bar at its head that is the same sheet nearer the lamp, and its shadow.
SHEETED = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let rib = step(0.5, fract(p.y / 6.0));
    var color = mix(params.sheet.rgb, params.rib.rgb, rib);
    let bar = params.bar;
    if (p.y < bar) {
        // The bar is rounded toward its foot, where it turns from the light.
        let down = p.y / bar;
        color = mix(vec3(1.0), color, 0.55 + 0.3 * down) * (1.0 - 0.13 * pow(down, 3.0) - 0.04 * down);
    }
    color *= 1.0 - 0.42 * smoothstep(1.2, 0.2, abs(p.y - bar));
    color = mix(color, vec3(1.0), 0.8 * smoothstep(1.6, 0.4, abs(p.y - 1.0)));
    color *= 1.0 - 0.34 * smoothstep(1.3, 0.3, e.away);
    // It hangs over the desktop: a wide shadow, further down than it is out, under a lamp straight above.
    let low = boxed(p - vec2(0.0, 14.0), params.box, params.corners).away;
    let near_ = boxed(p - vec2(0.0, 2.0), params.box, params.corners).away;
    let shadow = max(mix(0.30, 0.52, params.awake) * shaded(low - 6.0, 34.0), 0.34 * shaded(near_, 6.0));
    return over(ink(color, within(e.away)), ink(vec3(0.0, 0.03, 0.07), shadow));
}
"""


def rgb(color) -> tuple:
    return rgba(color)[:3]


def poured(tint=BLUE, clear=CLEAR, *, margin=16, corners=None, strength=1.0, breathes=0.0, cushion=0.0, toward=(0.0, -1.0), goes_on=(0.0, 0.0),
           poured=9.0, without=-1.0, awake=1.0, **told):
    """A drop of resin. ``toward`` is where its lamp hangs, and ``poured`` how many of its layers are there."""
    return laid(POURED, margin=margin, corners=corners, tint=tint, clear=clear, strength=float(strength), breathes=float(breathes),
                cushion=float(cushion), toward=toward, goes_on=goes_on, panel=tuple(PANEL_ABOVE), poured=poured, without=without, awake=awake, **told)


def hollowed(ground="#fbfbfb", deep=5.0, corners=None, margin=8):
    return laid(HOLLOWED, margin=margin, corners=corners, ground=ground, deep=float(deep))


def marked(role):
    """The tick, which stands a little out of its box, and the dot of a round choice."""
    def step(pen, placed):
        live = float(placed.own.get("live") or 0)
        if live < 0.02:
            return
        width, height = placed.place[2:4]
        with pen.layer(opacity=live):
            if role == "tick":
                pen.no_fill()
                pen.stroke("#101418")
                pen.stroke_width(2.7)
                pen.stroke_linecap("round")
                pen.stroke_linejoin("round")
                pen.path(Path.polygon([(0.27 * width, 0.50 * height), (0.45 * width, 0.72 * height), (0.88 * width, -0.02 * height)], closed=False))
            else:
                pen.no_stroke()
                pen.fill("#101418")
                pen.circle(width / 2, height / 2, 0.15 * width)
    return step


def ended(placed) -> tuple:
    """A row of tabs is one long drop that is cut: only its ends are round."""
    share, r = placed.own["share"], placed.place[3] / 2
    return (r if share == 0 else 0, r if share == 1 else 0, r if share == 1 else 0, r if share == 0 else 0)


def goes_on(placed) -> tuple:
    share = placed.own["share"]
    return 0.0 if share == 0 else 40.0, 0.0 if share == 1 else 40.0


def colored(color, awake):
    """The colour while the window is awake. One that sleeps keeps its shine and loses its colour, as all that is in it does."""
    return lambda placed: color if awake(placed) else CLEAR


def dress(awake=lambda placed: 1.0) -> Dress:
    # A scroll bar's thumb stands upright, and a panel straight above would lie on its upper end alone. The scroll bars of that
    # system were lit from the left, against the rule of everything else on it, and this one is.
    blue = colored(BLUE, awake)
    upright = dict(toward=(-1.0, 0.0), margin=18)
    return Dress(type=TYPE, mark=marked, finishes={
        "window": [laid(SHEETED, margin=60, corners=(11.0, 11.0, 0.0, 0.0), sheet=SHEET, rib=RIB, bar=33.0, awake=awake)],
        "button": [poured(breathes=3.4, awake=awake)],
        "tick": [poured(cushion=1, corners=5.0, margin=8, awake=awake)],
        "choice": [poured(margin=8, awake=awake)],
        "thumb": [poured(tint=blue, clear=blue, margin=8, strength=0.9)],
        "groove": [hollowed("#d7dade", 4)],
        "rail": [hollowed("#f1f2f3", 9)],
        "scroll": [poured(clear=blue, **upright)],
        "progress": [laid(TURNED, margin=3, tint=BLUE, clear=GRAPHITE, strength=1.0, cushion=0.0, toward=(0.0, -1.0), panel=tuple(PANEL_ABOVE),
                          poured=9.0, without=-1.0, awake=awake, turn=lambda placed: placed.own["turn"] % 1)],
        "tab": [poured(margin=16, awake=awake, corners=ended, goes_on=goes_on)],
        "field": [hollowed("#ffffff", 5, corners=0.0)],
        "tip": [slip("#fffccb", "#fffccb", "#fffccb", 0)],
    })


STYLESHEET = [
    rule(".word", font_size=17),
    rule(".control", transition="over 0.12s, down 0.10s, live 0.18s"),
]
