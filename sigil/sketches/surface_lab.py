"""Ten bodies on one floor, under three lamps and one turning sky, that differ only by what their material is told.

There is one kind of surface here. It is told a colour, how rough it is, how
much of a metal, which way it faces, what light it gives off and what it lets
through, and each of these is a number or a drawing. The five cards at the
back show what it can be told: numbers alone, a second material through a mask,
a drawing of heights, a drawing of amounts, a drawing of light. The five bodies
in front show what it sees, for each sends a part of the sky back. The last
is flat: its rounded edge is a drawing too.

Beneath, each body stands over its call and the drawings it was told. Then the
same ten stand there again four times with one thing changed, and at the foot
is the sky, two panoramas mixed, passing behind the lamps, which stay.

EDIT THESE FIRST, a word or a number each
  CARDS, BALLS: a body is a name, a shape and a call that makes its material. Any call goes on any shape, and an entry
    more or fewer spaces the row anew. In the calls are the plain colour, the glass, how metal and how rough each is.
  over(), bevelled(): a second material where a drawing is light, and an edge rounded over. Each takes any material.
  BLOTCHES, DOMES, SWEEP, LATTICE: the drawings the cards are told. Any drawing does, and a ``depth`` below 0 is sunk.
  OUTLINE, BEVEL: the outline of the last plate, which its face and its edge both follow, and how far the edge is rounded.
  STUDIO, SUNSET, CROSSFADE: the two skies, and how much of the second there is.
  TURN: degrees that the sky turns in a second; 0 holds it. BRIGHTNESS, SCATTERED, MIRRORED: how strong it is, and each way.
  RIG: the lamps, where each stands and how strongly it lights the middle of the floor. Leave one out.
  FLOOR, SQUARES: its two colours, the roughness of each, and how many squares it is across.
  CAMERA, ORBIT: how far off it stands, how high over the bodies and how wide it sees; with an ORBIT of 1 it goes round.
"""

from collections.abc import Callable
from dataclasses import replace
from math import acos, atan2, cos, log2, pi, radians, sin, tau
from typing import NamedTuple

from sigil import Frame, Graphics, Path, kit, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import Node, shader, solid, stack
from sigil.elements import box, canvas, row, rule, text
from sigil.fills import checker, distance, stripes, turbulence
from sigil.filters import color_matrix
from sigil.signals import computed, signal
from sigil.surface import height, normal
from sigil.world import (
    Material, curved_plane, environment, group, lumens, material, model, plane, point_light, scene, texture,
)

CROSSFADE, TURN = 0.45, 26
BRIGHTNESS, SCATTERED, MIRRORED = 0.45, 1, 1
RIG = {"Key": (-18, 32, 1.5), "Fill": (72, 12.8, 0.5), "Back": (162, 51.2, 0.5)}  # degrees round and up, and lux
FLOOR, SQUARES = (("#4d5461", 0.7), ("#2b303b", 0.35)), 40
CAMERA, ORBIT = {"radius": 9, "height": 1.2, "fov": "23deg"}, 0

EXPOSURE = 998                                  # at which a lux on white shows as a part in pi of white
DISTANCE = 3.52                                 # from the middle of the floor to each lamp
PITCH, STEP, LEAN = 1.18, 0.4, radians(-12)     # from body to body, how high the back row stands, how far a card leans
WIDE, HIGH = 1360, 640                          # the large picture
ROOM = kit.DARK


# The drawings. A card's is 240 by 330, whatever is drawn, and white is all of an amount.

CARD = 240, 330

CELLS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.cells;
    var nearest = 1.0;
    for (var index = 0; index < 9; index++) {
        let cell = floor(at) + vec2(f32(index % 3), f32(index / 3)) - 1.0;
        nearest = min(nearest, distance(at, cell + vec2(chance(cell), chance(cell + 17.0))));
    }
    return vec4(vec3(1.0 - nearest * nearest), 1.0);
}
"""

BLOTCHES = turbulence(("black", 0.46), ("white", 0.54), type="fractalNoise", base_frequency=2.5 / 240, num_octaves=3, seed=3)
DOMES = shader(CELLS, cells=(5, 7))             # a point strewn in each cell, and a dome over it
SWEEP = distance(Path.line(0, 0, 240, 0), ("rgb(255 240 5)", 0), ("rgb(255 15 209)", 330))      # green is rough, blue is metal
WIRE = ("transparent", 21), ("white", 6), ("transparent", 21)
LATTICE = stack(solid("black"), stripes(*WIRE), stripes(*WIRE, angle="90deg"))
OUTLINE, BEVEL = shapes.superellipse(log2(3.4)), 76         # of a plate that is 200 wide


def worn(drawing):
    """A drawing at the size of a card."""
    return texture(drawing, *CARD)


def channel(drawing, name: str):
    """One of a drawing's three channels, as a grey: several amounts may be packed in one picture."""
    picked = [float(name == each) for each in "RGB"] + [0, 0]
    return color_matrix(drawing, picked * 3 + [0, 0, 0, 1, 0])


# Materials out of materials.

WORDS = {"color": "white", "roughness": "white", "metallic": "white", "normal": "#8080ff", "emissive": "white",
         "transmission": "white"}               # what a surface is told, and the flat drawing that each number stands for

LAID = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let below = sample(input0, uv) * params.base * params.shares.x;
    let above = sample(input1, uv) * params.top * params.shares.y;
    return vec4(mix(below, above, sample(input2, uv).r).rgb, 1.0);
}
"""


def grey(amount: float) -> str:
    return f"rgb({255 * amount} {255 * amount} {255 * amount})"


def number(made: Material, word: str) -> str:
    """What a material says of a word beside its drawing, as a colour: the grey of an amount."""
    value = getattr(made, word, "white")
    return grey(value) if isinstance(value, float) else value or "black"


def over(base: Material, top: Material, mask) -> Material:
    """``top`` laid over ``base`` where ``mask`` is light: the one mask mixes every word of both, a number or a drawing alike.

    What a material says past WORDS, a thickness or a coat, stays as the base has it.
    """
    glow = [each.emissive_strength if each.emissive else 0 for each in (base, top)]
    laid = {"emissive_strength": max(glow) or 1}
    for word, flat in WORDS.items():
        maps, numbers = zip(*((getattr(each, f"{word}_texture"), number(each, word)) for each in (base, top)))
        if any(maps) or numbers[0] != numbers[1]:
            drawn = (each.source if each else solid(flat) for each in maps)
            shares = [(each / max(glow)) ** (1 / 2.2) for each in glow] if word == "emissive" else (1, 1)
            laid[f"{word}_texture"] = worn(shader(LAID, *drawn, mask, base=numbers[0], top=numbers[1], shares=shares))
            if word != "normal":
                laid[word] = 1 if isinstance(getattr(base, word), float) else "white"
    return replace(base, **laid)


def bevelled(surface: Material) -> Material:
    """A material whose edge is rounded over along OUTLINE, for a plate that is flat."""
    face = Graphics(200, 200)
    face.no_stroke()
    face.fill("white")
    face.path(shapes.contain(OUTLINE)(200, 200))
    # A drawing holds 256 heights, few for so long a slope, and a mirror shows each: the ways it faces are blurred together.
    facing = normal(height(face, shoulder=BEVEL), depth=0.8 * BEVEL).blurred(5)
    return replace(surface, normal_texture=texture(facing, 200, 200))


# The bodies. A shape stands on the ground and takes a material.

def card(made: Material):
    return curved_plane(0.96, 1.32, 1.2, position=(0, 0.65, 0), rotation=(LEAN, 0, 0), material=made)


def ball(made: Material):
    return model(solids.superellipsoid((0.5, 0.5, 0.5), 2, width_segments=96, height_segments=64), position=(0, 0.5, 0),
                 material=made)


def plate(made: Material):
    return model(solids.extrude(shapes.contain(OUTLINE)(1, 1), 0.02, parts="front"), position=(-0.5, 0.98, 0.1),
                 rotation=(LEAN, 0, 0), material=made)


class Body(NamedTuple):
    name: str
    shape: Callable
    call: Callable[[], Material]


CARDS = [
    Body("Plain", card, lambda: material("#9e473d", roughness=0.55)),
    Body("Stacked", card, lambda: over(material("#21332b", roughness=0.8), material("#ccb88f", roughness=0.3), BLOTCHES)),
    Body("Bumped", card, lambda: material("#6b7894", roughness=0.35, normal_texture=worn(normal(DOMES, depth=18)))),
    Body("Swept", card, lambda: material("#c7c2b3", roughness_texture=worn(channel(SWEEP, "G")),
                                         metallic_texture=worn(channel(SWEEP, "B")))),
    Body("Glowing", card, lambda: material("#4d2117", roughness=0.6, emissive="#ff9e3d", emissive_strength=2.4 / EXPOSURE,
                                           emissive_texture=worn(LATTICE))),
]
BALLS = [
    Body("Chrome", ball, lambda: material("#ebf2ff", metallic=1, roughness=0.04)),
    Body("Rough metal", ball, lambda: material("#d9dbe0", metallic=1, roughness=0.35)),
    Body("Dielectric", ball, lambda: material("#244d6b", roughness=0.15)),
    Body("Glass", ball, lambda: material(roughness=0.02, transmission=1, ior=1.5, thickness=1, attenuation_color="#e6faf0",
                                         attenuation_distance=1)),
    Body("Bevelled plate", plate, lambda: bevelled(material("#ebf2ff", metallic=1, roughness=0.04))),
]


# The surroundings.

PEAK = 4                                        # the light that white stands for: a panorama holds none brighter

SKY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var light = mix(params.nadir, params.zenith, pow(1.0 - uv.y, params.exponent));
    for (var index = 0u; index < params.places_count; index++) {
        let place = params.places[index];
        let across = abs(uv.x - place.x);
        let away = vec2(min(across, 1.0 - across), uv.y - place.y) / place.zw;
        light += params.lights[index].rgb * exp(-0.5 * dot(away, away));
    }
    light = select(light, params.ground, uv.y > 0.5) / params.peak;
    return vec4(mix(1.055 * pow(light, vec3(1.0 / 2.4)) - 0.055, 12.92 * light, step(light, vec3(0.0031308))), 1.0);
}
"""

MIXED = "fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(sample(input0, uv), sample(input1, uv), params.share); }"


def sky(*boxes, zenith, nadir, ground, exponent):
    """A panorama: a fall of light from straight above to the horizon, soft boxes over it, and a ground.

    A box is where its middle is across and down, how wide and how high it is, each a share of the panorama, and its light.
    """
    places, lights = zip(*boxes)
    return shader(SKY, zenith=zenith, nadir=nadir, ground=ground, exponent=exponent, peak=PEAK, places=places, lights=lights)


STUDIO = sky(((0.30, 0.30, 0.055, 0.09), (3.2, 3.2, 3.2)), ((0.72, 0.38, 0.075, 0.12), (1.1, 1.1, 1.1)),
             ((0.02, 0.22, 0.02, 0.20), (2.2, 2.2, 2.2)),
             zenith=(0.65, 0.67, 0.73), nadir=(0.10, 0.11, 0.13), ground=(0.06, 0.065, 0.08), exponent=1.4)
SUNSET = sky(((0.5, 0.47, 4, 0.07), (1.05, 0.45, 0.15)), ((0.5, 0.46, 0.035, 0.045), (2.6, 1.6, 0.7)),
             ((0.5, 0.52, 4, 0.008), (1.6, 0.9, 0.45)),
             zenith=(0.05, 0.10, 0.30), nadir=(0.16, 0.05, 0.16), ground=(0.05, 0.03, 0.05), exponent=1.6)


def skies(share: float = CROSSFADE):
    return shader(MIXED, STUDIO, SUNSET, share=share)


@sketch(size=(1440, 2030), capture_at=0.6, pixel_ratio=2)
def surface_lab():
    time = use_time()
    turned = computed(lambda: TURN * time() % 360)

    def around(panorama):
        return environment(texture(panorama, 1024, 512), intensity=BRIGHTNESS * PEAK, diffuse=SCATTERED, specular=MIRRORED,
                           rotation=computed(lambda: radians(turned())))

    def lab(cards=CARDS, balls=BALLS, rig=RIG, panorama=skies(), **placed):
        """The whole lab: ten bodies, a floor with a step, the lamps and the sky, each of which may be another."""
        lit = {"background": "black", "ambient_intensity": 0}
        if panorama:
            lit = dict.fromkeys(("environment", "background"), around(panorama))
        return scene(
            *stood(cards, STEP, -1.2), *stood(balls, 0, 0.96),
            squares(8, 8, rotation=(-pi / 2, 0, 0)),
            squares(6.4, STEP, position=(0, STEP / 2, -0.6)),
            squares(6.4, 1.4, position=(0, STEP, -1.3), rotation=(-pi / 2, 0, 0)),
            plane(4000, 4000, position=(0, -0.004, 0), rotation=(-pi / 2, 0, 0), material=material("#1c1f27", roughness=0.7)),
            *(lamp(*rig[name], shadows=name == "Key") for name in rig),
            kit.orbit_camera(computed(lambda: ORBIT * time()), target=(0, 1, 0), **CAMERA),
            exposure=EXPOSURE, tonemap="neutral", **lit, **placed)

    space = lab(position="absolute", inset=0)
    view = signal([])
    names = [(text(body.name, classes="name"), (x, y, z)) for bodies, y, z in ((CARDS, STEP + 1.42, -1.3), (BALLS, -0.12, 0.96))
             for body, x in zip(bodies, places(bodies))]

    @use_frame
    def follow(frame: Frame):
        for name, place in names:
            x, y = space.to_local(*space.project(place)[:2])
            name.translate_x, name.translate_y = x - 80, y - 8
        view.set([on_panorama(space.ray(*space.to_global(x, y)).direction) for x, y in round_the_picture()])

    small = {"height": 158}
    return kit.stage(
        box(space, *(name for name, _ in names), position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden",
            color=ROOM.foreground),
        kit.section("What each is told", *(kit.comparison(map(specimen, bodies)) for bodies in (CARDS, BALLS)),
                    note="The call that makes its material, and each word it says: a flat tile is a number, any other a drawing."),
        kit.section("One thing changed", kit.comparison(
            kit.figure(lab(rig={}, **small), label="No lamps", code="rig={}", caption="What is left is the sky's."),
            kit.figure(lab(panorama=None, **small), label="No sky", code="panorama=None",
                       caption="Metal has nothing to mirror but the lamps."),
            kit.figure(lab(panorama=skies(1), **small), label="The other sky", code="panorama=skies(1)",
                       caption="The sunset by itself."),
            kit.figure(lab([body._replace(shape=ball) for body in CARDS], [body._replace(shape=card) for body in BALLS], **small),
                       label="The shapes changed over", code="body._replace(shape=ball)", caption="Every material as it was."),
        ), note="The same bodies in the same lab, made again by the same call."),
        kit.columns(
            kit.section("Two skies", *(kit.figure(canvas(shown(each, 1024, 512), height=162), label=name)
                                       for name, each in (("STUDIO", STUDIO), ("SUNSET", SUNSET)))),
            kit.section("The one they make", canvas(lambda pen: panorama_of(pen, turned(), view()), height=360),
                        note=f"SUNSET over STUDIO at {CROSSFADE:.0%}. The lamps stay, the sky goes past. In red, what is seen above."),
            kit.section("The turn", kit.numeral(
                computed(lambda: f"{turned():.0f}"), "°",
                caption=f"round from where it began, {TURN}° a second. Nothing else in the lab moves. The mix is held: a sky that "
                        "is mixed anew is made ready anew for every roughness that mirrors it. Seen behind the bodies it is as "
                        "sharp and as bright as they mirror it, since one picture is both."),
                kit.table([("Once round", f"{360 / abs(TURN):.1f} s" if TURN else "held"), ("Intensity", BRIGHTNESS),
                           ("Diffuse, what is scattered", SCATTERED), ("Specular, what is mirrored", MIRRORED)])),
            spans=(3, 6, 3),
        ),
        title="Surface lab",
        subtitle="There is one kind of surface here. A body looks as it does by what its material is told, "
                 "and by what light reaches it.",
        stylesheet=[kit.STYLESHEET, rule(".name", position="absolute", left=0, top=0, width=160, text_align="center",
                                         font_size=12.5, font_weight=700)],
    )


# The room.

def places(bodies: list) -> list[float]:
    """How far across each body of a row stands."""
    return [PITCH * (at - (len(bodies) - 1) / 2) for at in range(len(bodies))]


def stood(bodies: list[Body], y: float, z: float):
    return [group(body.shape(body.call()), position=(x, y, z)) for body, x in zip(bodies, places(bodies))]


def squares(across: float, down: float, **placed):
    """A level of the floor. The squares are of one size on each, and as rough as FLOOR says of their colour."""
    side = 20
    size = [side * SQUARES / 8 * each for each in (across, down)]
    (pale, dull), (dark, smooth) = FLOOR
    return plane(across, down, material=material(
        color_texture=texture(checker(pale, dark, size=side), *size),
        roughness_texture=texture(checker(grey(dull), grey(smooth), size=side), *size),
    ), **placed)


def lamp(azimuth: float, elevation: float, strength: float, shadows: bool):
    round_, up = radians(azimuth), radians(elevation)
    return point_light((DISTANCE * sin(round_) * cos(up), DISTANCE * sin(up), DISTANCE * cos(round_) * cos(up)),
                       intensity=lumens(strength, DISTANCE), radius=0.15, shadows=shadows)


# What is said of it.

def shown(drawing, wide: float, high: float):
    """A drawing whole, as large as there is room for."""
    def show(pen: Graphics):
        pen.scale(min(pen.width / wide, pen.height / high))
        pen.image(drawing, 0, 0, wide, high)
    return show


def specimen(body: Body):
    """A body's name, its call, and a tile for each word its material says."""
    made, bare = body.call(), material()
    tiles, seen = [], []
    for word, flat in WORDS.items():
        drawn, value = getattr(made, f"{word}_texture"), getattr(made, word, None)
        if drawn:
            tiles.append((word, "drawn", shown(drawn.source, drawn.width, drawn.height)))
            seen.append(drawn.source)
        elif value != getattr(bare, word, None):
            tiles.append((word, value if isinstance(value, str) else f"{value:g}", shown(solid(number(made, word)), *CARD)))
    # The drawings it was made from, by the names the call has for them, where they are not worn as they are.
    named = ((name, globals().get(name)) for name in body.call.__code__.co_names)
    tiles += [(name, "", shown(drawn, *CARD)) for name, drawn in named if isinstance(drawn, Node) and drawn not in seen]
    return kit.figure(
        row(*(box(canvas(show, height=80), text(word, "\n", said, classes="caption", font_size=9.5, line_height=1.25),
                  gap=4, flex="1 1 0", min_width=0, max_width=58) for word, said, show in tiles), gap=7, height=112),
        text(kit.source(body.call), classes="code"), label=body.name)


# The sky as it is seen from the middle of the floor.

def on_panorama(direction) -> tuple[float, float]:
    x, y, z = direction
    return 0.5 + atan2(x, -z) / tau, acos(y) / pi


def round_the_picture(steps: int = 12):
    """Points along the edge of the large picture, once round it."""
    corners = (0, 0), (WIDE, 0), (WIDE, HIGH), (0, HIGH), (0, 0)
    return [(x + (to_x - x) * at / steps, y + (to_y - y) * at / steps)
            for (x, y), (to_x, to_y) in zip(corners, corners[1:]) for at in range(steps)]


def panorama_of(pen: Graphics, turned: float, view: list):
    """The mixed sky where its turn has brought it, the lamps before it, and in red the part that the large picture shows."""
    wide, high = pen.width, pen.width / 2
    with pen.layer(clip=shapes.xywh(0, 0, wide, high)):
        for start in (-1, 0):
            pen.image(skies(), round(wide * (start + (1 - turned / 360) % 1)), 0, wide, high)
    pen.no_fill()
    pen.stroke(ROOM.warm)
    pen.stroke_width(1.5)
    pen.polygon([(wide * x, high * y) for x, y in view])
    pen.no_stroke()
    pen.text_style(font_family=kit.SANS, font_size=11)
    for name, (azimuth, elevation, strength) in RIG.items():
        x, y = wide * ((1 - azimuth / 360) % 1), high * (0.5 - elevation / 180)
        pen.fill("white")
        pen.circle(x, y, 5 * strength ** 0.5)
        pen.text(f"{name}, {strength:g} lx", x + 11, y + 4)
    pen.fill(kit.PALETTE.ash)
    for share, side, aligned in ((0, "behind you", "left"), (0.25, "left", "center"), (0.5, "ahead", "center"),
                                 (0.75, "right", "center"), (1, "behind you", "right")):
        pen.text_align(aligned)
        pen.text(side, wide * share, high + 17)
