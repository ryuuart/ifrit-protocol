"""Brushed metal: a plate that was drawn under grit in one direction, and the one lamp in it.

The lamp is small and round. Every scratch is a little gutter that runs from
left to right. Its walls face up and down, by every angle there is, and
hardly ever to the side. So each scratch has a wall somewhere that throws
the lamp to the eye, but only where the lamp stands across from it: the round
lamp is drawn out up and down into a narrow band. It is brightest at the
lamp's own height, since few walls are steep. Its sides are ragged, because
no two scratches run quite the same way and each has the lamp a little to
the left or the right.

The scratches belong to the plate and the band to the lamp. When the window
is dragged the one goes along and the other stays where it is, and each
scratch flashes as it passes. A grey picture of metal does not do that.

What is turned on a lathe is scratched in circles, so the lamp makes two
wedges in it. They stay where they are while the knob goes round.
"""

from sigil.elements import Shadow, rule

from interface_gloss.controls import Dress, slip
from interface_gloss.lights import laid, lamp_at

STEEL, SLOT = "#aeb1b6", "#17191c"
LAMP, WARN, GLOW = "#66c4ff", "#ff9a2e", "#7dff9a"
TYPE = dict(font_family="Lucida Grande, Lucida Sans", font_size=15.5, line_height=1.2, color="#15171a")

METAL = """
fn layer_(index: f32) -> f32 { return clamp(params.worked - index + 1.0, 0.0, 1.0) * step(0.5, abs(params.without - index)); }

// Scratches one behind another along each line of the grain, every one as long as it happens to be, with its own lean.
fn scratch(at: vec2<f32>, long_: f32) -> f32 {
    let line = floor(at.y);
    let run = at.x / long_ + 61.0 * chance(vec2(line, 3.0));
    let cell = floor(run);
    return mix(chance(vec2(line, cell)), chance(vec2(line, cell + 1.0)), smoothstep(0.35, 0.65, fract(run))) - 0.5;
}
fn grain(at: vec2<f32>) -> f32 {
    return 0.46 * scratch(at * vec2(1.0, 2.0), 150.0) + 0.34 * scratch(at * vec2(1.0, 2.0) + vec2(50.0, 900.0), 46.0)
         + 0.20 * scratch(at * vec2(1.0, 0.5) + vec2(20.0, 400.0), 320.0);
}

// The plate at a place of itself, leaning by so much, and where that is on the screen. The lamp is worked out from the screen.
fn metal(at: vec2<f32>, there: vec2<f32>, leans: vec2<f32>) -> vec3<f32> {
    let lean = grain(at);
    let across = there.x;
    var lamp = params.lamp.x;
    // Where several lamps hang in a row, each place has the nearest.
    if (params.apart > 0.0) { lamp += params.apart * round((across - lamp) / params.apart); }
    if (params.nailed > 0.0) { lamp += params.slid; }
    // A scratch that runs a hundredth part off the level has the lamp that much to one side.
    let off = (across - lamp + params.ragged * lean + 420.0 * leans.x) / params.band;
    let steep = (there.y - params.lamp.y) / params.reach;
    let wide = (across - lamp) / (5.0 * params.band);                // the wall behind the lamp, which it lights
    let lit = 1.12 * exp(-off * off) * exp(-steep * steep) + 0.24 * exp(-wide * wide) * exp(-steep * steep);
    let scratched = 1.0 + 0.34 * lean * layer_(2.0);
    var color = params.steel.rgb * (0.88 * scratched + 0.46 * lit * layer_(3.0));
    // What leans up has the ceiling, which is pale; what leans down has the floor.
    color *= 1.0 - 0.46 * leans.y * step(0.0, leans.y) - 0.62 * leans.y * step(leans.y, 0.0);
    return color;
}
"""

PLATE = METAL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let bevel = smoothstep(3.6, 1.6, e.away) * layer_(4.0);
    var color = metal(p, params.place + p, e.out * bevel);
    color *= 1.0 - 0.55 * smoothstep(1.2, 0.2, e.away) * layer_(4.0);
    let low = boxed(p - vec2(0.0, 13.0), params.box, params.corners).away;
    let near_ = boxed(p - vec2(0.0, 2.0), params.box, params.corners).away;
    let shadow = max(mix(0.34, 0.60, params.awake) * shaded(low - 5.0, 30.0), 0.40 * shaded(near_, 6.0)) * params.casts;
    return over(ink(color, within(e.away)), ink(vec3(0.0, 0.02, 0.05), shadow));
}
"""

# Cut into the plate: the wall at the top is in its own shade, the one at the foot has the ceiling, and past the lip of it the plate
# is broken by a bright line.
WELL = """
fn well(p: vec2<f32>, size: vec2<f32>, corners: vec4<f32>, ground: vec3<f32>, deep: f32) -> vec4<f32> {
    let e = boxed(p, size, corners);
    let lip = boxed(p - vec2(0.0, 0.55 * deep), size, corners).away;
    let shade_ = 0.62 * shaded(-lip, deep) + 0.20 * shaded(-e.away, 0.8 * deep);
    let wall = smoothstep(2.2, 1.0, e.away);
    let walled = mix(vec3(0.10), vec3(0.46), smoothstep(-0.2, 1.0, e.out.y));
    let outer = (within(e.away + 1.6) - within(e.away)) * smoothstep(-0.9, 1.0, e.out.y);
    let line = (within(e.away + 1.2) - within(e.away)) * smoothstep(0.4, -1.0, e.out.y);
    let cut = ink(mix(ground * (1.0 - shade_), walled, wall), within(e.away));
    return over(cut, over(ink(vec3(1.0), 0.72 * outer), ink(vec3(0.0), 0.5 * line)));
}
"""

CUT = WELL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let ring = -boxed(p, params.box, params.corners).away;
    return over(well(p, params.box, params.corners, params.ground.rgb, params.deep),
                ink(params.lit.rgb, 0.85 * params.focus * smoothstep(7.0, 1.0, ring)));
}
"""

# A cap of the same metal that stands in a well a little wider than itself. Between them is a gap, and in the gap a lamp. Pressed,
# it goes down into the well: the wall throws its shade on it, and the edge that caught the ceiling is under the plate.
CAP = METAL + WELL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let hole = well(p, params.box, params.corners, vec3(0.05), 3.0);
    let gap = params.gap;
    let e = boxed(p - gap, params.box - 2.0 * gap, max(params.corners - gap, vec4(0.0)));
    let down = params.down;
    let bevel = smoothstep(3.0, 1.0, e.away);
    let round_ = 0.10 * (p.y / params.box.y * 2.0 - 1.0);        // a cap is never quite flat
    var color = metal(p + params.cut_at, params.place + p, vec2(0.0, round_) + e.out * bevel * mix(0.95, 0.35, down)) * 0.98;
    color *= 1.0 - down * (0.18 + 0.50 * smoothstep(9.0, 0.0, p.y - gap));
    color *= 1.0 - 0.4 * smoothstep(1.0, 0.0, e.away);
    color = mix(color, vec3(grey(color)) * 0.6 + 0.26, 0.65 * params.off);
    // The lamp in the gap, and its light on the walls and on the lower edges of the cap.
    let breath = 0.5 + 0.5 * sin(frame.time * 2.6);
    let chosen = params.live * mix(1.0, 0.45 + 0.55 * breath, params.breathes);
    let lamp = max(max(chosen, 0.55 * params.over), params.focus);
    let hue = mix(mix(vec3(0.95, 0.97, 1.0), params.lit.rgb, max(chosen, step(params.over, 0.01))), params.warn.rgb, params.focus);
    let outer = boxed(p, params.box, params.corners).away;
    let ring = within(outer) * exp(-max(e.away, 0.0) * 0.75);
    let spill = shaded(outer + 1.0, 11.0) * (1.0 - within(outer)) * 0.65 * chosen;
    var made = over(ink(color, within(e.away)), hole);
    made = over(made, ink(hue, spill));
    return made + vec4(hue * ring * lamp * 0.95, 0.0) * made.a;
}
"""

# A jewel: a round of coloured glass over a lamp, in a hole.
JEWEL = WELL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let hole = well(p, params.box, params.corners, vec3(0.04), 3.0);
    let gap = 3.0;
    let e = boxed(p - gap, params.box - 2.0 * gap, max(params.corners - gap, vec4(0.0)));
    let q = (p - 0.5 * params.box) / (0.5 * params.box - gap);
    let lit = max(params.live, 0.25 * params.over);
    let deep = clamp(1.0 - dot(q, q), 0.0, 1.0);
    let glass = params.lit.rgb * mix(vec3(0.13 + 0.10 * deep), vec3(0.75 + 0.5 * deep), lit) + vec3(1.0) * 0.55 * lit * pow(deep, 3.0);
    let glint = smoothstep(0.34, 0.26, length((q - vec2(-0.05, -0.52)) * vec2(0.62, 1.25))) * 0.62;
    let spill = shaded(boxed(p, params.box, params.corners).away + 2.0, 9.0) * lit * 0.6;
    return over(over(ink(mix(glass, vec3(1.0), glint), within(e.away)), hole), ink(params.lit.rgb, spill));
}
"""

# A dark window in the plate with a row of lamps behind it, lit one after another.
LAMPS = WELL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let hole = well(p, params.box, params.corners, vec3(0.055, 0.06, 0.065), 4.0);
    let count = floor((params.box.x - 8.0) / 9.0);
    let step_ = (params.box.x - 8.0) / count;
    let index = floor((p.x - 4.0) / step_);
    let q = vec2(fract((p.x - 4.0) / step_) * step_ - 0.5 * step_, p.y - 0.5 * params.box.y);
    let bar = within(boxed(q + vec2(0.5 * step_ - 1.4, 0.5 * params.box.y - 4.6), vec2(step_ - 2.8, params.box.y - 9.2), vec4(1.0)).away);
    let run = params.share * count;
    // All the lamps up to the level, or only the last of them.
    let on = clamp(run - index, 0.0, 1.0) * mix(0.72, 1.0, step(run - 1.5, index)) * mix(1.0, clamp(index - run + 2.0, 0.0, 1.0), params.dot);
    let hue = mix(params.lit.rgb, params.warn.rgb, smoothstep(0.82, 0.90, index / count));
    let halo = exp(-dot(q / vec2(5.0, 9.0), q / vec2(5.0, 9.0))) * on * 0.35;
    let inside = step(0.0, index) * step(index, count - 1.0);
    let glare = smoothstep(0.52, 0.48, p.y / params.box.y) * 0.07;
    var color = hue * (bar * mix(0.13, 1.0, on) + halo) * inside + glare;
    return hole + vec4(color * within(boxed(p, params.box, params.corners).away - 1.5), 0.0);
}
"""

# A knob from the lathe. Its scratches run round it, so where they run toward the lamp and away from it there is a wedge of light on
# either side. Only the mark is turned by the hand: its edge is milled, and that goes with the mark.
TURNED = METAL + WELL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let radius = 0.5 * params.box.x;
    let q = p - vec2(radius);
    let out = length(q);
    let way = q / max(out, 1e-4);
    let angle = atan2(q.y, q.x);
    let set_ = params.turn;
    let toward = normalize(params.lamp - params.place - radius + vec2(0.0, -60.0));
    let rim = radius * 0.80;
    // Fine turning on the face: how each circle leans, all the way round alike.
    let circle_ = floor(out * 2.0);
    let lean = 0.9 * (chance(vec2(circle_, 7.0)) - 0.5) + 0.5 * (chance(vec2(circle_, floor((angle - set_) / TURN * 9.0))) - 0.5);
    let facing = abs(dot(way, toward));                             // 1 where the scratches run square to the way to the lamp
    let wedge = exp(-pow(acos(min(facing, 1.0)) * (2.6 + 1.1 * lean), 2.0));
    let faint = 0.30 * exp(-pow(acos(min(abs(dot(way, normalize(vec2(1.0, 0.5)))), 1.0)) * 4.0, 2.0));
    var face = params.steel.rgb * (0.42 + 0.10 * lean + (1.02 + 0.30 * lean) * wedge + faint);
    // The lip between the face and the milled edge, and the edge: a tooth has one flank to the lamp and one from it.
    let teeth = 60.0;
    let tooth = fract((angle - set_) / TURN * teeth) * 2.0 - 1.0;
    let side = vec2(-way.y, way.x) * sign(tooth) * 0.75 + way * 0.75;
    let milled = params.steel.rgb * (0.52 + 0.62 * dot(side, toward)) * (0.62 + 0.38 * smoothstep(1.0, 0.55, abs(tooth)));
    var color = mix(face, milled, smoothstep(rim - 0.6, rim + 0.6, out));
    let lip = exp(-pow((out - rim) / 1.1, 2.0));
    color = mix(color, vec3(0.62 + 0.40 * dot(way, toward)), 0.85 * lip);
    color *= 1.0 - 0.6 * smoothstep(radius - 1.6, radius, out);
    // The mark is a cut with a little paint in it.
    let along = vec2(cos(set_), sin(set_));
    let mark = within(1.7 - abs(dot(q, vec2(-along.y, along.x)))) * within(dot(q, along) - 0.46 * radius) * within(0.72 * radius - dot(q, along));
    color = mix(color, params.warn.rgb, mark);
    let shade_ = shaded(radius - length(q - vec2(0.0, 8.0)), 15.0) * 0.62;
    let seat = smoothstep(radius + 3.4, radius + 1.6, out);
    return over(over(ink(color, within(radius - out)), ink(vec3(0.05), seat)), ink(vec3(0.0), shade_));
}
"""


# How wide the band of the lamp is; how far a scratch that runs off the level moves it, so that its sides are as ragged as that; and how
# far up and down it goes before the walls are too steep for the scratches to have any.
BAND, RAGGED, REACH = 58.0, 150.0, 520.0


def lamped(place, lamp, **told) -> dict:
    """What a program needs to know of the lamp. ``apart`` is for a row of lamps, and ``nailed`` for one that goes where the plate goes."""
    return {**dict(steel=STEEL, place=place, lamp=lamp, band=BAND, ragged=RAGGED, reach=REACH, apart=0.0, nailed=0.0, slid=0.0, worked=9.0, without=-1.0), **told}


def hangs(time):
    return lambda placed: lamp_at(time())


def plate(place, lamp, *, corners=11.0, awake=1.0, casts=1.0, margin=50, **told):
    """A plate that stands at a place of the screen."""
    return laid(PLATE, margin=margin, corners=corners, awake=awake, casts=float(casts), **lamped(place, lamp, **told))


def cut(ground="#0c0d0f", deep=6.0, corners=None):
    return laid(CUT, margin=9, corners=corners, ground=ground, deep=float(deep), lit=LAMP)


def capped(place, lamp, *, corners=6.0, gap=2.6, breathes=1.0, cut_at=(17.0, 311.0), **told):
    """A cap. ``cut_at`` is where on a larger sheet it was cut from, so that no two have the same scratches."""
    return laid(CAP, margin=12, corners=corners, gap=float(gap), lit=LAMP, warn=WARN, breathes=float(breathes), cut_at=cut_at, **lamped(place, lamp, **told))


def turned(place, lamp):
    return laid(TURNED, margin=24, warn=WARN, turn=lambda placed: placed.own["turn"], **lamped(place, lamp))


RING = METAL + """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    // A half round, turned on the lathe, and nothing within it.
    let round_ = clamp((e.away - 3.5) / 3.5, -1.0, 1.0);
    let toward = normalize(params.lamp - params.place - 0.5 * params.box + vec2(0.0, -60.0));
    let faces = -round_ * dot(e.out, toward);
    let color = params.steel.rgb * (0.50 + 0.55 * max(-faces, 0.0) + 0.9 * exp(-pow((faces + 0.62) * 4.0, 2.0)) - 0.30 * max(faces, 0.0));
    return ink(color, within(e.away) * within(7.0 - e.away));
}
"""


def ringed(place, lamp):
    """The bezel of a dial."""
    return laid(RING, **lamped(place, lamp))


def ridged(pen, placed):
    """The ridges on a fader's cap, with a line of paint in the middle one to read it by."""
    width, height = placed.place[2:4]
    upright = height > 1.2 * width and height < 60
    pen.no_stroke()
    for place in (-6, -3, 0, 3, 6):
        for color, on in ("#00000088", 0), ("#ffffffb0", 1):
            pen.fill(WARN if place == 0 and upright and not on else color)
            if upright:
                pen.rect(width / 2 + 0.72 * place + on - 0.5, 0.22 * height, 1, 0.56 * height)
            else:
                pen.rect(0.26 * width, height / 2 + place + on - 0.5, 0.48 * width, 1)


def dress(place, time, home, awake=lambda placed: 1.0) -> Dress:
    """``place`` answers where on the screen a control stands, from what is placed, and ``home`` where the corner of its window does."""
    lamp = hangs(time)

    def cut_at(placed):
        (x, y), (left, top) = place(placed), home()
        return 0.37 * (x - left) + 40, 0.61 * (y - top) + 900

    cap = lambda **told: capped(place, lamp, cut_at=cut_at, **told)
    return Dress(type=TYPE, mark=lambda role: (lambda pen, placed: None), knob=(24, 32), box=20, track=(22, 20), finishes={
        "window": [plate(place, lamp, awake=awake)],
        "button": [cap()],
        "tick": [laid(JEWEL, margin=9, corners=5.0, lit=GLOW)],
        "choice": [laid(JEWEL, margin=9, lit=WARN)],
        "thumb": [cap(corners=4.0, gap=1.5, breathes=0), ridged],
        "groove": [cut(SLOT, 3)],
        "rail": [cut("#3a3d41", 5, 5.0)],
        "scroll": [cap(corners=5.0, gap=2.2, breathes=0), ridged],
        "progress": [laid(LAMPS, margin=3, corners=4.0, lit=LAMP, warn=WARN, dot=lambda placed: placed.own["turn"])],
        "tab": [cap(corners=5.0, gap=1.8, breathes=0)],
        "field": [cut("#fafbf7", 5, 3.0)],
        "knob": [turned(place, lamp)],
        "tip": [slip("#fffccb", "#fffccb", "#fffccb", 0)],
    })


STYLESHEET = [
    rule(".word", font_size=15.5),
    rule(".off", color="#5d6166"),
    rule(".engraved", text_shadow=Shadow(0, 1, color="#ffffffb0")),
    rule(".control", transition="over 0.1s, down 0.05s, live 0.2s"),
]
