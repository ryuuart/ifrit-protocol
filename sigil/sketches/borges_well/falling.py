"""What goes down the well: a volume, one of the dead in his sheet, and the line that measures how deep.

Whoever dies here is put over the rail, and what falls has no floor to come to. A body is sewn into linen, and the linen is
wound and tied; nothing else is to be seen of him.
"""

from math import cos, sin, tau

import numpy as np
from borges_library.bodies import tube
from borges_library.numbering import COLUMNS, LINES

from sigil import Gradient, Graphics, fills
from sigil.world import Mesh, cuboid, cylinder, group, material, model, sphere, texture

from .lettering import RAGS, RED, tag
from .sight import RIGHT, UP, level
from .storey import flat


def net(places, uvs=True):
    """A surface through rows of places, lit by how it lies."""
    places = np.asarray(places, float)
    rows, columns = places.shape[:2]
    down, across = np.gradient(places, axis=0), np.gradient(places, axis=1)
    normals = np.cross(down, across)
    normals /= np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-12)
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1)
    v, u = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 1, columns), indexing="ij")
    return Mesh.triangles(places.reshape(-1, 3).tolist(), faces.ravel().tolist(), normals=normals.reshape(-1, 3).tolist(), uvs=np.stack([u, v], -1).reshape(-1, 2).tolist())


def printed(of, letters, side):
    """A page as it is printed, browner toward the edges, where air gets at it."""
    pen = Graphics(of.page[0] * 2400, of.page[1] * 2400)
    wide, high = pen.width, pen.height
    pen.no_stroke()
    inner = 0 if side > 0 else wide
    pen.fill(Gradient.linear(inner, 0, wide - inner, 0, [("#57503f", 0), ("#8f866c", 0.07), ("#a89f83", 0.25), ("#a3997b", 0.85), ("#83775a", 1)]))
    pen.rect(0, 0, wide, high)
    pen.fill(fills.turbulence("#6a553000", "#6a553080", type="fractalNoise", num_octaves=4, seed=3, base_frequency=(0.006, 0.006)))
    pen.rect(0, 0, wide, high)
    pen.fill("#15100b")
    left, top, step, line = wide * (0.13 if side > 0 else 0.10), high * 0.09, wide * 0.77 / COLUMNS, high * 0.80 / LINES
    pen.text_style("Courier New", step / 0.6, font_weight=700)
    for index in range(LINES):
        pen.text(letters[index * COLUMNS:(index + 1) * COLUMNS], left, top + (index + 0.8) * line)
    return texture(pen, density=1)


def open_volume(of, pages, opens=0.6):
    """An open volume, its hinge along z, seen from over it: two blocks of leaves that dive to the fold, on two boards, and the
    leaves between them that the wind of the fall holds up."""
    across, parts = np.linspace(0, 1, 13), []
    wide, long = of.page
    edge, leather = material("#8d8468", roughness=0.95, double_sided=True), material("#5a3a24", roughness=0.6)
    ends = (-long / 2, long / 2)
    papers = [material(roughness=0.95, specular=0.2, double_sided=True, color_texture=printed(of, letters, side)) for side, letters in zip((-1, 1), pages, strict=True)]
    for side, paper in zip((-1, 1), papers, strict=True):
        rise = of.thick * 0.52 * (1 - np.exp(-across * 9)) * (1 - 0.10 * across) + 0.10 * across * opens
        x = side * across * wide
        parts.append(model(net([np.column_stack([x, rise + 0.004, 0 * x + z])[::side] for z in ends]), material=paper))
        parts.append(model(Mesh.grid([[(x[-1], y, z) for y in (rise[-1] + 0.004, 0.10 * opens)] for z in ends]), material=edge))
        for z in ends:
            parts.append(model(Mesh.grid([np.column_stack([x, y, 0 * x + z]).tolist() for y in (rise + 0.004, 0.10 * across * opens)]), material=edge))
        parts.append(cuboid(wide + 0.008, 0.006, long + 0.014, position=(side * (wide / 2 + 0.004), 0.05 * opens - 0.004, 0), rotation=(0, 0, side * 0.10 * opens / wide), material=leather))
    for index, turn in enumerate(np.radians([32, 58, 81, 104, 137, 152])):
        bend = 0.5 * np.sin(index * 2.1)                     # each leaf is held at the fold and bent by the air
        along = turn + bend * across
        x, y = np.cumsum(np.cos(along)) * wide / 13, 0.02 + np.cumsum(np.sin(along)) * wide / 13
        parts.append(model(net([np.column_stack([x, y, 0 * x + z]) for z in np.linspace(*ends, 3)]), material=papers[index % 2]))
    return group(parts)


def linen():
    """A bed sheet, folded over him from the left and from the right: creases go along it, and where it was tied it is drawn
    together into many. It was not a new sheet."""
    pen = Graphics(512, 1024)
    pen.no_stroke()
    pen.fill("#a19b89")
    pen.rect(0, 0, 512, 1024)
    pen.fill(fills.turbulence("#4a402c00", "#4a402cd0", type="fractalNoise", num_octaves=5, seed=6, base_frequency=(0.012, 0.006)))
    pen.rect(0, 0, 512, 1024)
    chance = np.random.default_rng(2)
    pen.no_fill()
    for tie in TIES:
        for _ in range(60):
            x, long = chance.uniform(0, 512), chance.uniform(20, 110)
            for off, paint in ((0, (0.10, 0.085, 0.06, chance.uniform(0.15, 0.5))), (3, (0.95, 0.92, 0.82, chance.uniform(0.05, 0.25)))):
                pen.stroke(paint)
                pen.stroke_width(chance.uniform(1.5, 4))
                pen.line(x + off, tie * 1024, x + off + chance.normal(0, 14), tie * 1024 + long * chance.choice((-1, 1)))
    pen.stroke("#1c1810b0")                                  # the edge that lies uppermost, sewn down
    pen.stroke_width(5)
    pen.polygon([(292 + 16 * sin(y / 90), y) for y in range(150, 940, 10)], closed=False)
    pen.stroke("#e6e0cc60")
    pen.stroke_width(3)
    pen.polygon([(286 + 16 * sin(y / 90), y) for y in range(150, 940, 10)], closed=False)
    return texture(pen, density=1)


#: Where he is tied, along him from the crown: the neck, the breast, the hips, the knees and the ankles.
TIES = (0.155, 0.30, 0.50, 0.72, 0.905)


def shrouded(tall=1.70):
    """One of the dead in his sheet, on his back along z, tied at the neck, the breast, the hips, the knees and the feet."""
    #        along the body, half as broad there, and how far it lies over the back
    shape = np.array([(0, .015, .10), (.015, .060, .10), (.05, .088, .105), (.10, .096, .105), (.145, .080, .095), (.175, .092, .085), (.20, .165, .085), (.24, .205, .09), (.32, .200, .10), (.42, .172, .10),
                      (.50, .180, .10), (.56, .172, .095), (.66, .135, .085), (.76, .108, .08), (.84, .100, .075), (.91, .075, .07), (.945, .078, .085), (.975, .070, .115), (.995, .040, .125), (1, .012, .125)])
    share = np.linspace(0, 1, 96)
    broad, lie = np.interp(share, shape[:, 0], shape[:, 1]), np.interp(share, shape[:, 0], shape[:, 2])
    turn = np.linspace(0, tau, 97)
    pinch = 1 - sum(0.10 * np.exp(-((share - tie) / 0.008)**2) for tie in TIES)
    near = sum(np.exp(-((share - tie) / 0.05)**2) for tie in TIES)[:, None]  # near a tie the cloth stands in pleats
    folds = 1 + 0.05 * np.sin(2 * turn + 7 * share[:, None]) * (1 - near) + (0.012 + 0.030 * near) * np.sin(11 * turn + 5 * np.sin(6 * share[:, None])) + 0.02 * np.sin(5 * turn - 13 * share[:, None])
    wide = (broad * pinch)[:, None] * folds
    # Arms are crossed under the linen, and stand up of it.
    arms = 0.045 * np.exp(-((share[:, None] - 0.36) / 0.05)**2) * np.clip(np.cos(turn), 0, 1)**2
    places = np.stack([wide * np.sin(turn), lie[:, None] + (0.66 * wide + arms) * np.cos(turn), np.repeat((share[:, None] - 0.5) * tall, len(turn), 1)], -1)
    cloth = material(roughness=1, specular=0.15, double_sided=True, color_texture=linen())
    cord = material("#4b3f2c", roughness=1)
    parts = [model(net(places), material=cloth)]
    for tie in TIES:
        row = places[int(tie * 95)]
        parts.append(model(net(tube(np.vstack([row, row[1:2]]) * (1.03, 1, 1) + (0, 0.002, 0), np.full(98, 0.006), 6)), material=cord))
        knot = row[0] + (0, 0.006, 0)
        parts += [sphere(0.012, position=tuple(knot), material=cord)]
        for way in (-1, 1):                                  # the ends of the cord stand up in the wind
            parts.append(model(net(tube([knot, knot + (way * 0.03, 0.05, 0.01), knot + (way * 0.05, 0.13, -0.02)], [0.004, 0.003, 0.002], 5)), material=cord))
    tail = np.linspace(0, 1, 9)                              # and so does the end of the linen
    parts.append(model(net([[(x - 0.05 + 0.03 * sin(5 * s), 0.12 + 0.34 * s, 0.76 + 0.10 * sin(4 * s + x * 9)) for x in (0, 0.05, 0.10)] for s in tail]), material=cloth))
    return group(parts)


#: Where the line hangs: across and up on the sheet, from the axis of the well.
HANGS = (-0.30, 0.56)


def sounding(sight, floors, shown):
    """The line let down to measure the well, a knot at every floor. It hangs plumb, so on the sheet it runs to the nadir, and
    its knots stand as the rings do. ``shown`` says of a floor whether it has got there."""
    red, start = material(RED, roughness=0.9, emissive=RED, emissive_strength=0.0012), level(*HANGS)
    parts = [cylinder(0.0022, sight.of.storey * 90, position=tuple(start + (0, sight.up - 0.3 - sight.of.storey * 45, 0)), material=red)]
    way = (HANGS[0] * RIGHT + (HANGS[1] + sight.lean) * UP) / np.hypot(HANGS[0], HANGS[1] + sight.lean)
    side = np.cross((0, 1, 0), way)
    for floor in range(1, floors):
        place = start - (0, sight.of.storey * floor, 0)
        knot = [sphere(0.0075, position=tuple(place), material=red)]
        if floor < 13:
            card = material(roughness=1, specular=0.1, color_texture=tag(floor, float(sight.below(floor))), double_sided=True, alpha_mode="mask", emissive="#c9bd9c", emissive_strength=0.0003)
            knot.append(model(flat(0.27, 0.099, place + RIGHT * 0.145, fold=0.006), material=card))
        if floor in RAGS:
            paint, many = RAGS[floor]
            stuff = material(paint, roughness=1, double_sided=True)
            for index in range(many):
                turn = (index - (many - 1) / 2) * 0.5
                along = -RIGHT * cos(turn) + UP * sin(turn)
                knot.append(model(flat(0.13, 0.026, place + along * 0.07, along, np.cross(along, (0, 1, 0)), fold=0.012), material=stuff))
        parts.append(group(knot, visible=shown(floor)))
    return group(parts)
