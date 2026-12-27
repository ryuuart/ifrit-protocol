"""One kind of drawing worn by three kinds of surface in a studio: flat cards, a curved panel and a ribbon.

Three screens stand on an arc over a bowed strip of cells, and are carried
by it. Each of the four is a film lit from within, held in a dark rim: a
tree of elements that moves with the clock, worn by a surface no light
reaches, so it shows exactly the colours it is painted in, from the front
and, the other way round, from behind, and it casts a shadow as anything
does. The tape that loops round them wears one more tree six times over and
is lit, since it is print and not a display; it lies on the floor at three
places and rises between them. The shelf before them is black lacquer and
wears nothing. It shows what the panels of the studio are, bright shapes
with an edge, and not the screens beside it, for a surface here mirrors
what is round the scene and no body in it. The camera goes round it all
once in forty seconds.

EDIT THESE FIRST
  SPREAD — how many degrees of the arc lie between one card and the next.
  REPEATS — how many times the tape's card is printed along its length.
  STATIONS — what the tape goes through, evenly dealt round the middle, each a radius and a height.
  PANELS — what lights the set and is mirrored in it, each a shape of light said once.
"""

from math import cos, degrees, radians, sin, tau

from sigil import Path, curves, kit, sketch, solids
from sigil.elements import Tree, box, row, rule, text
from sigil.fills import tile
from sigil.kit import LightPanel
from sigil.world import World, curved_plane, cylinder, group, lathe, material, model, plane, texture

ARC, SPREAD = 300, 52  # The radius the cards and the strip are bowed to, and the degrees between two cards.
REPEATS = 6
STATIONS = [(360, -116), (230, -188)] * 3  # By turns far out and high, and close in and lying on the floor.
FLOOR = -190  # How high the floor lies.
GROUND = "#77787a"  # The paper the set stands on, which is its floor and goes up behind it.
# Where each panel stands round the set, whose screens face 90 degrees, and how high; how far off it is and how large, in
# EXTENTs; and how many lux it brings. The camera goes all the way round and looks down on the shelf, so a ring of strips
# hangs where the shelf throws that look back up: from every side it shows some of them, and the dark between.
PANELS = {
    "Key": LightPanel("52deg", "56deg", 6, 2.6, 2.6, "#fffaf3", 2400, shadows=True),
    **{f"Strip {bearing}": LightPanel(f"{bearing}deg", "26deg", 6, 1.2, 3.4, "#eef3ff", 250)
       for bearing in range(0, 360, 36)},
}
DARK = "#15161a"  # What carries and frames the displays.
EXTENT = 300  # How far the set comes from its middle.

STEP = tau / len(STATIONS)
# It runs to the right as it is seen from outside, so the print on it is read from there, its top toward the middle.
LOOP = curves.curve([(radius * cos(STEP * index), height, -radius * sin(STEP * index))
                     for index, (radius, height) in enumerate(STATIONS)], closed=True, upright=True)

STYLESHEET = [
    rule(":root", font_family="Helvetica"),
    rule(".screen", height="100%", padding=16, gap=10),
    rule(".heading", font_size=22, color="#bfd4ef"),
    rule(".note", font_size=19, color="#7e93b4"),
    rule(".display", font_size=46, color="#f2ebdc"),
    rule(".caption", font_size=20, color="#9eb8d9"),
]


def wave(turn: float) -> float:
    """A sine from 0 to 1."""
    return 0.5 + 0.5 * sin(turn)


def dimmed(color: tuple, light: float) -> tuple:
    return tuple(light * channel for channel in color)


def levels(time: float, accent: tuple):
    """Nine bars whose heights ride one wave."""
    return box(
        text("LEVELS", classes="heading"),
        row((box(width=14, height=18 + 62 * wave(2.1 * time + 0.55 * bar), background=accent) for bar in range(9)),
            height=92, gap=7, align_items="flex-end"),
        classes="screen", background="#12171f", gap=8,
    )


def trace(time: float, accent: tuple):
    """Fourteen cells that stand still while a light travels along them."""
    return box(
        text("TRACE", classes="heading"),
        row((box(flex_grow=1, background=dimmed(accent, 0.16 + 0.84 * (1 - (0.45 * time + cell / 14) % 1) ** 3))
             for cell in range(14)), height=44, gap=5),
        text("one wave, fourteen cells", classes="note"),
        classes="screen", background="#0f141c",
    )


def dial(time: float, accent: tuple):
    """A needle on a rail over a block that is as tall as the needle is far along."""
    reading = wave(1.15 * time)
    return box(
        text("DIAL", classes="heading"),
        box(box(position="absolute", left=6 + 150 * reading, width=10, height=26, background=accent),
            position="relative", height=26, background="#242938"),
        box(height=12 + 46 * reading, background=dimmed(accent, 0.35)),
        classes="screen", background="#14121f",
    )


def strip(time: float):
    """Twenty-six cells in a row, for the curve to be read by."""
    lit = [0.12 + 0.88 * wave(1.4 * time - 0.34 * cell) ** 4 for cell in range(26)]
    return row((box(flex_grow=1, background=dimmed((0.30, 0.95, 0.70), light)) for light in lit),
               classes="screen", background="#0d121a", padding=12, gap=6)


def tape(time: float):
    """The card on the tape: type that stands still over three marks that swing."""
    return box(
        text("WOVEN", classes="display"), text("a scene, sampled", classes="caption"),
        row((box(width=46 + 34 * wave(1.7 * time + 0.7 * mark), height=6, background="#eb8c40") for mark in range(3)),
            position="absolute", left=16, top=128, gap=10),
        classes="screen", background="#1f2430", padding=14, gap=6,
    )


SCREENS = [(levels, (0.30, 0.82, 1.00)), (trace, (1.00, 0.62, 0.24)), (dial, (0.70, 0.52, 1.00))]


def screen(tree: Tree):
    """What a display is made of: its own light, seen from both sides."""
    return material(color_texture=tree, unlit=True, double_sided=True)


def tube(x: float, bottom: float, top: float, z: float, radius: float = 3):
    """A dark tube that stands from one height to another."""
    return cylinder(radius, top - bottom, position=(x, (top + bottom) / 2, z), material=material(DARK, roughness=0.35))


def leg(x: float, top: float, z: float, radius: float = 3):
    """A tube that stands on the floor by a flat round foot."""
    return [tube(x, FLOOR, top, z, radius), tube(x, FLOOR, FLOOR + 3, z, 4 * radius)]


def rim(line: list[tuple[float, float]], y: float, height: float):
    """The dark frame round a display ``height`` high that goes across and back along a line: two rails and two ends."""
    rails = Path.polygons([[(-2, top), (2, top), (2, top + 4), (-2, top + 4)] for top in (-height / 2 - 4, height / 2)])
    return [
        model(curves.sweep(curves.curve([(x, y, z) for x, z in line]), rails),
              material=material(DARK, roughness=0.7)),
        [tube(x, y - height / 2 - 4, y + height / 2 + 4, z, 2.5) for x, z in (line[0], line[-1])],
    ]


def bowed(bearing: float) -> tuple[float, float]:
    """How far across and how far back the arc is, some degrees round from its middle."""
    return ARC * sin(radians(bearing)), ARC * cos(radians(bearing)) - ARC


def paper():
    """The ground: level under the set, and turned up all round it into a wall, with no edge anywhere."""
    turn = [(900 + 600 * sin(radians(angle)), FLOOR + 600 * (1 - cos(radians(angle)))) for angle in range(0, 91, 3)]
    return lathe([(0, FLOOR), *turn, (1500, 900)], segments=128, cast_shadow=False,
                 material=material(GROUND, roughness=1, specular=0, double_sided=True))


@sketch(size=(960, 620), capture_at=1.35, tags=("Geometry/Meshes",))
class SceneSurfaces:
    def setup(self):
        self.world = World(*self.context.size)
        self.cards = [Tree(320, 214, stylesheet=STYLESHEET) for _ in SCREENS]
        self.strip = Tree(1024, 128, stylesheet=STYLESHEET)
        self.tape = Tree(512, 160, stylesheet=STYLESHEET)
        printed = texture(tile(self.tape), REPEATS * self.tape.width, self.tape.height)  # Side by side along the loop.
        places = [bowed(SPREAD * (index - 1)) for index in range(len(SCREENS))]
        # The console is built facing the viewer and turned to where the camera starts.
        self.bodies = [
            *group(
                [plane(210, 140, position=(x, 78, z), material=screen(card)) for (x, z), card in zip(places, self.cards)],
                [rim([(x - 105, z), (x + 105, z)], 78, 140) for x, z in places],
                curved_plane(560, 76, 560 / ARC, position=(0, -40, 0), material=screen(self.strip)),
                rim([bowed(degrees(280 / ARC) * step / 12) for step in range(-12, 13)], -40, 76),
                [tube(x, -3, 9, z) for x, z in places],  # From the strip up to a card.
                [leg(x, -77, z) for x, z in map(bowed, (-35, 35))],
                model(solids.superellipsoid((330, 9, 74), 6), position=(0, -96, 96),
                      material=material("#08080a", roughness=0.05)),
                [leg(x, -98, 96, 5) for x in (-110, 110)],
                rotation=(0, radians(90), 0),
            ),
            model(curves.ribbon(LOOP, 46, roll="-90deg", segments=40),
                  material=material(color_texture=printed, roughness=0.4, double_sided=True)),
            paper(),
        ]

    def draw(self):
        time = self.context.clock.time
        for card, (content, accent) in zip(self.cards, SCREENS):
            card.render(content(time, accent))
        self.strip.render(strip(time))
        self.tape.render(tape(time))
        camera = kit.orbit_camera(time, 1020, 345, period=-40, azimuth="90deg", fov=radians(40))
        self.world.render(kit.studio(self.bodies, camera, panels=PANELS, reach=EXTENT, ground=GROUND))
        return self.world
