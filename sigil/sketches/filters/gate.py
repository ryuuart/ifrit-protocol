"""The last exposure, left in the gate: trails, and what is to be kept out of them."""


import numpy as np

from sigil import Frame, Graphics, curves, use_frame, use_time
from sigil.compositor import layer, previous, shader, solid, stack
from sigil.elements import box, image
from sigil.filters import blur, brightness
from sigil.signals import computed, signal

from filters.showing import framed, read
from filters.street import EYE, NEAR_MAP, NEAREST, WATER_MAP, LONG_TAKE, HEIGHT, WIDTH, seen_at

LAP = 5.0                                       # seconds until the two riders come by again
HALF_LIFE = 0.45                                # seconds in which half of what is in the gate is gone
RED_LAMP, WHITE_LAMP = "#ff2a14", "#ffe2b0"
WINDOW = (0, 196, WIDTH, 420)                   # what of the street the wide picture shows

# One goes out over the pavement, behind the bollards, and back on the setts. The other comes in along the right.
OUT = curves.curve([(-2.3, 0, 1.6), (-2.35, 0, -3), (-2.3, 0, -8.5), (-1.6, 0, -13.5), (0.2, 0, -19), (0.5, 0, -30), (0.3, 0, -47)])
IN = curves.curve([(1.2, 0, -50), (1.1, 0, -30), (2.75, 0, -13.5), (2.8, 0, -9.0), (1.3, 0, -5.0), (0.9, 0, 0.5)])

# A light is seen where nothing in the street stands nearer than it does.
HELD_OUT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return sample(input0, uv) * smoothstep(0.004, 0.0, sample(input1, uv).r - params.nearness);
}
"""

# Beside what is kept, the frame before is drawn out from the middle of the picture, so that a trail opens like a tunnel.
OPENED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = uv - vec2<f32>(0.52, 0.42);
    return sample(input0, uv - away * params.by * (0.3 + 2.0 * dot(away, away)));
}
"""


def place(way, share: float) -> tuple[float, float, float]:
    x, _, z = curves.on_curve(way, f"{100 * min(max(share, 0), 1):.4f}%").position
    return float(x), 0.0, float(z)


def lamp(pen: Graphics, way, start: float, end: float, high: float, radius: float, color: str, under: bool = False) -> None:
    """The line that a lamp draws while the gate is open, as wide as the lamp looks."""
    turn = -1 if under else 1
    points = []
    for share in np.linspace(start, end, 5):
        x, _, z = place(way, share)
        if EYE[2] - z > 0.8:
            points.append((*seen_at(x, turn * high, z), radius * 1047 / (EYE[2] - z)))
    pen.stroke(color)
    # A lamp that has gone far has square ends, so that two exposures meet and do not lie over each other. One that has hardly moved is a dot.
    far = points and np.hypot(points[-1][0] - points[0][0], points[-1][1] - points[0][1]) > 2 * points[0][2]
    pen.stroke_linecap("butt" if far else "round")
    for (x0, y0, wide), (x1, y1, _) in zip(points, points[1:]):
        pen.stroke_width(2 * wide)
        pen.line(x0, y0, x1, y1)


def rider(pen: Graphics, way, share: float, going: bool) -> None:
    """A rider on a small machine, dark, seen from behind or from before."""
    x, _, z = place(way, share)
    away = EYE[2] - z
    if away < 1.2:
        return
    (across, foot), unit = seen_at(x, 0, z), 1047 / away
    pen.push()
    pen.translate(across, foot)
    pen.scale(unit, -unit)
    pen.no_stroke()
    pen.fill("#07080a")
    pen.rect(-0.06, 0, 0.12, 0.62, 0.05)
    pen.rect(-0.2, 0.42, 0.4, 0.3, 0.1)
    pen.rect(-0.24, 0.62, 0.48, 0.68, 0.18)
    pen.circle(0, 1.46, 0.145)
    pen.rect(-0.34, 0.92, 0.68, 0.05, 0.02)
    if going:
        pen.fill("#26282c")
        pen.rect(-0.13, 0.80, 0.26, 0.3, 0.05)
    pen.pop()


def nearness_at(way, share: float) -> float:
    return NEAREST / max(EYE[2] - place(way, share)[2], 1.0)


def riders(time: float, delta: float):
    """The lamps of this exposure and the riders, each held out where something stands before it, and the lamps in the water."""
    lights, bodies = [], []
    for way, color, high, radius, start in ((OUT, RED_LAMP, 0.74, 0.045, -0.12), (IN, WHITE_LAMP, 0.86, 0.075, -0.02)):
        share, before = (((at + start * LAP) % LAP) / (0.8 * LAP) for at in (time, time - delta))
        if share >= 1 or before > share:
            continue
        near = nearness_at(way, share)
        light, under, body = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        lamp(light, way, before, share, high, radius, color)
        lamp(under, way, before, share, high, radius, color, under=True)
        rider(body, way, share, going=way is OUT)
        lights += [layer(shader(HELD_OUT, light, NEAR_MAP, nearness=near + 0.01), blend_mode="plus-lighter"),
                   layer(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv) * sample(input1, uv).r * 0.45; }", under, WATER_MAP), blend_mode="plus-lighter")]
        bodies.append(shader(HELD_OUT, body, NEAR_MAP, nearness=near + 0.01))
    return stack(solid("#000000"), *lights), stack(*bodies)


def kept(half_life: float, delta: float) -> float:
    """The share of a frame that is left to the next, for half of it to be gone after so many seconds."""
    return 0.5 ** (delta / half_life)


def embers(light):
    """The lamps as they burn: a hot core, what spreads close round it, and what spreads far."""
    return stack(layer(blur(light, 1.2), blend_mode="plus-lighter"), layer(brightness(blur(light, 7), 1.6), opacity=0.5, blend_mode="plus-lighter"),
                 layer(brightness(blur(light, 24), 2.2), opacity=0.5, blend_mode="plus-lighter"))


def trail(light, half_life: float, delta: float, opened: float = 0.0):
    before = previous() if not opened else shader(OPENED, previous(), by=opened)
    return stack(solid("#000000"), before.faded(1 - kept(half_life, delta), "#000000"), layer(embers(light), blend_mode="plus-lighter"))


class Gate:
    """The riders of this frame, and the trails that are made of them."""

    def __init__(self):
        self.time = use_time()
        self.delta = signal(1 / 60)

        @use_frame
        def shut(frame: Frame) -> None:
            self.delta.set(min(max(frame.delta, 1 / 240), 1 / 10))

        self.now = computed(lambda: riders(self.time(), self.delta()))

    def light(self):
        return self.now()[0]

    def bodies(self):
        return self.now()[1]

    def over_the_street(self, width: float, half_life: float = HALF_LIFE, opened: float = 0.0, window=WINDOW, bodies: bool = True):
        """The street as it stands, the riders, and over them what is in the gate, which is a picture of its own."""
        return box(
            framed(LONG_TAKE, width, window=window),
            bodies and box(framed(self.bodies, width, window=window, background="transparent"), position="absolute", inset=0),
            box(framed(computed(lambda: trail(self.light(), half_life, self.delta(), opened)), width, window=window), position="absolute", inset=0, mix_blend_mode="plus-lighter"),
            position="relative", width=width)

    def alone(self, width: float, window=WINDOW):
        return framed(self.light, width, window=window)

    def trail_alone(self, width: float, half_life: float = HALF_LIFE, window=WINDOW):
        return framed(computed(lambda: trail(self.light(), half_life, self.delta())), width, window=window)

    def everything(self, width: float, window=WINDOW):
        """The whole picture put through the gate, walls and all."""
        def burnt():
            frame = stack(LONG_TAKE, layer(self.light(), blend_mode="plus-lighter"))
            return stack(solid("#000000"), previous().faded(1 - kept(HALF_LIFE, self.delta()), "#000000"), layer(frame, opacity=0.12, blend_mode="plus-lighter"))
        return framed(computed(burnt), width, window=window)


# What is left at the end.

LEFT_GROUND = "#0c0e18"


def left_over():
    """One flash and the frames after it, by a layer of an opacity and by a fade toward the ground, read off their pictures."""
    def flash(fade):
        def made():
            time = use_time()

            def frame():
                pen = Graphics(24, 16)
                if time() < 0.05:
                    pen.no_stroke()
                    pen.fill("#ffb070")
                    pen.rect(0, 0, 24, 16)
                return stack(solid(LEFT_GROUND), fade(), pen)
            return box(image(computed(frame), width=24, height=16))
        return made

    ways = {"layer(opacity=)": lambda: layer(previous(), opacity=0.93), "faded()": lambda: previous().faded(0.07, LEFT_GROUND)}
    frames = (6, 12, 20, 30, 45, 60, 80, 100, 130, 160)
    return {name: [(frame, int(read(flash(fade), 24, 16, at=frame / 60 + 0.001)[8, 12, 0])) for frame in frames] for name, fade in ways.items()}
