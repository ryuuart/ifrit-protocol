"""Words set by the page engine over a lit scene: a paper, a world and a page, one stack."""

from functools import cache
from math import cos, sin

import numpy as np

from sigil import Image, kit, page, use_frame
from sigil.compositor import layer, solid, stack
from sigil.elements import Element, box, image
from sigil.fills import checker
from sigil.world import Mesh, Object, Scene, World, camera, cuboid, material, parametric, point_light, sphere

from .form import picture, smooth
from .husk import BERRY, DOWN, ROUND, Husk, left_over, net
from .leaf import Leaf, blade
from .look import CHECKER

WIDTH, HEIGHT = 620, 388
SMALL = 303
DARK = "#0d171b"
NIGHT_CHECKER = checker("#0d171b", "#1b2a30", size=7)
HUNG = Husk((0, 0, 0), 1, tilt=0, toward=0, turn=52)
HIGH = 1.36                                     # how high over the middle of the scene the top of the husk is
BURNS_AT = 0.0, HIGH - BERRY[0], 0.0
GROUND = -1.42
SWING = 0.2                                     # how far round the husk the camera goes to either side, in radians


@cache
def net_picture() -> Image:
    """The net laid flat: straw where there is a vein, orange where skin is left, and clear where there is neither."""
    down, about = np.meshgrid(np.linspace(0, 1, DOWN), np.arange(ROUND) / ROUND, indexing="ij")
    drawn = net()
    skin, vein = left_over(down, about, drawn.own), smooth(0.25, 0.6, drawn.vein)
    color = np.array([0.80, 0.30, 0.06]) * (1 - vein[..., None]) + np.array([0.80, 0.60, 0.34]) * vein[..., None]
    return picture(color, np.maximum(skin, vein))


@cache
def leaf_picture() -> Image:
    """A dead leaf laid flat, with its teeth cut."""
    drawn = blade(2)
    vein = drawn.vein[..., None]
    return picture(np.array([0.62, 0.42, 0.20]) * (1 - vein) + np.array([0.74, 0.60, 0.36]) * vein, drawn.inside)


def on_the_ground(leaf: Leaf, x: float, z: float) -> Mesh:
    """A leaf lying on the ground, its places as the drawing has them with the page for the ground: down the page is toward the viewer."""
    places, _, _ = leaf.places()
    rows, columns = (np.linspace(0, count - 1, many).astype(int) for count, many in zip(places.shape, (26, 60)))
    taken = places[np.ix_(rows, columns)] / 100
    height = taken[..., 2] - taken[..., 2].min()
    return Mesh.grid([[(float(x + across), float(GROUND + 0.012 + up), float(z + near)) for (across, near, _), up in zip(line, tall)] for line, tall in zip(taken, height)])


@cache
def bodies() -> tuple[Object, ...]:
    """A husk of the shot as a body, the berry in it, the ground it hangs over, and leaves that lie there."""
    def at(u: float, v: float) -> tuple[float, float, float]:
        x, y, z = HUNG.places(np.array(v), np.array(u))
        return float(x), float(HIGH - y), float(z)

    husk = parametric(at, width_segments=240, height_segments=90)
    skin = material(color_texture=net_picture(), alpha_mode="mask", alpha_cutoff=0.5, double_sided=True, roughness=0.8, diffuse_transmission=0.45)
    dead = material(color_texture=leaf_picture(), alpha_mode="mask", alpha_cutoff=0.5, double_sided=True, roughness=0.7)
    stalk = parametric(lambda u, v: (0.026 * sin(6.2832 * u) + 0.10 * (1 - v) ** 2, HIGH - 0.14 + 1.6 * (1 - v), 0.026 * cos(6.2832 * u)), width_segments=16, height_segments=24)
    # The ground leaves the picture on every side.
    ground = cuboid(60, 0.2, 60)
    return (Object(husk.mesh, skin), Object(stalk.mesh, material("#8a6a3c", roughness=0.8)),
            Object(sphere(BERRY[1]).mesh, material("#000000", emissive="#ff9232", emissive_strength=7), position=BURNS_AT),
            Object(ground.mesh, material("#8d8478", roughness=0.85), position=(0, GROUND - 0.1, 0)),
            Object(on_the_ground(Leaf((0, 0, 0), 24, 150, pitch=0, roll=3, droop=30, curl=4, fold=8, seed=2), -2.9, 0.55), dead),
            Object(on_the_ground(Leaf((0, 0, 0), 196, 96, pitch=0, roll=-3, droop=-24, curl=4, fold=8, seed=2), 2.3, -1.1), dead))


def words(sheet: page.Page) -> None:
    """The titles, in CSS: spaced letters, a name that runs across the husk, a rule, and credits in two columns."""
    def credit(what: str, who: str):
        return page.div(page.div(what, font_size=9, letter_spacing="0.12em", text_transform="uppercase", color="#b7a48a"), page.div(who, font_size=13, font_weight=600))

    sheet.render(page.div(
        page.div("One picture in four layers", font_size=10.5, letter_spacing="0.22em", text_transform="uppercase"),
        page.div("Winter", page.br(), "Cherry", font_size=112, font_weight=800, letter_spacing="-0.045em", line_height=0.84, margin=(6, 0, 0, -6), white_space="nowrap"),
        page.div(height=2, width=236, background="#f3e7d2", margin=(17, 0, 9)),
        page.div(credit("The husk", "Ten ribs"), credit("The skin", "Gone by February"), credit("The berry", "Burning"), credit("The shadow", "Thrown"),
                 width=236, display="grid", grid_template_columns="84px 1fr", gap=(5, 16)),
        width=WIDTH, height=HEIGHT, padding=(18, 28), color="#f3e7d2", font_family=kit.SANS))


def one_stack() -> Element:
    """The three made once and laid together: the dark, the world with no ground of its own, and over the finished frame the page."""
    world, sheet = World(2 * WIDTH, 2 * HEIGHT), page.Page(WIDTH, HEIGHT)
    berry = point_light(BURNS_AT, color="#ffb870", intensity=230_000, radius=0.02, shadows=True)
    view = camera((-1.15, 1.5, 8.6), (-1.15, -0.02, 0), fov="25deg")

    def seen(turn: float) -> None:
        # The camera goes round the husk, and the husk keeps its place on the right.
        def round_the_husk(x: float, y: float, z: float) -> tuple[float, float, float]:
            return x * cos(turn) + z * sin(turn), y, z * cos(turn) - x * sin(turn)

        view.position, view.target = round_the_husk(-1.15, 1.5, 8.6), round_the_husk(-1.15, -0.02, 0)
        world.render(Scene(objects=bodies(), lights=(berry,), camera=view, tonemap="aces", ambient_intensity=300, ambient_color="#9fc3cf"))

    seen(0.0)
    words(sheet)

    @use_frame
    def turning(frame) -> None:
        seen(SWING * sin(frame.time * 0.5))

    def apart(drawing, name: str, code: str, said: str, ground=CHECKER) -> Element:
        return kit.figure(box(image(stack(drawing), width=WIDTH, height=HEIGHT, scale=SMALL / WIDTH, transform_origin="0 0", flex_shrink=0), background=ground, width=SMALL, height=SMALL * HEIGHT / WIDTH, overflow="hidden"),
                          label=name, code=code, caption=said)

    whole = kit.figure(image(stack(solid(DARK), world, layer(world, blur=26, opacity=0.5, blend_mode="screen"), sheet), width=WIDTH, height=HEIGHT), code='stack(solid(DARK), world, layer(world, blur=26, opacity=0.5, blend_mode="screen"), page)',
                       caption="The words lie on the finished frame: the name runs over the net and takes no light from it, and as the camera goes round the husk the words stay. Neither ground is stated: the page and the world are clear where they have nothing.")
    return kit.columns(whole, box(kit.comparison(
        apart(world, "The world", "world.render(Scene(…))", "One light, within the berry. The net is a drawing with holes, and what comes through them falls on the ground."),
        apart(sheet, "The page", "page.render(div(…))", "Letters, a rule and two columns, as CSS lays them.", ground=NIGHT_CHECKER)),
        kit.table([("words that a scene must not light", "a page over a world"), ("words that hear a pointer or follow a value", "elements over scene(…)"), ("words on a thing in the scene", "a page as its color_texture")],
                  heads=("what is wanted", "what to write"), left=[1], grid_template_columns="1fr 1fr"), gap=16), spans=(6, 6))

