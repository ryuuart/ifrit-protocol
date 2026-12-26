"""Six ways to make a mesh, under one camera: a star, a ring, a vase, a slab, a tube and the panels along it.

On the left are bodies made from an outline, a profile and numbers: a
star pushed into a solid, a ring, a vase turned on a lathe, and the broad
slab of a superellipsoid, on which they stand and the way the light falls
is read. On the right one closed curve is used three times: a tube is
swept along most of it, the rest is drawn as a red line in the picture the
camera takes, and panels lean out from its frames all the way round. The
panels are one sheet at many places, matt and lit from the left, so the
way each one faces is seen in how light it is.

All of it is in one studio, over one ground. One light leads, high at the
left, and throws the only shadows. The curve hangs free, and it is by its
shadow that it is seen to be a round that rises and falls three times.
Nothing moves.

EDIT THESE FIRST
  EYE — where all of it is seen from.
  SIDE — the silhouette of the vase, a radius and a height a step; a lip and an inside are made to it.
  LEAN — how far a panel lies back: at 0 it faces to the side of the curve, at large values up from it.
  PANELS — how many stand along the curve.
  SWEPT — how far along the curve the tube goes; the red line is the rest.
  LIGHTS — where each light stands in the studio, how large it is and how many lux it brings: a small Key throws a hard shadow.
"""

from math import asin, atan, atan2, cos, hypot, pi, radians, sin, tau

from sigil import curves, kit, shapes, sketch, solids
from sigil.color import mix
from sigil.elements import box, canvas, image, rule, text
from sigil.kit import LightPanel
from sigil.world import World, camera, directional_light, group, instances, material, model, plane, torus

WIDTH, HEIGHT = 1400, 690
EYE = camera((0, 640, 930), (0, -72, 0), fov="45.8deg")
LEFT, RIGHT = -400, 470
FLOOR, TOP = -176, -124  # how high the ground lies, and the top of the slab on it
REACH, MIDDLE = 760, (0, FLOOR, 0)  # how far the bodies come from the middle of the studio, and where that is
GROUND, INK = kit.PALETTE.cell, kit.PALETTE.figure

STAR = shapes.star(radius=95, inner_radius=44 / 95, y=95 * (1 - cos(pi / 5)) / 2)  # as far above the middle as below
SIDE = [(46 + 34 * sin(3.1 * t + 0.4) + 18 * sin(8 * t), 240 * (t - 0.5)) for t in (step / 24 for step in range(25))]
WALL = 10  # how thick the vase is
LIP = [(SIDE[-1][0] - WALL / 2 * (1 - cos(turn)), SIDE[-1][1] + WALL / 2 * sin(turn))
       for turn in (pi * step / 8 for step in range(1, 8))]
VASE = [(0, SIDE[0][1]), *SIDE, *LIP, *((radius - WALL, height) for radius, height in SIDE[:0:-1]), (0, SIDE[1][1])]
KNOT = curves.curve([(RIGHT + 250 * cos(turn), 105 * sin(3 * turn), 250 * sin(turn))
                     for turn in (tau * step / 10 for step in range(10))], closed=True)
LEAN, PANELS, SWEPT = 1.2, 13, "72%"

# Distances and sizes are as many times REACH. The panels are far off, so a body at the side of
# the scene mirrors each where its lamp lights it from, and the ground is lit as far as it is seen.
LIGHTS = {
    "Key": LightPanel("-70deg", "62deg", 18, 2.4, 1.8, "#fffaf2", 2400, shadows=True),
    "Window": LightPanel("-42deg", "34deg", 24, 6.6, 10.2, "#fff9f1", 1300),
    "Strip": LightPanel("62deg", "12deg", 9, 0.75, 7.5, "#eef3ff", 700),
    "Rim": LightPanel("-160deg", "48deg", 18, 1.8, 12, "#ffffff", 700),
    "Fill": LightPanel("28deg", "24deg", 20, 16, 11, "#fff5ea", 260),
}

STYLESHEET = [
    rule(":root", background=GROUND, color=INK, font_family="Helvetica", font_size=15),
    rule(".title", font_family="'SF Pro', system-ui", font_size=32, letter_spacing=-0.4),
    rule(".heading", font_family="Menlo, monospace", font_size=20, letter_spacing=1.4),
    rule(".note", gap=8),
]


def panels():
    """One sheet at places round the curve, level across and facing between each frame's side and its up.

    They are solid, so the tube is hidden where a panel stands before it
    and cuts through where it does not. The curve is closed, so the last
    stands where it begins, and none is set there twice.
    """
    at, rotate, color = [], [], []
    for step in range(PANELS):
        share = (step + 1) / PANELS
        place = curves.on_curve(KNOT, share * KNOT.length())
        x, y, z = (side + LEAN * up for side, up in zip(place.right, place.up))
        tint = (0.86 * (0.35 + 0.6 * share), 0.87 * (0.9 - 0.5 * share), 0.92)
        at.append(place.position)
        rotate.append((-asin(y / hypot(x, y, z)), atan2(x, z), 0))
        color.append(mix((0.04, 0.04, 0.062), tint, 0.85, space="srgb"))
    matt = material(roughness=1, specular=0, double_sided=True)
    return instances(plane(96, 64, material=matt), at, rotation=rotate, color=color)


def lamps():
    """The lamp of every panel, with light from as far off as the sun's for the Key's.

    It comes from where the Key is mirrored and is as wide, and as bright
    in one place as in another. Its shadows are found in a picture that
    fits the scene, so they are as fine on the slab as under the curve.
    """
    key = LIGHTS["Key"]
    others = {name: panel for name, panel in LIGHTS.items() if panel is not key}
    return [
        *kit.studio_lamps(others, reach=REACH, target=MIDDLE),
        directional_light([-part for part in key.direction], color=key.color, intensity=key.illuminance,
                          angular_size=2 * atan(key.width / 2 / key.distance), shadows=key.shadows),
    ]


def bodies():
    """Everything the camera sees."""
    steel = material((0.72, 0.75, 0.82), metallic=1, roughness=0.06)
    copper = material((0.85, 0.55, 0.3), metallic=1, roughness=0.13)
    return kit.studio(
        model(solids.superellipsoid((420, 26, 200), 6), position=(LEFT, FLOOR + 26, 0),
              material=material((0.4, 0.43, 0.52), roughness=0.5)),
        # It stands on two feet and leans an arm on the ring, turned so that its face mirrors one side of the Window.
        model(solids.extrude(STAR, 40, bevel_size=7, bevel_segments=1), position=(LEFT - 240, TOP + 77.9, 65.4),
              rotation=(radians(-35), radians(1.8), 0), material=steel),
        torus(110, 40, position=(LEFT - 90, TOP + 40, -60), material=copper),
        model(solids.lathe(VASE), position=(LEFT + 195, TOP + 120, -20),
              material=material((0.35, 0.8, 0.6), roughness=0.2)),
        model(curves.tube(KNOT, 9, end=SWEPT), material=material((0.6, 0.68, 0.8), roughness=0.35)),
        panels(),
        EYE, panels=LIGHTS, lamps=lamps(), reach=REACH, target=MIDDLE, floor=FLOOR,
    )


def line(graphics):
    """The curve itself, from where the tube ends to where it begins, drawn where the camera sees it."""
    rest = curves.curve(place.position for place in curves.along(KNOT, 41, start=SWEPT))
    graphics.no_fill()
    graphics.stroke(kit.PALETTE.warm)
    graphics.stroke_width(1.4)
    graphics.path(curves.project(rest, EYE, WIDTH, HEIGHT))


def note(left, heading, words):
    return box(text(heading, classes="heading"), text(words), classes="note", position="absolute", left=left, top=606)


@sketch(size=(WIDTH, HEIGHT), tags=("Geometry/Meshes",))
class MeshGenerators:
    def setup(self):
        world = World(WIDTH, HEIGHT)
        world.render(bodies())
        return box(
            image(world, position="absolute", inset=0),
            canvas(line, position="absolute", inset=0),
            text("Six ways to make a mesh", classes="title", position="absolute", left=42, top=28),
            note(42, "Outline, profile and solid",
                 "Extruded star · torus · revolved vase. A superellipsoid forms the broad pedestal."),
            note(794, "One curve, two constructions",
                 "A circular profile sweeps the tube. Instanced quads follow the same curve’s frames."),
            stylesheet=STYLESHEET,
        )
