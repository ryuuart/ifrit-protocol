"""The instrument on its three legs: a head that turns round, a telescope that tips up and down in it, and what is taken hold of on both.

Its measures are of the thing as it would be in the yard, a little larger than life so that a hand can take hold of it.
"""

from math import cos, dist, pi, sin, tau

from sigil import Graphics, shapes, solids
from sigil.signals import computed, signal
from sigil.world import Body, cuboid, cylinder, group, instances, lathe, material, model, plane, sphere

from .lines import between, toward, upright_to
from .yard import STANDS, TRUNNION, shade

ENAMEL = material("#66753f", roughness=0.36, clearcoat=0.35, clearcoat_roughness=0.25)
STEEL = material("#d9dad7", metallic=1, roughness=0.26)
BLACK = material("#1b1c1a", roughness=0.42, clearcoat=0.2)
ASH = material("#c0925a", roughness=0.5, clearcoat=0.25, clearcoat_roughness=0.3)
GLASS = material("#1d2b33", roughness=0.05, clearcoat=1, specular=1)
BRASS = material("#d9ae55", metallic=1, roughness=0.3)
RED = material("#e4002b", roughness=0.35, clearcoat=0.4)


def circle_of_degrees() -> Graphics:
    """A silvered ring, engraved with a line for each degree, a longer one at each fifth and a figure at each tenth."""
    pen, middle = Graphics(1024, 1024), 512
    pen.clear("#dcdcd6")
    pen.translate(middle, middle)
    pen.stroke("#25241f")
    pen.text_style(font_family="Helvetica Neue", font_size=22, font_weight=600)
    pen.text_align("center")
    for degree in range(360):
        with pen.state():
            pen.rotate(tau * degree / 360)
            pen.stroke_width(2.4 if degree % 5 == 0 else 1.4)
            pen.line(0, -500, 0, -500 + (34 if degree % 10 == 0 else 26 if degree % 5 == 0 else 17))
            if degree % 10 == 0:
                pen.no_stroke()
                pen.fill("#25241f")
                pen.text(f"{degree}", 0, -444)
                pen.stroke("#25241f")
    return pen


def knob(radius: float, length: float, made=STEEL, **place) -> Body:
    """A milled head: a lathe that is given few sides stands for the milling."""
    ease = 0.12 * radius
    profile = [(0, 0), (radius - ease, 0), (radius, ease), (radius, length - ease), (radius - ease, length), (0.6 * radius, length),
               (0.55 * radius, length - ease), (0, length - ease)]
    return lathe(profile, segments=28, material=made, **place)


def standard(side: float) -> Body:
    """One of the two cheeks that carry the telescope: broad at its foot, round about the axis."""
    return model(solids.extrude(cheek(), 0.05, bevel_size=0.012, bevel_segments=5), position=(side * 0.108, 0, 0), rotation=(0, pi / 2, 0),
                 material=ENAMEL, key="standards")


def cheek():
    points = [(0.062 * cos(at), -0.012 - 0.07 * sin(at)) for at in (pi * step / 18 for step in range(19))]
    return shapes.polygon([*points, (-0.072, 0.16), (-0.05, 0.178), (0.05, 0.178), (0.072, 0.16)])


def telescope(**handlers) -> Body:
    """Along z, the glass before and the eye behind, about the axis it tips on."""
    def turned(profile, made, key="telescope", segments=48):
        return lathe(profile, rotation=(pi / 2, 0, 0), segments=segments, material=made, key=key)

    barrel = turned([(0, -0.06), (0.04, -0.06), (0.044, -0.05), (0.05, -0.03), (0.052, 0.0), (0.05, 0.03), (0.044, 0.05), (0.04, 0.07), (0.043, 0.11),
                     (0.05, 0.13), (0.05, 0.215), (0.047, 0.22), (0.044, 0.22), (0.044, 0.19), (0, 0.19)], ENAMEL)
    lens = turned([(0, 0.196), (0.02, 0.194), (0.043, 0.188), (0.043, 0.18)], GLASS)
    ring = turned([(0.03, -0.12), (0.036, -0.118), (0.036, -0.062), (0.03, -0.06)], STEEL, segments=36)
    ocular = turned([(0, -0.19), (0.016, -0.19), (0.017, -0.184), (0.028, -0.18), (0.03, -0.17), (0.03, -0.135), (0.024, -0.12), (0, -0.12)], BLACK, segments=30)
    finder = [cylinder(0.006, 0.12, position=(0, 0.066, 0.05), rotation=(pi / 2, 0, 0), material=BLACK, key="telescope"),
              *(cuboid(0.012, 0.03, 0.012, position=(0, 0.052, z), material=BLACK, key="telescope") for z in (0.0, 0.1))]
    axle = cylinder(0.03, 0.17, rotation=(0, 0, pi / 2), material=STEEL, key="telescope")
    return group(barrel, lens, ring, ocular, axle, *finder, key="telescope of the instrument", **handlers)


def head(yaw, pitch, hears=None, clamped=None, lid=None) -> tuple[Body, Body]:
    """What turns: the telescope between its two standards, a level under a hood on one of them, and the screws. Answers the head and its telescope."""
    hears = hears or {name: {} for name in ("head", "telescope", "clamp", "lid")}
    clamped = signal(False) if clamped is None else clamped
    lid = signal(False) if lid is None else lid
    barrel = telescope(**hears["telescope"])
    barrel.rotation.x = computed(lambda: -pitch())
    foot = lathe([(0, -0.205), (0.118, -0.205), (0.124, -0.198), (0.124, -0.18), (0.11, -0.165), (0.09, -0.16), (0, -0.16)], segments=80, material=ENAMEL,
                 key="standards")
    bridge = cuboid(0.2, 0.05, 0.075, radius=0.012, position=(0, -0.145, 0), material=ENAMEL, key="standards")
    drum = lathe([(0, 0), (0.062, 0), (0.066, 0.004), (0.066, 0.016), (0.06, 0.022), (0, 0.022)], position=(-0.133, 0, 0), rotation=(0, 0, pi / 2), segments=64,
                 material=ENAMEL, key="standards")
    face = lathe([(0, 0), (0.05, 0), (0.05, 0.004), (0, 0.004)], position=(-0.155, 0, 0), rotation=(0, 0, pi / 2), segments=48, material=STEEL, key="standards")
    focus = knob(0.036, 0.03, position=(0.132, 0, 0), rotation=(0, 0, -pi / 2), key="standards")
    # The clamp is three bodies on purpose, a stem, a washer and a knob on one line: what holds them hears of each that is under the pointer.
    clamp = group(cylinder(0.009, 0.07, position=(0, 0.035, 0), material=STEEL, key="clamp"),
                  lathe([(0, 0.034), (0.022, 0.034), (0.022, 0.04), (0, 0.04)], segments=28, material=BLACK, key="clamp"),
                  knob(0.024, 0.03, position=(0, 0.052, 0), key="clamp"),
                  group(cuboid(0.008, 0.004, 0.034, position=(0, 0.0835, 0), material=RED, key="clamp"), rotation=computed(lambda: (0, 0 if clamped() else pi / 2, 0))),
                  position=(0.055, -0.183, 0.112), rotation=(pi / 2, 0, 0), key="clamp of the head", **hears["clamp"])
    slow = knob(0.017, 0.05, position=(-0.055, -0.183, 0.114), rotation=(pi / 2, 0, 0), key="standards")
    # The level stands on a standard, clear of the telescope, so that its hood is seen and reached whichever way the head is turned.
    level = group(cuboid(0.046, 0.022, 0.13, radius=0.004, position=(0, 0.011, 0), material=STEEL, key="level"),
                  cylinder(0.013, 0.1, position=(0, 0.034, 0), rotation=(pi / 2, 0, 0), material=material("#d3e48f", roughness=0.08, clearcoat=1), key="level"),
                  sphere(0.01, scale=(0.8, 0.7, 1.9), position=(0, 0.042, 0), material=material("#f7f8ef", roughness=0.2), key="level"),
                  group(cuboid(0.054, 0.04, 0.138, radius=0.008, position=(-0.027, 0.02, 0), material=BRASS, key="lid"), position=(0.027, 0.02, 0),
                        rotation=computed(lambda: (0, 0, -1.9 if lid() else 0.0))),
                  position=(-0.108, 0.078, 0), key="lid of the level", **hears["lid"])
    turning = group(foot, bridge, standard(-1), standard(1), drum, face, focus, slow, level, clamp, barrel, key="head of the instrument",
                    rotation=computed(lambda: (0, yaw(), 0)), **hears["head"])
    return turning, barrel


def legs() -> list[Body]:
    """Three legs of ash, each two laths that come together in a shoe, under a plate."""
    made, top = [], TRUNNION[1] - 0.36
    for turn in (0.35, 0.35 + tau / 3, 0.35 + 2 * tau / 3):
        out = sin(turn), 0.0, cos(turn)
        side = cos(turn), 0.0, -sin(turn)
        foot = (0.5 * out[0], 0.0, 0.5 * out[2])
        hip = (0.085 * out[0], top, 0.085 * out[2])
        way = toward(foot, hip)
        turned = upright_to(way)
        middle = between(foot, hip, 0.36)
        for hand in (-1, 1):
            start = tuple(a + hand * 0.02 * b for a, b in zip(middle, side))
            end = tuple(a + hand * 0.052 * b for a, b in zip(hip, side))
            lath = cylinder(0.0145, dist(start, end), position=between(start, end, 0.5), material=ASH, key="leg")
            lath.quaternion = upright_to(toward(start, end))
            made.append(lath)
        for low, high, radius, wears, name in ((0.05, 0.52, 0.0165, ASH, "leg"), (0.36, 0.40, 0.034, STEEL, "leg"), (0.0, 0.055, 0.02, STEEL, "leg")):
            a, b = between(foot, hip, low), between(foot, hip, high)
            part = lathe([(0, 0), (radius * (0.3 if low == 0 else 1), 0), (radius, 0.4 * dist(a, b)), (radius, dist(a, b)), (0, dist(a, b))], position=a, segments=28, material=wears, key=name)
            part.quaternion = turned
            made.append(part)
        made.append(shade(0.05, 0.05, 0.07, 0.6, position=(foot[0], 0.003, foot[2])))
    return made


def instrument(survey, live: bool = False) -> tuple[Body, Body, Body]:
    """The whole of it, where it stands in the yard. Answers it, its head and its telescope."""
    turning, barrel = head(survey.yaw, survey.pitch, survey.handlers() if live else None, survey.clamped, survey.lid)
    turning.position = (0, TRUNNION[1], 0)
    plate = lathe([(0, 0), (0.12, 0), (0.128, 0.008), (0.128, 0.03), (0.12, 0.036), (0, 0.036)], position=(0, TRUNNION[1] - 0.375, 0), segments=64, material=ASH, key="leg")
    corner = [(0.118 * sin(tau * at / 3 + 0.35), 0.118 * cos(tau * at / 3 + 0.35)) for at in range(3)]
    screws = instances(knob(0.024, 0.032), [(x, TRUNNION[1] - 0.332, z) for x, z in corner], key="foot screws")
    base = model(solids.extrude(shapes.polygon([(1.28 * x, 1.28 * z) for x, z in corner], corner_radius=0.045), 0.026, bevel_size=0.006), rotation=(pi / 2, 0, 0),
                 position=(0, TRUNNION[1] - 0.285, 0), material=ENAMEL, key="foot of the instrument")
    drum = lathe([(0, 0), (0.1, 0), (0.1, 0.03), (0.142, 0.036), (0.146, 0.042), (0.146, 0.052), (0.142, 0.056), (0, 0.056)], position=(0, TRUNNION[1] - 0.268, 0),
                 segments=96, material=ENAMEL, key="foot of the instrument")
    circle = plane(0.28, 0.28, position=(0, TRUNNION[1] - 0.2115, 0), rotation=(-pi / 2, 0, 0), key="circle",
                   material=material(color_texture=circle_disc(), alpha_mode="mask", roughness=0.35, metallic=0.4))
    whole = group(*legs(), plate, screws, base, drum, circle, turning, position=(STANDS[0], 0, STANDS[1]), key="instrument")
    return whole, turning, barrel


def circle_disc() -> Graphics:
    """The engraved circle, cut out round."""
    pen = Graphics(1024, 1024)
    with pen.layer(clip=shapes.circle(x=512, y=512, radius=510)):
        pen.draw(circle_of_degrees())
    return pen

