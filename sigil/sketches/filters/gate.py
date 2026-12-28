"""The last exposure, left in the gate: trails, and what is to be kept out of them."""

from functools import partial

import numpy as np

from sigil import Frame, Graphics, Path, Session, curves, sketch, use_frame, use_time
from sigil.color import mix
from sigil.compositor import layer, previous, shader, solid, stack
from sigil.elements import box, image
from sigil.filters import bevel, blur, morphology
from sigil.signals import computed, signal

from filters.showing import framed, read
from filters.street import EYE, NEAR_MAP, NEAREST, WATER_MAP, LONG_TAKE, HEIGHT, WIDTH, seen_at

LAP = 5.0                                       # seconds until the two riders come by again
HALF_LIFE = 0.45                                # seconds in which half of what is in the gate is gone
RED_LAMP, WHITE_LAMP = "#ff1408", "#ffd9a0"
METRE = 1047                                    # how many units a metre is in the picture, a metre from the eye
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

# The frame before, drawn out from the middle of the picture a little, and the more the farther from it.
OPENED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = uv - vec2<f32>(0.52, 0.42);
    return sample(input0, uv - away * params.by * (0.3 + 2.0 * dot(away, away)));
}
"""


def place(way, share: float) -> tuple[float, float, float]:
    x, _, z = curves.on_curve(way, f"{100 * min(max(share, 0), 1):.4f}%").position
    return float(x), 0.0, float(z)


def lamp(pen: Graphics, way, start: float, end: float, seconds: float, high: float, radius: float, color: str, under: bool = False) -> None:
    """The line that a lamp draws while the gate is open, as wide as the lamp looks. A gate long open has already lost some of where it began."""
    turn = -1 if under else 1
    points = []
    for share in np.linspace(0, 1, max(5, round(240 * seconds))):
        x, _, z = place(way, start + (end - start) * share)
        if EYE[2] - z > 0.8:
            points.append((*seen_at(x, turn * high, z), radius * METRE / (EYE[2] - z), kept(HALF_LIFE, seconds * (1 - share))))
    # A lamp that has gone far has square ends, so that two exposures meet and do not lie over each other. One that has hardly moved is a dot.
    far = points and np.hypot(points[-1][0] - points[0][0], points[-1][1] - points[0][1]) > 2 * points[0][2]
    pen.stroke_linecap("butt" if far else "round")
    for (x0, y0, wide, _), (x1, y1, _, left) in zip(points, points[1:]):
        pen.stroke(mix("#000000", color, left))
        pen.stroke_width(2 * wide)
        pen.line(x0, y0, x1, y1)


def both_sides(points) -> Path:
    """An outline that is the same at the left as at the right, from the points of its right half, from the top down."""
    right = [(across, high) for across, high in points]
    return Path.polygon(right + [(-across, high) for across, high in reversed(right)], closed=True)


def limb(pen: Graphics, wide: float, *points) -> None:
    """An arm or a leg on each side, through its joints."""
    pen.stroke_width(wide)
    for side in (-1, 1):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            pen.line(side * x0, y0, side * x1, y1)


def rider(pen: Graphics, way, share: float, going: bool) -> None:
    """A rider on a scooter, seen from behind or from before, in metres from where its wheels meet the ground."""
    x, _, z = place(way, share)
    away = EYE[2] - z
    if away < 1.2:
        return
    (across, foot), unit = seen_at(x, 0, z), METRE / away
    pen.push()
    pen.translate(across, foot)
    pen.scale(unit, -unit)
    dark, cloth, skin = "#070605", "#110e0c", "#16120f"
    fill = lambda color: (pen.no_stroke(), pen.fill(color))
    line = lambda color: (pen.no_fill(), pen.stroke(color), pen.stroke_linecap("round"))
    # The bar with its grips, and the mirrors on their stalks.
    line(dark)
    limb(pen, 0.035, (0, 0.98), (0.2, 1.0), (0.37, 0.97))
    limb(pen, 0.018, (0.27, 1.0), (0.36, 1.2))
    fill(dark)
    for side in (-1, 1):
        pen.ellipse(side * 0.385, 1.225, 0.07, 0.045)
    # The tyre and what is over it.
    pen.rect(-0.055, 0, 0.11, 0.52, 0.05)
    if going:
        pen.path(both_sides([(0.06, 0.62), (0.085, 0.5), (0.075, 0.33), (0.05, 0.28)]))
        fill("#24201b")
        pen.rect(-0.085, 0.36, 0.17, 0.12, 0.01)
        fill(dark)
        pen.path(both_sides([(0.15, 0.86), (0.19, 0.8), (0.205, 0.66), (0.19, 0.55), (0.12, 0.47)]))
    # Legs, out over the boards, with a shoe each.
    line(cloth)
    limb(pen, 0.135, (0.13, 0.86), (0.235, 0.66 if going else 0.72))
    limb(pen, 0.1, (0.235, 0.66 if going else 0.72), (0.205, 0.36))
    line(dark)
    limb(pen, 0.085, (0.2, 0.31), (0.235, 0.29))
    if not going:
        # The shield before the knees, and the fork and mudguard under it.
        fill("#0d0b09")
        pen.path(both_sides([(0.05, 1.02), (0.1, 0.98), (0.19, 0.86), (0.2, 0.66), (0.15, 0.48), (0.07, 0.38)]))
        fill(dark)
        pen.path(both_sides([(0.035, 0.56), (0.085, 0.47), (0.09, 0.32), (0.07, 0.26)]))
    # The coat, which is widest at the shoulders and again where it is sat on.
    fill(cloth)
    pen.path(both_sides([(0.055, 1.42), (0.09, 1.375), (0.2, 1.335), (0.245, 1.27), (0.225, 1.12), (0.18, 0.98), (0.185, 0.88), (0.19, 0.82)]
                        if going else [(0.055, 1.42), (0.09, 1.375), (0.2, 1.335), (0.245, 1.27), (0.215, 1.12), (0.17, 1.0)]))
    line(cloth)
    limb(pen, 0.105, (0.215, 1.265), (0.325, 1.09))
    limb(pen, 0.085, (0.325, 1.09), (0.315, 0.985))
    if going:
        # A bag across the back, on its strap.
        line("#060504")
        pen.stroke_width(0.03)
        pen.line(-0.17, 1.34, 0.15, 1.0)
        fill("#090706")
        pen.rect(-0.02, 0.86, 0.26, 0.2, 0.04)
    # The helmet, and before it the glass.
    fill(skin)
    pen.path(both_sides([(0.0, 1.675), (0.07, 1.662), (0.118, 1.62), (0.136, 1.55), (0.128, 1.47), (0.1, 1.41), (0.05, 1.39)]))
    if not going:
        fill("#050607")
        pen.path(both_sides([(0.06, 1.59), (0.112, 1.575), (0.115, 1.5), (0.07, 1.465)]))
    pen.pop()


def shade_under(pen: Graphics, way, share: float) -> None:
    """What a machine keeps from the ground it stands on."""
    x, _, z = place(way, share)
    away = EYE[2] - z
    if away < 1.2:
        return
    (across, foot), unit = seen_at(x, 0, z), METRE / away
    pen.no_stroke()
    pen.fill("#000000a0")
    pen.ellipse(across, foot, 0.42 * unit, 0.05 * unit)


def nearness_at(way, share: float) -> float:
    return NEAREST / max(EYE[2] - place(way, share)[2], 1.0)


def riders(time: float, delta: float):
    """The lamps of this exposure and the riders, each held out where something stands before it, and the lamps in the water."""
    lights, bodies = [], []
    for way, color, high, radius, start in ((OUT, RED_LAMP, 0.74, 0.034, -0.21), (IN, WHITE_LAMP, 0.86, 0.055, 0.2)):
        share = ((time + start * LAP) % LAP) / (0.8 * LAP)
        before = share - delta / (0.8 * LAP)
        if share >= 1:
            continue
        near = nearness_at(way, share)
        light, under, ground, body = (Graphics(WIDTH, HEIGHT) for _ in range(4))
        shade_under(ground, way, share)
        lamp(light, way, before, share, delta, high, radius, color)
        lamp(under, way, before, share, delta, high, radius, color, under=True)
        rider(body, way, share, going=way is OUT)
        lights += [layer(shader(HELD_OUT, light, NEAR_MAP, nearness=near + 0.01), blend_mode="plus-lighter"),
                   layer(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv) * sample(input1, uv).r * 0.45; }", under, WATER_MAP), blend_mode="plus-lighter")]
        # The street's lamps hang over the riders, and give each of them a thin edge.
        edged = bevel(body, size=2.4, depth=2.4, azimuth="265deg", elevation="22deg", highlight="#ffc583d0", shadow="#00000000")
        bodies.append(shader(HELD_OUT, stack(blur(ground, 2.5), edged), NEAR_MAP, nearness=near + 0.01))
    return stack(solid("#000000"), *lights), stack(*bodies)


def kept(half_life: float, delta: float) -> float:
    """The share of a frame that is left to the next, for half of it to be gone after so many seconds."""
    return 0.5 ** (delta / half_life)


# A lamp and its trail as they burn: what is in the gate, what spreads close round it, and what spreads far. The far light is that of a
# lamp swollen to many times its size, so that it is a sum of many levels and not of a few, with a grain finer than one level over it.
BURNING = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = sample(input0, uv).rgb + sample(input1, uv).rgb * 0.8 + sample(input2, uv).rgb * 0.8;
    let grain = (chance(uv * frame.resolution) - 0.5) / 255.0;
    return vec4<f32>(light + grain * step(vec3<f32>(0.001), light), 1.0);
}
"""


def embers(film):
    """The halo is made of what is in the gate, and is not put back into it: what is laid on itself in every frame goes to white."""
    return shader(BURNING, blur(film, 1.3), blur(film, 7), blur(morphology(film, "dilate", radius=7), 22))


def in_the_gate(light, half_life: float, delta: float, opened: float = 0.0):
    # Drawn out alone, a trail comes apart into the pieces its frames laid. Blurred a little in each as well, it widens as it ages.
    before = previous() if not opened else shader(OPENED, blur(previous(), 2.2 * (60 * delta) ** 0.5), by=opened * 60 * delta)
    return stack(solid("#000000"), before.faded(1 - kept(half_life, delta), "#000000"), layer(light, blend_mode="plus-lighter"))


class Gate:
    """The riders of this frame, and the trails that are made of them."""

    def __init__(self):
        self.time = use_time()
        self.delta = signal(1 / 60)

        @use_frame
        def shut(frame: Frame) -> None:
            self.delta.set(max(frame.delta, 1 / 240))

        self.now = computed(lambda: riders(self.time(), self.delta()))

    def light(self):
        return self.now()[0]

    def bodies(self):
        return self.now()[1]

    def trail(self, half_life: float = HALF_LIFE, opened: float = 0.0):
        """The trails as they burn. What is in the gate is a drawing by itself, so what it finds of the frame before is only itself."""
        film = Graphics(WIDTH, HEIGHT)

        def lit():
            film.clear()
            film.image(in_the_gate(self.light(), half_life, self.delta(), opened), 0, 0, WIDTH, HEIGHT)
            return embers(film)
        return computed(lit)

    def over_the_street(self, width: float, half_life: float = HALF_LIFE, opened: float = 0.0, window=WINDOW, bodies: bool = True):
        """The street as it stands, the riders, and over them what is in the gate."""
        return box(
            framed(LONG_TAKE, width, window=window),
            bodies and box(framed(self.bodies, width, window=window, background="transparent"), position="absolute", inset=0),
            box(framed(self.trail(half_life, opened), width, window=window), position="absolute", inset=0, mix_blend_mode="plus-lighter"),
            position="relative", width=width)

    def alone(self, width: float, window=WINDOW):
        return framed(self.light, width, window=window)

    def trail_alone(self, width: float, window=WINDOW):
        return framed(self.trail(), width, window=window)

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


HALVES = (0.1, 0.3, 1.0)


def frames_to_nothing() -> list[int]:
    """How many frames after a white flash the last level of it is gone, for each half-life, counted in a run of the sketch."""
    @sketch(size=(8 * len(HALVES), 8), fps=60)
    def flashes():
        time = use_time()

        def frame(half: float):
            # The flash is a drawing that is empty after it: a stack of one layer fewer is another composition, and has no frame before.
            pen = Graphics(8, 8)
            if time() < 1e-6:
                pen.no_stroke()
                pen.fill("#ffffff")
                pen.rect(0, 0, 8, 8)
            return stack(solid("#000000"), previous().faded(1 - kept(half, 1 / 60), "#000000"), pen)
        return box(*(image(computed(partial(frame, half)), width=8, height=8) for half in HALVES), flex_direction="row")

    session, gone = Session(flashes), {}
    for number in range(600):
        shown = session.frame(number / 60).draw("device", pixel_ratio=1).image()
        row = np.frombuffer(shown.rgba8(), np.uint8).reshape(shown.height, shown.width, 4)[4, 4::8, 0]
        for half, level in zip(HALVES, row):
            if level == 0:
                gone.setdefault(half, number)
        if len(gone) == len(HALVES):
            break
    return [gone[half] for half in HALVES]
