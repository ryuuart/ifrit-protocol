"""A film worn by a thing: a zoetrope, a drum with twelve pictures of one beat on a strip inside it and a slit over against each.

A lamp hangs over it. Its light goes out through the slits and lies on the table in bars. The drum is turned one picture at a time, so that every place on
the strip has the next picture in it at once: the insects beat, and stay where they are. That stands in for what the slits do in a drum that turns
steadily, which is worked out beside it: the light of all the drum's places from one picture to the next.
"""

from functools import cache
from math import cos, floor, pi, sin, tau

import numpy as np

from sigil import Graphics, Image, Session, kit, sketch, use_time
from sigil.elements import Element, box, row
from sigil.io import image as picture, save as save_image
from sigil.kit import LightPanel, studio_surroundings
from sigil.signals import computed
from sigil.world import Mesh, camera, cylinder, group, lathe, material, model, point_light, texture

from . import films
from .look import light, numbers, screen, shown, taken

PICTURES = 12
A_SECOND = 12                                   # pictures that go by
RADIUS, THICK = 2.2, 0.07
STRIP = 0.03, 0.90                              # how high the paper begins and ends
SLIT = 0.98, 1.66                               # and the slits
RIM = 1.78
OPEN = 0.30                                     # how wide a slit is
FLOOR = -1.42
LAMP = 2.55                                     # how high the lamp hangs
TABLE = "#8f6f55"

PANELS = {
    "Window": LightPanel("-58deg", "44deg", 5, 1.6, 2.2, "#dfe8ff", 6200, shadows=True),
    "Door": LightPanel("128deg", "34deg", 5, 1.6, 2.4, "#ffd2a0", 1100),
}


def bent(radius: float, low: float, high: float, start: float, end: float, inward: bool, steps: int = 12) -> Mesh:
    """A sheet bent round the axis, seen from outside or from inside, its texture upright and unmirrored from there."""
    turns = np.linspace(start, end, steps + 1)[::-1 if inward else 1]
    around = np.stack([np.sin(turns), np.zeros_like(turns), np.cos(turns)], -1)
    points = np.stack([around * radius + (0, high, 0), around * radius + (0, low, 0)])
    faces = np.broadcast_to(around * (-1 if inward else 1), points.shape)
    return Mesh.grid(points.tolist(), faces.tolist())


def lid(low_radius: float, high_radius: float, height: float, start: float, end: float, up: bool, steps: int = 12) -> Mesh:
    """A flat ring, or a part of one."""
    turns = np.linspace(start, end, steps + 1)
    around = np.stack([np.sin(turns), np.zeros_like(turns), np.cos(turns)], -1)
    rows = [around * high_radius + (0, height, 0), around * low_radius + (0, height, 0)]
    points = np.stack(rows if not up else rows[::-1])
    faces = np.broadcast_to(np.array((0, 1 if up else -1, 0)), points.shape)
    return Mesh.grid(points.tolist(), faces.tolist())


def cheek(turn: float, low: float, high: float, side: int) -> Mesh:
    """The end of the wall where a slit is cut through it."""
    out = np.array((sin(turn), 0, cos(turn)))
    face = np.array((cos(turn), 0, -sin(turn))) * side
    across = (RADIUS, RADIUS + THICK) if side < 0 else (RADIUS + THICK, RADIUS)
    points = [[(out * radius + (0, height, 0)).tolist() for radius in across] for height in (high, low)]
    return Mesh.grid(points, [[face.tolist()] * 2] * 2)


def frieze() -> Graphics:
    """What is written round the drum in gilt, between two lines, once under each slit, so that it stays as they do when the drum is turned by one."""
    graphics = Graphics(4096, 104)
    graphics.no_stroke()
    graphics.fill("#ffd27a")
    for high, thick in ((2, 5), (97, 5)):
        graphics.rect(0, high, graphics.width, thick)
    graphics.text_style(kit.SANS, 50, font_weight=700, letter_spacing=9)
    graphics.text_align("center")
    for place in range(PICTURES):
        graphics.text("DARTER", (place + 0.5) * graphics.width / PICTURES + 4, 69)
        graphics.circle(place * graphics.width / PICTURES, 52, 6)
    return graphics


AT_THE_SLITS = {"eye": (0.0, 2.12, 6.0), "target": (0.0, 0.08, 0.0), "fov": "39deg"}
NEARER = {"eye": (0.0, 2.12, 6.0), "target": (0.0, 0.80, 0.0), "fov": "22deg"}
OVER_THE_RIM = {"eye": (0.0, 5.0, 5.4), "target": (0.0, 0.62, 0.0), "fov": "27deg"}
PARTS = 48                                      # places of the drum that the light of a steady turning is the mean of


@cache
def steadily(over: bool) -> Image:
    """What an eye has of the drum while it turns on by one picture without stopping, at the slits or over the rim: the mean of the light of all its places."""
    path = films.kept(f"steadily_{'over' if over else 'through'}.png", "darter.py", "zoetrope.py", films.shot, films.dial, films.one_beat)
    if not path.exists():
        size = (400, 300) if over else (824, 528)

        @sketch(size=size, fps=PARTS)
        def turning():
            time = use_time()
            return drum_on_a_table(lambda: time() - 0.5, *size, **(OVER_THE_RIM if over else NEARER))

        save_image(picture(screen(sum(light(numbers(frame.render())[..., :3]) for frame in Session(turning).frames(PARTS)) / PARTS)), path)
    return picture(path)


def zoetrope(time) -> Element:
    turned = computed(lambda: floor(time() * A_SECOND + 1e-6))
    stands = 1 - (OPEN * PICTURES / tau / RADIUS)
    return row(
        kit.figure(drum_on_a_table(turned, 848, 560, **AT_THE_SLITS), label="Turned by one picture at a time", width=848, flex_shrink=0,
                   caption="Every place on the strip has the next picture in it at once: the insects beat, and stay. The step stands in for what the slits do in a drum that turns steadily."),
        box(kit.figure(shown(steadily(False), 412, 264), label="Turned steadily, through the slits",
                       caption=f"A slit goes by one way as the picture behind it goes the other, and lets each be seen for a moment. The insects stand, narrower than they were drawn, and soft by the width of a slit. {stands:.0%} of the light is kept out."),
            row(kit.figure(drum_on_a_table(turned, 201, 150, **OVER_THE_RIM), label="Over the rim, by steps", caption="The strip itself.", width=201),
                kit.figure(shown(steadily(True), 201, 150), label="Over the rim, steadily", caption="Nothing shuts it out: a smear.", width=201), gap=10), gap=18, width=412), gap=20)


def drum_on_a_table(turned, width: float, height: float, eye, target, fov) -> Element:
    """The drum in its light, turned by so many pictures."""
    lacquer = material("#0b0b0e", roughness=0.32, clearcoat=1, clearcoat_roughness=0.05, double_sided=True)
    inside = material("#0b0a09", roughness=0.8, double_sided=True)
    brass = material("#e0ad52", metallic=1, roughness=0.22)
    paper = material("#a89d86", roughness=0.9, double_sided=True)
    part, gap = tau / PICTURES, OPEN / RADIUS
    drum = []
    for low, high in ((0, SLIT[0]), (SLIT[1], RIM)):
        drum += [model(bent(RADIUS + THICK, low, high, 0, tau, False, 96), material=lacquer), model(bent(RADIUS, low, high, 0, tau, True, 96), material=inside)]
    drum += [model(lid(RADIUS, RADIUS + THICK, SLIT[0], 0, tau, True, 96), material=inside), model(lid(RADIUS, RADIUS + THICK, SLIT[1], 0, tau, False, 96), material=inside),
             cylinder(RADIUS + THICK, 0.05, position=(0, -0.02, 0), material=inside), model(bent(RADIUS - 0.012, *STRIP, 0, tau, True, 96), material=paper)]
    for place in range(PICTURES):
        middle = place * part
        start, end = middle - part / 2 + gap / 2, middle + part / 2 - gap / 2
        drum += [model(bent(RADIUS + THICK, *SLIT, start, end, False), material=lacquer), model(bent(RADIUS, *SLIT, start, end, True), material=inside),
                 model(cheek(start, *SLIT, -1), material=inside), model(cheek(end, *SLIT, 1), material=inside)]
        # Round the inside the pictures run from left to right, and that is against the way the angle grows.
        ink = material(color_texture=taken(films.one_beat(), (-place % PICTURES) / PICTURES), alpha_mode="blend", roughness=0.9, double_sided=True)
        drum.append(model(bent(RADIUS - 0.024, *STRIP, middle + 0.01, middle + part - 0.01, True), material=ink))
    for radius, tube, high in ((RADIUS + THICK / 2, 0.062, RIM), (RADIUS + THICK, 0.045, 0.0)):
        drum.append(lathe([(radius + tube * cos(turn), high + tube * sin(turn)) for turn in np.linspace(-pi, pi, 17)], segments=128, material=brass))
    gilt = material(color_texture=texture(frieze()), alpha_mode="blend", metallic=1, roughness=0.34)
    drum.append(model(bent(RADIUS + THICK + 0.006, 0.36, 0.36 + tau * (RADIUS + THICK) * 104 / 4096, 0, tau, False, 96), material=gilt))
    foot = lathe([(0.0, -0.05), (0.30, -0.06), (0.20, -0.14), (0.12, -0.24), (0.11, -0.62), (0.20, -0.72), (0.25, -0.79), (0.16, -0.86), (0.18, -0.98), (0.58, -1.18), (1.04, -1.26), (1.14, -1.33), (1.14, FLOOR), (0.0, FLOOR)],
                 segments=96, material=brass)
    shade = lathe([(0.07, 0.42), (0.09, 0.30), (0.20, 0.22), (0.36, 0.06), (0.42, -0.02), (0.405, -0.02), (0.34, 0.05), (0.18, 0.19), (0.05, 0.26)], segments=64, position=(0, LAMP, 0),
                  material=material("#e0ad52", metallic=1, roughness=0.3, double_sided=True))
    lamp = point_light((0, LAMP - 0.06, 0), color="#ffc985", intensity=1150000, radius=0.10, shadows=True)
    return kit.studio(
        group(*drum, rotation=computed(lambda: (0, (0.5 - turned()) * part, 0))), foot, shade, cylinder(0.02, 6, position=(0, LAMP + 3.3, 0), material=brass), lamp,
        camera(eye, target, fov=fov), panels=PANELS, reach=2.6, floor=FLOOR, ground=TABLE, environment=studio_surroundings(PANELS, ground=TABLE, diffuse=0.16), background="#1b120c", width=width, height=height)
