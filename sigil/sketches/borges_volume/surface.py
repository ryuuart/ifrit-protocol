"""A body made of rows of places, each with where it is on the drawing that it wears."""

import numpy as np

from sigil.world import Mesh


def sheet(places, uvs=None, flip=False, normals=None):
    """A surface through rows of places. Without ``uvs`` the drawing lies on it from edge to edge, and ``flip`` turns its front
    to the other side."""
    places = np.asarray(places, float)
    rows, columns = places.shape[:2]
    if uvs is None:
        uvs = np.dstack(np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows)))
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    below = corner + columns
    faces = np.column_stack([corner, below, corner + 1, corner + 1, below, below + 1]).reshape(-1, 3)
    if flip:
        faces = faces[:, ::-1]
    normals = None if normals is None else np.asarray(normals).reshape(-1, 3).tolist()
    return Mesh.triangles(places.reshape(-1, 3).tolist(), faces.ravel().tolist(), normals, np.asarray(uvs).reshape(-1, 2).tolist())


def lengths(line):
    """How far along a line each of its places is."""
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
