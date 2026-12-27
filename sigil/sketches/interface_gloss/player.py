"""A skinned player: a picture of a machine cut out along its own outline, with a readout of liquid crystal and wheels to turn.

The outline is a region of the screen, which was told a row of whole pixels
at a time. A pixel was in the window or out of it, so a curve is a flight of
steps, and nothing of the window could be fainter than whole: there is no
shadow under it. The picture has the same pixels, and its bezel follows the
same steps. A skin is a picture and no more, so its lamp was painted in it and
goes where it goes: beside the metal, whose lamp stays, one sees which is which.

A segment of a liquid crystal is a shutter in a sheet of glass. What is
behind the glass is a grey-green mirror, a little way off, and so every dark
segment throws a shadow on it beside itself. One that is not driven is not
quite clear, and is seen if one looks for it.

A wheel stands half out of its slot and is seen from the side. Its teeth
stand at equal angles, so in the picture they crowd together toward the top
and the foot of it. Each has one flank to the lamp and one from it.
"""

from math import hypot

from sigil import Graphics, Path
from sigil.elements import rule

from interface_gloss.controls import Dress, slip
from interface_gloss.lights import PIXEL, laid

COLUMNS, ROWS = 294, 151                        # of the time's pixels
WIDTH, HEIGHT = COLUMNS * PIXEL, ROWS * PIXEL
TUBE = 236.0                                    # where the skin's painter had a long tube stand, across the picture
LACQUER, PLATE, AMBER = "#1d2430", "#c9ced4", "#ff9d2e"
GLASS, SEGMENT = "#a9b793", "#1b2316"
TYPE = dict(font_family="Geneva, Verdana", font_size=11.5, line_height=1.2, color="#dfe6ee")


def outside(x: float, y: float) -> float:
    """How far outside the machine a place is, less than 0 within it: two round ends of different sizes, a waist and a foot."""
    def bar(x0, y0, x1, y1, r0, r1):
        along = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)))
        return hypot(x - x0 - along * (x1 - x0), y - y0 - along * (y1 - y0)) - (r0 + along * (r1 - r0))

    def joined(first, second, soft):
        blend = max(0.0, min(1.0, 0.5 + 0.5 * (second - first) / soft))
        return second * (1 - blend) + first * blend - soft * blend * (1 - blend)

    return joined(joined(bar(104, 104, 104, 104.1, 102, 102), bar(120, 92, 372, 92, 70, 62), 34), bar(250, 186, 402, 176, 34, 34), 30)


def region() -> Path:
    """The outline as the system was told of it: a list of rectangles, each a run of whole pixels along some rows that are alike."""
    whole, open_ = Path(), {}
    for line in range(ROWS + 1):
        inside = [at for at in range(COLUMNS) if line < ROWS and outside((at + 0.5) * PIXEL, (line + 0.5) * PIXEL) < 0]
        starts = [at for at in inside if at - 1 not in inside]
        runs = {(start, next(at for at in range(start, COLUMNS + 1) if at not in inside)) for start in starts}
        for run in [run for run in open_ if run not in runs]:
            first = open_.pop(run)
            whole.extend(Path.rect(run[0] * PIXEL, first * PIXEL, (run[1] - run[0]) * PIXEL, (line - first) * PIXEL))
        for run in runs:
            open_.setdefault(run, line)
    return whole


# Lacquer over a moulding: black under a clear coat, so nearly all there is to see is the lamp in the coat. A plated bezel follows
# the outline, and mirrors a pale ceiling over a dark horizon.
BODY = """
fn segment(p: vec2<f32>, a: vec2<f32>, b: vec2<f32>, ra: f32, rb: f32) -> f32 {
    let along = clamp(dot(p - a, b - a) / dot(b - a, b - a), 0.0, 1.0);
    return length(p - mix(a, b, along)) - mix(ra, rb, along);
}
fn joined(a: f32, b: f32, soft: f32) -> f32 {
    let blend = clamp(0.5 + 0.5 * (b - a) / soft, 0.0, 1.0);
    return mix(b, a, blend) - soft * blend * (1.0 - blend);
}
fn outside(p: vec2<f32>) -> f32 {
    let head = length(p - vec2(104.0, 104.0)) - 102.0;
    let body = segment(p, vec2(120.0, 92.0), vec2(372.0, 92.0), 70.0, 62.0);
    let foot = segment(p, vec2(250.0, 186.0), vec2(402.0, 176.0), 34.0, 34.0);
    return joined(joined(head, body, 34.0), foot, 30.0);
}
fn room(climbs: f32) -> vec3<f32> {
    let above = mix(vec3(0.92, 0.95, 0.98), vec3(0.42, 0.50, 0.60), smoothstep(0.75, 0.02, climbs));
    let below = mix(vec3(0.05, 0.06, 0.08), vec3(0.52, 0.47, 0.42), smoothstep(-0.05, -0.85, climbs));
    return mix(below, above, smoothstep(-0.03, 0.03, climbs));
}
fn coat(at: vec2<f32>) -> vec4<f32> {
    // One colour to a pixel of the picture, worked out at its middle, as the region was.
    let p = (floor(at / params.cell) + 0.5) * params.cell;
    let away = -outside(p);
    let out = normalize(vec2(outside(p + vec2(0.5, 0.0)) - outside(p - vec2(0.5, 0.0)), outside(p + vec2(0.0, 0.5)) - outside(p - vec2(0.0, 0.5))) + 1e-5);
    let across = p.x - params.tube;
    // The bezel is a half round, seven units wide.
    let round_ = clamp((away - 3.5) / 3.5, -1.0, 1.0);
    let leans = -round_ * out;
    let plated = room(-leans.y * 0.95 + 0.10 * leans.x)
        + vec3(0.7) * exp(-pow((across * 0.004 + 1.3 * leans.x) * 2.0, 2.0)) * smoothstep(0.6, 0.0, abs(leans.y));
    // The body: a round shoulder from the bezel in, and a flat field crowned a little toward the viewer.
    let turned = 1.0 - clamp((away - 7.0) / 26.0, 0.0, 1.0);
    let shoulder = out * turned * turned * 0.9;
    let crown = vec2(0.0, (p.y - 100.0) / 260.0);
    let climbs = -(shoulder.y + crown.y);
    let fresnel = 0.05 + 0.55 * pow(turned, 3.0);
    let tube = exp(-pow((across + 330.0 * shoulder.x + 60.0 * crown.y) / 46.0, 2.0));
    var lacquer = params.lacquer.rgb * (0.75 + 0.7 * max(climbs, 0.0)) + room(climbs) * fresnel + vec3(0.80, 0.90, 1.0) * tube * 0.36;
    lacquer *= 1.0 - 0.6 * smoothstep(3.0, 0.0, away - 7.0);
    var color = mix(plated * params.plate.rgb * 1.12, lacquer, smoothstep(6.6, 7.4, away));
    color *= 1.0 - 0.6 * smoothstep(2.0, 0.0, away);
    return ink(color, 1.0);
}
"""

# A key of the same lacquer in a plated rim. The lamp is under it, and shows through its lettering and round its foot.
KEY = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let v = p.y / params.box.y;
    let down = params.down;
    let rim = within(e.away) - within(e.away - 2.0);
    let plated = mix(vec3(0.94, 0.96, 0.98), vec3(0.20, 0.23, 0.27), smoothstep(-0.25, 0.15, e.out.y)) + vec3(0.25) * smoothstep(0.6, 1.0, e.out.y);
    let gloss = mix(0.42, 0.13, v / 0.46) * step(v, 0.46) * (1.0 - 0.75 * down);
    let breath = smoothstep(-0.5, 0.5, sin(frame.time * 4.4));      // a small bulb, slow to heat and slow to go out
    let lit = max(max(params.live * mix(1.0, 0.25 + 0.75 * breath, params.breathes), 0.45 * params.over), down);
    var face = mix(params.lacquer.rgb * 1.25, params.amber.rgb, 0.10 * lit) + gloss + params.amber.rgb * lit * exp(-(1.0 - v) * 3.0) * 0.85;
    face *= 1.0 - 0.45 * down * smoothstep(8.0, 0.0, p.y);
    face = mix(face, vec3(0.30, 0.33, 0.37), 0.6 * params.off);
    let color = mix(face, plated * (1.0 - 0.45 * params.off), rim);
    let ring = (within(e.away - 2.5) - within(e.away - 4.0)) * params.focus;
    let seat = shaded(e.away + 1.5, 4.0);
    return over(ink(mix(color, params.amber.rgb, ring), within(e.away)), ink(vec3(0.0), 0.7 * seat));
}
"""

WHEEL = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, vec4(4.0));
    let middle = 0.5 * params.box - vec2(0.0, 0.0);
    let q = (p - middle) / (middle - vec2(4.0, 3.0));
    // How far round the wheel a place is: the arcsine of how high it stands.
    let round_ = asin(clamp(q.y, -1.0, 1.0));
    let teeth = (round_ + params.turn) / TURN * 44.0;
    let tooth = fract(teeth) * 2.0 - 1.0;
    let faces = vec3(0.0, sin(round_), cos(round_));
    let flank = sign(tooth) * 0.8;
    let leans = sin(round_ + flank * 0.75);
    let lit = 0.30 + 0.62 * max(-leans, 0.0) + 0.22 * exp(-pow((sin(round_) + 0.42) * 3.2, 2.0));
    let valley = smoothstep(0.98, 0.70, abs(tooth));
    var color = params.plate.rgb * lit * mix(0.35, 1.0, valley) * mix(0.35, 1.0, faces.z);
    color *= 1.0 - 0.5 * smoothstep(0.82, 1.0, abs(q.x));
    let inside = step(abs(q.x), 1.0) * step(abs(q.y), 1.0);
    let hole = ink(vec3(0.02), within(e.away));
    let lip = (within(e.away + 1.5) - within(e.away)) * smoothstep(-0.6, 1.0, e.out.y);
    return over(over(ink(color, inside * within(e.away)), hole), ink(vec3(0.75, 0.80, 0.86), 0.8 * lip));
}
"""

# The back of the readout: a brushed mirror under a green filter, with the wall of the case shading its head, and smoked glass over all.
CRYSTAL = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let inner = boxed(p - 4.0, params.box - 8.0, max(params.corners - 4.0, vec4(1.0)));
    let v = p.y / params.box.y;
    var back = params.glass.rgb * (0.96 + 0.05 * (noise(p * vec2(0.9, 0.12)) - 0.5) + 0.10 * (v - 0.5));
    back *= 1.0 - 0.42 * shaded(-boxed(p - vec2(4.0, 9.0), params.box - vec2(4.0, 8.0), vec4(4.0)).away, 9.0);
    let across = p.x - 0.55 * p.y - 0.60 * params.box.x;
    let glare = 0.13 * smoothstep(0.0, 1.5, across) * smoothstep(64.0, 62.5, across);
    back += glare;
    let walls = mix(vec3(0.02), vec3(0.30, 0.34, 0.38), smoothstep(0.0, 1.0, e.out.y));
    let color = mix(walls, back, within(inner.away));
    return ink(color, within(e.away));
}
"""

# The seven bars of a digit, each a line with its ends cut on the slant, in a box one wide and nearly two high.
BARS = {"a": ((0, 0), (1, 0)), "b": ((1, 0), (1, 1)), "c": ((1, 1), (1, 2)), "d": ((0, 2), (1, 2)), "e": ((0, 1), (0, 2)), "f": ((0, 0), (0, 1)),
        "g": ((0, 1), (1, 1))}
DRIVEN = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", " ": ""}


def bars(size: float, thick: float) -> dict[str, Path]:
    """The bars of a digit ``size`` wide, leaning by a tenth, each cut off where the next begins."""
    made = {}
    for name, ((x0, y0), (x1, y1)) in BARS.items():
        gap, half = 0.8 + 0.12 * thick, thick / 2
        if y0 == y1:
            line = [(gap, 0), (gap + half, -half), (size - gap - half, -half), (size - gap, 0), (size - gap - half, half), (gap + half, half)]
            line = [(x, y + y0 * size) for x, y in line]
        else:
            line = [(0, gap), (half, gap + half), (half, size - gap - half), (0, size - gap), (-half, size - gap - half), (-half, gap + half)]
            line = [(x + x0 * size, y + y0 * size) for x, y in line]
        made[name] = Path.polygon([(x - 0.10 * (y - size), y) for x, y in line])
    return made


def digits(pen: Graphics, words: str, x: float, y: float, size: float, thick: float):
    """Digits driven on and off. The dark of a bar lies in the glass, and its shadow on the mirror a little below and beside it."""
    shapes = bars(size, thick)
    pen.no_stroke()
    for color, moved, all_ in ((0.08, 0.10, 0.06, 0.26), 2.6, False), ((*(0.10, 0.13, 0.08), 0.07), 0, True), (SEGMENT, 0, False):
        at = x
        for letter in words:
            with pen.state():
                pen.translate(at + moved, y + 1.2 * moved)
                pen.fill(color)
                if letter == ":":
                    for dot in 0.6, 1.4:
                        pen.rect(-0.5 * thick, dot * size - thick / 2, thick, thick)
                else:
                    for name, shape in shapes.items():
                        if all_ or name in DRIVEN[letter]:
                            pen.path(shape)
            at += 0.55 * size if letter == ":" else 1.42 * size


def levels(pen: Graphics, heights, x: float, y: float, wide: float, high: float):
    """Bars of a level meter, ten shutters high, over their shadows and over the shutters that are open."""
    pen.no_stroke()
    step, count = wide / len(heights), 9
    for color, moved, all_ in ((0.08, 0.10, 0.06, 0.24), 2.2, False), ((0.10, 0.13, 0.08, 0.06), 0, True), (SEGMENT, 0, False):
        pen.fill(color)
        for place, level in enumerate(heights):
            for rung in range(count if all_ else round(level * count)):
                pen.rect(x + place * step + moved, y + high - (rung + 1) * high / count + 1.2 * moved, step - 1.6, high / count - 1.4)


def dress() -> Dress:
    return Dress(type=TYPE, mark=lambda role: (lambda pen, placed: None), height=22, gap=4, box=16, finishes={
        "window": [laid(BODY, cut=True, lacquer=LACQUER, plate=PLATE, corners=0.0, cell=PIXEL, tube=TUBE)],
        "button": [laid(KEY, margin=4, corners=5.0, lacquer=LACQUER, amber=AMBER, breathes=1.0)],
        "key": [laid(KEY, margin=4, lacquer=LACQUER, amber=AMBER, breathes=0.0)],
        "wheel": [laid(WHEEL, margin=2, plate=PLATE, turn=lambda placed: placed.own["turn"])],
        "tip": [slip(GLASS, GLASS, SEGMENT, 0)],
        "crystal": [laid(CRYSTAL, corners=8.0, glass=GLASS)],
    })


STYLESHEET = [
    rule(".word", font_size=11),
    rule(".off", color="#8a929b"),
    rule(".control", transition="over 0.0s, down 0.0s, live 0.0s"),
]
