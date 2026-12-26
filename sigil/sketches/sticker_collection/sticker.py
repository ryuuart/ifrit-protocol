"""A sticker made of a picture: where the knife goes round it, and the sheet it is cut from, lifted by a corner.

Nothing here knows what the picture is. The line of the knife is worked out from its alpha alone, frame by frame, and
the sheet is bent as a sheet can be, straight in one direction and round a cylinder in the other, so that nothing stretches.
"""

from math import pi

from sigil import Graphics
from sigil.compositor import shader

PICTURE = 512       # the pixels of a picture are counted so, whatever it has; every length below is one of these
STROKE = 8          # the white between the picture and the knife
TURN = 18           # the tightest turn of the knife round an inner corner
SHEET = 0.575       # half the sheet's width, in pictures: past the knife on every side, so that the waste stays in one piece
ROOM = 1.3          # how much wider than the picture its place on the page is, for the sheet and what it lifts
CURL = 26           # the radius that the sheet is bent round
CORNER = 150        # how far out from the middle the sticker is bent while only its corner is up
MAGENTA = "#ec008c"

# When, in seconds, the picture lies on a sheet, the knife has been round it, what is left over has been pulled off, the
# corner of the sticker comes up, all of it is lifted, and it is gone.
LAID, CUT, WEEDED, LIFTED, LEAVES, GONE = 0.4, 2.0, 3.0, 3.6, 4.4, 5.0

# How far each place is from the nearest that is looked for, up to `FAR` pixels. Worked out along each row first, and then
# down each column of what the rows said: of the places on a column the nearest is the one for which both ways together
# are the shortest. No filter answers a distance from an alpha, which is why these passes are written here.
FAR = 32
ALONG = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var best = 1.0;
    for (var step = -32; step <= 32; step++) {
        // The edge between two places is found by where it is crossed.
        let there = sought(uv + vec2<f32>(f32(step) / params.span, 0.0));
        if (there >= 0.5) { best = min(best, max(0.0, abs(f32(step)) - min(there, 1.0) + 0.5) / 32.0); }
    }
    return vec4<f32>(best, best, best, 1.0);
}
"""
DOWN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var best = 1.0;
    for (var step = -32; step <= 32; step++) {
        let along = sample(input0, uv + vec2<f32>(0.0, f32(step) / params.span)).r;
        if (along < 0.995) { best = min(best, length(vec2<f32>(along, f32(step) / 32.0))); }
    }
    return vec4<f32>(best, best, best, 1.0);
}
"""
# What is looked for, at least half where it is: what belongs to a picture, or what is further than `edge` from it.
IN_PICTURE = """
fn sought(at: vec2<f32>) -> f32 {
    let place = (at - 0.5) * params.span / 512.0 + 0.5;
    if (any(abs(place - 0.5) > vec2<f32>(0.5))) { return 0.0; }
    return sample(input0, place).a - params.least + 0.5;
}
"""
OUTSIDE = "fn sought(at: vec2<f32>) -> f32 { return (sample(input0, at).r * 32.0 - params.edge) / 2.0 + 0.5; }"

STICKER = """
const PI = 3.14159265;
fn over(top: vec4<f32>, under: vec4<f32>) -> vec4<f32> { return top + under * (1.0 - top.a); }
fn picture(p: vec2<f32>) -> vec4<f32> {
    let at = p / 512.0 + 0.5;
    if (any(at < vec2<f32>(0.0)) || any(at > vec2<f32>(1.0))) { return vec4<f32>(0.0); }
    return sample(input0, at);
}
// How far inside the line of the knife a place is.
fn inside(p: vec2<f32>) -> f32 {
    let at = clamp(p / params.span + 0.5, vec2<f32>(0.01), vec2<f32>(0.99));
    return sample(input1, at).r * 32.0 - params.turn;
}
fn within(p: vec2<f32>) -> f32 {
    let corner = abs(p) - vec2<f32>(params.sheet - 14.0);
    return 14.0 - length(max(corner, vec2<f32>(0.0))) - min(max(corner.x, corner.y), 0.0);
}
fn cover(far: f32) -> f32 { return clamp(far / params.pixel + 0.5, 0.0, 1.0); }

// The sheet has two parts, what is cut out and what is left over. Before the knife has been round they are one.
fn part(p: vec2<f32>, waste: bool) -> f32 {
    if (waste) { return min(within(p), select(-inside(p), 100.0, params.cut < 1.0)); }
    return inside(p);
}
// Window light on the laminate, in two bands that stay where they are while the sheet moves under them.
fn shine(p: vec2<f32>) -> f32 {
    let t = dot(p, vec2<f32>(0.80, 0.60)) + 12.0 * sin(p.y / 90.0);
    return smoothstep(-250.0, -205.0, t) * (1.0 - smoothstep(-150.0, -130.0, t)) +
        0.6 * smoothstep(-112.0, -104.0, t) * (1.0 - smoothstep(-90.0, -84.0, t));
}
fn front(p: vec2<f32>, q: vec2<f32>, waste: bool) -> vec4<f32> {
    let far = part(q, waste);
    let mask = cover(far);
    var film = mix(vec4<f32>(0.97, 0.97, 0.96, 1.0), vec4<f32>(0.075, 0.08, 0.085, 0.085), params.clear);
    // The cut edge of the sheet is seen: it catches the lamp on one side and is dark on the other.
    let rim = 1.0 - smoothstep(0.5, 4.0, far);
    let slope = part(q + vec2<f32>(-1.5, -2.0), waste) - part(q + vec2<f32>(1.5, 2.0), waste);
    let lit = clamp(-slope / 5.0, -1.0, 1.0) * rim;
    film += mix(vec4<f32>(0.0), vec4<f32>(0.34), params.clear * rim * (0.35 + 0.65 * max(lit, 0.0)));
    var color = film;
    if (!waste || params.cut < 1.0) { color = over(picture(q), film); }
    color = vec4<f32>(color.rgb * (1.0 + 0.16 * min(lit, 0.0)), color.a);
    // Once it is stuck a thumb goes over it, and the light with it.
    let thumb = abs(dot(p, vec2<f32>(0.8, 0.6)) - mix(-420.0, 420.0, params.pressed));
    color += (1.0 - color) * (0.13 * shine(p) + 0.35 * params.pressed * (1.0 - smoothstep(0.0, 60.0, thumb)));
    return color * mask;
}
fn back(q: vec2<f32>, waste: bool) -> vec4<f32> {
    let far = part(q, waste);
    var glue = mix(vec4<f32>(0.80, 0.79, 0.765, 1.0), vec4<f32>(0.10, 0.10, 0.105, 0.14), params.clear);
    if (!waste) {
        let print = picture(q);
        let through = vec4<f32>(mix(glue.rgb, over(print, glue).rgb, 0.07), 1.0);
        glue = select(through, over(print * 0.9, glue), params.clear > 0.5);
    }
    return glue * cover(far) * (1.1 - 0.10 * smoothstep(0.0, 4.0, far));
}
// The sheet with its corner lifted. `start` is where along `lift` it leaves the ground.
fn sheet(p: vec2<f32>, start: f32, waste: bool) -> vec4<f32> {
    let along = dot(p, params.lift);
    let past = along - start;
    let radius = params.curl;
    var seen = vec4<f32>(0.0);
    // Its shadow on the ground: soft, and as far off as the sheet is high.
    let near = p - vec2<f32>(3.0, 5.0);
    // Through clear film there is none to be seen: it lets the light through and is flat on the wall.
    if (dot(near, params.lift) < start) {
        let through = params.clear * cover(part(p, waste)) * (1.0 - picture(p).a);
        seen = vec4<f32>(0.0, 0.0, 0.0, 0.42 * smoothstep(-10.0, 5.0, part(near, waste)) * (1.0 - through));
    }
    if (past > -4.0) {
        let edge = p - params.lift * (past + radius * 0.7);
        let bow = (1.0 - smoothstep(0.4 * radius, 2.6 * radius, past)) * smoothstep(-17.0, 20.0, part(edge, waste));
        seen = over(vec4<f32>(0.0, 0.0, 0.0, 0.46 * bow), seen);
    }
    if (past <= 0.0) { seen = over(front(p, p, waste), seen); }
    if (past > 0.0 && past < radius) {
        // It goes up round the cylinder, and over the top of that comes back.
        let angle = asin(past / radius);
        let low = front(p, p + params.lift * (radius * angle - past), waste);
        seen = over(vec4<f32>(low.rgb * (1.0 - 0.45 * past / radius), low.a), seen);
    }
    if (past < radius) {
        let angle = select(PI - asin(clamp(past / radius, 0.0, 1.0)), PI, past <= 0.0);
        let length = select(radius * angle, PI * radius - past, past <= 0.0);
        let q = p + params.lift * (length - past);
        // What is lifted darkens what it hangs over.
        let hung = p + vec2<f32>(-9.0, -13.0);
        let drop = dot(hung, params.lift) - start;
        if (drop < radius) {
            let other = hung + params.lift * (PI * radius - 2.0 * drop);
            let dark = 0.38 * smoothstep(-12.0, 16.0, part(other, waste)) * mix(1.0, 0.4, params.clear);
            seen = vec4<f32>(seen.rgb * (1.0 - dark), seen.a);
        }
        let turned = back(q, waste);
        let round = 0.62 + 0.62 * sin(angle * 0.5 + 0.35) * smoothstep(PI * 0.5, PI * 0.8, angle);
        let light = select(round, 1.0 + 0.10 * smoothstep(-120.0, 0.0, past), past <= 0.0);
        seen = over(vec4<f32>(min(turned.rgb * light, vec3<f32>(turned.a)), turned.a), seen);
    }
    return seen;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = (uv - 0.5) * params.span;
    var seen = vec4<f32>(0.0);
    if (params.cut >= 1.0) { seen = sheet(p, params.leave, false); }
    if (params.weed > -400.0) { seen = over(sheet(p, params.weed, true), seen); }
    seen = seen * params.laid;
    if (params.cut < 1.0 && params.laid >= 1.0) {
        // The knife goes round once by the clock, and leaves its line behind it.
        let clock = fract(atan2(p.x, -p.y) / (2.0 * PI));
        let far = abs(inside(p));
        seen = over(params.ink * cover(1.5 - far) * step(clock, params.cut), seen);
        // The blade stands where the line is met from outside, that way from the middle.
        let toward = vec2<f32>(sin(params.cut * 2.0 * PI), -cos(params.cut * 2.0 * PI));
        var out = params.span * 0.5;
        while (out > 8.0 && inside(toward * out) < 0.0) { out -= 3.0; }
        let head = distance(p, toward * out);
        seen = over(vec4<f32>(0.0, 0.0, 0.0, 1.0) * cover(8.0 - head) * step(8.0, out), seen);
        seen = over(vec4<f32>(1.0) * cover(3.0 - head) * step(8.0, out), seen);
    }
    return seen;
}
"""


def pass_over(program: str, drawing, size: float, **told) -> Graphics:
    """A picture of distances, made by one of the programs above from another picture.

    A drawing that is handed to a program is laid on the ground of that program at the size it has, and not stretched
    over it, so every one of these is as large as the sticker's own place."""
    pen = Graphics(size, size)
    pen.image(shader(program, drawing, span=PICTURE * ROOM, **told), 0, 0, size, size)
    return pen


def knife_line(picture, size: float, least: float) -> Graphics:
    """How far inside the line of the knife each place is.

    The picture is made fatter by the stroke and one turn of the knife, and thinner again by the turn, which fills the
    corners that a blade cannot follow. What has an alpha of ``least`` belongs to the picture."""
    away = pass_over(DOWN, pass_over(IN_PICTURE + ALONG, picture, size, least=least), size)
    return pass_over(DOWN, pass_over(OUTSIDE + ALONG, away, size, edge=float(STROKE + TURN)), size)


def eased(share: float) -> float:
    share = min(1, max(0, share))
    return share * share * (3 - 2 * share)


def sticker(picture, moment: float, size: float, pixel: float, *, clear: bool, lift: tuple[float, float]):
    """The sheet and what is cut from it at a moment of the making, in seconds from its beginning, on a square ``size`` wide.

    ``lift`` is which way, one long, it is taken off. ``clear`` says that it is cut from clear film and not from white,
    and ``pixel`` is how many units a pixel of the page is wide.
    """
    span = PICTURE * ROOM
    past = span * 0.75          # so far out that nothing of the sheet is there
    # The corner comes up a little, waits for the hand, and then the whole goes.
    corner, whole = eased((moment - LIFTED) / 0.4), eased((moment - LEAVES) / (GONE - LEAVES))
    leave = past - (past - CORNER) * corner - (past + CORNER) * whole
    # The waste starts to leave once the knife has been round, and from then on it is a sheet of its own.
    weed = past - 2 * past * eased((moment - CUT) / (WEEDED - CUT)) if moment < WEEDED else -1e3
    thumb = (moment - WEEDED) / 0.6
    return shader(
        STICKER, picture, knife_line(picture, size, 0.03 if clear else 0.5), span=span, pixel=pixel * span / size,
        turn=float(TURN), sheet=PICTURE * SHEET, curl=float(CURL), clear=float(clear), lift=lift, ink=MAGENTA, leave=leave,
        laid=eased(moment / LAID), cut=min(1, max(0, (moment - LAID) / (CUT - LAID))), weed=weed,
        pressed=thumb if 0 < thumb < 1 else 0.0)
