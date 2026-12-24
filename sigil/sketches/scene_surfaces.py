"""One kind of drawing worn by three kinds of surface in a lit room: flat cards, a curved panel and a ribbon.

Three screens stand on an arc over a bowed strip of cells. Each of the four
is a tree of elements that moves with the clock, worn by a surface no light
reaches, so it shows exactly the colours it is painted in. The tape that
loops round them wears one more tree six times over and is lit, since it is
print and not a display. The shelf before them wears nothing and shows what
the lamps do. The camera goes round it all once in forty seconds.

A display throws no shadow on the room it lights, and a scene has no word
for a body that casts none. So the room is one world and the screens
another, laid over it through a third, a matte that is white where a screen
is seen and black where the shelf, the tape or the floor stands before it.

EDIT THESE FIRST
  SPREAD — how many degrees of the arc lie between one card and the next.
  REPEATS — how many times the tape's card is printed along its length.
  STATIONS — what the tape goes through, evenly dealt round the middle, each a radius and a height.
"""

from dataclasses import replace
from math import cos, radians, sin, tau

from sigil import curves, kit, sketch, solids
from sigil.compositor import stack
from sigil.elements import Tree, box, row, rule, text
from sigil.fills import tile
from sigil.masks import mask
from sigil.world import World, curved_plane, group, lumens, material, model, plane, point_light, scene, texture

ARC, SPREAD = 300, 52  # The radius the cards and the strip are bowed to, and the degrees between two cards.
REPEATS = 6
STATIONS = [(360, -116), (230, -180)] * 3  # By turns far out and high, and close in and low.
EXTENT = 300  # How far across the set is lit: the lamps, the floor and its depth are stated in it.

STEP = tau / len(STATIONS)
# What a camera set for a level of 9.7 stops divides the light by, given back: a light that delivers 1 then shows a
# white matte surface at one part in pi of white.
EXPOSURE = 1.2 * 2 ** 9.7
LOOP = curves.curve([(radius * cos(STEP * index), height, radius * sin(STEP * index))
                     for index, (radius, height) in enumerate(STATIONS)], closed=True)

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


def light(bearing: float, elevation: float, strength: float, **options):
    """A lamp that delivers ``strength`` at the middle of the scene from ``bearing`` degrees round it."""
    distance, around, raised = 2.2 * EXTENT, radians(bearing), radians(elevation)
    return point_light((distance * cos(raised) * sin(around), distance * sin(raised),
                        distance * cos(raised) * cos(around)),
                       intensity=lumens(strength, distance), **options)


def three_lamps(bearing: float, elevation: float, key: float, fill: float, back: float):
    """A key, a fill a quarter turn from it and lower, and a light from behind and higher.

    They are lamps and not the suns of ``kit.three_point``, so that the
    floor is lit in a pool under the key and darkens away from it.
    """
    return [light(bearing, elevation, key, shadows=True),
            light(bearing + 90, 0.4 * elevation, fill), light(bearing + 180, 1.6 * elevation, back)]


def screen(tree: Tree):
    """What a display is made of: its own light, seen from both sides."""
    return material(color_texture=tree, unlit=True, double_sided=True)


def silhouettes(things: list, color: str):
    """The same bodies, each filled flat with one colour."""
    return [replace(thing, material=material(color, unlit=True, double_sided=True)) for thing in things]


@sketch(size=(960, 620), capture_at=1.35, tags=("Geometry/Meshes",))
class SceneSurfaces:
    def setup(self):
        self.room, self.screens, self.matte = (World(*self.context.size) for _ in range(3))
        self.cards = [Tree(320, 214, stylesheet=STYLESHEET) for _ in SCREENS]
        self.strip = Tree(1024, 128, stylesheet=STYLESHEET)
        self.tape = Tree(512, 160, stylesheet=STYLESHEET)
        printed = texture(tile(self.tape), REPEATS * self.tape.width, self.tape.height)  # Side by side along the loop.
        bearings = [radians(SPREAD * (index - 1)) for index in range(len(SCREENS))]
        # The console is built facing the viewer and turned to where the camera starts.
        turned = (0, radians(90), 0)
        self.displays = group(
            [plane(210, 140, position=(ARC * sin(bearing), 78, ARC * cos(bearing) - ARC), material=screen(card))
             for bearing, card in zip(bearings, self.cards)],
            curved_plane(560, 76, 560 / ARC, position=(0, -40, 0), material=screen(self.strip)),
            rotation=turned,
        )
        self.bodies = [
            *group(model(solids.superellipsoid((330, 9, 74), 6), position=(0, -96, 96),
                         material=material((0.42, 0.45, 0.53), roughness=0.3)), rotation=turned),
            model(curves.ribbon(LOOP, 46, roll="-90deg"),
                  material=material(color_texture=printed, roughness=0.4, double_sided=True)),
            plane(4.2 * EXTENT, 4.2 * EXTENT, position=(0, -0.92 * EXTENT, 0), rotation=(radians(-90), 0, 0),
                  material=material((0.18, 0.18, 0.19))),
        ]
        self.silhouettes = silhouettes(self.displays, "white") + silhouettes(self.bodies, "black")
        self.lamps = three_lamps(-22, 26, key=2.2, fill=0.75, back=1.2)

    def draw(self):
        time = self.context.clock.time
        for card, (content, accent) in zip(self.cards, SCREENS):
            card.render(content(time, accent))
        self.strip.render(strip(time))
        self.tape.render(tape(time))
        camera = kit.orbit_camera(time, 1020, 345, period=-40, azimuth="90deg", fov=radians(40))
        self.room.render(scene(self.bodies, self.lamps, camera, background=(0.025, 0.028, 0.038),
                               ambient_intensity=0.06, exposure=EXPOSURE, tonemap="reinhard-luminance"))
        self.screens.render(scene(self.displays, camera, background=None))
        self.matte.render(scene(self.silhouettes, camera, background="black"))
        return stack(self.room, mask(self.screens, self.matte, mode="luminance"))
