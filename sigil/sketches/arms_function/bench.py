"""What the lamp stands at: a drawing board with a sheet on it, a clamp on the one side and a bracket on the wall at the other."""

from math import pi


from arms_function.lamp import cut, of
from arms_function.linkage import MIDDLE, SHEET, TILT
from sigil import Path, paths, shapes, solids
from sigil.compositor import shader
from sigil.kit import LightPanel
from sigil.world import cuboid, cylinder, group, heightfield, lathe, material, model, plane, texture

CLAMP, CLAMP_TURN = (-0.545, 0.112, -0.30), 0.35      # the mouth of each socket, and how what it is part of is turned
BRACKET, BRACKET_TURN = (0.5, 0.16, -0.5), -2.1
BOARD, WALL = (1.15, 0.022, 0.8), -0.62

# The room gives edges to what the lamp leaves dark: a window at the left, a tall strip across from it, and a rim behind.
PANELS = {
    "Window": LightPanel("-62deg", "26deg", 5, 2.4, 3.2, "#cfe0ff", 135, shadows=True),
    "Strip": LightPanel("70deg", "16deg", 5, 0.5, 4.6, "#ffffff", 70),
    "Rim": LightPanel("-140deg", "30deg", 5, 0.6, 4, "#ffffff", 90),
    "Over": LightPanel("180deg", "66deg", 4, 4, 1, "#f4f6ff", 26),
}

BEECH = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let plank = floor(uv.y * 5.0);
    let along = vec2(uv.x * 2.2 + plank * 3.7, uv.y * 34.0 + 0.5 * noise(vec2(uv.x * 5.0, uv.y * 9.0)));
    let grain = 0.6 * noise(along) + 0.4 * noise(along * vec2(7.0, 6.0));
    let fleck = smoothstep(0.80, 0.92, noise(uv * vec2(150.0, 640.0)));
    let tone = mix(params.pale.rgb, params.dark.rgb, 0.65 * grain + 0.12 * chance(vec2(plank, 4.0)) + 0.22 * fleck);
    let joint = smoothstep(0.0, 0.0022, abs(fract(uv.y * 5.0 + 0.5) - 0.5) / 5.0);
    return vec4(tone * mix(0.72, 1.0, joint), 1.0);
}
""", pale="#d9bf96", dark="#b08f62")


def board(sheet):
    """A beech board that leans to the reader, with paper tacked to it, on a block at the back."""
    wide, thick, deep = BOARD
    wood = material(color_texture=texture(BEECH, 2048, 1400), roughness=0.55, specular=0.6)
    edge = material("#b8976a", roughness=0.7)
    across, down = SHEET
    lift = lambda u, v: 0.0006 + 0.007 * sum(max(0, 1 - ((u - x) ** 2 * across ** 2 + (v - y) ** 2 * down ** 2) ** 0.5 / 0.07) ** 2
                                             for x, y in ((0, 1), (1, 1)))
    paper = heightfield(across, down, lift, width_segments=56, height_segments=40, position=(MIDDLE[0], thick / 2, MIDDLE[1]),
                        rotation=(-pi / 2, 0, 0), material=material(color_texture=sheet, roughness=0.9, specular=0.35))
    tack = [(0, 0.0032), (0.003, 0.003), (0.0048, 0.0018), (0.0052, 0)]
    return paper, group(
        cuboid(wide, thick, deep, radius=0.003, material=edge),
        plane(wide - 0.006, deep - 0.006, position=(0, thick / 2 + 0.0002, 0), rotation=(-pi / 2, 0, 0), material=wood),
        paper,
        [lathe(tack, segments=24, position=(MIDDLE[0] + x * (across / 2 - 0.014), thick / 2 + 0.0008, MIDDLE[1] + z * (down / 2 - 0.014)), material=of("steel"))
         for x, z in ((-1, -1), (1, -1), (-1, 0.84), (1, 0.84))],
        rule_and_tools(), rotation=(TILT, 0, 0))


def rule_and_tools():
    """A parallel rule on its two wires, a set square, a pencil and an eraser."""
    top, brass = BOARD[1] / 2, material("#c9a24e", metallic=1, roughness=0.3)
    ebony = material("#2a211b", roughness=0.4, clearcoat=0.6, clearcoat_roughness=0.1)
    wire = material("#57534b", metallic=0.6, roughness=0.5)
    clear = material((0.85, 0.42, 0.10, 0.34), alpha_mode="blend", roughness=0.12, specular=1)
    outline = shapes.polygon([(0, 0), (0, -150), (259, 0)])
    hole = shapes.polygon([(34, -30), (34, -92), (140, -30)])
    square = solids.extrude(paths.subtract(outline, hole), 2.4, bevel_size=0.5)
    pencil = [(0, 0), (0.0006, 0.001), (0.0011, 0.004), (0.0037, 0.022), (0.0037, 0.168), (0.0036, 0.172), (0, 0.173)]
    tip = [(r, y) for r, y in pencil if y < 0.03]
    return [
        group(cuboid(1.08, 0.006, 0.05, radius=0.001, position=(0, top + 0.0042, 0), material=material("#d7c39c", roughness=0.4, clearcoat=0.5, clearcoat_roughness=0.1)),
              cuboid(1.08, 0.0062, 0.007, radius=0.001, position=(0, top + 0.0042, -0.026), material=ebony),
              [cylinder(0.007, 0.004, position=(x, top + 0.0085, 0), material=brass) for x in (-0.5, 0.5)], position=(0, 0, 0.371)),
        [cylinder(0.0011, BOARD[2] - 0.03, position=(x, top + 0.004, 0), rotation=(pi / 2, 0, 0), material=wire) for x in (-0.557, 0.557)],
        model(square, scale=0.001, position=(-0.39, top + 0.0024, 0.268), rotation=(-pi / 2, pi / 2, 0), material=clear),
        group(lathe(pencil[3:], segments=6, material=material("#15161a", roughness=0.35, clearcoat=0.8)),
              lathe(tip, segments=24, material=material("#d2ab78", roughness=0.8)),
              lathe([(0, 0), (0.0006, 0.001), (0.0013, 0.0062)], segments=16, position=(0, -0.0001, 0), material=material("#26262a", metallic=0.6, roughness=0.4)),
              position=(0.528, top + 0.0045, 0.02), rotation=(pi / 2, 0, -2.95)),
        cuboid(0.052, 0.014, 0.022, radius=0.003, position=(-0.47, top + 0.007, -0.06), rotation=(0, 0.4, 0), material=material("#d9d4c8", roughness=0.95)),
    ]


JAW = 0.047                                     # from the mouth of the clamp's socket down to what it bites


def clamp(*held):
    """A cast clamp that bites the left edge of the board, screwed down on it from above, a socket on its back, and what stands in that."""
    bow = paths.subtract(shapes.xywh(-52, 0, 90, 71, corner_radius=8), shapes.xywh(-37, 14, 100, 43, corner_radius=4))
    thread = lathe([(0.0044 + 0.0009 * (step % 2), 0.0021 * step) for step in range(28)], segments=20, material=of("steel"))
    wing = paths.union(Path.circle(0, 0, 8), *(Path.ellipse(side * 13, -3, 9, 7) for side in (-1, 1)))
    return group(
        lathe([(0, -0.001), (0.0066, -0.001), (0.0066, 0), (0.0115, 0), (0.0125, -0.001), (0.0125, -0.013), (0.0155, -0.0165)], segments=32, material=of("black")),
        group(cut(bow, 21), position=(0.006, -0.016, 0)),
        group(lathe([(0, 0), (0.0105, 0), (0.0115, 0.001), (0.0115, 0.0035), (0.006, 0.0055), (0, 0.0055)], segments=32, material=of("steel")),
              group(thread, position=(0, 0.004, 0)), cut(wing, 5, "steel", position=(0, 0.066, 0), rotation=(0, pi / 2 - 0.35, 0)),
              position=(0.030, -JAW, 0)),
        group(*held, rotation=(0, CLAMP_TURN, 0)), position=CLAMP)


def strip(long: float, back: float):
    """So much of the edge of the board as a clamp needs to bite, where the rest of it is not shown."""
    return cuboid(0.1, 0.022, long, position=(CLAMP[0] + 0.02, CLAMP[1] - JAW - 0.011, CLAMP[2] + back), material=material("#b8976a", roughness=0.8))


def bracket(*held):
    """A steel plate on the wall, an arm out from it, and the same socket, turned another way than the clamp's."""
    back = WALL - BRACKET[2]
    return group(
        lathe([(0, -0.001), (0.0066, -0.001), (0.0066, 0), (0.0125, 0), (0.0135, -0.001), (0.0135, -0.045), (0.0125, -0.046), (0, -0.046)], segments=32, material=of("black")),
        cuboid(0.012, 0.024, -back, radius=0.002, position=(0, -0.023, back / 2), material=of("black")),
        cut(shapes.polygon([(0, 0), (-back * 1000 - 14, 0), (0, 70)]), 5, position=(0, -0.034, back), rotation=(0, -pi / 2, 0)),
        cuboid(0.07, 0.15, 0.006, radius=0.002, position=(0, -0.035, back + 0.003), material=of("steel")),
        [lathe([(0, 0.004), (0.004, 0.0036), (0.0062, 0.0015), (0.0066, 0)], segments=20, position=(x, y, back + 0.006), rotation=(pi / 2, 0, 0), material=of("steel"))
         for x in (-0.024, 0.024) for y in (0.028, -0.098)],
        group(*held, rotation=(0, BRACKET_TURN, 0)), position=BRACKET)


PLASTER = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cloud = 0.6 * noise(uv * vec2(9.0, 5.0)) + 0.4 * noise(uv * vec2(46.0, 27.0));
    return vec4(mix(params.dark.rgb, params.pale.rgb, cloud), 1.0);
}
""", dark="#7b776f", pale="#8f8b82")


def room(print_):
    """A wall with a blueprint pinned to it, and the bench under the board."""
    top = -0.092
    blue = material(color_texture=print_, roughness=0.95, specular=0.2)
    return [
        plane(5, 3, position=(0, 1, WALL), material=material(color_texture=texture(PLASTER, 1600, 960), roughness=0.95, specular=0.2)),
        cuboid(3.4, 0.05, 1.7, radius=0.004, position=(0, top - 0.025, 0.1), material=material("#4c4741", roughness=0.62)),
        cuboid(0.9, 0.13, 0.05, position=(0, top + 0.065, -0.28), material=material("#8a6f4a", roughness=0.8)),
        group(plane(0.5, 0.36, material=blue), [lathe([(0, 0.004), (0.004, 0.003), (0.0045, 0)], segments=16, position=(x, 0.17, 0), rotation=(pi / 2, 0, 0), material=of("steel"))
                                                for x in (-0.24, 0.24)], position=(0.17, 0.43, WALL + 0.004), rotation=(0, 0, 0.012)),
    ]
