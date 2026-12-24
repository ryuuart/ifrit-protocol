"""Liquid glass over a field of lines, strung with Bezier filaments: one Python model, three shaders.

Eight lobes drift on sines. A shader pass sums them into one smooth body
of glass that bends the field of lines beneath it, a little further for
red than for blue, and lights its rim. The same lobes anchor the
filaments, which a graphics strokes as plain curves; a third pass gives the
thin ones their travelling colour and the frame adds them as light.

EDIT THESE FIRST
  lobes() — where each lobe of glass is at a time, and how large.
  LINKS — which lobes a filament joins.
  THRESHOLD, STRENGTH — how readily the lobes merge, and how far the glass bends what is under it.
"""

from math import cos, hypot, sin

from sigil import Graphics, sketch
from sigil.compositor import layer, shader, stack

THRESHOLD = 1.16
STRENGTH = 42.0
LINKS = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (0, 6), (1, 6), (0, 7), (1, 7), (2, 6), (4, 6), (3, 7), (5, 7)]

# Three families of bright lines on a dark ground: two warped lattices and a spiral.
LINE_FIELD = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let side = max(min(frame.resolution.x, frame.resolution.y), 1.0);
    let at = (uv - vec2<f32>(0.5)) * frame.resolution / side;
    let radius = length(at);
    let angle = atan2(at.y, at.x);
    let warp_x = at.x + sin(at.y * 8.0 - frame.time * 0.72) * 0.075;
    let warp_y = at.y + sin(at.x * 7.0 + frame.time * 0.58) * 0.085;
    let a = sin(warp_x * 43.0 + sin(warp_y * 12.0) * 3.8);
    let b = sin(warp_y * 37.0 + sin(warp_x * 10.0) * 4.6);
    let c = sin(radius * 70.0 - angle * 5.0 - frame.time * 1.25);
    let line_a = 1.0 - smoothstep(0.030, 0.095, abs(a));
    let line_b = 1.0 - smoothstep(0.026, 0.088, abs(b));
    let line_c = 1.0 - smoothstep(0.020, 0.072, abs(c));
    var colour = vec3<f32>(0.004, 0.010, 0.032);
    colour += vec3<f32>(0.02, 0.90, 1.18) * line_a;
    colour += vec3<f32>(0.92, 0.08, 1.28) * line_b;
    colour += vec3<f32>(1.34, 0.42, 0.04) * line_c * 0.72;
    let vignette = 1.0 - 0.62 * smoothstep(0.26, 0.78, radius);
    return vec4<f32>(colour * vignette, 1.0);
}
"""

# The lobes as one body. Each lobe is (x, y, radius) in units; their summed
# weights are the body's thickness and their summed gradients point out of
# it, which is the way the glass bends what input0 holds.
GLASS = """
fn lobe(at: vec2<f32>, ball: vec4<f32>) -> vec3<f32> {
    let delta = at - ball.xy;
    let square = max(dot(delta, delta), 4.0);
    let weight = ball.z * ball.z / square;
    return vec3<f32>(weight, delta * weight / square);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let sum = lobe(at, params.ball0) + lobe(at, params.ball1) + lobe(at, params.ball2)
        + lobe(at, params.ball3) + lobe(at, params.ball4) + lobe(at, params.ball5)
        + lobe(at, params.ball6) + lobe(at, params.ball7);
    let field = sum.x;
    let outward = normalize(sum.yz + vec2<f32>(0.0001));
    let alpha = smoothstep(params.threshold * 0.86, params.threshold * 1.02, field);
    let depth = smoothstep(params.threshold, params.threshold * 4.2, field);
    let shell = 1.0 - smoothstep(params.threshold * 0.98, params.threshold * 1.34, field);
    let shimmer = 0.95 + 0.07 * sin(frame.time * 1.7 + field * 0.82);
    let bend = -outward * params.strength * (0.20 + depth * 0.80) * shimmer;
    let red = sample(input0, (at + bend * 1.075) / params.size).r;
    let green = sample(input0, (at + bend) / params.size).g;
    let blue = sample(input0, (at + bend * 0.925) / params.size).b;

    let normal = normalize(vec3<f32>(outward * (0.80 - depth * 0.24), 0.60 + depth * 0.40));
    let key = pow(max(dot(normal, normalize(vec3<f32>(-0.52, -0.62, 0.58))), 0.0), 42.0);
    let rim = pow(max(dot(normal, normalize(vec3<f32>(0.70, 0.10, 0.70))), 0.0), 68.0);
    let caustic = pow(max(sin(field * 11.0 - frame.time * 1.8), 0.0), 18.0);
    var colour = vec3<f32>(red, green, blue) * (1.12 + depth * 0.32);
    colour += vec3<f32>(0.22, 0.90, 1.36) * shell * 1.34;
    colour += vec3<f32>(2.20, 1.82, 0.96) * key * 1.82;
    colour += vec3<f32>(1.02, 0.46, 1.72) * rim * 1.36;
    colour += vec3<f32>(0.30, 1.08, 1.34) * caustic * depth * 0.42;
    return vec4<f32>(colour * alpha, alpha);
}
"""

# Colour for whatever input0 covers: cyan toward magenta down the frame,
# with a pearl pulse travelling across it.
FILAMENT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pulse = 0.5 + 0.5 * sin((uv.x * 1.3 + uv.y) * 19.0 - frame.time * 3.2);
    let cyan = vec3<f32>(0.16, 1.18, 1.32);
    let pearl = vec3<f32>(1.40, 1.32, 1.18);
    let magenta = vec3<f32>(1.18, 0.28, 1.20);
    var colour = mix(cyan, magenta, uv.y * 0.72 + pulse * 0.18);
    colour = mix(colour, pearl, pow(pulse, 7.0) * 0.82);
    return vec4<f32>(colour, 0.86) * sample(input0, uv).a;
}
"""


def lobes(t: float) -> list[tuple[float, float, float]]:
    """Each lobe's centre and radius at a time."""
    return [
        (302 + sin(t * 0.47) * 22, 352 + cos(t * 0.54) * 17, 112),
        (418 + cos(t * 0.43) * 24, 360 + sin(t * 0.51) * 20, 108),
        (132 + sin(t * 0.82) * 88, 224 + cos(t * 0.91) * 42, 88),
        (142 + cos(t * 0.68 + 0.4) * 82, 514 + sin(t * 0.77) * 48, 92),
        (584 - sin(t * 0.71 + 2) * 86, 220 + sin(t * 0.88 + 1.2) * 48, 90),
        (578 - cos(t * 0.73 + 1.1) * 84, 520 + cos(t * 0.84) * 42, 96),
        (356 + sin(t * 0.66 + 1.7) * 74, 102 + cos(t * 0.63 + 0.8) * 88, 82),
        (366 + cos(t * 0.61 + 2.5) * 70, 610 - cos(t * 0.63 + 0.8) * 78, 88),
    ]


def tendrils(graphics: Graphics, balls: list[tuple[float, float, float]], offset: float, t: float) -> None:
    """A curve for every link, bowed to one side by a curl that swings with time."""
    for index, (first, second) in enumerate(LINKS):
        ax, ay, _ = balls[first]
        bx, by, _ = balls[second]
        dx, dy = bx - ax, by - ay
        length = max(hypot(dx, dy), 1)
        nx, ny = -dy / length, dx / length
        curl = sin(t * (0.74 + index * 0.017) + index * 1.71) * (66 + (index * 17) % 52)
        ripple = cos(t * 1.13 + index * 0.83) * 38
        near, far = curl + offset, -curl * 0.58 + ripple + offset
        graphics.bezier(ax, ay, ax + dx * 0.28 + nx * near, ay + dy * 0.28 + ny * near,
                   ax + dx * 0.72 + nx * far, ay + dy * 0.72 + ny * far, bx, by)


@sketch(size=(720, 720), capture_at=0.05)
class LiquidGlass:
    def setup(self) -> None:
        # The fine filaments are drawn as coverage alone; a shader colours them.
        self.threads = Graphics(*self.context.size)

    def draw(self):
        time = self.context.clock.time
        balls = lobes(time)
        threads = self.threads
        threads.clear()
        threads.no_fill()
        threads.stroke("#ffffff")
        threads.stroke_width(1.35)
        threads.stroke_linecap("round")
        for offset in (-7, 0, 7):
            tendrils(threads, balls, offset, time)

        # A broad faint stroke under each filament, added to the frame as its glow.
        glow = self.context.canvas
        glow.no_fill()
        glow.stroke((30 / 255, 205 / 255, 1.0, 30 / 255))
        glow.stroke_width(5)
        glow.stroke_linecap("round")
        tendrils(glow, balls, 0, time)

        field = shader(LINE_FIELD)
        glass = shader(GLASS, field, size=self.context.size, threshold=THRESHOLD, strength=STRENGTH,
                       **{f"ball{index}": (x, y, radius, 0.0) for index, (x, y, radius) in enumerate(balls)})
        return stack(
            field,
            glass,
            layer(glow, blend_mode="plus-lighter"),
            layer(shader(FILAMENT, threads), blend_mode="plus-lighter"),
        )
