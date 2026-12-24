"""Eight balls of glass that merge into one body over a field of bright lines, their centres tied by bundles of curves.

Every ball is a field that falls off with distance, and the glass is
wherever the eight together are strong enough, so balls that drift near
one another grow a neck and join. The way the sum falls is the way the glass
bends what is behind it, red a little further than blue, and it lights the
rim cyan, the side towards the light a hot cream and the far side violet.
One program works out the lines and the glass, so the lines are found where
the glass bends them to and stay sharp however far it does.

EDIT THESE FIRST
  balls() — where each ball is at a time, and how large.
  LINKS — which balls a bundle of curves joins.
  THRESHOLD — how strong the sum must be to be glass: lower and the balls swell and merge.
  STRENGTH — how far the glass bends what is behind it, in units.
"""

from math import cos, hypot, sin

from sigil import Path, sketch
from sigil.compositor import shader

THRESHOLD = 1.16
STRENGTH = 42.0
LINKS = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (0, 6), (1, 6), (0, 7), (1, 7), (2, 6), (4, 6), (3, 7), (5, 7)]

GLASS = """
// Two warped lattices, cyan and magenta, and an amber spiral, darker towards the edges of the frame.
fn lines(at: vec2<f32>) -> vec3<f32> {
    let from_middle = at / params.size - 0.5;
    let radius = length(from_middle);
    let angle = atan2(from_middle.y, from_middle.x);
    let x = from_middle.x + 0.075 * sin(from_middle.y * 8.0 - frame.time * 0.72);
    let y = from_middle.y + 0.085 * sin(from_middle.x * 7.0 + frame.time * 0.58);
    let cyan = 1.0 - smoothstep(0.030, 0.095, abs(sin(x * 43.0 + sin(y * 12.0) * 3.8)));
    let magenta = 1.0 - smoothstep(0.026, 0.088, abs(sin(y * 37.0 + sin(x * 10.0) * 4.6)));
    let amber = 1.0 - smoothstep(0.020, 0.072, abs(sin(radius * 70.0 - angle * 5.0 - frame.time * 1.25)));
    let light = vec3(0.004, 0.010, 0.032) + vec3(0.02, 0.90, 1.18) * cyan
        + vec3(0.92, 0.08, 1.28) * magenta + vec3(0.965, 0.302, 0.029) * amber;
    return light * (1.0 - 0.62 * smoothstep(0.26, 0.78, radius));
}

// How strong one ball's field is here, and the way it falls.
fn pull(at: vec2<f32>, ball: vec3<f32>) -> vec3<f32> {
    let away = at - ball.xy;
    let square = max(dot(away, away), 4.0);
    return vec3(1.0, away / square) * ball.z * ball.z / square;
}

fn gleam(normal: vec3<f32>, towards: vec3<f32>, tightness: f32) -> f32 {
    return pow(max(dot(normal, normalize(towards)), 0.0), tightness);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let sum = pull(at, params.ball0) + pull(at, params.ball1) + pull(at, params.ball2) + pull(at, params.ball3)
        + pull(at, params.ball4) + pull(at, params.ball5) + pull(at, params.ball6) + pull(at, params.ball7);
    let field = sum.x;
    let outward = normalize(sum.yz + 0.0001);
    let glass = smoothstep(params.threshold * 0.86, params.threshold * 1.02, field);
    let depth = smoothstep(params.threshold, params.threshold * 4.2, field);
    let edge = 1.0 - smoothstep(params.threshold * 0.98, params.threshold * 1.34, field);

    let shimmer = 0.95 + 0.07 * sin(frame.time * 1.7 + field * 0.82);
    let bend = -outward * params.strength * (0.20 + 0.80 * depth) * shimmer;
    let bent = vec3(lines(at + bend * 1.075).r, lines(at + bend).g, lines(at + bend * 0.925).b);

    let normal = normalize(vec3(outward * (0.80 - 0.24 * depth), 0.60 + 0.40 * depth));
    let ripple = pow(max(sin(field * 11.0 - frame.time * 1.8), 0.0), 18.0);
    let lit = bent * (1.12 + 0.32 * depth)
        + vec3(0.295, 1.206, 1.822) * edge
        + vec3(4.004, 3.312, 1.747) * gleam(normal, vec3(-0.52, -0.62, 0.58), 42.0)
        + vec3(1.387, 0.626, 2.339) * gleam(normal, vec3(0.70, 0.10, 0.70), 68.0)
        + vec3(0.126, 0.454, 0.563) * ripple * depth;
    return vec4(lines(at) * (1.0 - glass) + min(lit * glass, vec3(1.0)), 1.0);
}
"""

# Cyan at the top of the frame to magenta at its foot, with pulses of pearl running up across it.
INK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pulse = 0.5 + 0.5 * sin((uv.x * 1.3 + uv.y) * 19.0 - frame.time * 3.2);
    let ink = mix(vec3(0.16, 1.18, 1.32), vec3(1.18, 0.28, 1.20), uv.y * 0.72 + pulse * 0.18);
    return vec4(mix(ink, vec3(1.40, 1.32, 1.18), 0.82 * pow(pulse, 7.0)), 0.86);
}
"""


def balls(time):
    """Each ball at a time: its centre and its radius."""
    return [
        (302 + 22 * sin(time * 0.47), 352 + 17 * cos(time * 0.54), 112),
        (418 + 24 * cos(time * 0.43), 360 + 20 * sin(time * 0.51), 108),
        (132 + 88 * sin(time * 0.82), 224 + 42 * cos(time * 0.91), 88),
        (142 + 82 * cos(time * 0.68 + 0.4), 514 + 48 * sin(time * 0.77), 92),
        (584 - 86 * sin(time * 0.71 + 2), 220 + 48 * sin(time * 0.88 + 1.2), 90),
        (578 - 84 * cos(time * 0.73 + 1.1), 520 + 42 * cos(time * 0.84), 96),
        (356 + 74 * sin(time * 0.66 + 1.7), 102 + 88 * cos(time * 0.63 + 0.8), 82),
        (366 + 70 * cos(time * 0.61 + 2.5), 610 - 78 * cos(time * 0.63 + 0.8), 88),
    ]


def tendril(start, end, index, time, aside):
    """A curve from one ball's centre to another's that sways to either side, its middle moved over by `aside`."""
    (x, y, _), (end_x, end_y, _) = start, end
    across, down = end_x - x, end_y - y
    length = max(hypot(across, down), 1)
    curl = sin(time * (0.74 + index * 0.017) + index * 1.71) * (66 + index * 17 % 52)
    ripple = 38 * cos(time * 1.13 + index * 0.83)

    def control(share, off):
        """The place that share of the way along, and so far off the straight line."""
        return x + across * share - down / length * off, y + down * share + across / length * off

    path = Path()
    path.move_to(x, y)
    path.bezier_curve_to(*control(0.28, curl + aside), *control(0.72, ripple - 0.58 * curl + aside), end_x, end_y)
    return path


@sketch(size=(720, 720), capture_at=1 / 15)
class RefractiveMetaballs:
    def draw(self):
        canvas, size, time = self.context.canvas, self.context.size, self.context.clock.time
        glass = balls(time)
        canvas.image(shader(GLASS, size=size, threshold=THRESHOLD, strength=STRENGTH,
                            **{f"ball{index}": ball for index, ball in enumerate(glass)}), 0, 0, *size)

        def weave(paint, weight, aside):
            """A curve for every link, each adding its light to those it crosses."""
            canvas.stroke(paint)
            canvas.stroke_width(weight)
            for index, (start, end) in enumerate(LINKS):
                canvas.instances(tendril(glass[start], glass[end], index, time, aside), [(0, 0)],
                                 blend_mode="plus-lighter")

        canvas.no_fill()
        canvas.stroke_linecap("round")
        weave("rgb(30 205 255 / 11.8%)", 5, 0)
        ink = shader(INK)
        for aside in (-7, 0, 7):
            weave(ink, 1.35, aside)
