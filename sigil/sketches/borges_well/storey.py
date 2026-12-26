"""One floor of the well: cast iron, painted, round a hole; boards about it; two lamps over the hole.

The iron is painted against rust, and the paint stays where nobody touches it. Where hands and sleeves lie, on the top of the
rail and on what stands up of the letters, it is gone and the metal is bright. The boards run along each side and are cut to
the angle of the room where two sides meet. Feet all go one way, between the rail and the books.
"""

from functools import cache
from math import pi, tau

import numpy as np

from sigil import Gradient, Graphics, Path, color, fills, paths, shapes, solids
from sigil.signals import computed
from sigil.world import Mesh, cuboid, cylinder, instances, material, model, point_light, sphere, texture

from .lettering import cast
from .sight import CORNERS, RIGHT, SIXTHS, UP

PAINT = "#2f5247"
FLAME, THROWN_ABOUT = "#ffdca6", "#97b7c0"
KERB, LIP, RAIL = 0.20, 0.036, 0.125                         # how broad the iron edge is at its corners, how it stands up, and how far out on it the rail stands
GLOBE = 0.07
ROOT = 3**0.5 / 2


def hexagon(radius):
    """A hexagon about the axis of the well, its corners so far from it."""
    return Path.polygon(CORNERS * radius)


def clouds(dark, across, along, seed=4, octaves=4, clear="#00000000"):
    """Unevenness, as fine across and along as is said, between a colour and none of it."""
    return fills.turbulence(clear, dark, type="fractalNoise", num_octaves=octaves, seed=seed, base_frequency=(across, along))


def flat(width, height, middle, across=RIGHT, up=UP, fold=0.0):
    """A sheet that lies level: its breadth goes one way and its height another, and its middle may stand higher than its ends."""
    share = np.linspace(-0.5, 0.5, 9 if fold else 2)
    rise = fold * (1 - (2 * share)**2)
    rows = [[np.asarray(middle) + across * width * s + up * height * h + (0, r, 0) for s, r in zip(share, rise, strict=True)] for h in (0.5, -0.5)]
    points = np.array(rows).reshape(-1, 3)
    count = len(share)
    faces = [(first, count + first, first + 1, first + 1, count + first, count + first + 1) for first in range(count - 1)]
    uvs = [(s + 0.5, v) for v in (0, 1) for s in share]
    return Mesh.triangles(points.tolist(), np.ravel(faces).tolist(), normals=[(0, 1, 0)] * len(points), uvs=uvs)


def around(of, turn, out=0.0, along=0.0, up=0.0):
    """Places by the side of the room they stand at: how far in from it, along it and up; and how a body turns to face the well."""
    turn, out, along, up = np.broadcast_arrays(turn, out, along, up)
    away = of.reach - out
    places = np.stack([along * np.cos(turn) - away * np.sin(turn), up, -along * np.sin(turn) - away * np.cos(turn)], -1)
    return places.reshape(-1, 3), np.stack([0 * turn, turn, 0 * turn], -1).reshape(-1, 3)


def on_floors(of, floors, body, places=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1), **said):
    """A body at its places on each of some floors, drawn at one go."""
    places = np.asarray(places, float).reshape(-1, 3)
    turned, sized = (np.broadcast_to(each, places.shape) for each in (rotation, scale))
    cells = np.array([(0, -of.storey * floor, 0) for floor in floors], float)
    return instances(body, (cells[:, None] + places).reshape(-1, 3), rotation=np.tile(turned, (len(cells), 1)),
                     scale=np.tile(sized, (len(cells), 1)), **said)


@cache
def iron(width, height, seed=1, foot=True):
    """Painted iron: brushed on by hand, dull with the dust that lies on it, rusty where water stood."""
    pen = Graphics(width, height)
    pen.no_stroke()
    for paint in (PAINT, clouds("#0a141170", 0.004, 0.01, seed), clouds("#b8c0a024", 0.02, 0.3, seed + 1, 2)):
        pen.fill(paint)
        pen.rect(0, 0, width, height)
    with pen.layer(opacity=0.5):
        pen.fill(fills.turbulence("#5a332000", "#5a3320ff", type="fractalNoise", num_octaves=5, seed=seed + 7, base_frequency=(0.02, 0.012)))
        pen.rect(0, height * 0.72, width, height * 0.28)
    if foot:
        pen.fill(Gradient.linear(0, 0, 0, height, [("#00000000", 0.7), ("#000000a0", 1)]))
        pen.rect(0, 0, width, height)
    return pen


@cache
def handled(rough):
    """A rail that hands come down on: green below, and along its top bare in the lengths where people stand."""
    pen = Graphics(512, 512)
    pen.no_stroke()
    pen.fill("#d8d8d8" if rough else PAINT)
    pen.rect(0, 0, 512, 512)
    if not rough:
        pen.fill(clouds("#06100c90", 0.03, 0.02, 2))
        pen.rect(0, 0, 512, 512)
    chance = np.random.default_rng(8)
    with pen.layer(blur=7):                                  # the seam of the texture is one side of the pipe, the middle the other
        for start in (0, 1):
            for _ in range(7):
                pen.fill("#585858e0" if rough else (0.80, 0.77, 0.68, chance.uniform(0.35, 0.95)))
                wide = chance.uniform(40, 150)
                pen.ellipse(chance.uniform(0, 512), start * 512, wide, chance.uniform(26, 60))
    return texture(pen, density=1)


def boards(of, density):
    """The boards of a floor, as they are seen from over it and as rough as they are."""
    made, side, inner, outer = [], of.side, (of.rim + KERB) * ROOT, of.reach - of.deep + 0.05
    count = 4
    wide = (outer - inner) / count
    for rough in (False, True):
        chance = np.random.default_rng(3)
        pen = Graphics(2 * side * density, 2 * ROOT * side * density)
        pen.scale(density)
        pen.translate(side, ROOT * side)
        pen.no_stroke()
        pen.fill("#808080" if rough else "#1c1712")
        pen.rect(-side, -side, 2 * side, 2 * side)
        for turn in range(6):
            with pen.state():
                pen.rotate(turn * pi / 3 + pi / 6)           # from here on x runs out from the well, and y along the side
                for course in range(count):
                    near, far = inner + course * wide, inner + (course + 1) * wide
                    half = np.array([near, far]) / 3**0.5
                    joint = chance.uniform(-0.45, 0.45) * half[0]
                    for start, end in ((-1, joint), (joint, 1)):
                        a, b = (np.array([edge * half[0], edge * half[1]]) if abs(edge) == 1 else np.array([edge, edge]) for edge in (start, end))
                        board = [(near, a[0]), (far, a[1]), (far, b[1]), (near, b[0])]
                        tone, warm = chance.uniform(0.74, 1.08), chance.uniform(-0.015, 0.02)
                        pen.fill((0.36 + 0.08 * tone,) * 3 if rough else (tone * (0.335 + warm), tone * 0.272, tone * (0.205 - warm)))
                        pen.polygon(board)
                        with pen.layer(clip=Path.polygon(board), opacity=0.9):
                            off = chance.uniform(0, 40)
                            pen.translate(0, off)
                            pen.fill(clouds("#00000090" if not rough else "#ffffff30", 0.28 * density / 4, 0.012 * density / 4, int(chance.integers(40))))
                            pen.rect(near, -off - 1.2, wide, 2.4)
                        if not rough:                        # the years of the tree, cut along
                            with pen.layer(clip=Path.polygon(board)):
                                for paint, broad, many in (((0.05, 0.035, 0.02, 0.34), 0.0011, 46), ((0.05, 0.035, 0.02, 0.22), 0.0026, 22), ((0.85, 0.74, 0.58, 0.13), 0.0015, 26)):
                                    x, y = chance.uniform(near, far, many), chance.uniform(-1.1, 1.0, many)
                                    pen.stroke(paint)
                                    pen.stroke_width(broad)
                                    pen.lines(np.column_stack([x, y, x + chance.normal(0, 0.003, many), y + chance.uniform(0.15, 0.9, many)]))
                                pen.no_stroke()
                    if not rough:                            # two nails to a joist
                        joists = np.arange(-1.0, 1.01, 0.33)
                        joists = joists[np.abs(joists) < half[0] - 0.02]
                        pen.fill("#0a0806")
                        pen.instances(Path.circle(0, 0, 0.0035), [(edge, along) for along in joists for edge in (near + 0.018, far - 0.018)])
        # Feet do not all fall on one line, so what they take off thins to either side of it.
        pen.no_fill()
        pen.stroke_linejoin("round")
        track = (inner + outer) / 2 / ROOT
        for blur, broad, wear in ((0.05, 0.26, 0.30), (0.03, 0.15, 0.30), (0.02, 0.07, 0.20)):
            with pen.layer(blur=blur):
                pen.stroke((0.95, 0.95, 0.95, wear) if rough else (0.60, 0.53, 0.43, wear))
                pen.stroke_width(broad)
                pen.path(hexagon(track))
        with pen.layer(blur=0.03):                           # brooms do not reach the foot of the cases
            pen.stroke((0.8, 0.8, 0.8, 0.7) if rough else (0.02, 0.018, 0.014, 0.9))
            pen.stroke_width(0.11)
            pen.path(hexagon(outer / ROOT - 0.01))
        pen.stroke("#ffffff" if rough else "#080605")
        pen.stroke_width(0.0045)
        pen.stroke_linejoin("miter")
        for course in range(count + 1):
            pen.path(hexagon((inner + course * wide) / ROOT))
        pen.lines(np.column_stack([CORNERS * inner / ROOT, CORNERS * outer / ROOT]))
        made.append(texture(pen, density=1))
    return material(roughness=1, specular=0.5, color_texture=made[0], roughness_texture=made[1])


def kerb(of, density):
    """The edge of the well: six plates of cast iron, bolted at the corners. What stands up of them, the bead, the bolts and the
    letters, is where sleeves come over it, and has lost its paint."""
    rim, outer = of.rim, of.rim + KERB
    pens = {}
    for kind, ground in (("paint", PAINT), ("height", "#000000"), ("bare", "#000000"), ("rough", "#c8c8c8")):
        pen = pens[kind] = Graphics(2 * outer * density, 2 * ROOT * outer * density)
        pen.scale(density)
        pen.translate(outer, ROOT * outer)
        pen.no_stroke()
        pen.fill(ground)
        pen.rect(-outer, -outer, 2 * outer, 2 * outer)
    stain = 0.01 * density / 4
    # Laid on by hand over a cast skin that is never quite even, and gone in spots, to the red lead under it or to rust.
    for kind, paint in (("paint", clouds("#050c0ad0", stain, stain, 9)), ("paint", clouds("#a9b89a30", 3 * stain, 3 * stain, 14, 3, "#a9b89a00")), ("height", clouds("#ffffff30", 60, 60, 17, 3, "#ffffff00"))):
        pens[kind].fill(paint)
        pens[kind].rect(-outer, -outer, 2 * outer, 2 * outer)
    chance = np.random.default_rng(21)
    for index, (turn, far, large) in enumerate(zip(chance.uniform(0, tau, 420), chance.uniform(rim * ROOT, outer, 420), chance.exponential(0.0014, 420), strict=True)):
        spot = [(far * np.cos(turn) + large * chance.uniform(0.6, 1.5) * np.cos(way), far * np.sin(turn) + large * chance.uniform(0.6, 1.5) * np.sin(way)) for way in np.arange(9) * tau / 9]
        pens["paint"].fill("#3b2118" if index % 3 else "#100e0b")
        pens["paint"].polygon(spot)
    for kind, pen in pens.items():
        pen.apply([RIGHT[0], RIGHT[2], -UP[0], -UP[2], 0, 0])   # from here on as the eye has it before it
        for turn in range(6):
            with pen.state():
                pen.rotate(-turn * pi / 3)
                cast(pen, kind, turn, rim, outer, ROOT)
    return material(roughness=1, specular=0.6, color_texture=texture(pens["paint"], density=1), relief=texture(pens["height"], density=1), relief_depth=0.009 * density,
                    relief_shoulder=0.004 * density, metallic_texture=texture(pens["bare"], density=1), metallic=0.45, roughness_texture=texture(pens["rough"], density=1))


@cache
def fascia():
    """The plate that closes a floor toward the well: a bead over it and one under, and smoke of old lamps."""
    pen = Graphics(2048, 128)
    pen.draw(iron(2048, 128, 5))
    pen.no_stroke()
    pen.fill("#050a08a8")
    pen.rect(0, 0, 2048, 128)
    pen.fill(clouds("#040807e0", 0.003, 0.02, 15))
    pen.rect(0, 0, 2048, 128)
    pen.fill(Gradient.linear(0, 0, 0, 128, [("#00000000", 0.3), ("#030605d0", 1)]))
    pen.rect(0, 0, 2048, 128)
    for y, high, paint in ((8, 4, "#000000b0"), (12, 3, "#ffffff40"), (100, 4, "#000000c0"), (104, 5, "#ffffff50"), (112, 3, "#000000b0")):
        pen.fill(paint)
        pen.rect(0, y, 2048, high)
    return pen


def storeys(of, floors, boarding, edge, fine=True):
    """The floor, the iron edge of the well and its rail, on some floors."""
    painted = material(roughness=0.62, specular=0.5, color_texture=iron(256, 256))
    slab, down, lying = paths.subtract(hexagon(of.side), hexagon(of.rim)), (0, -of.floor / 2, 0), (-pi / 2, 0, 0)
    lip = paths.subtract(hexagon(of.rim + KERB), hexagon(of.rim))
    rail = of.rim + RAIL
    bright = material(metallic=0.75, roughness=0.7, color_texture=handled(False), roughness_texture=handled(True))
    middles = around(of, SIXTHS, of.reach - rail * ROOT, 0, of.rail)
    along = np.column_stack([0 * SIXTHS + pi / 2, SIXTHS + pi / 2, 0 * SIXTHS])
    count = 9
    between, _ = around(of, SIXTHS[:, None], of.reach - rail * ROOT, (np.arange(1, count) / count - 0.5) * rail, of.rail / 2)
    posts = np.column_stack([CORNERS[:, 0] * rail, 0 * SIXTHS + of.rail / 2, CORNERS[:, 1] * rail])
    put = lambda body, *where, **said: on_floors(of, floors, body, *where, **said)
    parts = [
        put(model(solids.extrude(slab, of.floor, parts="front"), material=boarding), down, lying),
        put(model(solids.extrude(paths.subtract(hexagon(of.rim + 0.01), hexagon(of.rim)), of.floor, parts="sides"),
                  material=material("#c4d2ca", roughness=1, specular=0.05, color_texture=fascia())), down, lying, receive_shadow=False),
        put(model(solids.extrude(lip, LIP + 0.014, parts="sides"), material=painted), (0, LIP / 2 - 0.007, 0), lying, receive_shadow=False),
        put(model(solids.extrude(lip, of.floor + 2 * LIP, parts="front"), material=edge), down, lying),
        put(cylinder(0.019, rail, material=bright), middles[0], along),
        put(cylinder(0.022, of.rail, material=painted), posts),
        put(cylinder(0.0075, of.rail, material=painted), between),
        put(sphere(0.031, material=bright), posts + (0, of.rail / 2 + 0.004, 0)),
    ]
    if fine:                                                 # a foot of each post, held by its nuts
        nuts = (posts[:, None] * (1, 0, 1) + np.stack([0.036 * np.cos(SIXTHS), 0 * SIXTHS + LIP + 0.016, 0.036 * np.sin(SIXTHS)], -1)).reshape(-1, 3)
        parts += [put(cylinder(0.052, 0.016, material=painted), posts * (1, 0, 1) + (0, LIP + 0.006, 0)), put(cylinder(0.009, 0.016, material=painted), nuts)]
    return parts


TREADS = 13                                                  # one turn of the stair to a storey, so that every hall is alike


@cache
def plated():
    """A free side as a smith closes it: sheets of iron on a frame, their edges riveted."""
    pen = Graphics(420, 1200)
    pen.draw(iron(420, 1200, 3))
    pen.no_stroke()
    for top, foot in ((40, 400), (420, 780), (800, 1160)):
        for x, y, wide, high, paint in ((30, top, 360, 5, "#00000090"), (30, foot, 360, 4, "#ffffff28"), (30, top, 5, foot - top, "#00000090"), (386, top, 4, foot - top, "#ffffff28")):
            pen.fill(paint)
            pen.rect(x, y, wide, high)
        rivets = [(x, y) for y in range(top + 18, foot - 8, 36) for x in (48, 372)] + [(x, y) for x in range(84, 360, 36) for y in (top + 18, foot - 16)]
        for off, paint in ((1.6, "#000000c0"), (-1.2, "#c8d2c050")):
            pen.fill(paint)
            pen.instances(Path.circle(0, 0, 4.2), [(x + off, y + off) for x, y in rivets])
    return pen


def halls(of, floors):
    """The narrow hall behind either free side, and in it the stair that winds through all floors."""
    stair = of.stair
    middle, wide, long = of.reach + 0.10 + stair, stair + 0.06, 1.9
    frame = material(roughness=0.7, color_texture=plated())
    planks = material(roughness=0.8, color_texture=iron(512, 1024, 6, False))
    ground = paths.subtract(Path.rect(-wide, -long / 2, 2 * wide, long), Path.circle(0, middle - of.reach - long / 2, stair + 0.02))
    index = np.arange(2 * TREADS) - TREADS
    angles = index * tau / TREADS
    tread = solids.extrude(shapes.sector(start=0, end=tau / TREADS + 0.05, inner_radius=0.03, radius=stair), 0.03)
    grid = Graphics(256, 256)
    grid.draw(iron(256, 256, 2, False))
    grid.no_stroke()
    grid.fill("#050807")
    grid.instances(Path.circle(0, 0, 4.4), [(x + 6 * (y // 14 % 2), y) for y in range(8, 256, 14) for x in range(8, 256, 12)])
    step, post = material(roughness=0.6, metallic=0.3, color_texture=grid), material(roughness=0.6, color_texture=iron(256, 256))
    door, half = of.door, of.side / 2
    ends = np.array([(side * (half + door) / 2, of.high / 2, way * (of.reach + 0.02)) for side in (-1, 1) for way in (-1, 1)])
    parts = [on_floors(of, floors, cuboid(half - door, of.high, 0.05, material=frame), ends)]
    for way in (-1, 1):
        axis = np.array([0, 0, way * middle])
        turned = angles - way * pi / 2 - pi - 4 * tau / TREADS
        parts += [
            on_floors(of, floors, model(solids.extrude(ground, 0.16), material=planks), (0, -0.08, way * (of.reach + long / 2)), (-pi / 2, 0, 0) if way < 0 else (-pi / 2, 0, pi)),
            on_floors(of, floors, model(tread, material=step), axis + np.column_stack([0 * angles, (index + 1) * of.storey / TREADS - 0.02, 0 * angles]),
                      np.column_stack([0 * angles - pi / 2, turned, 0 * angles])),
            on_floors(of, floors, cylinder(0.045, of.storey, material=post), axis + (0, of.high / 2, 0)),
            on_floors(of, floors, cuboid(0.05, of.high, long, material=frame), [(side * wide, of.high / 2, way * (of.reach + long / 2)) for side in (-1, 1)]),
        ]
    return parts


@cache
def opal():
    """Milk glass from over it: whitest before the flame, darker toward its rim, where the look goes through more of the glass,
    and the iron cap that it hangs from."""
    pen = Graphics(256, 256)
    pen.no_stroke()
    pen.fill(Gradient.radial(128, 128, 128, [("#fff6dd", 0), ("#ffeec8", 0.5), ("#ffdb9c", 0.8), ("#e2a85c", 0.95), ("#a86f34", 1)]))
    pen.circle(128, 128, 127)
    pen.fill("#1a2420")
    pen.circle(128, 128, 44)
    pen.fill(PAINT)
    pen.circle(128, 128, 36)
    pen.fill("#9aa898")
    pen.circle(128, 122, 12)
    return texture(pen, density=1)


@cache
def lit_dust():
    """The dust about a lamp: it sends on of the light what comes to it, which is less the farther it is."""
    pen = Graphics(256, 256)
    pen.no_stroke()
    stops = [(color.with_alpha("#ffca84", 0.62 * max(1 / (1 + (9 * share)**1.7) - 0.0234 * share, 0) if share < 1 else 0), share) for share in np.linspace(0, 1, 16)]
    pen.fill(Gradient.radial(128, 128, 128, stops))
    pen.circle(128, 128, 128)
    return texture(pen, density=1)


def lamps(of, sight, floors, seen):
    """The lamps of some floors as they are seen: an arm from the corner of the floor over them, the glass, and lit dust about it.
    They stand in the building, so whatever comes before one of them hides it. ``seen`` says of floors how much of a light comes
    up from them: glass is some thousand times as bright as what it lights, so of that it stays white a long way down."""
    hanger = material(roughness=0.5, color_texture=iron(256, 256))
    arm = of.storey - of.floor - 0.05
    reach = of.rim - sight.lamps[1] @ RIGHT
    turned = np.arctan2(RIGHT[0], RIGHT[2])
    put = lambda body, *where, **said: on_floors(of, floors, body, *where, cast_shadow=False, **said)
    left = seen(np.repeat(np.asarray(floors), 2))
    tint = lambda part, alpha: np.column_stack([np.ones((len(part), 3)) * (1 if alpha else part[:, None]), part if alpha else np.ones(len(part))])
    glass = [model(flat(2 * GLOBE, 2 * GLOBE, (0, 0, 0)), material=material(unlit=True, alpha_mode="mask", color_texture=opal())),
             model(flat(1.5, 1.5, (0, 0, 0)), material=material(unlit=True, alpha_mode="blend", color_texture=lit_dust()))]
    return [
        put(cylinder(0.010, reach + 0.02, material=hanger), sight.lamps * (1, 0, 1) + np.sign(sight.lamps @ RIGHT)[:, None] * RIGHT * reach / 2 + (0, arm, 0), (pi / 2, turned, 0)),
        put(cylinder(0.008, arm - sight.lamps[0][1] - GLOBE, material=hanger), sight.lamps * (1, 0, 1) + (0, (arm + sight.lamps[0][1] + GLOBE) / 2, 0)),
        put(glass[0], sight.lamps + (0, GLOBE, 0), receive_shadow=False, color=tint(np.minimum(1, (600 * left)**(1 / 2.2)), False)),
        put(glass[1], sight.lamps + (0, GLOBE + 0.01, 0), receive_shadow=False, color=tint(np.minimum(1, (8 * left)**(1 / 2.2)), True)),
    ]


def light(of, sight, floors, seen, shadows=False):
    """What some floors are lit by: their two lamps, and what of that light is thrown about until it is everywhere and has lost its
    colour. The dust keeps back as much of it on the way to the eye as if the lamps were weaker, and so it is given."""
    made = []
    for floor in floors:
        down = np.array([0, of.storey * floor, 0])
        part = lambda floor=floor: float(seen(floor))
        made += [point_light(tuple(lamp - down), color=FLAME, intensity=computed(lambda part=part: of.lumens * part()), range=9 if shadows else 3.4, shadows=shadows) for lamp in sight.lamps]
        made.append(point_light((0, 1.3 - down[1], 0), color=THROWN_ABOUT, intensity=computed(lambda part=part: 0.16 * of.lumens * part()), range=3.4))
    return made
