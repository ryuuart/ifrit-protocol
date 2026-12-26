"""The walls of books: shelves of painted iron and what stands on them.

A volume is made as a binder makes it: leaves sewn on five cords, so that the back has five ridges, two boards, and skin drawn
over them. No two skins took the dye alike, some volumes are handled more than others, and some are out.
"""

from functools import cache
from math import cos, sin

import numpy as np
from borges_library.numbering import BOOKS, SHELVES, SYMBOLS

from sigil import Graphics
from sigil.color import rgba
from sigil.world import Mesh, cuboid, cylinder, group, material, model, texture

from .storey import around, iron, on_floors

WALLS = np.radians([60, 120, 240, 300])
CORDS = np.linspace(0.17, 0.86, 5)
#: Skins, by how many of them there are: vellum, which is not dyed, calf of three browns, and sheep dyed black, green and red.
SKINS = ["#8f8468", "#84785c", "#5c4631", "#4a3623", "#584330", "#3a2a1b", "#6b563c", "#262421", "#22252a", "#28372f", "#41201b", "#4a3623"]


def places(of):
    """Where the volumes of a shelf stand, along it from its middle."""
    return (np.arange(BOOKS) + 0.5) * of.run / BOOKS - of.run / 2


@cache
def backs(of, seed):
    """The backs of a wall in one drawing, as the binder left them and hands have: rubbed at head and tail."""
    chance = np.random.default_rng(seed)
    pen = Graphics(of.face * 900, of.high * 900)
    pen.no_stroke()
    pen.fill("#080a09")
    pen.rect(0, 0, pen.width, pen.height)
    pen.text_align("center", "alphabetic")
    pen.scale(900)
    pen.translate(of.face / 2, of.high)
    tall, wide = of.page[1] + 0.006, of.run / BOOKS * 0.955
    for foot in of.shelf_tops:
        for x in places(of):
            skin = np.array(rgba(SKINS[chance.integers(len(SKINS))])[:3])
            pale, left = skin[1] > 0.45, x - wide / 2
            skin = skin * chance.uniform(0.74, 1.1)
            pen.fill(tuple(np.clip(skin, 0, 1)))
            pen.rect(left, -foot - tall, wide, tall)
            for up, high in ((0, 0.022), (tall - 0.024, 0.024)):
                pen.fill((0.62, 0.54, 0.42, chance.uniform(0.1, 0.6)))
                pen.rect(left, -foot - up - high, wide, high)
            if not pale:
                pen.fill(["#3a1612", "#131210"][chance.integers(2)])
                pen.rect(left, -foot - 0.80 * tall, wide, 0.125 * tall)
            for cord in CORDS:
                pen.fill((0.02, 0.018, 0.012, 0.6))
                pen.rect(left, -foot - cord * tall + 0.003, wide, 0.006)
                pen.fill((0.85, 0.78, 0.62, chance.uniform(0.1, 0.4)))
                pen.rect(left, -foot - cord * tall - 0.004, wide, 0.006)
                if not pale:
                    pen.fill((0.78, 0.66, 0.38, chance.uniform(0.0, 0.7)))
                    pen.rect(left, -foot - cord * tall - 0.013, wide, 0.0018)
            pen.fill("#2a1c12" if pale else "#b99c5c")       # what is on a back does not say what is in the book
            word = "".join(chance.choice(list(SYMBOLS[1:23]), chance.integers(3, 6))).upper()
            pen.text(word, x, -foot - 0.725 * tall, font_family="Bodoni 72", font_size=0.0145, font_weight=700)
            for side in (0, wide * 0.9):
                pen.fill((0.01, 0.01, 0.008, 0.5))
                pen.rect(left + side, -foot - tall, wide * 0.1, tall)
    return texture(pen, density=1)


@cache
def volumes(of, seed, out=()):
    """The volumes of a wall as bodies: a rounded back with its cords, two boards, and between them a block of leaves that is
    lower than they are, so that from over it dust is seen lying in there."""
    chance = np.random.default_rng(seed)
    tall = of.page[1] + 0.006
    ups, raised = [tall, tall - 0.004], [-0.003, 0.0]
    for up in reversed(CORDS * tall):
        ups += [up + 0.007, up + 0.003, up - 0.003, up - 0.007]
        raised += [0, 0.004, 0.004, 0]
    ups, raised = np.array([*ups, 0.004, 0]), np.array([*raised, 0, -0.003])
    across = np.linspace(-1, 1, 7)
    round_back = 0.013 * np.sqrt(1 - 0.92 * across**2)
    rows, columns = len(ups), len(across)
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1)
    points, mapped, every, blocks, covers = [], [], [], [], []
    for shelf in range(SHELVES):
        for volume, along in enumerate(places(of)):
            if (shelf, volume) in out:
                continue
            foot, forward = of.shelf_tops[shelf], chance.uniform(-0.012, 0.008)
            if chance.random() < 0.03:
                forward = 0.05                               # left half drawn
            x, y = np.meshgrid(across * of.run / BOOKS * 0.482, ups)
            every.append(faces + len(points) * rows * columns)
            points.append(np.stack([along + x, foot + y, of.deep - 0.034 + forward + round_back + raised[:, None]], -1).reshape(-1, 3))
            mapped.append(np.stack([(along + x) / of.face + 0.5, 1 - (foot + y) / of.high], -1).reshape(-1, 2))
            blocks.append((along, foot + of.page[1] / 2 - 0.004, of.deep - 0.034 + forward - of.page[0] / 2))
            covers += [(along + side * (of.thick / 2 - 0.003), foot + tall / 2, of.deep - 0.035 + forward - of.page[0] / 2) for side in (-1, 1)]
    mesh = Mesh.triangles(np.concatenate(points).tolist(), np.concatenate(every).ravel().tolist(), uvs=np.concatenate(mapped).tolist())
    return mesh, np.array(blocks), np.array(covers)


def cases(of, floors, seed, out=()):
    """The iron of four walls on some floors, and their books apart from it, since they come after it."""
    painted = material(roughness=0.65, specular=0.45, color_texture=iron(1024, 128))
    leaves, cover = material("#8a8168", roughness=1, specular=0), material("#4a3626", roughness=0.7)
    levels, books = of.shelf_tops - of.board / 2, []
    for index, turn in enumerate(WALLS):
        mesh, blocks, covers = volumes(of, index % 2, out)
        place, turned = around(of, turn)
        way = np.array([[cos(turn), 0, -sin(turn)], [0, 1, 0], [sin(turn), 0, cos(turn)]])
        books += [
            on_floors(of, floors, model(mesh, material=material(color_texture=backs(of, seed + index), roughness=0.6, specular=0.5)), place, turned),
            on_floors(of, floors, cuboid(of.thick - 0.010, of.page[1] - 0.008, of.page[0] - 0.012, material=leaves), place + blocks @ way, turned),
            on_floors(of, floors, cuboid(0.0045, of.page[1] + 0.006, of.page[0], material=cover), place + covers @ way, turned)]
    walls = WALLS[:, None]
    frame = [
        on_floors(of, floors, cuboid(of.face, 0.012, of.deep, material=painted), *around(of, walls, of.deep / 2, 0, of.shelf_tops - 0.006)),
        on_floors(of, floors, cuboid(of.face, of.board, 0.008, material=painted), *around(of, walls, of.deep - 0.004, 0, levels)),
        on_floors(of, floors, cuboid(of.face, of.high, 0.012, material=material("#0a0e0c", roughness=0.9)), *around(of, WALLS, 0.006, 0, of.high / 2)),
        on_floors(of, floors, cuboid(of.face, of.plinth, of.deep - 0.02, material=painted), *around(of, WALLS, of.deep / 2 - 0.01, 0, of.plinth / 2)),
        on_floors(of, floors, cuboid(of.upright, of.high, of.deep + 0.008, material=painted), *around(of, walls, of.deep / 2, np.array([-1, 1]) * (of.face - of.upright) / 2, of.high / 2)),
    ]
    return frame, books


def shut(of, skin):
    """A closed volume that lies flat."""
    leather = material(skin, roughness=0.6, specular=0.5)
    wide, long = of.page
    return [cuboid(wide, 0.0045, long + 0.006, position=(0, side * (of.thick / 2 - 0.002), 0), material=leather) for side in (-1, 1)] + [
        cuboid(wide - 0.010, of.thick - 0.009, long - 0.006, position=(-0.004, 0, 0), material=material("#a29878", roughness=1, specular=0)),
        cylinder(of.thick / 2, long + 0.004, position=(wide / 2 - 0.003, 0, 0), rotation=(np.pi / 2, 0, 0), scale=(0.5, 1, 1), material=leather)] + [
        cylinder(of.thick / 2 + 0.003, 0.012, position=(wide / 2 - 0.003, 0, long / 2 - cord * long), rotation=(np.pi / 2, 0, 0), scale=(0.5, 1, 1), material=leather) for cord in CORDS]


def piles(of, floor, lying):
    """Volumes that somebody took down and did not put back: by the side they lie at, how far along it, and how each is turned."""
    made = []
    for side, along, turns in lying:
        turned = np.radians(side)
        place = around(of, turned, of.deep + 0.215, along)[0][0] - (0, of.storey * floor, 0)
        made.append(group([group(shut(of, ("#4f2620", "#6a5138", "#2f3f38", "#9c8e6e")[(index + floor) % 4]), position=(0.012 * index, of.thick * (index + 0.5) + 0.003, 0), rotation=(0, turned + turn, 0))
                           for index, turn in enumerate(turns)], position=tuple(place)))
    return made
