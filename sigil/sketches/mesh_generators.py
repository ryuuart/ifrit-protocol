"""Six ways to make a mesh, under one camera: a star, a ring, a vase, a slab, a tube and the panels along it.

On the left are bodies made from an outline, a profile and numbers: a
star pushed into a solid, a ring, a vase turned on a lathe, and the broad
slab of a superellipsoid, on which the way the light falls is read. On
the right one closed curve is used three times: a tube is swept along it,
panels lean out from its frames, and it is drawn as a line in the picture
the camera takes. The panels are one sheet at many places, lit by
nothing, so the colours they run through are their own. Nothing moves.

EDIT THESE FIRST
  EYE — where all of it is seen from.
  VASE — the silhouette that is turned, a radius and a height a step.
  LEAN — how far a panel lies back: at 0 it faces to the side of the curve, at large values up from it.
  PANELS — how many stand along the curve.
"""

from math import asin, atan2, cos, hypot, pi, radians, sin, tau

from sigil import curves, shapes, sketch, solids
from sigil.color import mix
from sigil.elements import box, canvas, image, rule, text
from sigil.world import World, camera, directional_light, group, instances, material, model, plane, scene, torus

WIDTH, HEIGHT = 1400, 500
EYE = camera((0, 520, 1000), fov=radians(34))
LEFT, RIGHT = -400, 470
GROUND = (0.04, 0.04, 0.062)

STAR = shapes.star(radius=95, inner_radius=44 / 95, y=95 * (1 - cos(pi / 5)) / 2)  # As far above the middle as below it.
VASE = [(46 + 34 * sin(3.1 * t + 0.4) + 18 * sin(8 * t), 240 * (t - 0.5)) for t in (step / 24 for step in range(25))]
KNOT = curves.curve([(RIGHT + 250 * cos(turn), 105 * sin(3 * turn), 250 * sin(turn))
                     for turn in (tau * step / 10 for step in range(10))], closed=True)
LEAN, PANELS = 1.2, 13

STYLESHEET = [
    rule(":root", background=GROUND, color=(0.93, 0.916, 0.878), font_family="Helvetica", font_size=15),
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
        color.append(mix(GROUND, tint, 0.85, space="srgb"))
    return instances(plane(96, 64, material=material(unlit=True, double_sided=True)), at, rotation=rotate, color=color)


def bodies():
    """Everything the camera sees."""
    steel = material((0.72, 0.75, 0.82), roughness=0.3)
    copper = material((0.85, 0.55, 0.3), roughness=0.3)
    return scene(
        model(solids.superellipsoid((420, 26, 200), 6), position=(LEFT, -150, 0),
              material=material((0.3, 0.32, 0.4), roughness=0.5)),
        # Each is leaned to one side and then, as a group of one, turned to face up and aside.
        group(model(solids.extrude(STAR, 40), rotation=(0, 0, radians(8)), material=steel),
              position=(LEFT - 290, 60, 0), rotation=(radians(-18), radians(38), 0)),
        group(torus(110, 40, rotation=(0, 0, radians(14)), material=copper),
              position=(LEFT + 20, 40, -60), rotation=(radians(-32), 0, 0)),
        model(solids.lathe(VASE), position=(LEFT + 310, 30, -30), material=material((0.35, 0.8, 0.6), roughness=0.3)),
        model(curves.tube(KNOT, 9), material=material((0.6, 0.68, 0.8), roughness=0.35)),
        panels(),
        directional_light((-0.55, -0.7, -0.45), color=(1, 0.96, 0.9), intensity=2.9),
        directional_light((0.7, -0.2, -0.3), color=(0.4, 0.55, 0.9), intensity=1.3),
        EYE, ambient_intensity=0.3, ambient_color=(0.8, 0.8, 1), exposure=998, tonemap="neutral",
    )


def line(graphics):
    """The curve itself, drawn over the bodies where the camera sees it."""
    graphics.no_fill()
    graphics.stroke((1, 1, 1, 0.35))
    graphics.stroke_width(1.2)
    graphics.path(curves.project(KNOT, EYE, WIDTH, HEIGHT))


def note(left, heading, words):
    return box(text(heading, classes="heading"), text(words), classes="note", position="absolute", left=left, top=590)


@sketch(size=(WIDTH, 690), tags=("Geometry/Meshes",))
class MeshGenerators:
    def setup(self):
        world = World(WIDTH, HEIGHT)
        world.render(bodies())
        return box(
            text("Six ways to make a mesh", classes="title", position="absolute", left=42, top=28),
            box(image(world), canvas(line, position="absolute", inset=0), position="absolute", left=0, top=82),
            note(42, "Outline, profile and solid",
                 "Extruded star · torus · revolved vase. A superellipsoid forms the broad pedestal."),
            note(794, "One curve, two constructions",
                 "A circular profile sweeps the tube. Instanced quads follow the same curve’s frames."),
            stylesheet=STYLESHEET,
        )
