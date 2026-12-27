"""The lamp: what an arm is, the parts it is put together of, and what they are made of.

A part is made about the pin that it turns on, and x is out from the post. The words of a pose are signals, so that a lamp which
stands still and one that moves are one call.
"""

from collections.abc import Callable
from contextlib import contextmanager
from math import atan2, cos, pi, sin, tau
from typing import NamedTuple

import numpy as np

from arms_function.linkage import BESIDE, BULB, HOOK, HORN, LENGTH, OUT, POST, UP, Pose, stretched
from sigil import Graphics, Path, curves, paths, shapes, solids
from sigil.compositor import shader
from sigil.fills import turbulence
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import Mesh, cuboid, cylinder, group, lathe, material, model, sphere, spot_light, texture

RED = "#d8001f"                                 # of the enamel. In light it comes to the red of the sheet

# What it is made of. Paint goes from the ends of a bar, where hands and pins are, and where it is gone there is steel: one drawing
# of that says the colour, how rough it is and what is metal.

SCUFFS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let end = min(uv.x, 1.0 - uv.x);
    let rubbed = smoothstep(0.085, 0.0, end) + 0.55 * exp(-pow((uv.x - params.hook) / 0.018, 2.0));
    let grain = 0.6 * sample(input0, uv).r + 0.4 * noise(vec2(uv.x * 260.0, uv.y * 7.0));
    return vec4(vec3(smoothstep(0.60, 0.72, 0.62 * rubbed + 0.62 * grain - 0.06)), 1.0);
}
""", turbulence("black", "white", type="fractalNoise", base_frequency=(0.03, 0.2), num_octaves=4, seed=6), hook=HOOK / LENGTH)
PAINTED = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(mix(params.paint.rgb, params.steel.rgb, sample(input0, uv).r), 1.0); }",
                 SCUFFS, paint="#141517", steel="#a9a7a1")
POLISH = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(mix(0.42, 0.26, sample(input0, uv).r)), 1.0); }", SCUFFS)
PEEL = texture(normal(turbulence("black", "white", type="fractalNoise", base_frequency=0.13, num_octaves=2, seed=3), depth=0.09), 1280, 256)

LOUVRES = 18


def slots(paper, ink) -> Graphics:
    """The holes round the neck of the shade, as a drawing."""
    pen = Graphics(1024, 256)
    pen.clear(paper)
    pen.no_stroke()
    pen.fill(ink)
    for at in range(LOUVRES):
        pen.path(shapes.xywh((at + 0.5) * 1024 / LOUVRES - 8, 34, 16, 118, corner_radius=8))
    return pen


class Finish(NamedTuple):
    """What each part of a lamp is of."""

    enamel: object
    neck: object
    lining: object
    black: object
    bar: object
    steel: object
    glass: object
    cord: object


def enamel(**said):
    return material(roughness=0.4, clearcoat=1, clearcoat_roughness=0.05, clearcoat_normal_texture=PEEL, **said)


LAMP = Finish(
    enamel=enamel(color=RED),
    neck=enamel(color_texture=slots(RED, "#170204"), emissive="#ffb878", emissive_texture=slots("black", "white"), emissive_strength=70),
    lining=material("#f4efe4", roughness=0.55, specular=0.6, double_sided=True),
    black=enamel(color="#141517"),
    bar=material(color_texture=texture(PAINTED, 1024, 64), roughness_texture=texture(POLISH, 1024, 64),
                 metallic_texture=texture(SCUFFS, 1024, 64), clearcoat=0.35, clearcoat_roughness=0.2),
    steel=material("#c4c5c4", metallic=1, roughness=0.24),
    glass=material("black", emissive="#ffe9c9", emissive_strength=900),
    cord=material("#101010", roughness=0.65),
)
CLAY = Finish(*[material("#cfcac0", roughness=0.9, specular=0.3)] * 6, glass=material("#cfcac0"), cord=material("#cfcac0"))


# An arm, and the lamp that is one arm in another.

class Arm(NamedTuple):
    apart: float                                # its two bars, to each side of the plane they lie in
    beside: tuple[float, float]                 # the pin of its second rod, from the pin of the arm
    second: bool = True                         # whether it has that rod


LOW, HIGH = Arm(0.0175, BESIDE[0]), Arm(0.0115, BESIDE[1])


def arm(this, lean, *held):
    """Two bars, and at their far end what they hold, turned back by as much as they lean."""
    return group(
        group(
            bars(this),
            group(*held, position=(LENGTH, 0, 0),
                  rotation=(0, 0, computed(lambda: -lean()))),
            rotation=(0, 0, lean),
        ),
        group(rod(this), position=(*this.beside, 0),
              rotation=(0, 0, lean)),
        springs(lean),
    )


class Lamp(NamedTuple):
    """A lamp, and those of its parts that are asked where they stand."""

    whole: object
    lower: object                               # a part that leans as each arm does
    elbow: object                               # the two plates
    upper: object
    wrist: object
    spigot: object
    shade: object


def lamp(pose: Callable[[], Pose], *end, finish: Finish = LAMP, yaw=None, level: bool = True, lit: float = 900, **placed) -> Lamp:
    """The whole lamp on the pin of its post, turned as a pose says, with a shade on it or what else it is given.

    ``yaw`` is the turn of the post in what holds it, where that is turned itself. Not ``level``, it has no second rods and its plates are not turned back.
    """
    post_turn, lower, upper, roll, tilt = (computed(lambda word=word: getattr(pose(), word)) for word in Pose._fields)
    with worn(finish):
        lamp_shade = shade(tilt, bulb(lit)) if not end else None
        turning = spigot(roll, *(end or (lamp_shade,)))
        elbow_plate, wrist_plate = elbow(), wrist()
        with_it = lambda lean, *held: held if level else [group(*held, rotation=(0, 0, lean))]
        high = arm(HIGH._replace(second=level), upper, *with_it(upper, wrist_plate, turning))
        low = arm(LOW._replace(second=level), lower, *with_it(lower, elbow_plate, high))
        whole = group(post(), group(low, position=(0, POST, 0)), cord(pose) if level and not end else None, rotation=(0, post_turn if yaw is None else yaw, 0), **placed)
    return Lamp(whole, low, elbow_plate, high, wrist_plate, turning, lamp_shade)


FINISH = [LAMP]


@contextmanager
def worn(finish: Finish):
    """What is made in here is made of that."""
    FINISH.append(finish)
    try:
        yield
    finally:
        FINISH.pop()


def of(name: str):
    return getattr(FINISH[-1], name)


# Its parts. A plate is drawn in millimetres, and then is as large as it is.

def cut(outline, thick: float, name="black", **placed):
    """Sheet metal cut to an outline, its edges broken."""
    return model(solids.extrude(outline, thick, bevel_size=0.5, bevel_segments=2), scale=0.001, material=of(name), **placed)


def hull(*places, round_: float, waist=None):
    """A plate round some pins, as wide everywhere, with a bite out of it."""
    outline = paths.offset(shapes.polygon([(1000 * x, -1000 * y) for x, y in places]), round_, linejoin="round")
    return paths.subtract(outline, Path.circle(*waist)) if waist else outline


def bolt(x: float, y: float, half: float, of_="steel", radius: float = 0.0032):
    """A pin through everything at a place, with a washer and a domed nut at both ends."""
    side = [(0, half + 0.0075), (0.0025, half + 0.007), (0.0046, half + 0.0052), (0.0054, half + 0.0028), (0.0054, half + 0.0012),
            (0.0075, half + 0.0012), (0.0075, half), (radius, half)]
    return lathe([*side, *((r, -y) for r, y in reversed(side))], segments=20, position=(x, y, 0), rotation=(pi / 2, 0, 0), material=of(of_))


def bars(this: Arm):
    """The two bars of an arm, and through them the pin that its springs are hooked to."""
    return [*(cuboid(LENGTH + 0.013, 0.011, 0.0045, radius=0.0012, position=(LENGTH / 2, 0, side * this.apart), material=of("bar"))
              for side in (-1, 1)),
            bolt(HOOK, 0, 0.034), cylinder(0.0055, 2 * this.apart - 0.005, position=(LENGTH / 2, 0, 0), rotation=(pi / 2, 0, 0), material=of("black"))]


def rod(this: Arm):
    return cuboid(LENGTH + 0.011, 0.0095, 0.006, radius=0.0012, position=(LENGTH / 2, 0, 0), material=of("bar")) if this.second else None


def cheeks(outline, apart: float, thick: float = 2.6):
    return [cut(outline, thick, position=(0, 0, side * apart)) for side in (-1, 1)]


def horn():
    """Two studs outside the cheeks, for the springs to be hooked to. An arm swings up between them."""
    return [cylinder(0.003, 0.014, position=(0, HORN, side * 0.03), rotation=(pi / 2, 0, 0), material=of("steel")) for side in (-1, 1)]


def post():
    """A strap bent up on both sides of the arm, on a pin that drops into a socket."""
    ear = hull((0, -0.05), (0.002, 0), (0, HORN), LOW.beside, round_=8.5)
    return group(
        cylinder(0.006, 0.05, position=(0, -0.022, 0), material=of("steel")),
        lathe([(0, 0.022), (0.013, 0.022), (0.0145, 0.02), (0.0145, 0.004), (0.017, 0.003), (0.017, 0), (0, 0)], segments=32, material=of("steel")),
        cuboid(0.017, 0.005, 0.053, radius=0.001, position=(0, 0.0545, 0), material=of("black")),
        lathe([(0, 0.062), (0.007, 0.062), (0.007, 0.057), (0.0065, 0.022), (0, 0.022)], segments=6, material=of("steel")),
        group(cheeks(ear, 0.0252), horn(), bolt(0, 0, 0.027), bolt(*LOW.beside, 0.027), position=(0, POST, 0)))


def elbow():
    """The plate between two arms: three pins, and a horn for the springs of the upper one."""
    outline = hull((0, 0), LOW.beside, (0, HORN), round_=8.5)
    outline = paths.subtract(outline, Path.circle(-11, -15, 4.2))
    return group(cheeks(outline, 0.0252), horn(), bolt(0, 0, 0.027), bolt(*LOW.beside, 0.027), bolt(*HIGH.beside, 0.027))


def wrist():
    """The plate that ends both rods of the upper arm in one pin, for the spigot."""
    outline = hull((0, 0), HIGH.beside, (0.032, UP), (0.044, UP), round_=8, waist=(-30, -13, 23))
    return group(cheeks(outline, 0.0165, 2.2), bolt(0, 0, 0.0185), bolt(*HIGH.beside, 0.0185), bolt(0.034, UP, 0.0185),
                 cylinder(0.0085, 0.03, position=(0.044, UP, 0), rotation=(0, 0, pi / 2), material=of("steel")))


def spigot(roll, *held):
    """A stub that turns about its own length, and the sprung strap that takes the shade by its neck."""
    reach = 0.0385                              # from the middle of the neck out to the strap
    way = [(0, 0, 0.037), (-0.012, 0, 0.0375), *((-reach * cos(turn), 0, -reach * sin(turn)) for turn in np.linspace(-1.05, 1.05, 9)),
           (-0.012, 0, -0.0375), (0, 0, -0.037)]
    strap = curves.sweep(curves.curve([(1000 * x, y, 1000 * z) for x, y, z in way]), shapes.xywh(-0.8, -6, 1.6, 12, corner_radius=0.5), segments=5)
    knurls = [(0.0092 if turn % 2 else 0.0084) for turn in range(48)]
    knob = shapes.polygon([(1000 * r * cos(tau * at / 48), 1000 * r * sin(tau * at / 48)) for at, r in enumerate(knurls)])
    return group(
        cylinder(0.0055, 0.022, position=(0.056 - OUT, 0, 0), rotation=(0, 0, pi / 2), material=of("steel")),
        cuboid(0.011, 0.018, 0.018, radius=0.0015, position=(-0.0415, 0, 0), material=of("steel")),
        model(strap, scale=0.001, material=of("steel")),
        cut(knob, 11, "steel", position=(0, 0, 0.0455)), bolt(0, 0, 0.0385),
        *held, position=(OUT, UP, 0), rotation=(roll, 0, 0))


def dome(start, end, count: int = 14, first: float = 0.62):
    """Part of an oval, that begins as steep as ``first`` and is upright at its foot."""
    (inner, top), (outer, foot) = start, end
    return [(outer - (outer - inner) * (1 - sin(turn)) / (1 - sin(first)), foot + (top - foot) * cos(turn) / cos(first))
            for turn in np.linspace(first, pi / 2, count)]


FOOT = -0.118                                   # of the shade, from the pin of the yoke
SHOULDER, SKIRT = ((0.0405, -0.013), (0.0535, -0.052)), ((0.0565, -0.0565), (0.0862, FOOT + 0.007))


def bell() -> list[tuple[float, float]]:
    """The outside of a shoulder and a skirt, and the lip that is rolled in at its foot."""
    return [(0.0385, -0.010), *dome(*SHOULDER), (0.0538, -0.0545), *dome(*SKIRT), (0.0874, FOOT + 0.004), (0.0877, FOOT + 0.001),
            (0.0864, FOOT), (0.085, FOOT + 0.0015)]


def neck() -> list[tuple[float, float]]:
    return [(0.0245, 0.058), (0.0285, 0.055), (0.0302, 0.050), (0.0385, -0.012)]


def lining() -> list[tuple[float, float]]:
    """The inside of those, from the lip up, and across under the neck."""
    return [(0.0848, FOOT + 0.0012), *((r - 0.0018, y - 0.0012) for r, y in reversed(dome(*SKIRT))),
            *((r - 0.0018, y - 0.0012) for r, y in reversed(dome(*SHOULDER))), (0.030, -0.014), (0, -0.014)]


def shade(tilt, *held):
    """A cap with a switch, a neck with holes for the heat, a shoulder and a bell, red outside and white within."""
    cap = [(0, 0.098), (0.013, 0.098), (0.018, 0.0955), (0.0198, 0.091), (0.0205, 0.058), (0.026, 0.0565)]
    return group(
        lathe(bell(), segments=96, material=of("enamel")), lathe(lining(), segments=96, material=of("lining")),
        lathe([(0, -0.0135), (0.0384, -0.0135)], segments=48, material=of("enamel")),
        lathe(neck(), segments=96, material=of("neck")), lathe(cap, segments=48, material=of("black")),
        group(cylinder(0.0062, 0.004, material=of("steel")), cylinder(0.0036, 0.011, material=of("black")), position=(0.0035, 0.077, 0.0205), rotation=(pi / 2, 0, 0)),
        *held, rotation=(0, 0, tilt))


def bulb(lumens: float):
    """What is seen of the light, and the light. It goes with the shade and is told nothing of where that is."""
    if not lumens:
        return [sphere(0.026, position=(0, -BULB, 0), material=of("cord"))]
    return [sphere(0.026, position=(0, -BULB, 0), material=of("glass"), cast_shadow=False),
            spot_light((0, -BULB, 0), (0, -1, 0), radius=0.02, intensity=lumens, color="#ffe4c0", inner_cone_angle="38deg",
                       outer_cone_angle="62deg", shadows=True)]


# What changes its length: a spring, whose wire stays round as its turns part, and a cord.

TURNS, SIDES = 27, 7


def coil(long: float) -> Mesh:
    """A spring drawn out to a length, from eye to eye. To scale one would draw out its wire as well."""
    end, wire, steps = 0.011, 0.0011, TURNS * 13
    along = np.linspace(0, 1, steps)
    turned = tau * TURNS * along
    wide = 0.0082 * np.clip(np.minimum(along, 1 - along) * TURNS / 2.2, 0.06, 1) ** 0.7
    middle = np.column_stack([end + (long - 2 * end) * along, wide * np.cos(turned), wide * np.sin(turned)])
    out = np.column_stack([np.zeros(steps), np.cos(turned), np.sin(turned)])
    middle = np.vstack([[0, 0, 0], middle[:1] * (1, 0, 0) - (0.003, 0, 0), middle, middle[-1:] * (1, 0, 0) + (0.003, 0, 0), [long, 0, 0]])
    out = np.vstack([out[:1], out[:1], out, out[-1:], out[-1:]])
    ahead = np.gradient(middle, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    out -= (out * ahead).sum(1, keepdims=True) * ahead
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    aside, round_ = np.cross(ahead, out), np.linspace(0, tau, SIDES, endpoint=False)
    faces = (out[:, None] * np.cos(round_)[None, :, None] + aside[:, None] * np.sin(round_)[None, :, None])
    count = len(middle)
    first = (np.arange(count - 1)[:, None] * SIDES + np.arange(SIDES)).ravel()
    after = (np.arange(count - 1)[:, None] * SIDES + (np.arange(SIDES) + 1) % SIDES).ravel()
    corners = np.column_stack([first, after, after + SIDES, first, after + SIDES, first + SIDES])
    return Mesh.triangles((middle[:, None] + wire * faces).reshape(-1, 3).tolist(), corners.ravel().tolist(), faces.reshape(-1, 3).tolist())


def springs(lean):
    """One to each side of an arm, from the horn over its pin to the hook along it."""
    made = computed(lambda: coil(float(stretched(lean()))))
    way = computed(lambda: atan2(HOOK * sin(lean()) - HORN, HOOK * cos(lean())))
    return [model(made, position=(0, HORN, side * 0.0325), rotation=(0, 0, way), material=of("steel")) for side in (-1, 1)]


def cord(pose):
    """From the cap in a loop to the wrist, along the upper arm, over the elbow, down the lower arm and off the bench."""
    def way():
        _, lower, upper, roll, tilt = pose()
        def on(start, lean, along, off, z):
            return start[0] + along * cos(lean) - off * sin(lean), start[1] + along * sin(lean) + off * cos(lean), z
        def of_cap(x, y):
            across, up = x * cos(tilt) - y * sin(tilt), x * sin(tilt) + y * cos(tilt)
            return yoke[0] + across, yoke[1] + up * cos(roll), up * sin(roll)
        elbow_ = LENGTH * cos(lower), POST + LENGTH * sin(lower)
        wrist_ = elbow_[0] + LENGTH * cos(upper), elbow_[1] + LENGTH * sin(upper)
        yoke = wrist_[0] + OUT, wrist_[1] + UP
        rods = [(start[0] + x, start[1] + y) for start, (x, y) in ((elbow_, HIGH.beside), ((0, POST), LOW.beside))]
        return curves.curve([
            of_cap(-0.0195, 0.082), of_cap(-0.034, 0.09), (wrist_[0] + 0.045, wrist_[1] + 0.075, 0.004), (wrist_[0] + 0.004, wrist_[1] + 0.066, 0.002),
            on(rods[0], upper, LENGTH - 0.05, 0.010, 0), on(rods[0], upper, LENGTH / 2, 0.009, 0), on(rods[0], upper, 0.05, 0.010, 0),
            (elbow_[0] - 0.036, elbow_[1] + 0.045, 0), (elbow_[0] - 0.056, elbow_[1] + 0.008, 0),
            on(rods[1], lower, LENGTH - 0.05, 0.010, 0), on(rods[1], lower, LENGTH / 2, 0.009, 0), on(rods[1], lower, 0.03, 0.012, 0),
            (-0.058, 0.07, 0), (-0.062, 0.0, 0), (-0.072, -0.09, 0), (-0.08, -0.2, 0)])
    return model(computed(lambda: curves.tube(way(), 0.0027, radial_segments=8, segments=6)), material=of("cord"))
