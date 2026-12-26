"""A lighting designer's model box on a table, and before it the devices that steer it, as bodies in one dark studio.

The box is given a `Stage`, whose every value is a share, and never knows what
moves them. A device is given what it says it holds, and is drawn as that
says: a cap stands where its motor has brought it, and a pad gives the light it
was last told.

EDIT THESE FIRST
  SILKS, FEET, GEL: how many silks hang and how strongly each takes the wash, how many footlights stand, and in which colours.
  LEAN, FLUTTER: how far the strongest wind bends a silk, in radians, and how much it shakes.
  PANELS: what stands round the table, as a lamp and as what metal mirrors of it.
"""

from collections.abc import Callable
from functools import partial
from math import atan2, cos, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Path, kit, shapes, solids
from sigil.color import mix, rgba
from sigil.motion import square
from sigil.signals import Readable, computed
from sigil.world import (
    Mesh, cuboid, cylinder, environment, group, lumens, material, model, plane, rect_light, scene, spot_light, texture,
)
from control_surfaces.wires import BLINKING, PULSING

UNIT = 998                                      # the exposure at which a lux on white shows as a part in pi of white
WIDE, HIGH, DEEP = 5.2, 2.6, 2.3                # the box, inside
FLOOR = 0.12                                    # of the stage, over the table
SILKS = [1, 0.62, 0.86, 0.7, 0.94, 0.56]        # how strongly each takes the wash
HANG = [-1.7 + 0.68 * place for place in range(len(SILKS))]
LONG, BROAD, LEAN, FLUTTER = 1.62, 0.46, 0.95, 0.30
FEET = 8
GEL = ["#ff9a3a", "#35c4ff", "#9a7bff"]         # over the footlights, one after another, and the colour of each one's pad
ACTOR = 0.42                                    # where the one who stands on the stage is, as a share of its width
WASH = 4.2                                      # lux of a head at full on the middle of the stage


class Stage(NamedTuple):
    """Everything the box is given. All but the wash are shares, and the wash is three amounts of light."""
    wind: Callable[[], float]                   # from -1, to the left, to 1
    gust: Callable[[], float]
    gone: Callable[[], float]                   # how far the wind has carried a wave
    wash: list[Callable[[], float]]
    open: Callable[[], bool]                    # the shutter of the strobe
    feet: list[Callable[[], float]]
    follow: Callable[[], float]
    followed: Callable[[], float]
    master: Callable[[], float]


def light(*levels: float) -> str:
    """Amounts of light as a colour, which a screen's numbers for one are not."""
    return f"color(srgb-linear {' '.join(f'{min(1, max(0, level)):.4f}' for level in levels)})"


# The silks.

def blown(wind: float, gust: float) -> float:
    """How hard the air goes, and which way: a gust goes as the wind does."""
    return wind + (0.8 if wind >= 0 else -0.8) * gust


def slope(place: int, wind: float, gust: float, gone: float, down):
    """How far from upright a silk hangs at a depth, in radians: more toward its foot, and with a wave that runs down it."""
    air = blown(wind, gust)
    return LEAN * np.tanh(1.3 * air) * (0.35 + 0.65 * down) + FLUTTER * min(1.3, abs(air)) * down * np.sin(6 * down - gone + 1.7 * place)


def silk(place: int, wind: float, gust: float, gone: float, columns: int = 11, rows: int = 25) -> Mesh:
    """A length of cloth from its batten down, as long however it is blown, with pleats that it hangs in."""
    down, across = np.linspace(0, 1, rows)[:, None], np.linspace(-0.5, 0.5, columns)[None]
    turn = slope(place, wind, gust, gone, down)
    step = LONG / (rows - 1)
    side = WIDE / 2 - 0.03                      # a wall stops the cloth, which then hangs against it
    x = np.clip(HANG[place] + np.cumsum(np.sin(turn), 0) * step + BROAD * across, -side, side) - HANG[place]
    y = -np.cumsum(np.cos(turn), 0) * step
    air = min(1.4, abs(blown(wind, gust)))
    z = (0.045 * np.sin(tau * 2 * across + place) * (1 - 0.4 * down)
         + 0.11 * air * down * np.sin(7 * down - 1.1 * gone + 3.5 * across + place))
    points = np.stack(np.broadcast_arrays(x, y, z), -1)
    return Mesh.grid(points.tolist())


def lean(stage: Stage) -> float:
    """How far the first silk hangs from upright, from its batten to its foot, in degrees, to the right where it is more than 0."""
    turn = slope(0, stage.wind(), stage.gust(), stage.gone(), np.linspace(0, 1, 25))
    return float(np.degrees(np.arctan2(np.sin(turn).sum(), np.cos(turn).sum())))


# The box.

EYE = 0, 3.3, 7.0                               # where the viewer is, whom a beam of haze is turned to


def haze() -> Graphics:
    """A beam seen from the side: brightest along its middle, and spent toward its end."""
    pen = Graphics(128, 256)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 128, 0, [("rgb(255 255 255 / 0)", 0), ("rgb(255 255 255 / 0.55)", 0.32), ("white", 0.5),
                                            ("rgb(255 255 255 / 0.55)", 0.68), ("rgb(255 255 255 / 0)", 1)]))
    pen.rect(0, 0, 128, 256)
    with pen.layer(blend_mode="destination-in"):
        pen.fill(Gradient.linear(0, 0, 0, 256, [("white", 0), ("rgb(255 255 255 / 0.35)", 0.4), ("rgb(255 255 255 / 0)", 1)]))
        pen.rect(0, 0, 128, 256)
    return pen


def beam(start, end, near: float, far: float, levels: Callable[[], tuple], opacity: float):
    """The haze that a lamp lights on its way. The renderer has no air, so it is one sheet from the lamp to where it is aimed, turned to the viewer."""
    start, end = np.array(start, float), np.array(end, float)
    sideways = np.cross(end - start, np.array(EYE) - start)
    sideways /= np.linalg.norm(sideways)
    rows = [[(start + (end - start) * down + sideways * side * (near + (far - near) * down)).tolist() for side in (1, -1)]
            for down in np.linspace(0, 1, 12)]

    @computed
    def lit() -> str:
        """What is seen through is mixed and not added, so a dim beam is as bright a colour that covers less."""
        most = max(*levels(), 1e-6)
        return light(*(level / most for level in levels())).replace(")", f" / {min(1, most) * opacity:.4f})")

    return model(Mesh.grid(rows), cast_shadow=False, receive_shadow=False, material=material(
        lit, color_texture=texture(haze()), unlit=True, alpha_mode="blend", double_sided=True))


def across(share: float) -> float:
    return WIDE * (share - 0.5)


def boards() -> Graphics:
    """The stage, planks painted black and worn along the middle, where people walk."""
    pen, chance = Graphics(1040, 460), np.random.default_rng(3)
    pen.clear("#1b1b1d")
    pen.no_stroke()
    for plank in range(26):
        tone = 24 + 7 * chance.random()
        pen.fill(f"rgb({tone} {tone} {tone + 1.5})")
        pen.rect(plank * 40, 0, 39, 460)
    pen.fill(Gradient.radial(520, 250, 420, [("rgb(255 240 220 / 0.10)", 0), ("rgb(255 240 220 / 0)", 1)]))
    pen.rect(0, 0, 1040, 460)
    return pen


def walnut() -> Graphics:
    """Grain that runs along the board."""
    pen, chance = Graphics(900, 200), np.random.default_rng(11)
    pen.clear("#7a4a2b")
    pen.no_fill()
    for line in range(90):
        y, bend, dark = 200 * chance.random(), 9 * chance.random(), chance.random()
        pen.stroke(f"rgb({52 + 40 * dark} {27 + 22 * dark} 14 / {0.12 + 0.3 * chance.random()})")
        pen.stroke_width(0.6 + 1.6 * chance.random())
        pen.path(shapes.curve([(x, y + bend * sin(x / 130 + 5 * dark + y / 40)) for x in range(-20, 960, 60)]))
    return pen


def actor() -> Path:
    """Somebody in a long coat, cut from card, a hundred units from sole to crown."""
    coat = shapes.curve([(-7, -80), (-11, -76), (-13, -60), (-13, -44), (-10, -44), (-14, -16), (-6, -15), (-5, 0), (-1, 0), (0, -14), (2, 0),
                         (6, 0), (6, -15), (13, -17), (9, -46), (13, -56), (22, -66), (20, -69), (11, -62), (10, -77), (6, -81)], tension=0.35,
                        closed=True)
    coat.extend(Path.circle(0, -90, 8.5))
    coat.extend(Path.rect(-3, -84, 6, 6))
    return coat


def box_of(stage: Stage) -> list:
    """A box of walnut, black inside and open to the viewer, with all that hangs and stands in it."""
    dark = material("#17171a", roughness=0.85)
    wood = material(color_texture=texture(walnut()), roughness=0.42, clearcoat=0.35, clearcoat_roughness=0.22)
    steel = material("#c3c6ca", metallic=1, roughness=0.32)
    can = material("#26272a", metallic=0.6, roughness=0.4)
    thick, top = 0.09, FLOOR + HIGH
    side = partial(cuboid, HIGH + FLOOR + thick, thick, DEEP + 0.1, radius=0.012, rotation=(0, 0, pi / 2), material=wood)
    things = [
        cuboid(WIDE, 0.03, DEEP, position=(0, FLOOR - 0.015, -DEEP / 2), material=material(color_texture=texture(boards()), roughness=0.5)),
        cuboid(WIDE + 2 * thick, FLOOR, 0.05, radius=0.012, position=(0, FLOOR / 2, 0.025), material=wood),
        plane(WIDE, HIGH, position=(0, FLOOR + HIGH / 2, -DEEP), material=dark),
        *(plane(DEEP, HIGH, position=(where * (WIDE / 2 - 0.002), FLOOR + HIGH / 2, -DEEP / 2), rotation=(0, -where * pi / 2, 0), material=dark)
          for where in (-1, 1)),
        *(side(position=(where * (WIDE + thick) / 2, (top + thick) / 2, -DEEP / 2)) for where in (-1, 1)),
        cuboid(WIDE + 2 * thick, thick, DEEP + 0.1, radius=0.012, position=(0, top + thick / 2, -DEEP / 2), material=wood),
    ]

    hung = FLOOR + HIGH - 0.42
    for place, taken in enumerate(SILKS):
        body = model(computed(lambda place=place: silk(place, stage.wind(), stage.gust(), stage.gone())),
                     position=(HANG[place], hung, -1.0 - 0.42 * (place % 2)),
                     material=material(mix("black", "#f3ede2", taken, "srgb-linear"), roughness=0.75, double_sided=True,
                                       diffuse_transmission=0.35))
        things.append(body)
    things += [cylinder(0.018, WIDE, position=(0, hung + 0.012, z), rotation=(0, 0, pi / 2), material=steel) for z in (-1.0, -1.42)]

    def washed(share: float) -> tuple:
        flash = stage.master() * share if stage.open() else 0
        return tuple(part() * flash for part in stage.wash)

    truss = top - 0.13
    things.append(cylinder(0.022, WIDE, position=(0, truss, -0.3), rotation=(0, 0, pi / 2), material=steel))
    for x, share in ((-1.7, 1), (0, 0.8), (1.7, 1)):
        aim = 0.8 * x, 1.1, -1.3
        tip = atan2(truss - 0.16 - aim[1], 1.0)
        head = group(cylinder(0.105, 0.2, rotation=(pi / 2, 0, 0), material=can),
                     cylinder(0.088, 0.01, position=(0, 0, -0.101), rotation=(pi / 2, 0, 0),
                              material=material("black", emissive=computed(lambda share=share: light(*washed(share))), emissive_strength=1.4 / UNIT)),
                     position=(x, truss - 0.16, -0.3), rotation=(-tip, 0, 0), cast_shadow=False)
        things += [head, spot_light((x, truss - 0.18, -0.38), aim, color=computed(lambda share=share: light(*washed(share))),
                                    intensity=lumens(WASH, 1.4), inner_cone_angle="16deg", outer_cone_angle="42deg", radius=0.08, shadows=True),
                   beam((x, truss - 0.2, -0.4), (0.8 * aim[0], FLOOR + 0.1, -2.0), 0.09, 0.8, partial(washed, share), 0.34)]

    for place in range(FEET):
        x, gel, value = across((place + 0.5) / FEET), GEL[place % 3], stage.feet[place]
        given = computed(lambda gel=gel, value=value: mix("black", gel, min(1, value() * stage.master()), "srgb-linear"))
        gelled = [part ** 2.2 for part in rgba(gel)[:3]]
        things += [
            group(cylinder(0.06, 0.13, material=can), cylinder(0.05, 0.008, position=(0, 0.067, 0),
                  material=material("#3a3a3c", roughness=0.2, emissive=given, emissive_strength=1.5 / UNIT)),
                  position=(x, FLOOR + 0.085, -0.17), rotation=(-0.62, 0, 0)),
            cuboid(0.05, 0.05, 0.03, position=(x, FLOOR + 0.03, -0.15), material=can),
            spot_light((x, FLOOR + 0.17, -0.24), (x * 0.94, FLOOR + 1.75, -1.35), color=given, intensity=lumens(5.5, 1.7), radius=0.05,
                       inner_cone_angle="6deg", outer_cone_angle="24deg", shadows=True),
            beam((x, FLOOR + 0.16, -0.22), (x * 0.96, FLOOR + 1.9, -1.2), 0.045, 0.42,
                 lambda gelled=gelled, value=value: tuple(part * value() * stage.master() for part in gelled), 0.5),
        ]

    person = model(solids.extrude(actor(), 2.4), scale=0.0052, position=(across(ACTOR), FLOOR, -0.62), rotation=(0, 0.12, 0),
                   material=material("#f2eee6", roughness=0.9))
    foot = cylinder(0.075, 0.012, position=(across(ACTOR), FLOOR + 0.006, -0.62), material=material("#f2eee6", roughness=0.9))
    lamp = spot_light((1.3, 2.35, 2.2), (0, 0, 0), color="#fff3dc", intensity=computed(lambda: lumens(7, 3.5) * stage.followed() * stage.master()),
                      inner_cone_angle="4.6deg", outer_cone_angle="5deg", radius=0.03, shadows=True)
    lamp.target = computed(lambda: (across(stage.follow()), FLOOR + 0.3, -0.62))
    return [*things, person, foot, lamp]


# What stands beside it.

TUBES = [((-3.05, 0, -0.1), False), ((0.0, FLOOR + HIGH + 0.15, -0.45), True), ((3.05, 0, -0.1), False)]


def tubes(levels: Callable[[], list[int]]) -> list:
    """Three lamps, each a tube with three levels of light. They light the table and the box from without."""
    things, metal = [], material("#2a2b2e", metallic=0.7, roughness=0.4)
    for place, ((x, y, z), lying) in enumerate(TUBES):
        color = computed(lambda place=place: light(*(level / 255 for level in levels()[3 * place:3 * place + 3])))
        long = 3.4 if lying else 1.9
        tube = group(cylinder(0.035, long, material=material("black", emissive=color, emissive_strength=1.25 / UNIT), cast_shadow=False),
                     *(cylinder(0.042, 0.07, position=(0, end * long / 2, 0), material=metal, cast_shadow=False) for end in (-1, 1)),
                     position=(x, y if lying else 0.12 + long / 2, z), rotation=(0, 0, pi / 2 if lying else 0))
        things.append(tube)
        if not lying:
            things.append(cylinder(0.16, 0.03, position=(x, 0.015, z), material=metal))
            things.append(cylinder(0.02, 0.12, position=(x, 0.07, z), material=metal))
        size = {"width": long, "height": 0.09} if lying else {"width": 0.09, "height": long}
        middle = (x, y if lying else 0.12 + long / 2, z)
        for aim in ([(x, y - 1, z + 1.2)] if lying else [(0, 0.5, 2.2), (x * 0.3, 1, -9)]):
            things.append(rect_light(middle, aim, **size, color=color, intensity=lumens(0.55, 1.6, **size), range=6))
    return things


# The devices. A face is one drawing of what is printed on it and one of what is lit, both in the face's own units, 500 to a unit of space.

SCALE = 500
PRINT, DIM, FACE = "#d9d6cc", "#7d7a72", "#222325"
SLOT = 190, 530                                 # where a fader stands at its top and at its foot


def faced(wide: float, deep: float, printed: Callable[[Graphics], None], lit: Callable[[Graphics], None], *bodies, tall: float = 0.17) -> list:
    """A case with its face, and what stands on that at places in the face's units."""
    def drawn(draw: Callable, ground: str) -> Graphics:
        pen = Graphics(wide * SCALE, deep * SCALE)
        pen.clear(ground)
        pen.no_stroke()
        draw(pen)
        return pen

    return [
        cuboid(wide + 0.04, tall, deep + 0.04, radius=0.03, position=(0, tall / 2, 0), material=material(FACE, roughness=0.5)),
        plane(wide, deep, position=(0, tall + 0.002, 0), rotation=(-pi / 2, 0, 0), material=material(
            color_texture=texture(drawn(printed, FACE)), roughness=0.5,
            emissive_texture=computed(lambda: texture(drawn(lit, "black"))), emissive_strength=1.15 / UNIT)),
        group(*bodies, position=(-wide / 2, tall, -deep / 2)),
    ]


def at(x: float, y: float, up: float = 0) -> tuple[float, float, float]:
    return x / SCALE, up, y / SCALE


def slots(pen: Graphics, places: list[float], numbered: bool) -> None:
    top, foot = SLOT
    pen.text_style(kit.SANS, 11)
    for x in places:
        pen.fill("#060607")
        pen.rect(x - 3, top - 12, 6, foot - top + 24, 3)
        pen.fill(DIM)
        for mark in range(11):
            y = foot + (top - foot) * mark / 10
            pen.rect(x + 25, y - 0.6, 12 if mark % 5 == 0 else 7, 1.2)
            if numbered and mark % 5 == 0:
                pen.text(f"{10 * mark}", x + 41, y + 4)


def cap(x: float, share: Readable[float], metal, line: str, wide: float = 0.085):
    """The cap of a fader, which stands where the share is."""
    top, foot = SLOT
    body = group(cuboid(wide, 0.05, 0.15, radius=0.016, position=(0, 0.045, 0), material=metal),
                 cuboid(wide + 0.002, 0.006, 0.012, position=(0, 0.0705, 0), material=material(line, roughness=0.6)),
                 cuboid(0.012, 0.03, 0.03, position=(0, 0.01, 0), material=material("#0a0a0b")), position=at(x, 0))
    body.position.z = computed(lambda: (foot + (top - foot) * share()) / SCALE)
    return body


def motor_desk(holds: Callable[[], dict]) -> list:
    """Eight faders with a motor, a strip of names over them, a light for the finger and two buttons for the page."""
    places = [70 + 104 * index for index in range(8)]

    def printed(pen: Graphics):
        slots(pen, places, numbered=True)
        pen.fill("#0a0b0d")
        pen.rect(22, 30, 836, 72, 6)
        pen.fill(DIM)
        pen.text_style(kit.SANS, 13)
        pen.text("page", 894, 44)
        for button in range(2):
            pen.fill("#35363a")
            pen.rect(890, 56 + 62 * button, 66, 50, 6)

    def lit(pen: Graphics):
        state = holds()
        pen.text_align("center")
        for index, x in enumerate(places):
            pen.fill("#7fd0ff")
            pen.text_style(kit.SANS, 21, font_weight=600)
            pen.text(state.get("names", [""] * 8)[index], x + 6, 62)
            pen.fill("#4a90b8")
            pen.text_style(kit.SANS, 17)
            pen.text(f"{100 * state.get('places', [0] * 8)[index]:.0f}", x + 6, 88)
            held = state.get("finger") == index
            pen.fill("#ff2f4e" if held else "#2a0a10")
            pen.circle(x, 138, 9)
        pen.text_style(kit.SANS, 24, font_weight=700)
        for button in range(2):
            pen.fill("#ffd9a0" if state.get("page") == button + 1 else "#4a4238")
            pen.text(f"{button + 1}", 923, 90 + 62 * button)

    silver = material("#dfe1e4", metallic=0.55, roughness=0.34)
    caps = [cap(x, computed(lambda index=index: holds().get("places", [0] * 8)[index]), silver, "#17171a") for index, x in enumerate(places)]
    finger = group(*(cuboid(*size, position=where, material=material("#ff2f4e", emissive="#ff2f4e", emissive_strength=1.1 / UNIT), cast_shadow=False)
                     for size, where in (((0.13, 0.008, 0.008), (0, 0.085, -0.095)), ((0.13, 0.008, 0.008), (0, 0.085, 0.095)),
                                         ((0.008, 0.008, 0.198), (-0.061, 0.085, 0)), ((0.008, 0.008, 0.198), (0.061, 0.085, 0)))),
                   visible=computed(lambda: holds().get("finger") is not None))
    finger.position = computed(lambda: at(places[holds().get("finger") or 0],
                                          SLOT[1] + (SLOT[0] - SLOT[1]) * holds().get("places", [0] * 8)[holds().get("finger") or 0]))
    return faced(1.96, 1.2, printed, lit, *caps, finger)


IDLE = 1                                        # the number of the dim white that a pad has with nothing to say
COLORS = {IDLE: "#2c2b29", 9: GEL[0], 37: GEL[1], 45: GEL[2], 3: "#fff1da"}


def glow(said: tuple | None, time: float) -> str:
    """The light of a pad, by the number of a colour and by the way it is shown."""
    if not said or said[0] not in COLORS:
        return "black"
    number, how = said
    share = {BLINKING: square(time, 0.1, 1, period=0.5), PULSING: 0.55 + 0.45 * cos(tau * time)}.get(how, 1)
    return mix("black", COLORS[number], share, "srgb-linear")


def pad_controller(holds: Callable[[], dict], time: Callable[[], float]) -> list:
    """Four rows of four pads, and eight encoders with no end, each in a ring of eleven lights."""
    knobs = [(618 + 124 * (index % 2), 84 + 138 * (index // 2)) for index in range(8)]

    def printed(pen: Graphics):
        pen.text_style(kit.SANS, 12)
        pen.text_align("center")
        pen.fill(PRINT)
        for index, (x, y) in enumerate(knobs):
            pen.text(f"{16 + index}", x, y + 66)

    def lit(pen: Graphics):
        rings = holds().get("rings", {})
        for index, (x, y) in enumerate(knobs):
            told = rings.get(str(48 + index), [None])[0]
            for lamp in range(11):
                turn = radians(-225 + 27 * lamp)
                on = told is not None and lamp <= 10 * told / 127 + 0.01
                pen.fill("#ffe2b0" if on else "#1a1714")
                pen.circle(x + 46 * cos(turn), y + 46 * sin(turn), 5)

    rubber = "#a9a7a0"
    bodies = []
    for index in range(16):
        note, x, y = 36 + index, 86 + 124 * (index % 4), 510 - 138 * (index // 4)
        down = computed(lambda note=note: note in holds().get("down", []))
        color = computed(lambda note=note: glow(holds().get("lights", {}).get(str(note)), time()))
        pad = cuboid(0.21, 0.05, 0.235, radius=0.02, position=at(x, y), material=material(rubber, roughness=0.7, emissive=color,
                                                                                         emissive_strength=0.95 / UNIT))
        pad.position.y = computed(lambda down=down: 0.006 if down() else 0.022)
        bodies.append(pad)
    grip = material("#161718", roughness=0.35, clearcoat=0.4)
    for index, (x, y) in enumerate(knobs):
        knob = group(cylinder(0.058, 0.09, position=(0, 0.045, 0), material=grip),
                     cuboid(0.008, 0.004, 0.04, position=(0, 0.091, -0.033), material=material(PRINT)), position=at(x, y))
        bodies.append(knob)
    return faced(1.62, 1.2, printed, lit, *bodies)


def lighting_desk(holds: Callable[[], dict]) -> list:
    """Eight faders with no motor, and a little screen that shows the levels it says."""
    places = [66 + 96 * index for index in range(8)]

    def printed(pen: Graphics):
        slots(pen, places, numbered=False)
        pen.fill("#0a0b0d")
        pen.rect(22, 26, 790, 118, 6)
        pen.text_style(kit.SANS, 12)
        pen.text_align("center")
        pen.fill(PRINT)
        for index, x in enumerate(places):
            pen.text(f"{index + 1}", x, 172)

    def lit(pen: Graphics):
        if not holds().get("on"):
            return
        for x, level in zip(places, holds().get("levels", [])):
            pen.fill("#16301f")
            pen.rect(x - 28, 44, 56, 62)
            pen.fill("#5fe08a")
            pen.rect(x - 28, 106 - 62 * level / 255, 56, 62 * level / 255)
            pen.text_align("center")
            pen.text_style(kit.SANS, 16)
            pen.text(f"{level}", x, 130)

    white = material("#e8e4da", roughness=0.5)
    caps = [cap(x, computed(lambda index=index: (holds().get("levels") or [0] * 8)[index] / 255), white, "#e4002b") for index, x in enumerate(places)]
    return faced(1.668, 1.2, printed, lit, *caps)


# The studio.

class Panel(NamedTuple):
    around: float                               # degrees to the right of the viewer
    up: float
    away: float
    width: float
    height: float
    color: str
    lux: float


PANELS = [                                      # each stands where the box keeps it off the stage
    Panel(-40, 63, 6, 3.2, 1.6, "#ffe9d2", 2.1),
    Panel(96, 22, 5.6, 0.5, 3.6, "#cfe0ff", 0.8),
    Panel(-100, 26, 6, 0.4, 3, "#ffe2c4", 0.5),
    Panel(180, 52, 6, 5, 0.8, "#e6ecff", 0.7),
]
AIM = 0, 0.2, 1.4


def dark_room() -> Graphics:
    """What surrounds the table: a dark room, and in it each panel as large and as bright as its lamp is."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#17181b", 0), ("#2a2a2c", 0.48), ("#201d1a", 0.52), ("#120f0d", 1)]))
    pen.rect(0, 0, 1024, 512)
    for panel in PANELS:
        x, y = (0.5 + (180 - panel.around) / 360) % 1 * 1024, 512 * (0.5 - panel.up / 180)
        wide, high = 1024 * atan2(panel.width / 2, panel.away) / pi / cos(radians(panel.up)), 1024 * atan2(panel.height / 2, panel.away) / pi
        bright = min(1, 0.14 * panel.lux * panel.away ** 2 / (panel.width * panel.height))
        pen.fill(mix("black", panel.color, bright, "srgb-linear"))
        for turn in (-1024, 0, 1024):
            pen.rect(x + turn - wide / 2, y - high / 2, wide, high, 3)
    return pen


def studio(*things, dim: float = 1, **said):
    """Things on a dark table. `kit.studio` has the same table with a pale room round it, which no word of it makes dark."""
    def lamp(panel: Panel):
        around, up = radians(panel.around), radians(panel.up)
        where = tuple(middle + panel.away * part for middle, part in zip(AIM, (sin(around) * cos(up), sin(up), cos(around) * cos(up))))
        size = {"width": panel.width, "height": panel.height}
        return rect_light(where, AIM, **size, color=panel.color, intensity=lumens(dim * panel.lux, panel.away, **size), shadows=True,
                          shadow_samples=64)

    return scene(*things, *map(lamp, PANELS),
                 plane(40, 30, rotation=(-pi / 2, 0, 0), material=material("#5a5048", roughness=0.6)),
                 **{"environment": environment(texture(dark_room()), intensity=2.6 * dim, diffuse=0.35), "exposure": UNIT, "tonemap": "neutral", "bloom": 0.10,
                    "background": "#0b0b0c"} | said)

