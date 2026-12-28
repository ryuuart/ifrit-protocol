"""Colours given at the points of a mesh, worn by it. A ``Mesh`` has a lane for places on a drawing and none for colour, so a drawing is made that holds them."""

import numpy as np

from sigil import io
from sigil.world import Mesh, material, model, texture


def dyed(mesh: Mesh, colors, *, stuff: dict | None = None, **placed):
    """A mesh with a colour at each of its points, from 0 to 1 as a picture has it, and between the points what lies between.

    Every triangle is given four dots of a drawing to itself, three of them at its corners and the fourth so that the way from one to
    the other is straight. Its corners are then no other triangle's, and three times as many.
    """
    positions, normals, _, indices = (np.asarray(lane) for lane in mesh.measures)
    first, second, third = np.asarray(colors, "f4")[indices.reshape(-1, 3)].swapaxes(0, 1)
    count = len(first)
    across = int(np.ceil(np.sqrt(count)))
    up = -(-count // across)
    row, column = np.divmod(np.arange(count), across)
    dots = np.zeros((2 * up, 2 * across, 3), "f4")
    dots[2 * row, 2 * column], dots[2 * row, 2 * column + 1], dots[2 * row + 1, 2 * column] = first, second, third
    dots[2 * row + 1, 2 * column + 1] = np.clip(second + third - first, 0, 1)
    corner = np.array([(0.5, 0.5), (1.5, 0.5), (0.5, 1.5)])
    on_drawing = (2 * np.column_stack([column, row])[:, None] + corner) / (2 * across, 2 * up)
    made = Mesh.triangles(positions[indices], np.arange(3 * count), normals[indices], on_drawing.reshape(-1, 2))
    return model(made, material=material(color_texture=texture(io.image(dots)), **(stuff or {"roughness": 0.8})), **placed)


def matched(places, colors, mesh: Mesh):
    """The colour of each point of a mesh, by the points of a file that stand at the same places."""
    here = np.asarray(mesh.measures[0], "f4")
    _, which = np.unique(np.concatenate([np.asarray(places, "f4"), here]), axis=0, return_inverse=True)
    which = which.ravel()
    held = np.zeros((which.max() + 1, 3))
    held[which[:len(places)]] = colors
    return held[which[len(places):]]
