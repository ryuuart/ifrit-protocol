"""The honest part: the renderer's own picture of each finish, read point by point against what was worked out."""

from collections.abc import Callable
from math import cos, degrees, pi, radians, sin

import numpy as np

import sigil
from sigil import Graphics, io, kit, sketch
from sigil.elements import box, canvas
from sigil.world import camera, cylinder, directional_light, environment, material, scene, sphere

from surface_lobes.optics import LUMINANCE, in_plane, lobe

APART = radians(40)                             # how far the lamp stands from the eye, which both stand still
ROWS, WIDE = 16, 2048                           # how many rows of the picture a finish has, and how many places across
STRENGTHS = (0.0025, 0.05, 1)                   # of the lamp: a picture holds 256 levels, so a needle and its skirt take several
FAINTEST = 10 ** -3.2                           # of a white paper's light, and less is not drawn


def levels_of(make: Callable, wide: int, high: int) -> np.ndarray:
    """The levels of a picture, 0 to 1, taken once and aside from the page. ``make`` answers a scene or a drawing."""

    @sketch(size=(wide, high), pixel_ratio=1)
    def aside():
        return make()

    return io.to_array(sigil.render(aside, 0, to="device"))[..., :3] / 255


def pictured(make: Callable, wide: int, high: int) -> np.ndarray:
    """How much light is at each place of a picture."""
    shown = levels_of(make, wide, high)
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def scanned(materials) -> tuple[np.ndarray, np.ndarray]:
    """A round bar of each finish pictured under one lamp. A bar turns through every slope, so a row of it is a whole turn of a sample.

    What is answered is the slope at each place, and for each bar how light it is there beside a white sheet that faces the lamp.
    """
    high, light = 2 * ROWS / WIDE, 0
    def bars():
        return [cylinder(1, 0.98 * high, position=(0, high * ((len(materials) - 1) / 2 - at), 0), material=made)
                for at, made in enumerate(materials)]

    for strength in STRENGTHS:
        read = pictured(lambda: scene(
            *bars(), directional_light((-sin(APART), 0, -cos(APART)), intensity=pi * strength),
            camera((0, 0, 5), orthographic=high * len(materials)),
            ambient_intensity=0, background="black", exposure=998, tonemap="none", samples=4, width=WIDE, height=ROWS * len(materials)),
            WIDE, ROWS * len(materials))[ROWS // 2::ROWS]
        light = np.where(read < 0.95, read / strength, light)       # the strongest lamp that does not go past white here
    across = (np.arange(WIDE) + 0.5) / WIDE * 2 - 1
    return np.arcsin(across), light


def worked_out(made, slopes: np.ndarray) -> np.ndarray:
    """The same light by the formulas: at each slope the eye and the lamp stand to one side of the surface or to both."""
    light = np.zeros((len(slopes), 3))
    for at, slope in enumerate(slopes):
        lamp = APART - slope
        if abs(lamp) < pi / 2:
            light[at] = lobe(made, in_plane(lamp), in_plane([-slope]))[0] / max(cos(slope), 1e-3) * cos(lamp) * pi
    return light


def readings(finishes):
    """A chart for each finish: a line for the formula and a dot for what was read, and how far apart they are where they are farthest."""
    slopes, light = scanned([made for _, made, _ in finishes])
    figures = []
    for (name, made, _), read in zip(finishes, light):
        line = np.radians(np.linspace(-49, 89, 277))
        formula = worked_out(made, line) @ LUMINANCE
        at = np.radians(np.arange(-44, 85, 4.0))
        dots = np.interp(at, slopes, read @ LUMINANCE)
        ratio = dots / np.maximum(worked_out(made, at) @ LUMINANCE, 1e-9)
        # Of every dot that is drawn, the one that is farthest from the line.
        worst = int(np.argmax(np.where(dots > FAINTEST, np.abs(np.log(np.maximum(ratio, 1e-9))), 0)))
        middle = float(np.interp(APART / 2, slopes, read @ LUMINANCE) / (worked_out(made, np.array([APART / 2]))[0] @ LUMINANCE))
        figures.append(kit.figure(kit.well(charted(line, formula, at, dots, worst, named=not figures), height=176, padding=0), label=name,
                                  caption=f"{middle:.2f} times the formula where it mirrors the lamp. Farthest apart at "
                                          f"{degrees(at[worst]):.0f}°, ringed: {ratio[worst]:.2f} times"))
    return kit.comparison(figures, columns=3)


def charted(line, formula, at, dots, worst: int, named: bool):
    def draw(pen: Graphics):
        def place(angle, light):
            return ((np.degrees(angle) + 50) / 140 * pen.width, 10 + (2.2 - np.log10(np.maximum(light, 1e-9))) / 5.4 * (pen.height - 30))

        pen.stroke(kit.PALETTE.rule)
        pen.stroke_width(0.75)
        pen.text_style(font_family=kit.SANS, font_size=9.5)
        for tens in (-2, 0, 2):
            _, y = place(0, 10.0 ** tens)
            pen.line(0, float(y), pen.width, float(y))
        x, _ = place(APART / 2, 1)
        pen.line(float(x), 0, float(x), pen.height)
        pen.no_stroke()
        pen.fill(kit.PALETTE.ash)
        for tens, words in ((-2, "0.01"), (0, "white paper"), (2, "100")) if named else ():
            _, y = place(0, 10.0 ** tens)
            pen.text(words, 6, float(y) - 3)
        pen.text_align("center")
        for slope in (-40, 20, 80):
            pen.text(f"{slope}°", float(place(radians(slope), 1)[0]), pen.height - 4)
        pen.text_align("left")
        pen.no_fill()
        pen.stroke(kit.PALETTE.foreground)
        pen.stroke_width(1.25)
        points, seen = np.stack(place(line, formula), axis=1), formula > FAINTEST
        for stretch in np.split(np.arange(len(line)), np.flatnonzero(np.diff(seen)) + 1):
            if seen[stretch[0]]:
                pen.polygon(points[stretch], closed=False)
        pen.no_stroke()
        pen.fill(kit.PALETTE.warm)
        for x, y, light in zip(*place(at, dots), dots):
            if light > FAINTEST:
                pen.circle(float(x), float(y), 2.2)
        pen.no_fill()
        pen.stroke(kit.PALETTE.warm)
        pen.stroke_width(1)
        pen.circle(*(float(each) for each in place(at[worst], dots[worst])), 5.5)
    return draw


# The even white room.

WHITES = [
    ("Mirror", dict(metallic=1, roughness=0.1)),
    ("Rough metal", dict(metallic=1, roughness=0.75)),
    ("Brushed metal", dict(metallic=1, roughness=0.32, anisotropy=0.9)),
    ("Plaster", dict(roughness=0.9)),
    ("Glossy", dict(roughness=0.1)),
    ("Coated", dict(roughness=0.8, clearcoat=1, clearcoat_roughness=0.05)),
    ("Furred", dict(roughness=0.9, sheen_color="white", sheen_roughness=0.35)),
    ("Coated metal", dict(metallic=1, roughness=0.3, clearcoat=1, clearcoat_roughness=0.05)),
    ("Black, furred", dict(color="black", roughness=1, specular=0, sheen_color="white", sheen_roughness=0.35)),
]


def white_room(wide: float = 440, columns: int = 3):
    """White balls of every finish in a room that is evenly white. What sends all of its light on cannot be told from the wall.

    The last ball is black under white fur, and falls short by rights. Any other that does is short by the renderer's own doing.
    """
    cell = wide / columns
    lines = -(-len(WHITES) // columns)
    high, radius = lines * (cell + 6), 0.40
    room = Graphics(512, 256)
    room.clear("rgb(188 188 188)")
    around = environment(room, intensity=1000)
    places = [((at % columns + 0.5) - columns / 2, lines / 2 * (cell + 6) / cell - (at // columns + 0.5) * (cell + 6) / cell + 0.06, 0)
              for at in range(len(WHITES))]

    def seen(**said):
        return scene(*(sphere(radius, position=place, rotation=(-pi / 2, 0, 0), material=material(given.get("color", "white"), **{
            word: value for word, value in given.items() if word != "color"})) for place, (_, given) in zip(places, WHITES)),
            camera((0, 0, 5), orthographic=high / cell), environment=around, background=around, exposure=1, tonemap="none", **said)

    light = pictured(lambda: seen(width=wide, height=high), round(wide), round(high)) @ LUMINANCE
    down, across = np.mgrid[:light.shape[0], :light.shape[1]]
    read = []
    for x, y, _ in places:
        middle, level = wide / 2 + cell * x, high / 2 - cell * y
        inside = np.hypot(across + 0.5 - middle, down + 0.5 - level) < 0.93 * radius * cell
        read.append(float(light[inside].mean() / light[2, 2]))

    def outlined(pen: Graphics):
        pen.text_style(font_family=kit.SANS, font_size=11)
        for (name, _), (x, y, _), share in zip(WHITES, places, read):
            middle, level = wide / 2 + cell * x, high / 2 - cell * y
            pen.no_fill()
            pen.stroke(kit.PALETTE.warm if abs(share - 1) > 0.004 else kit.PALETTE.foreground)
            pen.stroke_width(0.8)
            pen.stroke_dasharray((2, 3))
            pen.circle(middle, level, radius * cell + 1)
            pen.stroke_dasharray(None)
            pen.no_stroke()
            pen.fill(kit.PALETTE.foreground if share > 0.5 else "white")
            pen.text_align("center")
            pen.text(f"{share:.3f}", middle, level + 4)
            pen.fill(kit.PALETTE.foreground)
            pen.text(name, middle, level + radius * cell + 17)

    return box(seen(position="absolute", inset=0), canvas(outlined, position="absolute", inset=0), position="relative", width=wide, height=high)
