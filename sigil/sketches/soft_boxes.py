"""Any light over any surface: five lights crossed with six finishes, and one thing that is a light and the panel you see of it.

A polished surface shows the shape of what lights it, so a rectangle, a tube, a
bulb and a round panel are told apart by their marks alone. A rough one spreads
the mark, until all that is left of a light is where it stands and its colour.
The large room has four lights over a row of balls from mirror to matte, with a
coat of lacquer at the end, and one of the lights glides and turns. Under it the
same calls stand as rows and columns, each measured from the pixels of the ball
with that light alone on it.
Every light is handed to ``visible``, which gives it back with a panel or a ball
of its own shape, size and colour, so the light you see, the one that is
mirrored and the one that shades are one word.

Round them is a dim studio: two white boards, a polished ground, and a sheet of
paper that thins out over it at the front and curves up into a wall behind. It is
what a mirror shows between the lights, so that a ball is seen whole and a mark is
seen on it.

EDIT THESE FIRST, a word or a number each
  LIGHTS: a call each. Make ``rect_light`` a ``disk_light`` with a ``radius``, and what is seen, mirrored and shaded follows.
    Its place and what it is turned toward, its size, its colour, ``face``, which is how bright its lit face is, and
    ``shadows`` are each said once. An entry more is another light in the room and a row more in the crossing.
  SURFACES: a call each. Any material goes there, and an entry more is a ball and a column more.
  FORMS, FORM: what the surfaces are worn by, and which of them stands in the room. WORN: which surface the others are shown in.
  MOVES: which light moves, by its name. GLIDE, SWING, LOOP: how far, how many degrees it turns, and the seconds of a round.
  BODY: how a light's own body is shown: ``flat``, in its colour, ``bright``, as bright as its face is, or ``None``.
  GROUND: any material. PAPER, HIGH_UP, ON_THE_WALL: the wall that curves down into it, and its light.
  BOARDS: what a mirror sees beside the lights, each where it stands, how large and how bright. ``{}`` is none. BEHIND, FLOOR: the
    wall and the pale floor that it sees. CEILING, WALL: the room round those. EVEN: how much of all that falls on every side.
  EXPOSURE, TONEMAP: how the picture is taken.
  EYE: where the camera stands, what it looks at and how wide it sees.
"""

from collections.abc import Callable
from dataclasses import replace
from functools import cache
from math import asin, atan2, cos, hypot, pi, radians, sin, tan, tau

import numpy as np

from sigil import Frame, Gradient, Graphics, Path, Session, kit, on_mount, shapes, sketch, solids, use_frame, use_time
from sigil.color import mix, with_alpha
from sigil.compositor import layer, stack
from sigil.elements import box, canvas, column, row, rule, text
from sigil.kit import LightPanel
from sigil.plot import line
from sigil.scales import log
from sigil.signals import computed, signal
from sigil.text import layout
from sigil.world import (
    camera, cuboid, disk_light, group, lumens, material, model, parametric, plane, point_light, rect_light, scene, sphere,
    texture, torus,
)


# A light and its body.

def flat(color, face: float):
    return material(color, unlit=True)


def bright(color, face: float):
    return material("black", emissive=color, emissive_strength=face)


BODY = flat


def outline(light) -> Path | None:
    """The outline of what a light comes from, or None of a light that has no size."""
    if hasattr(light, "width"):
        return shapes.xywh(-light.width / 2, -light.height / 2, light.width, light.height)
    return shapes.circle(radius=light.radius) if getattr(light, "radius", 0) else None


def facing(position, target) -> tuple[float, float, float]:
    """The turns that bring what looks along z to look from one point toward another."""
    x, y, z = (to - at for to, at in zip(target, position))
    return atan2(-y, hypot(x, z)), atan2(x, z), 0


def visible(light, face: float | None = None, body: Callable | None = BODY):
    """A light and the body it comes from as one thing, to be placed, turned and moved.

    ``face`` is how bright its lit face is, so of two lights with one ``face`` the larger gives more light.
    """
    shape, is_ball = outline(light), not hasattr(light, "target") or hasattr(light, "outer_cone_angle")
    place, turn = tuple(light.position), (0, 0, 0)
    if shape and face:
        light.intensity = pi * face * shape.area() * (4 if is_ball else 1)      # a ball has four times its outline
    if hasattr(light, "target"):
        turn, light.target = facing(place, light.target), (0, 0, 1)
    light.position = 0, 0, 0
    if not (shape and body):
        return group(light, position=place, rotation=turn)
    worn = body(light.color, face)
    seen = sphere(light.radius, material=worn) if is_ball else model(solids.extrude(shape, 0.001, parts="front"), material=worn)
    return group(light, seen, position=place, rotation=turn, cast_shadow=False)


# What meets. A light has the brightness of its face beside it; one with no size has no face, and states its lumens.

LIGHTS = {
    "Softbox": (6, lambda: rect_light((0, 470, -620), (0, 0, -29), width=460, height=240, color="#fff3e4", shadows=True)),
    "Strip": (9, lambda: rect_light((-780, 200, 480), (0, 200, 480), width=34, height=520, color="#bcd4ff", shadows=True)),
    "Bulb": (120, lambda: point_light((600, 110, 300), radius=26, color="#ffb070", shadows=True)),
    "Disc": (16.5, lambda: disk_light((-520, 440, -300), (-520, 0, 30), radius=70, color="#d8ffe8", shadows=True)),
}
NO_SIZE = {"No size": (None, lambda: point_light(color="#ffffff", intensity=2_300_000, shadows=True))}

SURFACES = {
    "Mirror": lambda: material("#d4d6dc", metallic=1, roughness=0.02),
    "Polished": lambda: material("#d4d6dc", metallic=1, roughness=0.12),
    "Satin": lambda: material("#d4d6dc", metallic=1, roughness=0.25),
    "Dull": lambda: material("#d4d6dc", metallic=1, roughness=0.45),
    "Matte": lambda: material("#d4d6dc", metallic=1, roughness=0.75),
    "Lacquer": lambda: material("#5c0f16", roughness=0.6, clearcoat=1, clearcoat_roughness=0.03),
}
OTHERS = {
    "Gold": lambda: material("#f2b84b", metallic=1, roughness=0.2),
    "Film": lambda: material("#9a9aa2", metallic=1, roughness=0.12, iridescence=1, iridescence_thickness=450),
    "Brushed": lambda: material("#d4d6dc", metallic=1, roughness=0.35, anisotropy=0.9),
    "Glaze": lambda: material("#1f5c7a", roughness=0.08),
    "Clay": lambda: material("#cf9272", roughness=0.95),
    "Velvet": lambda: material("#6b2034", roughness=0.9, sheen_color="#ffdbe2", sheen_roughness=0.35),
}
GROUND = lambda: material("#8a8c90", roughness=0.14)


def letter(character: str, high: float, deep: float):
    """A letter as a solid, its middle at the middle."""
    drawn = layout(character, font_family=kit.SANS, font_weight=700, font_size=1.4 * high).outline()
    left, top, width, height = drawn.bounds()
    return solids.extrude(drawn.transformed((1, 0, 0, 1, -left - width / 2, -top - height / 2)), deep, bevel_size=9)


FORMS = {
    "Ball": lambda worn: sphere(80, material=worn),
    "Ring": lambda worn: group(torus(56, 25, rotation=(pi / 2, 0, 0), material=worn), rotation=(0, -0.35, 0)),
    "Block": lambda worn: cuboid(112, 112, 112, radius=22, rotation=(0, -0.35, 0), material=worn),
    "Letter": lambda worn: model(letter("R", 150, 50), rotation=(0, -0.35, 0), material=worn),
}
FORM, WORN = "Ball", "Satin"

# The studio round the lights: two white boards at the sides, which give back a little of what falls on them and are mirrored near
# the edge of a ball, clear of every light, and the pale wall behind the row, which is mirrored all round that edge. None is a
# lamp, so whatever is as bright as a light in a mirror is one.

BOARDS = {
    "Left": LightPanel("-108deg", "12deg", 6, 3.4, 5.5, "#f2eee8", 0.30),
    "Right": LightPanel("108deg", "10deg", 6, 3.0, 5.0, "#f2eee8", 0.14),
}
CEILING, WALL = "#2b2a28", "#393735"
BEHIND = "#f2eee8", 1.0                         # the wall that is mirrored behind the row, and how bright
FLOOR = "#e6e4e2", 0.36                         # what a mirror in a cell sees below it, and how bright: as pale as the ground is there
EVEN = 0.42                                     # the share of all that light round a body that falls on it from every side
PAPER, HIGH_UP = "#8c8984", "#4d4a47"           # the wall, down to where it goes over into the ground, and high up
ON_THE_WALL = lambda: rect_light((0, 480, -560), (0, 60, -1150), width=4000, height=260,        # turned from the row
                                 intensity=lumens(2.1, 725, width=4000, height=260))

MOVES, GLIDE, SWING, LOOP = "Softbox", 330, 18, 8.0
EXPOSURE, TONEMAP = 0.9, "neutral"
EYE = {"position": (0, 640, 1800), "target": (0, 80, 0), "fov": "35deg"}
PITCH = 200                                     # from body to body
BENCH = (-150, 210, 330)                        # where every light of the crossing stands, turned to the middle of the body
BESIDE = (-270, 60, 320)                        # where it stands over the other forms, for a flat face to give it back to the eye
NEAR = {"position": (0, 60, 597), "target": (0, -6, 0), "fov": "20deg"}        # the eye of a cell
UNIT = 998                                      # the exposure at which a light that delivers 1 shows on white as a part in pi
WIDE, HIGH = 1360, 690                          # the large picture
ROOM = kit.DARK


def kept_off(away: float) -> float:
    """The share of an even light that a ball keeps off the ground it lies on, so many of its radii from where it touches."""
    return 0.85 / (1 + away * away) ** 1.5


@cache
def around(floored: bool):
    """What a mirror sees beside the lights: the boards in the room, the wall behind the row, which has no edge, and ``floored``
    a pale floor, with the dark at its own foot."""
    white, begins = 2.6, 14 / 180                   # what is as bright as that is white; the floor begins so far under the horizon
    seen = kit.studio_surroundings(BOARDS, ground="#8a8784" if floored else "#6c6a67", ceiling=CEILING, wall=WALL,
                                   white=white, diffuse=EVEN)

    def as_bright(color: str, face: float):
        return mix("black", color, face / white, "srgb-linear")

    wall, floor = Graphics(2048, 1024), Graphics(2048, 1024)
    wall.no_stroke()
    wall.fill(as_bright(*BEHIND))
    wall.rect(1024 - 350, 512 - 160, 700, 220)      # a third of the way round and 28 degrees up, straight behind
    floor.no_stroke()
    color, face = FLOOR
    floor.fill(Gradient.linear(0, 1024 * (0.5 + begins), 0, 1024, [
        (with_alpha(as_bright(color, face * (1 - kept_off(tan(pi * (0.5 - begins) * (1 - at))))), min(1, 9 * at)), at)
        for at in np.linspace(0, 1, 33)]))
    floor.rect(0, 1024 * (0.5 + begins), 2048, 1024)
    drawn = stack(seen.texture.source, layer(wall, blur=40), floor if floored else None)
    return replace(seen, texture=texture(drawn, 2048, 1024))


def shown(*things, floored: bool = False, **given):
    """A scene in the studio, taken as the head of the file says."""
    return scene(*things, **{"exposure": UNIT * EXPOSURE, "tonemap": TONEMAP, "background": WALL, "environment": around(floored), **given})


def fading(color: str, past: float, stops: int = 12) -> list[tuple]:
    """A colour that goes, slowly at first and at last, from all of it at one place of a gradient to none at its end."""
    parts = [at / stops for at in range(stops + 1)]
    return [(with_alpha(color, 1 - part * part * (3 - 2 * part)), past + (1 - past) * part) for part in parts]


def foot():
    """The dark under a body 2 units wide, as a sheet to lie there: the share of an even light that a ball of that width keeps off."""
    dark = Graphics(256, 256)
    dark.no_stroke()
    dark.fill(Gradient.radial(128, 128, 128, [(with_alpha("black", (1 - at ** 4) * kept_off(2.4 * at)), at) for at in np.linspace(0, 1, 17)]))
    dark.rect(0, 0, 256, 256)
    return plane(4.8, 4.8, rotation=(-pi / 2, 0, 0), material=material(color_texture=dark, unlit=True, alpha_mode="blend"), cast_shadow=False)


def stand(ground: Callable, *bodies, back: float = -1150, curl: float = 520, fades: float = 500):
    """What bodies stand on: the ground, the dark at the foot of each, and a sheet of paper that curves down from the wall and
    thins out over the ground behind them, so that the one goes over into the other with no line.

    It lies as high as the lowest of them reaches, and 80 under the middle of the scene where it is given none.
    """
    high, bend, long = 1300, curl * pi / 2, 4400

    def at(u: float, v: float) -> tuple[float, float, float]:
        along, x = v * (high + bend + fades), 11000 * (u - 0.5)
        if along < high:
            return x, curl + high - along, back
        turned = min(along - high, bend) / curl
        return x, curl * (1 - sin(turned)), back + curl * (1 - cos(turned)) + max(along - high - bend, 0)

    graded = Graphics(16, 1024)
    graded.no_stroke()
    graded.fill(Gradient.linear(0, 0, 0, 1024, [(HIGH_UP, 0.18), (PAPER, 0.32), *fading(PAPER, (high + 0.8 * bend) / (high + bend + fades))]))
    graded.rect(0, 0, 16, 1024)
    feet = [foot() for _ in bodies]
    floor = group(
        ON_THE_WALL(),
        parametric(at, width_segments=2, height_segments=160, position=(0, 2, 0), cast_shadow=False,
                   material=material(color_texture=graded, roughness=1, specular=0, alpha_mode="blend")),
        plane(11000, long, position=(0, 0, back + long / 2), rotation=(-pi / 2, 0, 0), material=ground()),
        *feet, position=(0, -81, 0))

    @on_mount
    def lay():
        floor.position.y = min((body.bounds.min[1] for body in bodies), default=-80) - 1
        for dark, body in zip(feet, bodies):
            x, _, z = body.bounds.center
            dark.position = x, 0.5, z
            dark.scale = (body.bounds.max[0] - body.bounds.min[0]) / 2, (body.bounds.max[2] - body.bounds.min[2]) / 2, 1

    return floor


def bench(light, surface: Callable, form: str = FORM, bare: bool = False, place: tuple = BENCH, **given):
    """One light over one surface: a cell of the crossing. The light stands where every other does, out of the picture, and
    higher only where it would reach into the ground.

    ``bare`` leaves out what they stand on, and the shadows with it, for a picture to measure.
    """
    face, call = light
    lamp = call()
    if bare:
        lamp.shadows = False                    # there is nothing for one to fall on
    place = place[0], max(place[1], getattr(lamp, "height", 0) / 2 - 75), place[2]
    rig = visible(lamp, face, None)
    rig.position, rig.rotation = place, facing(place, (0, 0, 0))
    body = FORMS[form](surface())
    return shown(rig, body, None if bare else stand(GROUND, body), camera(**NEAR), floored=True, **given)


def measured(lights: list, surfaces: list, side: int = 144) -> list[list[tuple[float, float]]]:
    """How far each light is spread on a ball of each surface: the share of the ball that is at least half as bright as its
    brightest place, and how many times longer than wide that part is. Both are read from a picture of the ball, in which a
    mark of less than ten pixels is a speck with no shape, and counts as round."""
    ball = pi * (side / 2 * tan(asin(80 / 600)) / tan(radians(10))) ** 2

    @sketch(size=(side * len(surfaces), side * len(lights)))
    def sheet():
        time = use_time()
        taken = {"exposure": computed(lambda: UNIT * 4 / 16 ** time()), "tonemap": "none", "environment": None, "ambient_intensity": 0,
                 "background": "black", "width": side, "height": side, "samples": 4}
        return column(row(bench(light, surface, "Ball", bare=True, **taken) for surface in surfaces) for light in lights)

    session = Session(sheet)
    shots = [np.frombuffer(session.frame(at).draw("device", pixel_ratio=1).image().rgba8(), np.uint8)
             .reshape(len(lights), side, len(surfaces), side, 4)[..., :3].max(-1).swapaxes(1, 2) for at in range(4)]

    def spread(cells) -> tuple[float, float]:
        cell = next((cell for cell in cells if cell.max() < 250), cells[-1])    # the longest exposure that is not burnt out
        light = (cell / 255) ** 2.2
        places = np.argwhere(light >= light.max() / 2)
        short, long = np.linalg.eigvalsh(np.cov(places.T, bias=True) + np.eye(2) / 12)
        return len(places) / ball, (long / short) ** 0.5 if len(places) > 9 else 1.0

    return [[spread([shot[down, across] for shot in shots]) for across in range(len(surfaces))] for down in range(len(lights))]


@sketch(size=(1440, 2002 + 163 * len({**LIGHTS, **NO_SIZE}) + 158 * (len(FORMS) - 1)), capture_at=1.3, pixel_ratio=2)
def soft_boxes():
    time = use_time()
    sway = computed(lambda: sin(tau * time() / LOOP))

    def room(lights=LIGHTS, surfaces=SURFACES, form=FORM, ground=GROUND, moves=MOVES, body=BODY, eye=EYE, **given):
        """The lights and the bodies in one room, each of which may be others, and the lights by their names."""
        rigs = {name: visible(call(), face, body) for name, (face, call) in lights.items()}
        if rig := rigs.get(moves):
            x, turned = rig.position.x, rig.rotation.y
            rig.position.x = computed(lambda: x + GLIDE * sway())
            rig.rotation.y = computed(lambda: turned + radians(SWING) * sway())
        bodies = [group(FORMS[form](call()), position=(x, 0, 0)) for call, x in zip(surfaces.values(), across(surfaces))]
        return shown(*rigs.values(), *bodies, stand(ground, *bodies), camera(**eye, near=40), **given), rigs

    space, rigs = room(position="absolute", inset=0)
    names = [(text(name, classes=["name", {"live": name == MOVES}]), lambda rig=rig: top(rig.bounds)) for name, rig in rigs.items()]
    names += [(text(name, classes="name"), lambda x=x: (x, -80, 110)) for name, x in zip(SURFACES, across(SURFACES))]
    lamps, seen_from_above = {name: call() for name, (_, call) in LIGHTS.items()}, signal({})

    @use_frame
    def follow(frame: Frame):
        for name, place in names:
            x, y = space.to_local(*space.project(place())[:2])
            name.translate_x, name.translate_y = x - 60, y - 22
        seen_from_above.set({name: from_above(rig, lamps[name]) for name, rig in rigs.items()})

    every = {**LIGHTS, **NO_SIZE}
    spreads = measured([*every.values()], [*SURFACES.values()])
    dark = {"dark": True, "place": "stretch", "padding": 14, "height": 196, "background": WALL}

    def changed(label: str, code: str, caption: str, **words):
        return kit.figure(room(height=325 * HIGH / WIDE, **words)[0], label=label, code=code, caption=caption)

    def moving(call):
        face, _ = LIGHTS[MOVES]
        return {**LIGHTS, MOVES: (face, call)}

    closer = {**EYE, "target": (0, 0, 0), "fov": "20deg"}
    disc = lambda: disk_light((0, 470, -620), (0, 0, -29), radius=180, color="#fff3e4", shadows=True)
    ball = lambda: point_light((0, 470, -620), radius=110, color="#fff3e4", shadows=True)
    return kit.stage(
        box(space, *(name for name, _ in names), classes="room", height=HIGH),
        kit.columns(
            kit.section("The room from above", kit.well(lambda pen: plan(pen, seen_from_above(), sway()), padding=0, height=330),
                        note="Each light as large as it is, how high it stands, and which way it shines."),
            kit.section("A light and its body are one", kit.listing(
                f'face, light = LIGHTS["{MOVES}"]', "seen = visible(light(), face)",
                f"seen.position.x = computed(lambda: {GLIDE} * sway())", marked="visible", font_size=11),
                kit.comparison(kit.figure(over_a_ground(LIGHTS[MOVES], body, height=130), code=f"BODY = {name}", caption=said)
                               for name, body, said in (("flat", flat, "In its colour."), ("bright", bright, "As bright as it is."),
                                                        ("None", None, "Mirrored, not seen."))),
                text("This is a function of the sketch. It reads shape, size and colour from the light, so none is said twice.",
                     classes="caption")),
            kit.section(f"The {MOVES.lower()}", kit.numeral(
                computed(lambda: f"{abs(GLIDE * sway()):.0f}"), caption=computed(lambda:
                    f"units {'right' if sway() >= 0 else 'left'} of where it stands at rest, and turned {abs(SWING * sway()):.0f}° "
                    "the same way. Its panel and its mark go with it.")),
                kit.table([("There and back", f"{LOOP:g} s"), ("Farthest to a side", GLIDE), ("Brightness of its face", LIGHTS[MOVES][0]),
                           ("Lumens", lumens_of(LIGHTS[MOVES]))])),
            spans=(5, 4, 3)),
        kit.section("Every light over every surface", box(
            text(""), text("The light itself", classes="label"),
            *(box(text(name, classes="label"), text(told(call), classes="code")) for name, call in SURFACES.items()),
            *(part for (name, light), spread in zip(every.items(), spreads) for part in (
                box(text(name, classes="label"), text(kit.source(light[1]), classes="code"),
                    text(f"face={light[0]:g}, so {lumens_of(light)} lumens" if light[0] else "No face, so no body and no shape.",
                         classes="caption")),
                box(alone(light, height=132), None if light[0] else text("nothing to see", classes="unseen"), position="relative"),
                *(box(bench(light, surface, height=132), text(spelled(share, longer), classes="caption"), gap=5)
                  for surface, (share, longer) in zip(SURFACES.values(), spread)))),
            classes="crossing", grid_template_columns=f"216px repeat({len(SURFACES) + 1}, 1fr)"),
            note="Each light stands at one place. Under a cell is how much of the ball, with that light alone, is at least half as "
                 "bright as its brightest place, and how long that part is to its width."),
        kit.columns(
            kit.section("The shape goes, the colour stays", 
                kit.well(spreading(every, spreads, 1, (0.9, 14), {1: "1", 2: "2", 5: "5", 10: "10"}), **dark),
                text("How many times longer than wide the bright part is. At 1 it is round, whatever the light was.", classes="caption"),
                kit.well(spreading(every, spreads, 0, (0.00005, 0.5), {0.0001: "0.01%", 0.001: "0.1%", 0.01: "1%", 0.1: "10%"}), **dark),
                text("How much of the ball it covers. Across is how rough the surface is, of those with no coat.", classes="caption")),
            kit.section("And over every form", box(
                text(""), *(text(name, classes="label") for name in every),
                *(part for form in list(FORMS)[1:] for part in (
                    box(text(form, classes="label")),
                    *(bench(light, SURFACES[WORN], form, place=BESIDE, height=146) for light in every.values()))),
                classes="crossing", grid_template_columns=f"52px repeat({len(every)}, 1fr)"),
                note=f"One surface, {WORN}, on what has a hole, an edge or a flat face."),
            spans=(5, 7)),
        kit.section("One word changed",
            kit.comparison(
                changed("A disc in its place", "disk_light(..., radius=180)", "Its body, its mark and its shadow follow.",
                        lights=moving(disc)),
                changed("A ball in its place", "point_light(..., radius=110)", "It lights the ground behind it too.", lights=moving(ball)),
                changed("Another one moves", 'moves="Disc"', "The softbox stands still.", moves="Disc"),
                changed("Another form", 'form="Letter"', "From lower. A flat face mirrors one place in the room.",
                        form="Letter", eye={**closer, "position": (0, 240, 1800)})),
            kit.comparison(
                changed("Other surfaces", "surfaces=OTHERS", "Seen closer. " + ", ".join(OTHERS) + ".",
                        surfaces=OTHERS, eye=closer),
                changed("A mirror for a ground", "roughness=0.02", "Every shape has its edge.",
                        ground=lambda: material("#8a8c90", roughness=0.02)),
                changed("A matte ground", "roughness=0.8", "Only the colours are left.",
                        ground=lambda: material("#8a8c90", roughness=0.8)),
                changed("Another eye", "position=(700, 60, 1100)", "The marks go with the eye.",
                        eye={"position": (700, 60, 1100), "target": (100, 60, 0), "fov": "38deg"})),
            note="The same room, made again by the same call."),
        title="Any light, any surface",
        subtitle="A smooth surface shows the shape of a light. A rough one spreads it, until only its place and its colour are left.",
        footer="A surface mirrors the lights and the studio round them, two dim boards and a pale wall, and never the other bodies. "
               "A light without shadows=True shines through what stands before it. A ball of light is mirrored dimmer than its face "
               "is, the more so the larger it is.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", flex_shrink=0, overflow="hidden", color=ROOM.foreground),
            rule(".name", position="absolute", left=0, top=0, width=120, text_align="center", font_size=11.5, font_weight=700),
            rule(".live", color=ROOM.warm),
            rule(".unseen", position="absolute", left=0, right=0, top=58, text_align="center", font_size=11, color=ROOM.foreground),
            rule(".crossing", display="grid", gap=(12, 8)),
            rule(".code", font_size=10), rule(".caption", font_size=11),
        ])


# The pieces of the sheet.

def across(things) -> list[float]:
    """How far across each of a row stands, the row in the middle."""
    return [PITCH * (at - (len(things) - 1) / 2) for at in range(len(things))]


def spelled(share: float, longer: float) -> str:
    return f"{100 * share:.2g}% of it, {longer:.1f} : 1" if share >= 0.001 else "a speck, under 0.1% of it"


def told(call: Callable) -> str:
    return f"roughness={call().roughness:g}"


def top(bounds) -> tuple[float, float, float]:
    """The middle of the upper edge of what stands in a scene."""
    return bounds.center[0], bounds.max[1], bounds.center[2]


def lumens_of(light) -> str:
    """How many lumens a light gives, once its size and the brightness of its face are known."""
    face, call = light
    lamp = call()
    visible(lamp, face, None)
    return f"{lamp.intensity:,.0f}"


def over_a_ground(light, body: Callable | None, **placed):
    """A light over a polished ground, which mirrors it whatever is seen of it."""
    face, call = light
    rig = visible(call(), face, body)
    rig.position, rig.rotation = (0, 110, -260), facing((0, 110, -260), (0, -100, 200))
    return shown(rig, stand(lambda: material("#8a8c90", roughness=0.06)),
                 camera((0, 220, 900), (0, 0, 0), fov="32deg"), **placed)


def alone(light, body: Callable | None = BODY, **placed):
    """A light by itself, turned a little from the eye. All are seen from one distance, so they are at one scale."""
    face, call = light
    rig = visible(call(), face, body)
    rig.position, rig.rotation = (0, 0, 0), (0, 0.5, 0)
    return shown(rig, group(stand(GROUND), position=(0, -420, 0)), camera((0, 0, 1600), (0, 0, 0), fov="21deg"), **placed)


def from_above(rig, light) -> tuple:
    """Where a light is in the room: what it comes from, the middle of that and a place it shines toward."""
    shape = outline(light)
    edge = [rig.to_global((x, y, 0))[::2] for x, y in shape.points()] if shape else []
    ahead = rig.to_global((0, 0, 260))[::2] if hasattr(light, "target") else None
    return edge, rig.to_global(), ahead


def plan(pen: Graphics, lights: dict, sway: float):
    """The room from above: the row, the lights and the edges of what the eye sees."""
    unit = 1500 / pen.height                    # of the room, to a unit of the page
    pen.translate(pen.width / 2, 0.52 * pen.height)
    pen.scale(1 / unit)
    pen.no_fill()
    pen.stroke_width(unit)
    pen.stroke(kit.PALETTE.sky)
    (x, _, z), low = EYE["position"], 0.48 * 1500
    wide = tan(radians(float(EYE["fov"].removesuffix("deg")) / 2)) * WIDE / HIGH
    for side in (-1, 1):
        pen.line(x + side * wide * (z - low), low, x + side * wide * (z + 780), -780)
    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    for each in across(SURFACES):
        pen.circle(each, 0, 80)
    pen.text_style(kit.SANS, 11 * unit)
    pen.fill(kit.PALETTE.ash)
    pen.text_align("center")
    pen.text(f"the eye, {z - low:,.0f} further back", x, low - 14 * unit)
    for name, (edge, (x, y, z), ahead) in lights.items():
        color = kit.PALETTE.warm if name == MOVES else kit.PALETTE.figure
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(unit)
        if name == MOVES:
            far = x - GLIDE * (sway + 1), x - GLIDE * (sway - 1)
            pen.lines([(far[0], z, far[1], z), *((end, z - 6 * unit, end, z + 6 * unit) for end in far)])
        if ahead:
            pen.line(x, z, *ahead)
        pen.stroke_width(2 * unit)
        if edge:
            pen.polygon(edge)
        pen.no_stroke()
        pen.fill(color)
        pen.circle(x, z, 3 * unit)
        left = ahead and ahead[0] > x + 1           # its name stands on the side that it does not shine toward
        ends = [x, *(at for at, _ in edge)]
        beside = min(ends) - 9 * unit if left else max(ends) + 9 * unit
        pen.text_align("right" if left else "left")
        pen.text_style(kit.SANS, 11 * unit, font_weight=700)
        pen.text(name, beside, z - 6 * unit)
        pen.text_style(kit.SANS, 11 * unit, font_weight=400)
        pen.text(f"{y:.0f} up", beside, z + 15 * unit)


def spreading(lights: dict, spreads: list, which: int, y: tuple, ticks):
    """One of the two measures of every light against how rough a surface is, a line in the colour of each."""
    rough = sorted((call().roughness, at) for at, call in enumerate(SURFACES.values()) if not call().clearcoat)
    return kit.chart({name: line([(each, spread[at][which]) for each, at in rough], stroke=call().color, stroke_width=2,
                                 stroke_dasharray=None if outline(call()) else (3, 3))
                      for (name, (_, call)), spread in zip(lights.items(), spreads)},
                     x=(0, rough[-1][0]), y=log(y), y_ticks=ticks)
