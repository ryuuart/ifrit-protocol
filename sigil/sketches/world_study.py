"""Three forms on three plinths under one moving three-point rig, the words laid over the frame.

The forms are Python data: a vessel turned from a profile, a knot evaluated
from a function of two parameters and a regular solid. The world lights
them; the words are a page laid over the finished frame.

EDIT THESE FIRST
  PROFILE — the vessel's outline, radius and height from foot to lip.
  knot() — a point of the knot's surface.
  STATIONS — each form's caption and glaze.
"""

from math import cos, pi, radians, sin

from sigil import kit, sketch
from sigil.page import Element, Page, column, div, row, text
from sigil.compositor import solid, stack
from sigil.world import World, box, camera, dodecahedron, lathe, material, parametric, scene

INK, MUTED, RULE, PAPER = "#ebeee7", "#93a4aa", "#364550", "#141d25"
WIDTH, HEIGHT = 1200, 820

PROFILE = [(0, -0.64), (0.40, -0.64), (0.45, -0.52), (0.52, -0.15), (0.42, 0.24), (0.24, 0.54),
           (0.25, 0.70), (0.19, 0.70), (0.18, 0.54)]


def knot(u: float, v: float) -> tuple[float, float, float]:
    """A tube wound three times round a ring: a fraction along the knot and a fraction round its section."""
    along, section = u * 2 * pi, v * 2 * pi
    radius = 1.16 + 0.35 * cos(3 * along) + 0.13 * cos(section)
    return (radius * cos(2 * along), 0.44 * sin(3 * along) - 0.13 * sin(section), radius * sin(2 * along))


# One station each: its number, the form's name, the call that made it and its glaze.
STATIONS = (
    ("01", "Turned profile", "lathe(PROFILE)", "#87b9ad"),
    ("02", "Parametric knot", "parametric(knot)", "#dfa573"),
    ("03", "Twelve faces", "dodecahedron(0.52)", "#bdcbd8"),
)


def caption(number: str, title: str, call: str, detail: str, color: str) -> Element:
    return column(
        div(height=1, background=RULE),
        row(
            text(number, font_size=12, color=color),
            column(text(title, font_size=19, color=INK), text(call, font_size=13, color=MUTED),
                   text(detail, font_size=12, color=MUTED), gap=6),
            gap=20,
        ),
        gap=12, width=352,
    )


def words(details: list[str]) -> Element:
    return column(
        column(
            text("WORLD STUDY  /  01", font_size=12, color=MUTED),
            text("One rig. Three forms.", font_size=38, color=INK),
            text("Python describes each shape; the world lights it.", font_size=15, color=MUTED),
            gap=10,
        ),
        div(flex_grow=1),
        row((caption(*station[:3], detail, station[3]) for station, detail in zip(STATIONS, details)), gap=24),
        column(
            text("WORLD FRAME / DEVICE", font_size=12, color=MUTED),
            text("Three glazes share roughness 0.45 under a three-point rig of suns.", font_size=12, color=MUTED),
            gap=10,
        ),
        width=WIDTH, height=HEIGHT, padding=(36, 48), gap=30, font_family=kit.SANS,
    )


@sketch(size=(WIDTH, HEIGHT), capture_at=1.0)
class WorldStudy:
    def setup(self):
        self.world = World(WIDTH, HEIGHT)
        self.page = Page(WIDTH, HEIGHT)
        glazes = [station[3] for station in STATIONS]
        # The forms are made once; each frame only turns them.
        self.forms = (
            lathe(PROFILE, segments=64, material=material(glazes[0], roughness=0.45, double_sided=True)),
            parametric(knot, width_segments=180, height_segments=22,
                       material=material(glazes[1], roughness=0.45, double_sided=True)),
            dodecahedron(0.52, material=material(glazes[2], roughness=0.45)),
        )
        # How each form stands on its plinth: its scale and the height of its centre.
        self.stands = ((1.0, 0.0), (0.42, -0.36), (1.0, -0.24))
        self.details = [f"{len(form.mesh.measures[0]):,} points · {len(form.mesh.measures[3]) // 3:,} triangles"
                        for form in self.forms]

    def draw(self):
        time = self.context.clock.time
        things = []
        for index, (x, form, (size, height)) in enumerate(zip((-2.05, 0.0, 2.05), self.forms, self.stands)):
            things.append(form.replace(position=(x, height, 0), rotation=(0, radians(time * 14), 0), scale=size,
                                       key=f"form-{index}"))
            things.append(box(1.6, 0.18, 1.36, position=(x, -0.74, 0), key=f"plinth-{index}",
                              material=material("#283642", roughness=0.9)))
        self.world.render(scene(
            things,
            kit.three_point(radians(-35 + time * 8), radians(38), shadows=True),
            camera((0, 1.75, 5.1), (0, -0.09, 0), fov=radians(46.6)),
            ambient_intensity=40,
        ))
        self.page.render(words(self.details))
        return stack(solid(PAPER), self.world, self.page)
