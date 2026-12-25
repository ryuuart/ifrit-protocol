"""The Library of Babel seen along one of its rows of hexagons, over the open notebook of whoever walks it.

The rooms are what the tale counts out and nothing else: six sides, of which
four are walls of books and two stand open to the next room; five shelves a
wall and thirty-two books a shelf; a railed well in the middle, through which
the floors above and below go on; two round lamps hung crosswise; a spiral
stair. Oak, brass, calf and lamplight, and a dusk that thickens from room to
room until only lamps are left.

The lamps gutter a little, loose leaves fall down the wells for ever, and
the eye sways as that of someone who stands at a rail. In the notebook every
mark of the drawn wall is one book, and a red dot walks the row of rooms round
well after well, and begins again.

EDIT THESE FIRST
  ROOMS, FLOORS: how many rooms stand in the row, and which floors of them are there.
  LAMP, DUSK: the light of a lamp, and what the distance turns to.
  LEATHER: the colours the books are bound in.
  WALK: the seconds the red dot takes from the first room to the last.
"""

from itertools import pairwise
from math import atan, pi, sin, tan, tau

import numpy as np

from sigil import Gradient, Graphics, Path, color, curves, fills, motion, paths, shapes, sketch, solids, use_time
from sigil.elements import box, canvas, column, linear_gradient, row, rule, text
from sigil.signals import computed
from sigil.world import (camera, cuboid, cylinder, group, instances, lathe, lumens, material, model, plane, point_light,
                         scene, sphere, texture)

WIDTH, HEIGHT = 1600, 1100
ROOMS, FLOORS = 6, range(-4, 4)
SHELVES, BOOKS = 5, 32
WALK = 24

LAMP, FLAME, DUSK = 6500, "#ffd29c", "#17130c4d"
OAK, WALNUT, BRASS, GILT = "#8a5a30", "#5a3820", "#d9a650", "#e0b266"
LEATHER = ["#693d2a", "#4d4e32", "#805a31", "#6b2f21", "#8d7148", "#4c3d34", "#3d4641", "#343c47", "#532a27"]
TITLES = "MIXA LVM QVRA MAV AXM VAR TXX".split()

BOOK = "Baskerville, Georgia, serif"
PLAIN = "Avenir Next, Helvetica Neue, sans-serif"
INK, RED = "#4a3f2c", "#9d3f22"


# The plan of a room, about its middle. A side is told by the turn that brings the front of a body to face the middle
# from it; the two sides that stand open are those of the turns 0 and half a circle.

SIDE, STEP, STOREY = 12.0, 24.15, 5.5                       # the length of a side, and from room to room and floor to floor
REACH, WELL = SIDE * 3**0.5 / 2, 5.25 * 3**0.5 / 2          # from the middle to a side, and to the edge of the well
WALLS, SIXTHS = np.radians([60, 120, 240, 300]), np.radians(np.arange(0, 360, 60))
CELLS = np.array([(0, floor * STOREY, -18 - STEP * room) for room in range(ROOMS) for floor in FLOORS])
CORNERS = np.column_stack([np.cos(SIXTHS), np.sin(SIXTHS)])
BRIDGED, BRIDGE = CELLS[CELLS[:, 2] < -18], STEP / 2        # the rooms with a bridge before them, and how far off it is
HANGS = [(-3.8, 3.6, 2.8), (3.8, 3.6, -2.8)]                # the two lamps


def at_side(turn, away, along=0.0, up=0.0):
    """Places at the sides of a room, ``away`` from its middle, and the rotation of what stands there."""
    turn, away, along, up = np.broadcast_arrays(turn, away, along, up)
    places = np.stack([along * np.cos(turn) - away * np.sin(turn), up, -along * np.sin(turn) - away * np.cos(turn)], -1)
    return places.reshape(-1, 3), np.stack([0 * turn, turn, 0 * turn], -1).reshape(-1, 3)


def in_every_room(body, places, rotation=(0, 0, 0), scale=(1, 1, 1), cells=CELLS):
    """One body at the same places of every room."""
    places = np.asarray(places, float).reshape(-1, 3)
    turned, sized = (np.broadcast_to(each, places.shape) for each in (rotation, scale))
    return instances(body, (cells[:, None] + places).reshape(-1, 3), rotation=np.tile(turned, (len(cells), 1)),
                     scale=np.tile(sized, (len(cells), 1)))


# What the rooms are made of.


def grain(width, height):
    """Sawn timber: a grain that runs across, over a slow change of tone."""
    pen = Graphics(width, height)
    pen.no_stroke()
    fine = fills.turbulence("#00000000", "#00000070", type="fractalNoise", base_frequency=(0.004, 0.16), num_octaves=4)
    broad = fills.turbulence("#00000000", "#00000050", type="fractalNoise", base_frequency=(0.003, 0.02), seed=4)
    for paint in ("white", fine, broad):
        pen.fill(paint)
        pen.rect(0, 0, width, height)
    return pen


def hexagon(radius):
    return Path.polygon(CORNERS * radius)


def boards(size=2048, count=26):
    """The floor from above: six fields of boards that run out from the well, and a border round it."""
    chance = np.random.default_rng(59)
    pen = Graphics(size, round(size * 3**0.5 / 2))
    pen.translate(pen.width / 2, pen.height / 2)
    pen.scale(size / (2 * SIDE))
    pen.stroke("#1c120a")
    pen.stroke_width(0.024)

    def seam(share, out):
        """A place on a seam, whose share of the field runs from -1 to 1, so far out from the middle."""
        return share * out / 3**0.5, out

    for sixth in SIXTHS:
        with pen.state():
            pen.rotate(sixth)
            for left, right in pairwise(np.linspace(-1, 1, count + 1)):
                tone = chance.uniform(0.62, 1)
                pen.fill((tone, tone * 0.97, tone * 0.92))
                pen.polygon([seam(left, WELL), seam(right, WELL), seam(right, REACH), seam(left, REACH)])
                for out in chance.uniform(WELL, REACH, 2):
                    pen.line(*seam(left, out), *seam(right, out))
    pen.no_fill()
    for radius, width, shade in ((5.25, 0.9, "#6b4a2c"), (5.75, 0.05, "#1c120a"), (11.9, 0.5, "#6b4a2c")):
        pen.stroke(shade)
        pen.stroke_width(width)
        pen.path(hexagon(radius))
    return pen


def structure():
    """The floors, the walls behind the books, the shelves, the posts and the beams."""
    planks = material("#c39a68", roughness=0.42, color_texture=boards())
    oak = material(OAK, roughness=0.5, color_texture=grain(1024, 128))
    walnut = material(WALNUT, roughness=0.6, color_texture=grain(1024, 256))
    upright = material(OAK, roughness=0.5, color_texture=grain(1024, 96))

    def oaken(places, rotation=(0, 0, 0), sizes=(1, 1, 1)):
        return in_every_room(cuboid(1, 1, 1, material=oak), places, rotation, sizes)

    slab = solids.extrude(paths.subtract(hexagon(SIDE), hexagon(5.25)), 0.28)

    shelves = at_side(WALLS[:, None], REACH - 0.15, 0, 0.29 + 0.83 * np.arange(SHELVES))
    cornices = at_side(WALLS[:, None], REACH - 0.2, 0, np.array([0.1, 4.66, 5.1]))
    posts = at_side(WALLS[:, None], REACH - 0.2, np.array([-5.75, 0, 5.75]), 2.5)
    beams = [(0, 5.03, side * REACH) for side in (-1, 1)]
    jambs = [(x, 2.5, side * REACH) for side in (-1, 1) for x in (-5.6, 5.6)]
    return [
        in_every_room(model(slab, material=planks), [(0, -0.14, 0)], (-pi / 2, 0, 0)),
        in_every_room(cuboid(4.4, 0.28, STEP - 2 * REACH, material=oak), [(0, -0.14, BRIDGE)], cells=BRIDGED),
        in_every_room(cuboid(SIDE, 5.24, 0.1, material=walnut), *at_side(WALLS, REACH + 0.02, 0, 2.62)),
        oaken(*shelves, (11.6, 0.09, 0.36)),
        oaken(*cornices, np.tile([(11.6, 0.2, 0.44), (11.6, 0.12, 0.44), (11.6, 0.24, 0.62)], (4, 1))),
        in_every_room(cylinder(0.17, 5, material=upright), *posts),
        oaken(beams, sizes=(SIDE, 0.42, 0.5)),
        oaken(jambs, (0, 0, pi / 2), (5.1, 0.42, 0.5)),       # stood up from lying, so that the grain runs up them
    ]


def books():
    """Thirty-two to a shelf, whatever their widths, with gilt bands on their backs and a title on some."""
    chance = np.random.default_rng(501)
    shape = len(CELLS), len(WALLS), SHELVES, BOOKS
    width = chance.uniform(0.64, 1.5, shape)
    width *= 11.2 / width.sum(-1, keepdims=True)
    along = np.cumsum(width, -1) - width / 2 - 5.6
    tall, deep = chance.uniform(0.56, 0.72, shape), chance.uniform(0.2, 0.32, shape)
    bottom = 0.335 + 0.83 * np.arange(SHELVES)[:, None]
    cells = np.broadcast_to(CELLS[:, None, None, None], (*shape, 3))
    turn = np.broadcast_to(WALLS[:, None, None], shape)

    def on_backs(body, up, out, sizes, some=np.s_[:], tilt=0.0, **said):
        """A body at one height of the backs of some of the books."""
        places, turns = at_side(turn[some], (REACH - deep - out)[some], along[some], (bottom + tall * up)[some])
        sizes = np.stack(np.broadcast_arrays(*(np.broadcast_to(size, shape)[some] for size in sizes)), -1)
        return instances(body, places + cells[some].reshape(-1, 3), rotation=turns + (tilt, 0, 0),
                         scale=sizes.reshape(-1, 3), **said)

    skins = np.array([color.rgba(shade)[:3] for shade in LEATHER])[chance.integers(len(LEATHER), size=shape)]
    skins = skins * chance.uniform(0.7, 1.15, (*shape, 1))
    # The section of a book, its round back foremost, is drawn lying down and stood up by a quarter turn.
    section = Path.from_svg("M -0.5 1 L -0.5 0.12 C -0.4 -0.04, 0.4 -0.04, 0.5 0.12 L 0.5 1 Z")
    gilt = material(GILT, metallic=0.5, roughness=0.4)
    return [
        on_backs(model(solids.extrude(section, 1), material=material(roughness=0.5)), 0.5, 0, (width * 0.94, deep, tall),
                 tilt=pi / 2, color=skins.clip(0, 1).reshape(-1, 3)),
        [on_backs(plane(0.72, 0.02, material=gilt), up, 0.004, (width, 1, 1)) for up in (0.12, 0.23, 0.76, 0.87)],
        [on_backs(plane(0.2, 0.44, material=lettered(title)), 0.5, 0.006, (width / 0.35, 1, 1),
                  np.s_[:, :, 1::2, 2 * index::14]) for index, title in enumerate(TITLES)],
    ]


def lettered(title):
    """A title that runs down the back of a book, in gold leaf."""
    pen = Graphics(40, 88)
    pen.translate(20, 44)
    pen.rotate(pi / 2)
    pen.fill(GILT)
    pen.text_align("center", "middle")
    pen.text(title, 0, 0, font_family=BOOK, font_size=30, font_weight=700)
    return material(color_texture=texture(pen, density=2), alpha_mode="blend", roughness=0.5)


def rails():
    """The brass rail round each well and along each bridge, on turned balusters."""
    brass = material(BRASS, metallic=0.75, roughness=0.32)
    heights, length = np.array([0.12, 0.66]), STEP - 2 * REACH
    baluster = [(0.02, -0.33), (0.045, -0.3), (0.02, -0.24), (0.028, -0.05), (0.05, 0.02), (0.022, 0.1), (0.018, 0.33)]
    around, _ = at_side(SIXTHS[:, None], WELL + 0.05, np.linspace(-2.6, 2.6, 14)[:-1], 0.33)
    beside = [(x, 0.33, BRIDGE + share * length) for x in (-2.15, 2.15) for share in np.linspace(-0.45, 0.45, 8)]
    return [
        in_every_room(cuboid(5.3, 0.05, 0.07, material=brass), *at_side(SIXTHS[:, None], WELL + 0.05, 0, heights)),
        in_every_room(lathe(baluster, segments=10, material=brass), around),
        in_every_room(cuboid(0.07, 0.05, length, material=brass), [(x, up, BRIDGE) for x in (-2.15, 2.15) for up in heights],
                      cells=BRIDGED),
        in_every_room(lathe(baluster, segments=10, material=brass), beside, cells=BRIDGED),
    ]


def lamps(time):
    """Two globes a room on their cords; those of the room before the eye gutter, and cast shadows."""
    globe = sphere(0.19, material=material("black", emissive=FLAME, emissive_strength=9000))
    cord = cylinder(0.014, 1.42, material=material("#3b3426"))
    cap = cylinder(0.07, 0.12, material=material(BRASS, metallic=0.8, roughness=0.3))
    lights = []
    for x, y, z in (CELLS[:, None] + HANGS).reshape(-1, 3):
        first = z > -24 and 0 < y < STOREY
        strength = lumens(LAMP, 4)
        if first:
            strength = computed(lambda x=x: lumens(LAMP, 4) * (1 + 0.05 * motion.noise(1.7 * time(), x)))
        lights.append(point_light((x, y, z), color=FLAME, intensity=strength, range=17, shadows=first))
    hung = np.array(HANGS)
    return [in_every_room(globe, hung), in_every_room(cord, hung + (0, 0.9, 0)), in_every_room(cap, hung + (0, 0.22, 0)),
            lights]


def stair(x=-5.15, z=-6.65, count=200, turn=0.19, rise=0.154, bottom=-20.0):
    """A spiral of oak round an iron post, which goes down and up past what can be seen."""
    index = np.arange(count)
    angles, heights = index * turn, bottom + index * rise
    step = solids.extrude(shapes.sector(start=0, end=0.2, inner_radius=0.08, radius=1.34), 0.05)
    iron = material("#4b4536", metallic=0.7, roughness=0.45)
    out = np.stack([x + 1.28 * np.cos(angles), heights + 0.42, z + 1.28 * np.sin(angles)], -1)
    rail = curves.curve(out + (0, 0.42, 0))
    return [
        instances(model(step, material=material("#a5713e", roughness=0.5)),
                  np.stack([0 * angles + x, heights, 0 * angles + z], -1),
                  rotation=np.stack([0 * angles - pi / 2, -angles, 0 * angles], -1)),
        instances(cylinder(0.014, 0.84, material=iron), out),
        model(curves.tube(rail, 0.03, radial_segments=8, segments=2),
              material=material(BRASS, metallic=0.75, roughness=0.35)),
        cylinder(0.08, 34, position=(x, -4, z), material=iron),
    ]


def reader(x, y, z, facing=0.0):
    """Someone in a long coat and a hat, with a book open at the breast."""
    cloth = material("#5e5144", roughness=0.9)
    coat = lathe([(0, 1.42), (0.09, 1.40), (0.2, 1.30), (0.19, 1.0), (0.16, 0.86), (0.25, 0.2), (0.24, 0.12), (0, 0.12)],
                 segments=24, material=cloth)
    hat = lathe([(0, 1.76), (0.09, 1.75), (0.105, 1.65), (0.2, 1.63), (0.2, 1.618), (0, 1.618)], segments=24, material=cloth)
    arms = [cuboid(0.09, 0.09, 0.36, radius=0.04, position=(side * 0.17, 1.08, 0.2), rotation=(0.35, side * -0.35, 0),
                   material=cloth) for side in (-1, 1)]
    leaves = [cuboid(0.17, 0.015, 0.24, position=(side * 0.08, 1.05, 0.4), rotation=(0.6, 0, side * 0.25),
                     material=material("#e9d9ae", roughness=0.9)) for side in (-1, 1)]
    return group(coat, sphere(0.105, position=(0, 1.56, 0.02), material=material("#b98c62", roughness=0.7)),
                 hat, arms, leaves,
                 [cylinder(0.05, 0.2, position=(side * 0.08, 0.08, 0), material=cloth) for side in (-1, 1)],
                 position=(x, y, z), rotation=(0, facing, 0), scale=1.12)


def near_side(time):
    """What the eye stands before, the panelled wall that the first rooms open out of; a lamp behind the eye; the leaves."""
    panel = material("#4a3826", roughness=0.55, color_texture=grain(512, 1024))
    frames = np.array([(side * (6.2 + 2.6 * index + 1.2), 2.6 + floor * STOREY, -7.35)
                       for side in (-1, 1) for index in range(6) for floor in range(-2, 3)])
    return [
        [cuboid(20, 60, 0.2, position=(side * 16.1, 0, -7.5), material=panel) for side in (-1, 1)],
        instances(cuboid(2.0, 4.3, 0.12, radius=0.05, material=panel), frames),
        point_light((4.6, 2.2, 1.5), color=FLAME, intensity=lumens(3000, 9), range=30, shadows=True),
        instances(plane(0.3, 0.42, material=material("#e6d7ae", roughness=0.9, double_sided=True)),
                  computed(lambda: falling(time())), rotation=computed(lambda: tumbling(time()))),
    ]


CHANCE = np.random.default_rng(7).uniform(size=(6, 40))


def falling(time, depth=5 * STOREY):
    """Where each loose leaf is: down a well for ever, from side to side as paper goes."""
    start, speed, across, along, sway, room = CHANCE
    swing = 0.5 * np.sin((0.7 + sway) * time + tau * start)
    return np.stack([5 * across - 2.5 + swing, depth / 2 - (depth * start + (0.7 + 0.7 * speed) * time) % depth,
                     -18 + 4 * along - 2 - STEP * np.floor(1.6 * room)], -1)


def tumbling(time):
    start, speed, across, along, sway, _ = CHANCE
    return np.stack([1.2 * np.sin((0.7 + sway) * time + tau * start + 1), tau * across + 0.6 * time * (along - 0.5),
                     1.5 * np.sin(speed * time + tau * along)], -1)


def dusk():
    """A thin sheet of dusk between each two rooms, so that the row fades as it goes."""
    veil = material(DUSK, unlit=True, alpha_mode="blend")
    return [plane(90, 90, position=(0, 0, -18 - STEP * (room + 0.5)), material=veil) for room in range(ROOMS)]


def library(time):
    # The eye sways a little about what it looks at, which stays in the middle of the row.
    across = computed(lambda: 0.4 + 0.22 * sin(tau * time() / 19))
    up = computed(lambda: 4 + 0.09 * sin(tau * time() / 13))
    eye = camera((across, up, 1), (0.4, 4 - 19 * tan(0.115), -18), fov=2 * atan(617 / 800))
    return scene(
        structure(), books(), rails(), lamps(time), stair(), near_side(time), dusk(),
        reader(6.3, 0, -11.8, -0.9), reader(-6.8, 5.5, -20.8), reader(2.9, 0, -50.1), reader(-3.2, -5.5, -37.1),
        eye, ambient_intensity=260, ambient_color="#ffd9a8", bloom=0.12, tonemap="aces", background="#0b0d0b",
        position="absolute", left=0, top=-236, width=1760, height=1234, samples=4)


# The notebook on the desk.


def leaf_of_book(inset=0.0):
    """The outlines of the two pages, a little smaller for each leaf deeper in the book."""
    down = 2 * inset
    left = (f"M {60 - inset} {901 + down} C 250 {889 + down}, 640 {881 + down}, 752 {901 + inset} "
            f"C 792 {908 + inset}, 816 920, 823 938 L 825 1100 L {30 - down} 1100 Z")
    right = (f"M {1534 + inset} {897 + down} C 1350 {884 + down}, 1010 {880 + down}, 884 {901 + inset} "
             f"C 850 {908 + inset}, 830 920, 823 938 L 825 1100 L {1578 + down} 1100 Z")
    return Path.from_svg(left), Path.from_svg(right)


def notebook(pen: Graphics):
    """The desk, the covers, the leaves under the open ones and the two open pages, hollow toward the sewing."""
    pen.no_stroke()
    with pen.layer(shadow=(0, -10, 40, "#000000c0")):
        pen.fill(Gradient.linear(0, 965, 0, 1100, [("#4a3018", 0), ("#24170c", 1)]))
        pen.rect(-20, 968, WIDTH + 40, 160)
    pen.fill(fills.turbulence("#00000000", "#000000a0", type="fractalNoise", base_frequency=(0.003, 0.11), num_octaves=4))
    pen.rect(0, 968, WIDTH, 132)
    with pen.layer(shadow=(6, 0, 30, "#000000e0")):
        pen.fill("#3b1c12")
        for cover in leaf_of_book(13):
            pen.path(cover)
    for depth in range(8, 0, -1):
        pen.fill("#b59f70" if depth % 2 else "#e6d8b2")
        for page in leaf_of_book(depth):
            pen.path(page)
    for page, (edge, sewn) in zip(leaf_of_book(), ((30, 823), (1578, 823))):
        pen.fill(Gradient.linear(edge, 0, sewn, 0, [("#c9b588", 0), ("#e6d8b2", 0.12), ("#e2d3ab", 0.7), ("#efe3c2", 0.88),
                                                    ("#bba678", 0.965), ("#6d5836", 1)]))
        pen.path(page)
        pen.fill(fills.turbulence("#7a551800", "#7a551826", type="fractalNoise", base_frequency=0.012, num_octaves=5, seed=3))
        pen.path(page)
        pen.fill(fills.turbulence("#ffffff00", "#5a401a30", type="fractalNoise", base_frequency=(0.7, 0.4), num_octaves=2))
        pen.path(page)
    pen.fill(Gradient.linear(0, 885, 0, 1100, [("#ffd9a03c", 0), ("#ffd9a000", 0.4), ("#1a0f0440", 1)]))
    for page in leaf_of_book():
        pen.path(page)


def four_walls(pen: Graphics):
    """The four walls of a room drawn book by book, 640 strokes, and the one that is looked for in red."""
    chance = np.random.default_rng(640)
    wall, shelf = np.meshgrid(np.arange(4), np.arange(SHELVES), indexing="ij")
    x = (wall % 2 * 124)[..., None] + 3.4 * np.arange(BOOKS) + 2.5
    y = np.broadcast_to((wall // 2 * 49 + 8.4 * shelf + 8.4)[..., None], x.shape)
    ends = np.stack([x, y, x, y - chance.uniform(4.6, 7, x.shape)], -1)
    pen.stroke(INK)
    pen.stroke_width(1.7)
    pen.lines(ends.reshape(-1, 4))
    pen.stroke(RED)
    pen.line(*ends[1, 3, 19])
    pen.stroke("#6c5a3c")
    pen.stroke_width(0.7)
    pen.lines(np.column_stack([x[..., 0].ravel() - 2.5, y[..., 0].ravel() + 0.6, x[..., -1].ravel() + 2.5,
                               y[..., 0].ravel() + 0.6]))


def itinerary(time, count=9, unit=2.32):
    """The plan of nine rooms in a row, with their walls, wells, lamps and stairs, and the way through them."""
    step, middle = STEP * unit, 32
    middles = [step * (index + 0.5) for index in range(count)]
    corners = CORNERS[:, ::-1] * unit                        # the row runs across the page

    # The way goes round one side of a well and then the other.
    round_a_well = (-8.2, 0), (-5, 5.9), (5, 5.9), (8.2, 0)
    turns = [(x + across * unit, middle + (-1)**index * down * unit)
             for index, x in enumerate(middles) for across, down in round_a_well]
    way = shapes.rounded(Path.polygon([(0, middle), *turns, (step * count, middle)], closed=False), 7)

    def plan(pen: Graphics):
        pen.no_fill()
        for x in middles:
            with pen.state():
                pen.translate(x, middle)
                pen.stroke("#91754c")
                pen.stroke_width(0.6)
                pen.polygon(corners * SIDE)
                pen.polygon(corners * 5.25)
                pen.lines([(REACH * unit, y, step - REACH * unit, y) for y in (-5, 5)])
                pen.circle(step / 2, 0, 2.6)
                pen.stroke(INK)
                pen.stroke_width(2.6)
                for start, end in ((0, 1), (2, 3), (3, 4), (5, 0)):
                    pen.line(*corners[start] * 11.6, *corners[end] * 11.6)
                pen.no_stroke()
                pen.fill("#b5802c")
                for x_lamp, _, z_lamp in HANGS:
                    pen.circle(z_lamp * unit * 0.72, x_lamp * unit * 0.72, 1.7)
                pen.no_fill()

    def walk(pen: Graphics):
        gone = way.length() * motion.loop(time(), WALK)
        x, y, _ = way.point_at_length(gone)
        pen.no_fill()
        pen.stroke("#9d3f2270")
        pen.stroke_width(0.9)
        pen.stroke_dasharray((2, 3))
        pen.path(way)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.stroke_dasharray((gone, way.length() + 1))
        pen.path(way)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(x, y, 3.4)

    return box(canvas(plan, classes="whole"), canvas(walk, classes="whole"),
               position="relative", width=step * count, height=64)


STYLESHEET = [
    rule(":root", background="#0b0d0b", color="#d8c5a0", font_family=BOOK, line_height=1),
    rule(".whole", position="absolute", inset=0),
    rule(".placed", position="absolute"),
    rule(".small", font_family=PLAIN, letter_spacing=1.7, font_size=9),
    rule(".page", color=INK, font_size=15),
    rule(".heading", color="#713d29", font_size=13, letter_spacing=2),
    rule(".line", height=1, background="#6c5a3c90"),
    rule(".faint", color="#66553a", font_size=12),
]


def masthead():
    return column(
        text("ESPACIOS IMAGINADOS   /   JORGE LUIS BORGES", classes="small", font_size=11, letter_spacing=2.1),
        text("La Biblioteca", font_size=55, letter_spacing=-0.7, color="#e5d4ac", margin_top=26),
        text("de Babel", font_size=42, color="#be9e65", margin_top=4),
        text("Una galería es una medida.\nLa búsqueda no tiene término.", font_size=17, line_height="24px", color="#c4b590",
             margin_top=20),
        classes="placed", left=61, top=48)


def left_page():
    return column(
        text("CUADERNO DEL VIAJERO", classes="heading"),
        box(classes="line", margin=(16, 0, 12)),
        row(column(text("20 ANAQUELES   /   640 VOLÚMENES", font_size=14, letter_spacing=0.8),
                   text("Cuatro paredes · cinco estantes · treinta y dos libros por estante"),
                   text("Dos lámparas. Un pozo central. Una escalera entre pisos."),
                   text("A book has 410 pages; each page, 40 lines and about 80 characters.", classes="faint"), gap=12.5),
            canvas(four_walls, width=236, height=94), justify_content="space-between"),
        classes="placed page", left=109, top=938, width=655)


def right_page(time):
    return column(
        text("ITINERARIO / SEARCH FOR A CATALOGUE", classes="heading", font_size=12, letter_spacing=1.2),
        box(classes="line", margin=(16, 0, 12)),
        text("La forma se repite. El sentido no se deja localizar.", font_size=16),
        row(text("01", font_family="Menlo, monospace", font_size=13), itinerary(time), text("∞", font_size=23),
            color=RED, align_items="center", justify_content="space-between", margin=(3, 0, 2)),
        text("25 SÍMBOLOS / COMBINACIONES FINITAS / RECORRIDO SIN TÉRMINO", classes="small faint", font_size=8,
             letter_spacing=1.1),
        classes="placed page", left=893, top=938, width=604)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=4, tags=("Studies/Literature", "Diagrams/Architecture"))
def borges_library():
    time = use_time()
    # What the words stand on is darker, and so are the edges, as at the end of what a lamp reaches.
    shade = [linear_gradient("to right", "#0a0b08d8", ("#0a0b08a0", 0.18), ("#0a0b0800", 0.34), ("#0a0b0800", 0.84),
                             "#0a0b0890"),
             linear_gradient("to top", ("#0a0b08c0", 0.14), ("#0a0b0800", 0.3))]
    return box(
        library(time),
        box(classes="whole", background=shade),
        masthead(),
        column(text("POZOS, PASILLOS, ANAQUELES / HACIA EL CATÁLOGO", classes="small"),
               text("Uncounted rooms. A finite alphabet. Each book waits for its reader.", font_size=13),
               classes="placed", left=62, top=848, gap=8),
        canvas(notebook, classes="whole"),
        left_page(), right_page(time),
        stylesheet=STYLESHEET)
