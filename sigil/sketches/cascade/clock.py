"""A tide clock: a brass case, a white enamel face that the pen draws, and one hand that goes round from high water to high water.

The hand is turned by the turns of the tide themselves, so that it stands at
HIGH and at LOW when the tables say so.

The face is one drawing told to three words of its material. Where black
enamel is laid it is black, it is smoother than the white, and it stands a
hair proud of it. The brass is dull all over but where a thumb has turned the
case, and that one patch is told to its color and to its roughness.
"""

from collections.abc import Callable
from math import atan, cos, pi, radians, sin, tan, tau

from sigil import Graphics, kit, shapes, solids
from sigil.compositor import shader
from sigil.elements import Tree, canvas
from sigil.fills import turbulence
from sigil.signals import Readable, computed
from sigil.surface import normal
from sigil.world import camera, cuboid, cylinder, group, material, model, parametric, plane, sphere, texture

from .tide import share

FACING = (pi / 2, 0, 0)                         # turns the axis of a lathe toward the viewer
WHITE, BLACK = "#f3eee0", "#15161a"
FACE = 0.82                                     # how far the face reaches, where the rim is 1.2

# Dull brass is one color and rough, and bare brass another and keen. The mask is clouds, and a patch that a thumb keeps bright
# low at the right of the rim. The drawing goes once round the case, its middle at the foot, and the clouds go out from there to
# both sides alike, so that they meet at the top.
WORN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cloud = sample(input0, vec2(abs(uv.x - 0.5) * 2.0, uv.y)).r;
    let away = length((uv - vec2(params.at, 0.62)) * vec2(7.5, 1.2));
    let dull = clamp(smoothstep(0.30, 0.72, cloud) * 0.75 + 0.18, 0.0, 1.0) * smoothstep(0.35, 1.0, away + (cloud - 0.5) * 0.5);
    return mix(params.bare, params.dull, dull);
}
"""


def dial(pen: Graphics, said: Callable[[], str], ground, ink) -> None:
    """The face: high water at the top and low at the foot, the hours that are left to each down either side, and the hour it is."""
    pen.scale(pen.width / 512)
    pen.clear(ground)
    pen.translate(256, 256)

    def place(share: float, radius: float) -> tuple[float, float]:
        return radius * sin(tau * share), -radius * cos(tau * share)

    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(2.5)
    pen.circle(0, 0, 228)
    pen.circle(0, 0, 206)
    for minute in range(72):
        whole = minute % 6 == 0
        pen.stroke_width(6 if whole else 2)
        pen.line(*place(minute / 72, 206), *place(minute / 72, 228))
    pen.no_stroke()
    pen.fill(ink)
    pen.text_align("center", "middle")
    pen.text_style("Iowan Old Style, Georgia, serif", 46, font_weight=700)
    for hour in range(1, 6):
        for share, left in ((hour / 12, 6 - hour), (0.5 + hour / 12, 6 - hour)):
            pen.text(f"{left}", *place(share, 170))
    pen.text_style("Iowan Old Style, Georgia, serif", 31, font_weight=700, letter_spacing=2)
    pen.text("HIGH", 0, -176)
    pen.text("LOW", 0, 178)
    pen.text_style("Iowan Old Style, Georgia, serif", 17, font_weight=400, font_style="italic", letter_spacing=0)
    pen.text("hours to low", 82, -32)
    pen.text("hours to high", -82, 38)
    pen.text_style("Iowan Old Style, Georgia, serif", 34, font_weight=700, font_style="normal", font_variant_numeric="tabular-nums")
    pen.text(said(), 0, 92)
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(2)
    pen.rect(-54, 70, 108, 42)


def enamel(said: Callable[[], str]):
    """White enamel with the pen's black in it: one drawing, in three pairs of tones."""
    def drawn(ground: str, ink: str) -> Tree:
        tree = Tree(512, 512)
        tree.render(canvas(lambda pen: dial(pen, said, ground, ink), width=512, height=512))
        return tree

    return material(color_texture=texture(drawn(WHITE, BLACK), density=2), roughness=1, roughness_texture=texture(drawn("#484848", "#161616")),
                    normal_texture=texture(normal(drawn("black", "white"), depth=1.2)))


def brass(at: float = 0.70):
    clouds = turbulence("black", "white", type="fractalNoise", base_frequency=(0.02, 0.05), num_octaves=5, seed=7)

    def told(bare: str, dull: str):
        return texture(shader(WORN, clouds, at=at, bare=bare, dull=dull), 1024, 256)

    return material(color_texture=told("#e6bf78", "#84694a"), metallic=1, roughness=1, roughness_texture=told("#1c1c1c", "#808080"))


def case(said: Callable[[], str], hour: Readable[float]):
    made = brass()
    rim = [(0.80, -0.02), (0.80, 0.09), (0.815, 0.125), (0.85, 0.14), (0.89, 0.13), (0.92, 0.10), (0.925, 0.075), (0.95, 0.07),
           (1.0, 0.075), (1.06, 0.07), (1.12, 0.055), (1.165, 0.035), (1.19, 0.01), (1.2, -0.02), (1.19, -0.05), (1.16, -0.065)]
    drum = [(1.04, -0.06), (1.04, -0.46), (1.0, -0.5), (0, -0.5)]

    def face(u: float, v: float) -> tuple[float, float, float]:
        x, y = FACE * (2 * u - 1), FACE * (1 - 2 * v)
        return x, y, 0.035 - 0.05 * (x * x + y * y)

    def screw(share: float):
        x, y = 1.06 * cos(tau * share), 1.06 * sin(tau * share)
        return group(cylinder(0.045, 0.03, rotation=FACING, material=material("#d9b668", metallic=1, roughness=0.25)),
                     cuboid(0.078, 0.013, 0.004, position=(0, 0, 0.0145), material=material("#191511", roughness=0.9)),
                     position=(x, y, 0.078), rotation=(0, 0, share * 7))

    hand = shapes.polygon([(-0.022, 0.16), (-0.014, -0.1), (-0.05, -0.36), (0, -0.68), (0.05, -0.36), (0.014, -0.1), (0.022, 0.16)])
    turned = computed(lambda: -tau * share(hour()))
    return group(
        model(solids.lathe(rim, segments=220, crease_angle="24deg"), rotation=FACING, material=made),
        model(solids.lathe(drum, segments=120), rotation=FACING, material=made),
        parametric(face, width_segments=40, height_segments=40, material=enamel(said)),
        group(model(solids.extrude(hand, 0.018), material=material("#22408f", metallic=1, roughness=0.22)),
              cylinder(0.05, 0.03, rotation=FACING, material=material("#22408f", metallic=1, roughness=0.2)),
              position=(0, 0, 0.062), rotation=computed(lambda: (0, 0, turned()))),
        *map(screw, (0.125, 0.375, 0.625, 0.875)))


def shelf():
    """A slab of slate whose front edge is turned over, and the wall behind it."""
    return [
        model(solids.extrude(shapes.xywh(-6, 0, 12, 2.6), 0.6, bevel_size=0.05, bevel_segments=6), position=(0, -1.6, 1.05), rotation=(pi / 2, 0, 0),
              material=material("#33373b", roughness=0.42)),
        plane(12, 8, position=(0, 1, -1.15), material=material("#8e8a82", roughness=0.95))]


def tide_clock(said: Callable[[], str], hour: Readable[float], width: float, height: float) -> Tree:
    """The clock on its shelf in the studio, as a tree of its own that any other maker shows as a picture."""
    room = Tree(width, height)
    # The angle of a camera is the one it sees up and down, so a picture narrower than the clock is wide is given more of it.
    feet = [sphere(0.1, position=(x, -1.2, -0.12), material=brass(0.2)) for x in (-0.42, 0.42)]
    room.render(kit.studio(
        group(case(said, hour), *feet, rotation=(radians(-3), radians(14), 0)), *shelf(),
        camera((-0.9, 0.5, 7.2), (0.02, -0.05, 0), fov=2 * atan(tan(radians(12.5)) * max(1.0, 0.86 * height / width))),
        reach=1.25, ground="#4a4844", exposure=1.0, width=width, height=height))
    return room
