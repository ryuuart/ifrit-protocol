"""Where the picture is soft: by how near a thing is, by the edge of the lens, and by a filter that knows neither."""

from sigil import Image
from sigil.compositor import Drawing, Node, shader
from sigil.filters import blur

from filters.street import HEIGHT, LONG_TAKE, NEAR_MAP, NEAREST, SHORT, SHORT_TAKE, WIDTH

MOST = 36                                       # the widest disc that is gathered, as its radius in units

# Between the numbers of a picture and the light they stand for.
CODES = """
fn linear(shown: vec3<f32>) -> vec3<f32> {
    return select(pow((shown + 0.055) / 1.055, vec3<f32>(2.4)), shown / 12.92, shown <= vec3<f32>(0.04045));
}
fn coded(light: vec3<f32>) -> vec3<f32> {
    let held = clamp(light, vec3<f32>(0.0), vec3<f32>(1.0));
    return select(1.055 * pow(held, vec3<f32>(1.0 / 2.4)) - 0.055, held * 12.92, held <= vec3<f32>(0.0031308));
}
"""

# The light a picture had, by its two takes. Where the longer is burnt out the shorter still knows.
LIGHT = CODES + """
fn light(uv: vec2<f32>) -> vec3<f32> {
    let long = sample(input0, uv).rgb;
    let burnt = step(0.95, max(long.r, max(long.g, long.b)));
    return mix(linear(long), linear(sample(input1, uv).rgb) * params.times, burnt);
}
"""

# Every point of what is out of focus is a disc, and a pixel is the sum of the discs that reach it. The library has a Gaussian and no
# disc, and no filter that takes how wide from a drawing, so the discs are gathered here, in two sums. What stands before the plane that
# is sharp, and nearest of what reaches this pixel, lies over the rest, as densely as its discs cover it. Of the rest, a farther thing
# does not reach over a nearer one.
DISC = LIGHT + """
fn wide(nearness: f32) -> f32 { return clamp(abs(nearness - params.focus) * params.aperture, 0.4, params.most); }
// The places stand closest at the middle, where a small disc would else be missed.
fn place(index: f32) -> vec3<f32> {
    let away = pow(index / params.readings, 0.72) * params.most;
    let angle = index * 2.399963;
    return vec3<f32>(away * vec2<f32>(cos(angle), sin(angle)) / params.size, away);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let nearness = sample(input2, uv).r;
    let here = wide(nearness);
    var close = nearness;
    for (var index = 0.5; index < params.readings; index += 2.0) {
        let at = place(index);
        let there = sample(input2, uv + at.xy).r;
        if (wide(there) > at.z) { close = max(close, there); }
    }
    var far = nearness;
    for (var index = 0.5; index < params.readings; index += 2.0) {
        let at = place(index);
        if (at.z < wide(close) + 2.0) { far = min(far, sample(input2, uv + at.xy).r); }
    }
    // A wall that goes off slantwise is one thing, and only a step in nearness parts one thing from another.
    let split = select(max((close + far) / 2.0, params.focus + 0.02), 2.0, close - far < 0.1);
    let before = nearness > split;
    var behind = vec4<f32>(0.0);
    var over = vec4<f32>(0.0);
    for (var index = 0.5; index < params.readings; index += 1.0) {
        let at = place(index);
        let there = sample(input2, uv + at.xy).r;
        var disc = wide(there);
        // Each place counts for the ring that it stands for.
        let ring = 1.44 * params.most * params.most * pow(at.z / params.most, 0.61) / params.readings;
        if (there > split) {
            over += vec4<f32>(light(uv + at.xy), 1.0) * smoothstep(at.z - 0.5, at.z + 0.5, disc) * ring / (disc * disc);
        } else {
            if (there < nearness - 0.01) { disc = min(disc, here); }
            // Of what a soft thing hides there is no picture: it is guessed from what is seen round it, and most from the nearest.
            let guessed = ring / pow(at.z + 0.5, 3.0);
            behind += vec4<f32>(light(uv + at.xy), 1.0) * select(smoothstep(at.z - 0.5, at.z + 0.5, disc) * ring / (disc * disc), guessed, before);
        }
    }
    let covered = select(clamp(over.a, 0.0, 1.0), 1.0, behind.a < 1e-6);
    let total = mix(behind.rgb / max(behind.a, 1e-6), over.rgb / max(over.a, 1e-6), covered);
    return vec4<f32>(coded(total), 1.0);
}
"""

# A picture made softer where a map is white: the sharp one, and it under half a blur and the whole of it, each mixed with the next.
BLUR_BY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let level = 2.0 * clamp(sample(input3, uv).r * params.share, 0.0, 1.0);
    return mix(mix(sample(input0, uv), sample(input1, uv), min(level, 1.0)), sample(input2, uv), max(level - 1.0, 0.0));
}
"""


def width_of_disc(distance: float, focus: float, aperture: float) -> float:
    """How far a point at a distance spreads, as a radius in units, with the lens set for another."""
    return abs(NEAREST / distance - NEAREST / focus) * aperture


def defocused(street: Drawing = LONG_TAKE, *, focus: float, aperture: float, short: Image = SHORT_TAKE, near: Image = NEAR_MAP,
              times: float = 2.0 ** SHORT, size=(WIDTH, HEIGHT), most: float = MOST, readings: int = 760) -> Node:
    """The street as a lens set for ``focus`` metres has it. Without the light that the short take holds, ``times`` is 1."""
    return shader(DISC, street, short if times != 1 else street, near, focus=min(NEAREST / focus, 1.0), aperture=aperture, most=most, times=times, size=size, readings=readings)


def blur_by(drawing: Drawing, by: Drawing, std_deviation: float, share: float = 1.0) -> Node:
    """A drawing blurred by a map: by the whole deviation where that is white, and not at all where it is black."""
    return shader(BLUR_BY, drawing, blur(drawing, std_deviation / 2), blur(drawing, std_deviation), by, share=share)
