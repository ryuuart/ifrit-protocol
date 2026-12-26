"""Six ways to make a mesh, under one camera: a star, a ring, a vase, a slab, a tube and the panels along it.

On the left are bodies made from an outline, a profile and numbers: a
star pushed into a solid, a ring, a vase turned on a lathe, and the broad
slab of a superellipsoid, on which they stand and the way the light falls
is read. On the right one closed curve is used three times: a tube is
swept along it, panels lean out from its frames, and it is drawn as a red
line in the picture the camera takes. The panels are one sheet at many
places, lit by nothing, so the colours they run through are their own.

All of it is in one studio, over one ground. The curve hangs free, and a
small lamp overhead throws its shadow, by which it is seen to be a round
that rises and falls three times. Nothing moves.

EDIT THESE FIRST
  EYE — where all of it is seen from.
  VASE — the silhouette that is turned, a radius and a height a step.
  LEAN — how far a panel lies back: at 0 it faces to the side of the curve, at large values up from it.
  PANELS — how many stand along the curve.
  LIGHTS — where each light stands in the studio, how large it is and how many lux it brings: a small one throws a hard shadow.
"""

from math import asin, atan2, cos, hypot, pi, radians, sin, tau

from sigil import curves, kit, shapes, sketch, solids
from sigil.color import mix
from sigil.elements import box, canvas, image, rule, text
from sigil.kit import LightPanel
from sigil.world import World, camera, group, instances, material, model, plane, torus

WIDTH, HEIGHT = 1400, 690
EYE = camera((0, 520, 1000), (0, -72, 0), fov="45.8deg")
LEFT, RIGHT = -400, 470
FLOOR, TOP = -176, -124  # how high the ground lies, and the top of the slab on it
GROUND, INK = kit.PALETTE.cell, kit.PALETTE.figure

STAR = shapes.star(radius=95, inner_radius=44 / 95, y=95 * (1 - cos(pi / 5)) / 2)  # as far above the middle as below
VASE = [(46 + 34 * sin(3.1 * t + 0.4) + 18 * sin(8 * t), 240 * (t - 0.5)) for t in (step / 24 for step in range(25))]
KNOT = curves.curve([(RIGHT + 250 * cos(turn), 105 * sin(3 * turn), 250 * sin(turn))
                     for turn in (tau * step / 10 for step in range(10))], closed=True)
LEAN, PANELS = 1.2, 13

# Distances and sizes are as many times 760 units, as far as the bodies reach. What casts a shadow stands near, for a shadow is
# found in a picture taken from the lamp, in which bodies that are far off are few points across. What casts none stands far
# off and lights the ground as far as it is seen.
LIGHTS = {
    "Key": LightPanel("-42deg", "34deg", 8, 2.2, 3.4, "#fff9f1", 2400, shadows=True),
    "Strip": LightPanel("62deg", "12deg", 9, 0.75, 7.5, "#eef3ff", 700),
    "Rim": LightPanel("-160deg", "48deg", 18, 1.8, 12, "#ffffff", 700),
    "Over": LightPanel("162deg", "65deg", 3.2, 0.7, 0.4, "#f6f8ff", 1400, shadows=True),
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
    return instances(plane(96, 64, material=material(unlit=True, double_sided=True)), at, rotation=rotate, color=color)


def bodies():
    """Everything the camera sees."""
    steel = material((0.72, 0.75, 0.82), metallic=1, roughness=0.3)
    copper = material((0.85, 0.55, 0.3), metallic=1, roughness=0.3)
    return kit.studio(
        model(solids.superellipsoid((420, 26, 200), 6), position=(LEFT, FLOOR + 26, 0),
              material=material((0.3, 0.32, 0.4), roughness=0.5)),
        # It leans back on the ring, its feet before it, and so far that its face mirrors the edge of the key and not the ground.
        model(solids.extrude(STAR, 40), position=(LEFT - 181, TOP + 85, 92), rotation=(radians(-28), radians(9), 0),
              material=steel),
        torus(110, 40, position=(LEFT - 205, TOP + 40, -60), material=copper),
        model(solids.lathe(VASE), position=(LEFT + 230, TOP + 120, -20),
              material=material((0.35, 0.8, 0.6), roughness=0.3, double_sided=True)),
        model(curves.tube(KNOT, 9), material=material((0.6, 0.68, 0.8), roughness=0.35)),
        panels(),
        EYE, panels=LIGHTS, reach=760, target=(0, FLOOR, 0), floor=FLOOR,
    )


def line(graphics):
    """The curve itself, drawn over the bodies where the camera sees it."""
    graphics.no_fill()
    graphics.stroke(kit.PALETTE.warm)
    graphics.stroke_width(1.2)
    graphics.path(curves.project(KNOT, EYE, WIDTH, HEIGHT))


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
