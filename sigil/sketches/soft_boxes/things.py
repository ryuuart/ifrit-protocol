"""What is lit: things that are photographed for a living, each a form that stands on y = 0 and takes a material. Lengths are metres."""

from math import cos, pi, sin

from sigil import Graphics, shapes, solids
from sigil.world import cuboid, group, material, model, parametric, sphere

from soft_boxes.head import EYE, FOOT, head


def turned(*profile, crease="40deg", scale: float = 0.01):
    """What a lathe leaves of a smooth line through pairs of a radius and a height, in centimetres."""
    return solids.lathe(shapes.curve([(radius * scale, -height * scale) for radius, height in profile]), segments=128,
                        crease_angle=crease, tolerance=0.00004)


def sharp(*profile, crease="25deg", scale: float = 0.01):
    """The same with a straight line from each pair to the next."""
    return solids.lathe([(radius * scale, height * scale) for radius, height in profile], segments=128, crease_angle=crease)


SHAKER = sharp((0, 0), (5.3, 0), (5.5, 0.25), (2.8, 13.9), (2.85, 14.0), (2.85, 14.5), (2.72, 14.6), (2.62, 15.6), (2.3, 16.7), (1.8, 17.5),
               (1.35, 17.9), (1.35, 18.2), (1.5, 18.3), (1.5, 20.4), (1.3, 21.0), (0.9, 21.3), (0, 21.4), crease="16deg")
FLASK = sharp((0, 0), (3.8, 0), (4.0, 0.25), (4.0, 12.7), (3.85, 13.4), (3.4, 14.1), (2.7, 14.6), (2.1, 14.8), (1.95, 15.1), (0, 15.1), crease="24deg")
STOPPER = sharp((0, 15.1), (1.9, 15.1), (1.9, 17.6), (1.75, 17.9), (0, 17.9))
BOWL = turned((0, 0.6), (3.2, 0.5), (3.6, 0), (3.9, 0.2), (3.9, 1.0), (5.6, 2.3), (6.7, 4.4), (6.8, 5.9), (6.75, 6.05))
LID = turned((6.95, 5.9), (7.0, 6.1), (6.6, 7.3), (5.0, 8.7), (2.9, 9.5), (2.5, 9.7), (2.45, 10.4), (2.7, 10.6), (2.6, 10.8), (0, 10.7))
BOTTLE = turned((0.2, 0.7), (3.4, 0.5), (3.9, 0), (4.3, 0.4), (4.35, 1.4), (4.35, 11.0), (4.0, 13.3), (2.6, 15.3), (1.7, 16.8), (1.55, 20.4),
                (1.95, 20.7), (1.95, 21.5), (1.5, 21.7), (1.25, 20.4), (1.35, 16.8), (2.3, 15.0), (3.65, 13.0), (3.95, 11.0), (3.95, 1.9),
                (0.2, 1.5))
STEM = turned((3.4, 0.05), (3.4, 0.2), (1.2, 0.5), (0.45, 1.2), (0.38, 5.0), (0.6, 7.4), (2.6, 9.0), (3.5, 11.4), (3.3, 14.6), (2.85, 17.0),
              (2.75, 17.0), (3.18, 14.6), (3.35, 11.4), (2.45, 9.2), (0.1, 8.0))
IRIS = Graphics(8, 512)
IRIS.no_stroke()
IRIS.fill("#d8d2c8")
IRIS.rect(0, 0, 8, 512)
for wide, shade in ((27, "#3a2d22"), (25, "#66523f"), (11, "#0a0908")):      # the poles of a ball lie along the line of sight
    IRIS.fill(shade)
    IRIS.rect(0, 0, 8, 512 * wide / 180)
    IRIS.rect(0, 512 - 512 * wide / 180, 8, 512 * wide / 180)


def shaker(worn):
    return model(SHAKER, material=worn)


def flask(worn):
    return group(model(FLASK, material=worn), model(STOPPER, material=material("#17171a", roughness=0.5)))


def bowl(worn):
    return group(model(BOWL, material=worn), model(LID, material=worn))


def bust(worn):
    """The head, with glass eyes."""
    (x, y, z), radius = EYE
    glass = material(color_texture=IRIS, roughness=0.03)
    return group(model(head(), material=worn), *(sphere(radius / 100, position=(side * x / 100, (y - FOOT) / 100, z / 100), material=glass)
                                                 for side in (-1, 1)))


def bottle(worn):
    return model(BOTTLE, material=worn, cast_shadow=not worn.transmission)


def glasses(worn):
    """The bottle and a glass on a stem beside it."""
    return group(group(bottle(worn), position=(-0.05, 0, 0)), model(STEM, material=worn, position=(0.054, 0, 0.02), cast_shadow=False))


def cushion(worn):
    """Two faces sewn round a square and stuffed, with a button pulled in at the middle."""
    half = 0.085

    def sewn(u, v):
        y, face = 1 - 2 * v, 1 if 0.25 <= u <= 0.75 else -1
        x = 4 * u - 2 if face > 0 else 4 * (1 - u) if u > 0.5 else -4 * u
        rounded = half / max((abs(x) ** 7 + abs(y) ** 7) ** (1 / 7) / max(abs(x), abs(y), 1e-6), 1e-6)
        plump = 0.036 * (max(0, 1 - abs(x) ** 2.4) * max(0, 1 - abs(y) ** 2.4)) ** 0.5
        pulled = 0.018 / (1 + (x * x + y * y) / 0.02)
        up = face * (plump - pulled)
        return x * rounded * (0.93 + 0.07 * y * y), max(0, 0.029 + up), -y * rounded * (0.93 + 0.07 * x * x)
    return group(parametric(sewn, width_segments=128, height_segments=64, material=worn),
                 sphere(0.006, position=(0, 0.047, 0), scale=(1, 0.6, 1), material=worn))


def ball(worn, radius: float = 0.075):
    return sphere(radius, position=(0, radius, 0), material=worn)


def post(worn, high: float = 0.3, wide: float = 0.035):
    return cuboid(wide, high, wide, position=(0, high / 2, 0), material=worn)


def sweep(worn, wide: float = 16, high: float = 4.4, back: float = -2.4, front: float = 3, bend: float = 0.9):
    """A sheet of paper that comes down from the wall and curves out over the ground."""
    upright, turn = high - bend, bend * pi / 2
    length = upright + turn + front - back - bend

    def at(u, v):
        across, past = wide * (u - 0.5), length * v - upright
        if past < 0:
            return across, bend - past, back
        around = min(pi / 2, past / bend)
        return across, bend * (1 - sin(around)), back + bend * (1 - cos(around)) + max(0, past - turn)
    return parametric(at, width_segments=2, height_segments=140, material=worn)
