"""Thirteen balls on two optical rails, each beside one that differs from it by a single layer, and under each the lobe it sends back.

A lamp goes to and fro before the rails, as in an instrument that measures a
finish. A ball shows a finish; a lobe says it: how much of the lamp's light
leaves the surface in each direction, worked out for every picture from the
numbers the ball's material was given. The ground each lobe stands on is the
surface cut through, which is the reason for its shape: fibres, scratches, a
film some hundred nanometres thick, a clear coat. The dashed lobe is the ball's
without its layer. On the page at the right two of the layers are given by
drawings, each in one half and left out of the other.

EDIT THESE FIRST
  FINISHES: each ball's name, what its material is given, and which ball it differs from.
  LOOP: how many seconds the lamp takes to go to both sides and come back.
  page_maps(): the drawings the page wears.
"""

from dataclasses import dataclass, field
from math import atan2, cos, degrees, hypot, pi, radians, sin, tau

import numpy as np

from sigil import Gradient, Graphics, kit, sketch, use_time
from sigil.elements import box, canvas, row, text
from sigil.signals import Readable, computed
from sigil.world import (
    camera, cuboid, cylinder, directional_light, environment, lumens, material, plane, point_light, scene, sphere,
)

LOOP = 8.0                                      # seconds for the lamp to go and come back, and for a ball to turn once
WIDE, HIGH, UNIT = 1360, 752, 1360 / 12         # the room in units of the page, and how many of those are one of the scene
PITCH, ROWS = WIDE / 8, (92, 468)               # from ball to ball, and how far down the middle of each row is
RADIUS, REACH = 0.6, 77                         # a ball in the scene, and the outermost ring of a lobe on the page
ROOM = kit.DARK


# The finishes, and the lobe that follows from what one is given.

@dataclass(frozen=True)
class Finish:
    name: str
    given: dict                                 # what sigil.world.material() takes
    beside: "Finish | None" = None              # the ball this one differs from
    layer: dict = field(default_factory=dict)   # by what

    @property
    def whole(self) -> dict:
        return self.given | self.layer


def with_layer(beside: Finish, name: str, **layer) -> Finish:
    return Finish(name, beside.given, beside, layer)


CLOTH = Finish("Cloth", dict(color="#5a1626", roughness=0.9))
METAL = Finish("Metal", dict(color="#e8e8ee", metallic=1, roughness=0.32))
POLISHED = Finish("Polished", dict(color="#9a9aa2", metallic=1, roughness=0.12))
PLASTIC = Finish("Plastic", dict(color="#2a5c99", roughness=0.3))
MATTE = Finish("Matte", dict(color="#9a2414", roughness=0.75))
FILM = dict(iridescence=1, iridescence_ior=1.33)
FINISHES = [
    [CLOTH, with_layer(CLOTH, "Sheen", sheen_color="#ffc4d0", sheen_roughness=0.35),
     METAL, with_layer(METAL, "Brushed over", anisotropy=0.9),
     with_layer(METAL, "Brushed round", anisotropy=0.9, anisotropy_rotation="90deg"),
     POLISHED, with_layer(POLISHED, "Film, thin", **FILM, iridescence_thickness=320),
     with_layer(POLISHED, "Film, thick", **FILM, iridescence_thickness=560)],
    [PLASTIC, with_layer(PLASTIC, "Specular, dull", specular=0.1),
     with_layer(PLASTIC, "Specular, tinted", specular=1, specular_color="#ffb060"),
     MATTE, with_layer(MATTE, "Coated", clearcoat=1, clearcoat_roughness=0.05)],
]

AWAY = np.radians(np.linspace(-90, 90, 361))    # every direction light may leave in, from the surface's normal
LUMINANCE = np.array([0.2126, 0.7152, 0.0722])


def linear(color: str) -> np.ndarray:
    """A colour as amounts of light."""
    shown = np.array([int(color[at:at + 2], 16) for at in (1, 3, 5)]) / 255
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def spread(finish: Finish) -> tuple[float, float]:
    """How rough the surface is along the plane the lamp goes in, and across it."""
    given = finish.whole
    rough = given["roughness"] ** 2
    drawn_out = rough + (1 - rough) * given.get("anisotropy", 0) ** 2
    return (rough, drawn_out) if "anisotropy_rotation" in given else (drawn_out, rough)


def mirrored_by_facets(along: float, across: float, lamp: float) -> np.ndarray:
    """The light that facets tilted by GGX's distribution mirror each way, those in one another's shadow left out."""
    half = (AWAY + lamp) / 2
    facets = 1 / (pi * along * across * ((np.sin(half) / along) ** 2 + np.cos(half) ** 2) ** 2)
    leaving, coming = np.maximum(np.cos(AWAY), 1e-3), cos(lamp)
    return facets * 0.5 / (coming * np.hypot(along * np.sin(AWAY), leaving) + leaving * hypot(along * sin(lamp), coming))


def film_color(under: np.ndarray, ior: float, nanometres: float, cosine: np.ndarray) -> np.ndarray:
    """What a film mirrors: the waves its two faces send back, added for each colour of the spectrum and seen by an eye."""
    wave = np.linspace(400, 700, 31)
    inside = np.sqrt(1 - (1 - cosine[:, None] ** 2) / ior ** 2)
    late = np.cos(4 * pi * ior * nanometres * inside / wave)
    root = np.sqrt(under.mean())
    body = (1 + root) / (1 - root)
    top, floor = (1 - ior) / (1 + ior), (ior - body) / (ior + body)
    mirrored = (top ** 2 + floor ** 2 + 2 * top * floor * late) / (1 + (top * floor) ** 2 + 2 * top * floor * late)

    def bell(middle, below, above):
        return np.exp(-0.5 * ((wave - middle) / np.where(wave < middle, below, above)) ** 2)

    eye = np.stack([1.056 * bell(599.8, 37.9, 31) + 0.362 * bell(442, 16, 26.7) - 0.065 * bell(501.1, 20.4, 26.2),
                    0.821 * bell(568.8, 46.9, 40.5) + 0.286 * bell(530.9, 16.3, 31.1),
                    1.217 * bell(437, 11.8, 36) + 0.681 * bell(459, 26, 13.8)])
    screen = np.array([[3.2405, -1.5371, -0.4985], [-0.9693, 1.8760, 0.0416], [0.0556, -0.2040, 1.0572]]) @ eye
    return np.maximum(mirrored @ (screen / screen.sum(axis=1, keepdims=True)).T, 0.001)


def lobe(finish: Finish, lamp: float) -> np.ndarray:
    """How much red, green and blue leaves in each direction of AWAY, of light that comes from `lamp`."""
    given = finish.whole
    color, metal = linear(given["color"]), given.get("metallic", 0)
    facing = np.cos((AWAY - lamp) / 2)
    head_on = metal * color + (1 - metal) * 0.04 * given.get("specular", 1) * linear(given.get("specular_color", "#ffffff"))
    if "iridescence" in given:
        head_on = film_color(head_on, given["iridescence_ior"], given["iridescence_thickness"], facing)
    grazing = ((1 - facing) ** 5)[:, None]
    sent = (1 - metal) * color / pi + mirrored_by_facets(*spread(finish), lamp)[:, None] * (head_on + (1 - head_on) * grazing)
    if "sheen_color" in given:
        # Fibres that stand up send light on where they are met side on: Charlie's distribution.
        rough = given["sheen_roughness"] ** 2
        fibres = (2 + 1 / rough) * np.abs(np.sin((AWAY + lamp) / 2)) ** (1 / rough) / tau
        coming, leaving = cos(lamp), np.cos(AWAY)
        sent = sent + (fibres / (4 * (coming + leaving - coming * leaving)))[:, None] * linear(given["sheen_color"])
    if "clearcoat" in given:
        smooth = max(given["clearcoat_roughness"], 0.089) ** 2       # no surface is drawn smoother than this
        passed = given["clearcoat"] * (0.04 + 0.96 * grazing)
        sent = sent * (1 - passed) + passed * mirrored_by_facets(smooth, smooth, lamp)[:, None]
    return sent * np.cos(AWAY)[:, None]                              # a surface is seen the narrower, the more from the side


def width_of(sent: np.ndarray) -> float:
    """Over how many degrees a lobe is at least half as strong as where it is strongest."""
    strength = sent @ LUMINANCE
    return 180 * float(np.mean(strength >= strength.max() / 2))


# The room: rails, balls, the page, and the light.

@sketch(size=(1440, 1192), capture_at=2.0, pixel_ratio=2)
def surface_lobes():
    time = use_time()
    swing = computed(lambda: 0.75 * sin(tau * time() / LOOP))
    lamp = computed(lambda: lamp_at(swing()))
    read = computed(lambda: min(1.0, (time() % LOOP) / 1.5))          # how much of each lobe has been read, in each round
    lobes = {finish.name: computed(lambda finish=finish: lobe(finish, lamp())) for shelf in FINISHES for finish in shelf}
    maps = page_maps()
    placed = [(finish, PITCH * (at + 0.5), down) for shelf, down in zip(FINISHES, ROWS) for at, finish in enumerate(shelf)]

    space = scene(
        *(part for finish, across, down in placed for part in mounted(finish, across, down, time)),
        *(part for shelf, down in zip(FINISHES, ROWS) for part in rail(PITCH * len(shelf), down + 98)),
        page(maps, swing),
        *lights(swing),
        camera((0, 0, 17.5), fov=2 * atan2(HIGH / UNIT / 2, 17.5)),
        environment=studio(), exposure=850, tonemap="neutral", position="absolute", inset=0, width=WIDE, height=HIGH,
    )
    return kit.stage(
        box(space, *(station(finish, across, down, lobes, lamp, read) for finish, across, down in placed), page_notes(maps),
            background=ROOM.background, color=ROOM.foreground, position="relative", width=WIDE, height=HIGH),
        kit.columns(
            kit.section("How a lobe is read", kit.well(lambda pen: explained(pen, lobes, lamp(), read()), dark=True, height=218),
                        note="The coated ball's, large."),
            kit.section("The lamp", kit.numeral(computed(lambda: f"{abs(degrees(lamp())):.0f}"), "°",
                                                caption="from the normal. What is mirrored leaves as far to the other side.")),
            kit.section("Two materials, one layer apart", kit.listing(
                "cloth = material(", '    "#5a1626", roughness=0.9)', "velvet = replace(cloth,", '    sheen_color="#ffc4d0",',
                "    sheen_roughness=0.35)", marked=("sheen_color", "sheen_roughness"), accent=kit.PALETTE.foreground, font_size=13),
                text("A ball meets the lamp at every slope at once, so one picture of it holds a whole lobe. "
                     "That is why finishes are measured on balls. A lobe is as wide as the directions that get at least "
                     "half of its strongest light.", classes="note")),
            spans=(5, 3, 4),
        ),
        title="Surface lobes",
        subtitle="What a finish sends back, and which way. Each layer stands beside the surface without it.",
        stylesheet=kit.STYLESHEET,
    )


def lamp_at(swing: float) -> float:
    """How far from the normal the lamp stands, in the plane it goes in: light that goes to the right comes from the left."""
    return -atan2(swing, hypot(0.45, 0.8))


def spot(across: float, down: float) -> tuple[float, float]:
    """Where in the scene a point of the room's picture is, at the depth of the rails."""
    return (across - WIDE / 2) / UNIT, (HIGH / 2 - down) / UNIT


def mounted(finish: Finish, across: float, down: float, time: Readable[float]):
    """A ball on its post. Its poles stand up and down, and it turns about them, its brushing with it."""
    x, y = spot(across, down)
    black = material("#1a1a18", metallic=0.7, roughness=0.4)
    return (
        sphere(RADIUS, position=(x, y, 0), rotation=(-pi / 2, computed(lambda: tau * time() / LOOP), 0),
               material=material(**finish.whole, **grain(finish))),
        cylinder(0.045, 0.24, position=(x, y - 0.7, 0), material=black),
        cylinder(0.12, 0.07, position=(x, y - 0.79, 0), material=black),
    )


def rail(long: float, down: float):
    """A rail that carries the posts, with a scale along its face: a tenth of the scene's unit to a stroke, a longer one at each ball."""
    marks = Graphics(long, 12)
    marks.clear("#8d897f")
    marks.no_stroke()
    marks.fill("#141410")
    for at in range(round(long / UNIT * 10)):
        marks.rect(at * UNIT / 10, 8, 0.8, 4)
    for ball in np.arange(PITCH / 2, long, PITCH):
        marks.rect(float(ball) - 0.75, 0, 1.5, 12)
    x, y = spot(long / 2, down)
    return (cuboid(long / UNIT, 12 / UNIT, 0.3, position=(x, y, 0), material=material("#23231f", metallic=0.6, roughness=0.5)),
            plane(long / UNIT, 12 / UNIT, position=(x, y, 0.151), material=material(color_texture=marks, roughness=0.8)))


def grain(finish: Finish) -> dict:
    """What a finish is made of, as a drawing: the twill of a cloth, and the scratches of a brushed ball, which lie across its shine."""
    pen = Graphics(1024, 512)
    if CLOTH in (finish, finish.beside):
        pen.stroke("white")
        pen.stroke_width(3)
        pen.lines([(at, 0, at - 512, 512) for at in range(0, 1537, 8)])
        return {"relief": pen, "relief_depth": 1.2, "relief_shoulder": 2}
    if "anisotropy" not in finish.layer:
        return {}
    pen.clear("white")
    pen.no_stroke()
    over = "anisotropy_rotation" not in finish.layer
    chance = np.random.default_rng(4)
    for at in range(0, 1024 if over else 512, 3):
        pen.fill(f"rgb(0 0 0 / {chance.uniform(0, 0.3):.2f})")
        pen.rect(*((at, 0, 3, 512) if over else (0, at, 1024, 3)))
    return {"roughness_texture": pen}


def lights(swing: Readable[float]):
    """The key that goes to and fro, one from behind that a sheen sends on along its edge, and two over the page, one for each word."""
    x, y = spot(*PAGE_AT)
    over = computed(lambda: x + 1.6 * swing())
    return (
        directional_light((swing, -0.45, -0.8), color="#fff8ef", intensity=2.2),
        directional_light((0.1, -0.55, 0.85), color="#eef3ff", intensity=1.6),
        *(point_light((over, y + up, back), color="#fffbf5", intensity=lumens(2, 2.6)) for up, back in ((2.8, -1.75), (2.05, -0.55))),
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

PAGE, PAGE_AT = (720, 480), (1094, 482)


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
            pen.fill(color)
            pen.text(word, 40, down)
        return pen

    return dict(
        color_texture=drawn("#14204a", "#dcdde4"), roughness_texture=drawn("#e6e6e6", "#333333"),
        metallic_texture=drawn("black", "white"), sheen_color_texture=drawn("#a8c0ff", "black", below="black"),
        anisotropy_texture=drawn("#ff8000", "#ff80ff", polished="#ff8000"),      # out along the page, and in blue how far
    )


def page(maps: dict, swing: Readable[float]):
    return plane(3.75, 2.5, position=(*spot(*PAGE_AT), 0),
                 rotation=(radians(-58), computed(lambda: radians(-8 + 10.7 * swing())), 0),
                 material=material(**maps, sheen_roughness=0.4, anisotropy=0.95, double_sided=True))


def page_notes(maps: dict):
    def shown(name: str):
        def show(pen: Graphics):
            pen.scale(pen.width / PAGE[0])
            pen.image(maps[name], 0, 0)
        return box(canvas(show, height=61), text(name.removesuffix("_texture"), font_family=kit.MONO, font_size=9.5, color=ROOM.ash), gap=4)

    return box(
        text("One page, two of the layers", font_size=12.5, font_weight=700),
        text("Velvet over felt, brushed steel over polished: one material, whose five drawings say what is where.",
             font_size=11, color=ROOM.ash),
        box(*map(shown, maps), display="grid", grid_template_columns="repeat(5, 1fr)", gap=8, margin_top=12),
        position="absolute", left=PITCH * 5 + 8, top=ROWS[1] + 122, width=PITCH * 3 - 24, gap=3,
    )


# A lobe on the page.

DECADES = (-3, 2)       # the middle and the outermost ring, as powers of ten: each ring is ten times the light


def station(finish: Finish, across: float, down: float, lobes: dict, lamp: Readable[float], read: Readable[float]):
    """What is said of a ball under it: its name, what it is given, and its lobe."""
    says = finish.layer or finish.given
    return box(
        row(text(finish.name, font_weight=700), text(computed(lambda: f"{width_of(lobes[finish.name]()):.0f}° wide")),
            font_size=12.5, justify_content="space-between", padding_right=8, font_variant_numeric="tabular-nums"),
        text("\n".join(f"{name}={value!r}".replace("'", '"') for name, value in says.items()), font_family=kit.MONO, font_size=9.5,
             line_height=1.25, height=40, color=ROOM.foreground if finish.layer else ROOM.ash),
        canvas(lambda pen: diagram(pen, finish, lobes, lamp(), read()), height=130),
        position="absolute", left=across - PITCH / 2 + 8, top=down + 112, width=PITCH - 8, gap=3,
    )


def diagram(pen: Graphics, finish: Finish, lobes: dict, lamp: float, read: float, reach: float = REACH):
    """A lobe over the surface that sends it back. As much of it is drawn as is `read`, from left to right."""
    pen.translate(reach, reach + 8)
    draw_lobe(pen, lobes[finish.name](), lobes[finish.beside.name]() if finish.beside else None, lamp, read, reach)
    cut_through(pen, finish, reach)


def rings(reach: float) -> np.ndarray:
    return np.linspace(0, reach, DECADES[1] - DECADES[0] + 1)[1:]


def far_out(sent: np.ndarray, reach: float) -> np.ndarray:
    """How far from the middle so much light is drawn."""
    strength = np.log10(np.maximum(sent @ LUMINANCE, 1e-9))
    return reach * np.clip((strength - DECADES[0]) / (DECADES[1] - DECADES[0]), 0, 1)


def draw_lobe(pen: Graphics, sent: np.ndarray, plain: np.ndarray | None, lamp: float, read: float, reach: float):
    """The rings, the lamp's ray, the lobe in the colours of its light, and dashed the one of the ball beside."""
    pen.no_fill()
    pen.stroke(ROOM.rule)
    pen.stroke_width(0.75)
    for ring in rings(reach):
        pen.arc(0, 0, ring, ring, pi, tau)
    pen.line(0, 0, 0, -reach)

    seen = max(2, round(len(AWAY) * read))

    def outline(sent: np.ndarray) -> np.ndarray:
        far = far_out(sent, reach)
        return np.stack([far * np.sin(AWAY), -far * np.cos(AWAY)], axis=1)[:seen]

    light = np.clip(sent / sent.max(axis=1, keepdims=True), 0, 1) ** (1 / 2.2)
    stops = [("rgb({:.0f} {:.0f} {:.0f})".format(*(255 * light[at])), at / 360) for at in range(0, 361, 12)]
    pen.no_stroke()
    pen.fill(Gradient.conic(0, 0, -pi, 0, stops))
    pen.polygon([(0, 0), *outline(sent).tolist()])
    if plain is not None:
        pen.no_fill()
        pen.stroke([(ROOM.foreground, 1), (ROOM.background, 2.4)])
        pen.stroke_dasharray((3, 2.5))
        pen.polygon(outline(plain), closed=False)
        pen.stroke_dasharray(None)
    pen.stroke(ROOM.warm)
    pen.stroke_width(1.25)
    pen.line(reach * sin(lamp), -reach * cos(lamp), 0, 0)
    pen.no_stroke()
    pen.fill(ROOM.warm)
    pen.circle(reach * sin(lamp), -reach * cos(lamp), 3.5)


def cut_through(pen: Graphics, finish: Finish, reach: float, deep: float = 18):
    """The surface under a lobe, cut along the way the lamp goes. Its slopes are as steep as the facets the lobe is worked out from."""
    given = finish.whole
    chance = np.random.default_rng(2)
    film = given.get("iridescence_thickness", 0) / 50                     # fifty nanometres to a unit
    fibres = 8 if "sheen_color" in given else 0
    coat = 6 if "clearcoat" in given else 0
    along = np.arange(-reach, reach + 1, 2.0)
    height = np.cumsum(chance.normal(0, 2 * spread(finish)[0], len(along)))
    height -= np.convolve(np.pad(height, 6, mode="edge"), np.ones(13) / 13, mode="valid")    # rough, but level on the whole
    top = np.maximum(film + fibres + coat + height - height.min(), 0)

    pen.no_stroke()
    pen.fill(given["color"] + "b0")
    pen.polygon([*zip(along.tolist(), np.minimum(top, deep).tolist()), (reach, deep), (-reach, deep)])
    if fibres:
        pen.stroke(given["sheen_color"])
        pen.stroke_width(0.8)
        roots = np.stack([along, top], axis=1)
        lean = chance.normal(0, given["sheen_roughness"], len(along))
        pen.lines(np.hstack([roots, roots + 8 * np.stack([np.sin(lean), -np.cos(lean)], axis=1)]))
    if film or coat:
        pen.fill("rgb(255 255 255 / 0.22)")
        pen.polygon([(-reach, 0), (reach, 0), *zip(along[::-1].tolist(), top[::-1].tolist())])
        pen.stroke(ROOM.foreground)
        pen.stroke_width(0.8)
        pen.line(-reach, 0, reach, 0)


def explained(pen: Graphics, lobes: dict, lamp: float, read: float):
    """The coated ball's lobe, large, with a name to each part."""
    coated, reach = FINISHES[1][-1], 164
    pen.translate(18, 14)
    diagram(pen, coated, lobes, lamp, read, reach)
    far = far_out(lobes[coated.name](), reach)

    def tip(away: float) -> tuple[float, float] | None:
        """Where the lobe ends that way, once it is drawn as far."""
        long = np.interp(away, AWAY, far)
        return (long * sin(away), -long * cos(away)) if degrees(away) < 180 * read - 90 else None

    ring = rings(reach)[-2]
    pen.text_style(font_family=kit.SANS, font_size=12)
    for down, part, says in (
        (-158, tip(-lamp), ("The coat mirrors the lamp:", "narrow, and white")),
        (-108, (ring * sin(1.05), -ring * cos(1.05)), ("Each ring is ten times", "the light of the one within")),
        (-58, tip(radians(60)), ("The paint scatters red;", "dashed, it has no coat")),
        (4, (reach, 4), ("Cut through: a level coat", "over rough paint")),
    ):
        if part:
            pen.no_fill()
            pen.stroke(ROOM.ash)
            pen.stroke_width(0.75)
            pen.polygon([part, (188, down - 4), (196, down - 4)], closed=False)
        pen.no_stroke()
        pen.fill(ROOM.foreground)
        for line, words in enumerate(says):
            pen.text(words, 201, down + 15 * line)
