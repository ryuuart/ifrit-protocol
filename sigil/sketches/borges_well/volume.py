"""The volume that is let go: two boards in leather, and its leaves, which the wind of the fall holds apart.

It lies open where most of the word stands. A leaf is two pages, and no page of the library is like another, so each has what
the numbering puts there. Paper is thin: of the light that falls on one side of a leaf a part comes out at the other.
"""

import numpy as np
from borges_library.numbering import COLUMNS, LINES, SYMBOLS, number_of, text_of

from sigil import Gradient, Graphics, fills
from sigil.world import Mesh, cuboid, group, material, model, texture

from .surface import net

#: The leaves that stand up from either block, from the middle outward: at what turn from level each leaves the fold, how much it
#: is bent on its way to the edge, and how much more at its foot than at its head.
STANDING = [(57, -34, 9), (37, -12, -12), (22, -9, 10)]
LEANING = [(124, 26, -10), (147, 5, 12), (161, 9, -8)]


def printed(of, letters, right):
    """A page as it is printed, browner toward the edges, where air gets at it, and grey in the fold."""
    pen = Graphics(of.page[0] * 2400, of.page[1] * 2400)
    wide, high = pen.width, pen.height
    pen.no_stroke()
    inner = 0 if right else wide
    pen.fill(Gradient.linear(inner, 0, wide - inner, 0, [("#4d4738", 0), ("#7d7560", 0.06), ("#948b72", 0.22), ("#90866b", 0.85), ("#73684e", 1)]))
    pen.rect(0, 0, wide, high)
    pen.fill(fills.turbulence("#5a462600", "#5a462680", type="fractalNoise", num_octaves=4, seed=ord(letters[0]) + ord(letters[1]), base_frequency=(0.006, 0.006)))
    pen.rect(0, 0, wide, high)
    pen.fill("#0e0a07")
    left, top, step, line = wide * (0.13 if right else 0.10), high * 0.09, wide * 0.77 / COLUMNS, high * 0.80 / LINES
    pen.text_style("Courier New", step / 0.6, font_weight=700)
    for index in range(LINES):
        pen.text(letters[index * COLUMNS:(index + 1) * COLUMNS], left, top + (index + 0.8) * line)
    return texture(pen, density=1)


def open_volume(of, address, page, opens=0.6):
    """The volume of an address, open at a page, its hinge along z, seen from over it: two blocks of leaves that dive to the fold,
    on two boards, and the leaves between them; and how far out they reach."""
    letters = np.frombuffer(SYMBOLS.encode(), np.uint8)[text_of(number_of(*address))].tobytes().decode()
    long_ = LINES * COLUMNS
    text = lambda number: letters[(number - 1) * long_:number * long_]
    paper = lambda number: material(roughness=1, specular=0.08, diffuse_transmission=0.22, color_texture=printed(of, text(number), number % 2 == 1))
    across, parts, reaches = np.linspace(0, 1, 13), [], []
    wide, long = of.page
    edge, leather = material("#948b72", roughness=1, specular=0.1, double_sided=True, diffuse_transmission=0.35), material("#4c3120", roughness=0.6)
    ends = (-long / 2, long / 2)
    left = page - page % 2                                   # of the two pages that lie open together the even one is on the left
    for side, number in ((-1, left - 2 * len(LEANING)), (1, left + 1 + 2 * len(STANDING))):
        rise = of.thick * 0.52 * (1 - np.exp(-across * 9)) * (1 - 0.10 * across) + 0.10 * across * opens
        x = side * across * wide
        parts.append(model(net([np.column_stack([x, rise + 0.004, 0 * x + z])[::side] for z in ends]), material=paper(number)))
        parts.append(model(Mesh.grid([[(x[-1], y, z) for y in (rise[-1] + 0.004, 0.10 * opens - 0.006)] for z in ends]), material=edge))
        for z in ends:
            parts.append(model(Mesh.grid([np.column_stack([x, y, 0 * x + z]).tolist() for y in (rise + 0.004, 0.10 * across * opens - 0.006)]), material=edge))
        parts.append(cuboid(wide + 0.008, 0.006, long + 0.014, position=(side * (wide / 2 + 0.004), 0.05 * opens - 0.004, 0), rotation=(0, 0, side * 0.10 * opens / wide), material=leather))
    # The leaves are sewn through the fold, and where the thread goes there is no seeing between them.
    parts.append(model(Mesh.grid([[(x, 0.0125, z) for x in (-0.006, 0.006)] for z in ends]), material=material("#4d4738", roughness=1, specular=0, double_sided=True)))
    share, down = np.meshgrid(np.linspace(0, 1, 29), np.linspace(-0.5, 0.5, 15))
    for leaves, first in ((STANDING, left + 1), (LEANING, left - 1)):
        for index, (turn, bend, twist) in enumerate(leaves):
            # Held at the fold, a leaf bends more the farther from it, for all the wind past that place bears on it.
            along = np.radians(turn + bend * share**1.4 + twist * (down + 0.3 * np.sin(5 * share + index)) * share**1.7)
            step = wide / (share.shape[1] - 1)
            run = lambda part: np.concatenate([np.zeros((len(part), 1)), np.cumsum((part[:, 1:] + part[:, :-1]) / 2, 1)], 1) * step
            out = 0.0016 * (len(leaves) - index) * (1 if leaves is STANDING else -1)
            places = np.stack([run(np.cos(along)) + out, 0.012 + run(np.sin(along)), down * long], -1)
            reaches.append(places[::7, ::7].reshape(-1, 3))
            facing = np.stack([-np.sin(along), np.cos(along), 0 * along], -1) * 0.0003
            recto = first + (2 * index if leaves is STANDING else -2 * index)
            parts.append(model(net(places + facing), material=paper(recto)))
            parts.append(model(net((places - facing)[:, ::-1]), material=paper(recto + 1)))
    boards = np.array([(x, y, z) for x in (-wide - 0.01, wide + 0.01) for y in (-0.01, of.thick + 0.06) for z in ends])
    return group(parts), np.concatenate([*reaches, boards])
