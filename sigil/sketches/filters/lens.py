"""Where the picture is soft: by how near a thing is, by the edge of the lens, and by a filter that knows neither."""

from sigil import Image
from sigil.compositor import Drawing, Node, shader
from sigil.filters import blur

from filters.street import HEIGHT, LONG_TAKE, NEAR_MAP, NEAREST, SHORT, SHORT_TAKE, WIDTH

MOST = 30                                       # the widest disc that is gathered, as its radius in units

# What both programs read: the light a picture had, by its two takes. Where the longer is burnt out the shorter still knows.
LIGHT = """
fn linear(shown: vec3<f32>) -> vec3<f32> {
    return select(pow((shown + 0.055) / 1.055, vec3<f32>(2.4)), shown / 12.92, shown <= vec3<f32>(0.04045));
}
fn coded(light: vec3<f32>) -> vec3<f32> {
    let held = clamp(light, vec3<f32>(0.0), vec3<f32>(1.0));
    return select(1.055 * pow(held, vec3<f32>(1.0 / 2.4)) - 0.055, held * 12.92, held <= vec3<f32>(0.0031308));
}
fn light(uv: vec2<f32>) -> vec3<f32> {
    let long = sample(input0, uv).rgb;
    let burnt = step(0.95, max(long.r, max(long.g, long.b)));
    return mix(linear(long), linear(sample(input1, uv).rgb) * params.times, burnt);
}
"""

# Every point of what is out of focus is a disc, and a pixel is the sum of the discs that reach it. The library has a Gaussian and no
# disc, and no filter that takes how wide from a drawing, so the discs are gathered here. A nearer thing lays its disc over what is
# behind it. A farther one does not reach over what is nearer.
DISC = LIGHT + """
fn wide(nearness: f32) -> f32 { return min(abs(nearness - params.focus) * params.aperture, params.most); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let nearness = sample(input2, uv).r;
    let here = max(wide(nearness), 0.6);
    var total = vec3<f32>(0.0);
    var weight = 0.0;
    // The places stand closest at the middle, where a small disc would else be missed, and each counts for the ring it stands for.
    for (var index = 0; index < 560; index++) {
        let out = pow(f32(index) / 560.0, 0.72);
        let away = out * params.most;
        let angle = f32(index) * 2.399963;
        let at = uv + away * vec2<f32>(cos(angle), sin(angle)) / params.size;
        let there = sample(input2, at).r;
        var disc = max(wide(there), 0.6);
        if (there < nearness - 0.01) { disc = min(disc, here); }
        let share = smoothstep(away - 0.8, away + 0.8, disc) / (disc * disc) * (pow(out, 0.61) + 0.001);
        total += light(at) * share;
        weight += share;
    }
    return vec4<f32>(coded(total / max(weight, 1e-6)), 1.0);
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
              times: float = 2.0 ** SHORT, size=(WIDTH, HEIGHT), most: float = MOST) -> Node:
    """The street as a lens set for ``focus`` metres has it. Without the light that the short take holds, ``times`` is 1."""
    return shader(DISC, street, short if times != 1 else street, near, focus=min(NEAREST / focus, 1.0), aperture=aperture, most=most, times=times, size=size)


def blur_by(drawing: Drawing, by: Drawing, std_deviation: float, share: float = 1.0) -> Node:
    """A drawing blurred by a map: by the whole deviation where that is white, and not at all where it is black."""
    return shader(BLUR_BY, drawing, blur(drawing, std_deviation / 2), blur(drawing, std_deviation), by, share=share)
