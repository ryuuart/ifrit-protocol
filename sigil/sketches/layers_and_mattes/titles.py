"""Words set by the page engine over a lit scene: a paper, a world and a page, one stack."""

from math import cos, pi, sin

from sigil import kit, page, use_frame
from sigil.compositor import solid, stack
from sigil.elements import Element, box, image
from sigil.kit import LightPanel
from sigil.world import Object, Scene, World, camera, cuboid, lathe, material, parametric, spot_light

from .look import CHECKER

WIDTH, HEIGHT = 620, 388
SMALL = 303
PAPER = "#d9d0bf"
# Where the light of the lamp comes from and what the brass mirrors. Each is a lamp, and a bright shape where it stands.
PANELS = {
    "Window": LightPanel("-58deg", "24deg", 6, 2.4, 3.4, "#c9dcff", 1500, shadows=True),
    "Strip": LightPanel("64deg", "10deg", 6, 0.5, 5, "#ffffff", 700),
    "Rim": LightPanel("-140deg", "30deg", 6, 0.6, 4, "#ffffff", 900),
    "Over": LightPanel("180deg", "62deg", 6, 6, 1.2, "#fff6ea", 500),
}
# The lamp of the shot, from its foot up: how far from the axis, and how high.
STEM = [(0, -1.12), (0.66, -1.12), (0.67, -1.09), (0.62, -1.05), (0.34, -0.98), (0.11, -0.92), (0.08, -0.88), (0.12, -0.84), (0.13, -0.80), (0.08, -0.75), (0.06, -0.70),
        (0.10, -0.58), (0.17, -0.42), (0.19, -0.30), (0.15, -0.18), (0.07, -0.08), (0.06, -0.03), (0.12, 0.01), (0.12, 0.05), (0.05, 0.10), (0.05, 0.5), (0, 0.5)]
SHADE = [(0.96, 0.02), (0.50, 1.18)]
BULB = 0.42                                     # how high it burns, within the shade
CUP = [(0, 0.04), (0.10, 0.05), (0.21, 0.20), (0.25, 0.36), (0.265, 0.36), (0.225, 0.18), (0.12, 0.02), (0.12, 0), (0, 0)]
SWING = 0.2                                     # how far round the lamp the camera goes to either side, in radians


def lamp() -> list[Object]:
    """Its bodies as a world takes them. The shade is pleated: what is turned on a lathe is folded in and out round the axis."""
    folds = 44

    def cloth(u: float, v: float) -> tuple[float, float, float]:
        out = SHADE[0][0] + (SHADE[1][0] - SHADE[0][0]) * v
        out *= 1 + 0.022 * cos(folds * 2 * pi * u)
        return out * sin(2 * pi * u), SHADE[0][1] + (SHADE[1][1] - SHADE[0][1]) * v, out * cos(2 * pi * u)

    shade = parametric(cloth, width_segments=folds * 8, height_segments=6)
    stem = lathe(STEM, segments=96)
    brass = material("#d8a24c", metallic=1, roughness=0.16)
    linen = material("#e9dcc2", roughness=0.9, double_sided=True, emissive="#ffca86", emissive_strength=0.4)
    # It leaves the picture on both sides.
    sill, sheet = cuboid(40, 0.24, 2.8, radius=0.03), cuboid(0.9, 0.012, 0.6)
    cup, clay = lathe(CUP, segments=64), material("#e8e0d2", roughness=0.35, double_sided=True)
    turned = 0, sin(0.2), 0, cos(0.2)
    return [Object(stem.mesh, brass), Object(shade.mesh, linen), Object(sill.mesh, material("#6d4a35", roughness=0.42), position=(0, -1.245, 0)),
            Object(cup.mesh, clay, position=(-1.5, -1.125, 0.35)), Object(sheet.mesh, material("#efe6d4", roughness=0.8), position=(-2.75, -1.118, 0.35), rotation=turned)]


def bulb():
    """The light that the shade lets out below it, on the stem, the sill and what stands there."""
    return spot_light((0, BULB, 0), (0, -1.1, 0), color="#ffc27a", intensity=380_000, outer_cone_angle="66deg", inner_cone_angle="50deg", radius=0.1, shadows=True, shadow_samples=16)


def words(sheet: page.Page) -> None:
    """The titles, in CSS: spaced letters, a name that runs across the shade, a rule, and credits in two columns."""
    def credit(what: str, who: str):
        return page.div(page.div(what, font_size=9, letter_spacing="0.12em", text_transform="uppercase", color="#5d5548"), page.div(who, font_size=13, font_weight=600))

    sheet.render(page.div(
        page.div("A picture in eight strips", font_size=10.5, letter_spacing="0.22em", text_transform="uppercase"),
        page.div("Night Rain", font_size=122, font_weight=800, letter_spacing="-0.055em", line_height=0.95, margin=(1, 0, 0, -7), white_space="nowrap"),
        page.div(height=2, width=236, background="#1a1712", margin=(15, 0, 8)),
        page.div(credit("The street", "Out of focus"), credit("The rain", "Two sheets"), credit("The lamp", "Turned brass"), credit("The matte", "Her own"),
                 width=236, display="grid", grid_template_columns="1fr 1fr", gap=(5, 16)),
        width=WIDTH, height=HEIGHT, padding=(16, 28), color="#1a1712", font_family=kit.SANS))


def one_stack() -> Element:
    """The three made once and laid together: the paper, the world with no ground of its own, and over the finished frame the page."""
    world, sheet = World(2 * WIDTH, 2 * HEIGHT), page.Page(WIDTH, HEIGHT)
    bodies, lights = tuple(lamp()), (*kit.studio_lamps(PANELS, reach=1.3), bulb())
    room = kit.studio_surroundings(PANELS, ground=PAPER, wall="#3c3833")

    view = camera((-1.35, 0.9, 7.4), (-1.35, -0.16, 0), fov="26deg")

    def seen(turn: float) -> None:
        # The camera goes round the lamp, and the lamp keeps its place on the right.
        def round_the_lamp(x: float, y: float, z: float) -> tuple[float, float, float]:
            return x * cos(turn) + z * sin(turn), y, z * cos(turn) - x * sin(turn)

        view.position, view.target = round_the_lamp(-1.35, 0.9, 7.4), round_the_lamp(-1.35, -0.16, 0)
        world.render(Scene(objects=bodies, lights=lights, camera=view, environment=room, tonemap="neutral", ambient_intensity=0))

    seen(0.0)
    words(sheet)

    @use_frame
    def turning(frame) -> None:
        seen(SWING * sin(frame.time * 0.5))

    def apart(drawing, name: str, code: str, said: str, ground=CHECKER) -> Element:
        return kit.figure(box(image(stack(drawing), width=WIDTH, height=HEIGHT, scale=SMALL / WIDTH, transform_origin="0 0", flex_shrink=0), background=ground, width=SMALL, height=SMALL * HEIGHT / WIDTH, overflow="hidden"),
                          label=name, code=code, caption=said)

    whole = kit.figure(image(stack(solid(PAPER), world, sheet), width=WIDTH, height=HEIGHT), code="stack(solid(PAPER), world, page)",
                       caption="The words lie on the finished frame: the name runs over the pleats and takes no light from them, and as the camera goes round the lamp the words stay. Neither ground is stated: the page and the world are clear where they have nothing.")
    return kit.columns(whole, box(kit.comparison(
        apart(world, "The world", "world.render(Scene(…))", "A lamp that lights its own foot and the sill, and nothing round them."),
        apart(sheet, "The page", "page.render(div(…))", "Letters, a rule and two columns, as CSS lays them.")),
        kit.table([("words that a scene must not light", "a page over a world"), ("words that hear a pointer or follow a value", "elements over scene(…)"), ("words on a thing in the scene", "a page as its color_texture")],
                  heads=("what is wanted", "what to write"), left=[1], grid_template_columns="1fr 1fr"), gap=16), spans=(6, 6))

