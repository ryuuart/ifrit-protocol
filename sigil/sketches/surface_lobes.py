"""Thirteen balls on two optical rails, each beside one that differs from it by one layer, and under each the lobe it sends back.

A lamp goes to and fro before the rails, as in an instrument that measures a
finish. A ball shows a finish; a lobe says it: how much of the lamp's light
leaves the surface in each direction, from the one spot that the lamp passes
straight over, which is ringed on the ball. The lobes are worked out in
surface_lobes/optics.py from the published formulas such a surface is shaded by
and from the numbers the ball's material was given; they are not read from the
renderer. The ground each lobe stands on is the surface cut through, which is
the reason for its shape: fibres, scratches, a film some hundred nanometres
thick, a clear coat. The dashed lobe is the ball's without its layer.

On the page at the right two of the layers are given by drawings, each in one
half and left out of the other. One row of lamps hangs over it. The polished
word mirrors the row as the narrow thing it is, and the brushed word draws it
out across the whole of its width.

EDIT THESE FIRST
  CLOTH and what follows it: each finish, what its material is given, and which one it differs from.
  LOOP: how many seconds the lamp takes to go to both sides and come back.
  page_maps(): the drawings the page wears.
"""

from dataclasses import replace
from math import acos, atan2, cos, degrees, hypot, pi, radians, sin, tau

import numpy as np

from sigil import Gradient, Graphics, kit, sketch, use_time
from sigil.elements import box, canvas, row, text
from sigil.signals import Readable, computed
from sigil.world import (
    camera, cuboid, cylinder, directional_light, environment, lumens, material, plane, scene, sphere, spot_light,
)

from surface_lobes.dial import EVEN, RINGS, Finish, dial, explained
from surface_lobes.optics import lobe, shown, width_of

LOOP = 8.0                                      # seconds for the lamp to go and come back, and for a ball to turn once
WIDE, HIGH, UNIT = 1360, 752, 1360 / 12         # the room in units of the page, and how many of those are one of the scene
PITCH, ROWS = WIDE / 8, (92, 468)               # from ball to ball, and how far down the middle of each row is
RADIUS, REACH = 0.6, 77                         # a ball in the scene, and the outermost ring of a lobe on the page
EYE = (0, 0.8, 17.5)                            # the eye stands a little above the rails and looks at their middle
FALLS = (0.45, 0.8)                             # how far the lamp's light goes down and back; how far across is its swing
ROOM = kit.DARK


def finish(name: str, even: bool = False, **given) -> Finish:
    return Finish(name, given, material(**given), even=even)


CLOTH = finish("Cloth", color="#5a1626", roughness=0.9, even=True)
SHEEN = CLOTH.with_layer("Sheen", sheen_color="#ffc4d0", sheen_roughness=0.35)
METAL = finish("Metal", color="#e8e8ee", metallic=1, roughness=0.32)
POLISHED = finish("Polished", color="#9a9aa2", metallic=1, roughness=0.12)
PLASTIC = finish("Plastic", color="#2a5c99", roughness=0.3)
MATTE = finish("Matte", color="#9a2414", roughness=0.75)
COATED = MATTE.with_layer("Coated", clearcoat=1, clearcoat_roughness=0.05)
FILM = dict(iridescence=1, iridescence_ior=1.33)
SHELVES = [
    [CLOTH, SHEEN,
     METAL, METAL.with_layer("Brushed over", anisotropy=0.9),
     METAL.with_layer("Brushed round", anisotropy=0.9, anisotropy_rotation="90deg"),
     POLISHED, POLISHED.with_layer("Film, thin", **FILM, iridescence_thickness=320),
     POLISHED.with_layer("Film, thick", **FILM, iridescence_thickness=560)],
    [PLASTIC, PLASTIC.with_layer("Specular, dull", specular=0.1),
     PLASTIC.with_layer("Specular, tinted", specular=1, specular_color="#ffb060"),
     MATTE, COATED],
]


# Where the lamp is.

def lamp_at(swing: float) -> float:
    """How far from the normal the lamp stands over the spot it passes straight over; from the left, its light goes right."""
    return -atan2(swing, hypot(*FALLS))


def mirrored_at(swing: float) -> float:
    """How far from the normal the lamp stands where a ball shows it to the eye: half way from one to the other."""
    down, back = FALLS
    return acos(back / hypot(swing, down, back)) / 2


def spot(across: float, down: float, near: float = 0) -> tuple[float, float]:
    """Where in the scene that point of the room's picture is, on an upright plane so ``near`` to the eye."""
    _, high, far = EYE
    whole = hypot(high, far)
    right, up = (across - WIDE / 2) / UNIT, (HIGH / 2 - down) / UNIT
    share = (far - near) / (far + up * high / whole)
    return share * right, high + share * (up * far / whole - high)


@sketch(size=(1440, 1192), capture_at=2.0, pixel_ratio=2)
def surface_lobes():
    time = use_time()
    sway = computed(lambda: sin(tau * time() / LOOP))
    swing = computed(lambda: 0.75 * sway())
    lamp = computed(lambda: lamp_at(swing()))
    reader = computed(lambda: radians(-78 * cos(2 * tau * time() / LOOP)))     # there and back twice in a round
    maps = page_maps()
    placed = [(finish, PITCH * (at + 0.5), down) for shelf, down in zip(SHELVES, ROWS) for at, finish in enumerate(shelf)]

    space = scene(
        *(part for finish, across, down in placed for part in mounted(finish, across, down, time)),
        *(part for shelf, down in zip(SHELVES, ROWS) for part in rail(PITCH * len(shelf), down + 98)),
        page(maps, sway),
        *lights(swing, sway),
        camera(EYE, fov=2 * atan2(HIGH / UNIT / 2, hypot(*EYE))),
        environment=studio(), exposure=850, tonemap="neutral", position="absolute", inset=0, width=WIDE, height=HIGH,
    )
    said = [f"    {name}={value!r},".replace("'", '"') for name, value in SHEEN.given.items()]
    return kit.stage(
        box(space, canvas(ringed, position="absolute", inset=0),
            *(station(finish, across, down, lamp, swing) for finish, across, down in placed), page_notes(maps),
            background=ROOM.background, color=ROOM.foreground, position="relative", width=WIDE, height=HIGH),
        kit.columns(
            kit.section("How a lobe is read", kit.well(lambda pen: explained(pen, COATED, lamp(), reader()), dark=True, height=218),
                        note="The coated ball's, large. An eye goes round it and reads the light."),
            kit.section("The lamp", kit.numeral(
                computed(lambda: f"{abs(degrees(lamp())):.0f}"), "°",
                caption=computed(lambda: "from the normal of the ringed spot, which looks "
                                         f"{degrees(atan2(*FALLS)):.0f}° upward: the lamp passes straight over it. A ball "
                                         f"shows you the lamp elsewhere, where it stands {degrees(mirrored_at(swing())):.0f}° "
                                         "from the normal, and a film has another colour there."))),
            kit.section("Two materials, one layer apart", kit.listing(
                "from dataclasses import replace", "",
                f'cloth = material("{CLOTH.made.color}", roughness={CLOTH.made.roughness})', "velvet = replace(cloth,", *said[:-1],
                said[-1].rstrip(",") + ")", marked=tuple(SHEEN.given), accent=kit.PALETTE.foreground, font_size=13),
                text("A ball meets the lamp at every slope at once, so one picture of it holds a whole lobe. "
                     "That is why finishes are measured on balls. A lobe is as wide as the directions that get at least "
                     "half of its strongest light, and has the colour the surface has from there beside white paper.",
                     classes="note")),
            spans=(5, 3, 4),
        ),
        title="Surface lobes",
        subtitle="What a finish sends back, and which way. Each layer stands beside the surface without it.",
        stylesheet=kit.STYLESHEET,
    )


# The room: rails, balls, and the light.

def mounted(finish: Finish, across: float, down: float, time: Readable[float]):
    """A ball on its post. Its poles stand up and down, and it turns about them, its brushing with it."""
    x, y = spot(across, down)
    black = material("#1a1a18", metallic=0.7, roughness=0.4)
    return (
        sphere(RADIUS, position=(x, y, 0), rotation=(-pi / 2, computed(lambda: tau * time() / LOOP), 0),
               material=replace(finish.made, **grain(finish))),
        cylinder(0.045, 0.24, position=(x, y - 0.7, 0), material=black),
        cylinder(0.12, 0.07, position=(x, y - 0.79, 0), material=black),
    )


def rail(long: float, down: float):
    """A rail that carries the posts, with a scale on its face: a tenth of the scene's unit to a stroke, a longer one at a ball."""
    marks = Graphics(long, 12)
    marks.clear("#8d897f")
    marks.no_stroke()
    marks.fill("#141410")
    for at in range(round(long / UNIT * 10)):
        marks.rect(at * UNIT / 10, 8, 0.8, 4)
    for ball in np.arange(PITCH / 2, long, PITCH):
        marks.rect(float(ball) - 0.75, 0, 1.5, 12)
    # The face stands nearer than the posts do. It is cut to where the eye sees it, so a stroke is seen under its post.
    (left, y), (right, _) = spot(0, down, near=0.15), spot(long, down, near=0.15)
    middle, wide = (left + right) / 2, right - left
    return (cuboid(wide, 12 / UNIT, 0.3, position=(middle, y, 0), material=material("#23231f", metallic=0.6, roughness=0.7)),
            plane(wide, 12 / UNIT, position=(middle, y, 0.151), material=material(color_texture=marks, roughness=0.8)))


def grain(finish: Finish) -> dict:
    """What a finish is made of, as a drawing: the twill of a cloth, or scratches, which lie across the way a shine is drawn."""
    pen = Graphics(1024, 512)
    if CLOTH in (finish, finish.beside):
        pen.stroke("white")
        pen.stroke_width(3)
        pen.lines([(at, 0, at - 512, 512) for at in range(0, 1537, 8)])
        return {"relief": pen, "relief_depth": 1.2, "relief_shoulder": 2}
    if not finish.made.anisotropy:
        return {}
    pen.clear("white")
    scratches(pen, finish.made.anisotropy_rotation)
    return {"roughness_texture": pen}


def scratches(pen: Graphics, turned: float):
    """Fine lines over the whole of a drawing, each a little smoother than it is, upright and then turned."""
    chance = np.random.default_rng(4)
    with pen.state():
        pen.no_stroke()
        pen.translate(pen.width / 2, pen.height / 2)
        pen.rotate(-turned)                     # a drawing goes down where a texture goes up
        long = hypot(pen.width, pen.height)
        for at in np.arange(-long / 2, long / 2, 3):
            pen.fill(f"rgb(0 0 0 / {chance.uniform(0, 0.3):.2f})")
            pen.rect(float(at), -long / 2, 3, long)


def ringed(pen: Graphics):
    """A ring on each ball round the spot that its lobe is read at."""
    up = RADIUS * UNIT * FALLS[0] / hypot(*FALLS)
    pen.no_fill()
    pen.stroke([(ROOM.foreground, 1), ("#00000080", 2.6)])
    for shelf, down in zip(SHELVES, ROWS):
        for at in range(len(shelf)):
            pen.circle(PITCH * (at + 0.5), down - up, 4)


def lights(swing: Readable[float], sway: Readable[float]):
    """The key that goes to and fro, one from behind that a sheen sends on along its edge, and the row over the page."""
    x, y = spot(*PAGE_AT)
    # Twelve lamps stand where the page mirrors them to the eye, one behind another from its near edge to past its far one:
    # brushing draws each out along a bow, which meets the ends of the word nearer than its middle.
    lean, far = radians(PAGE_LEAN), 2.3

    def hung(along: float):
        up, back = y + along * cos(lean), -along * sin(lean)
        return spot_light(computed(lambda: (x + 0.7 * sway(), up + far * sin(2 * lean), back + far * cos(2 * lean))),
                          computed(lambda: (x + 0.7 * sway(), up, back)), color="#fffbf5", intensity=lumens(0.2, far),
                          inner_cone_angle="46deg", outer_cone_angle="58deg")

    return (
        directional_light(computed(lambda: (swing(), -FALLS[0], -FALLS[1])), color="#fff8ef", intensity=2.2),
        directional_light((0.1, -0.55, 0.85), color="#eef3ff", intensity=1.6),
        *(hung(along) for along in np.linspace(-1.2, 2, 12).tolist()),
    )


def studio():
    """What is round the room: dark below, less so above, with two soft boxes. White stands for the brightest of them."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#5c5e65", 0), ("#26262a", 1)]))
    pen.rect(0, 0, 1024, 512)
    for across, down, wide, tall, color in ((0.30, 0.40, 0.08, 0.18, "255 246 231"), (0.72, 0.44, 0.05, 0.24, "142 164 190")):
        with pen.state():
            pen.translate(1024 * across, 512 * down)
            pen.scale(1024 * wide, 512 * tall)
            pen.fill(Gradient.radial(0, 0, 3, [(f"rgb({color} / {np.exp(-4.5 * at * at):.3f})", at) for at in np.linspace(0, 1, 13)]))
            pen.circle(0, 0, 3)
    return environment(pen, intensity=4, diffuse=0.6)


# The page: one material, whose layers are drawn.

PAGE, PAGE_AT, PAGE_LEAN = (720, 480), (1086, 476), 58


def page_maps() -> dict:
    """What the page wears, a drawing each: velvet over felt, brushed steel over polished."""
    def drawn(ground: str, letters: str, below: str = "", polished: str = "", scratched: bool = False) -> Graphics:
        pen = Graphics(*PAGE)
        pen.clear(ground)
        pen.no_stroke()
        if below:
            pen.fill(below)
            pen.rect(0, 240, 720, 240)
        pen.text_style(font_family="Helvetica Neue", font_size=118, font_weight=800, letter_spacing=4)
        for word, down, color in (("BRUSHED", 160, letters), ("POLISHED", 400, polished or letters)):
            with pen.layer():
                pen.fill(color)
                pen.text(word, 40, down)
                if scratched and word == "BRUSHED":
                    with pen.layer(blend_mode="source-atop"):       # on the letters alone
                        scratches(pen, 0)
        return pen

    return dict(
        color_texture=drawn("#14204a", "#dcdde4"), roughness_texture=drawn("#e6e6e6", "#333333", scratched=True),
        metallic_texture=drawn("black", "white"), sheen_color_texture=drawn("#a8c0ff", "black", below="black"),
        anisotropy_texture=drawn("#ff8000", "#ff80ff", polished="#ff8000"),      # out along the page, and in blue how far
    )


def page(maps: dict, sway: Readable[float]):
    return plane(3.96, 2.64, position=(*spot(*PAGE_AT), 0),
                 rotation=(radians(-PAGE_LEAN), computed(lambda: radians(-8 + 8 * sway())), 0),
                 material=material(**maps, sheen_roughness=0.4, anisotropy=0.95, double_sided=True))


def page_notes(maps: dict):
    def drawing(name: str):
        def show(pen: Graphics):
            pen.scale(pen.width / PAGE[0])
            pen.image(maps[name], 0, 0)
        return box(canvas(show, height=61), text(name.removesuffix("_texture"), font_family=kit.MONO, font_size=9.5, color=ROOM.ash), gap=4)

    return box(
        text("One page, two of the layers", font_size=12.5, font_weight=700),
        text("Velvet over felt, brushed steel over polished: one material, whose five drawings say what is where. "
             "A narrow row of lamps over it is mirrored as it is by the polished word, and drawn out from side to side by the brushed one.",
             font_size=11, color=ROOM.ash),
        box(*map(drawing, maps), display="grid", grid_template_columns="repeat(5, 1fr)", gap=8, margin_top=8),
        position="absolute", left=PITCH * 5 + 8, top=ROWS[1] + 118, width=PITCH * 3 - 24, gap=3,
    )


# What is said of a ball.

def station(finish: Finish, across: float, down: float, lamp: Readable[float], swing: Readable[float]):
    """Under each ball its name, what it is given, and its lobe."""
    def drawn(pen: Graphics):
        dial(pen, finish, lamp(), REACH)
        pen.text_style(font_family=kit.SANS, font_size=9.5)
        pen.fill(ROOM.ash)
        if finish.even:
            pen.text(f"{EVEN / RINGS:.3f} a ring", -REACH, -REACH + 1)
        if finish.made.iridescence:
            # The colour the lamp has in the ball, where it is met at another angle than here.
            met = np.array([mirrored_at(swing())])
            pen.text(f"at {degrees(met[0]):.0f}°", REACH - 34, -REACH + 4)
            pen.fill(shown(lobe(finish.made, -met[0], met), met)[0])
            pen.circle(REACH - 41, -REACH + 1, 4)

    def width() -> str:
        wide = width_of(lobe(finish.made, lamp()))
        return f"{wide:.0f}° wide" if wide >= 1 else "under 1° wide"

    return box(
        row(text(finish.name, font_weight=700), text(computed(width)),
            font_size=12.5, justify_content="space-between", padding_right=8, font_variant_numeric="tabular-nums"),
        text("\n".join(f"{name}={value!r}".replace("'", '"') for name, value in finish.given.items()), font_family=kit.MONO,
             font_size=9.5, line_height=1.25, height=40, color=ROOM.foreground if finish.beside else ROOM.ash),
        canvas(drawn, height=130),
        position="absolute", left=across - PITCH / 2 + 8, top=down + 112, width=PITCH - 8, gap=3,
    )
