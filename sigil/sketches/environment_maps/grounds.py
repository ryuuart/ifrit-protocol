"""What is under a set and behind it: the ground laid from a sheet, the walls stood from one, and a place drawn as closely as one camera sees it."""

from collections.abc import Callable
from dataclasses import replace
from math import cos, pi, sin, tan
from typing import NamedTuple

import numpy as np

from sigil import io
from sigil.world import Mesh, camera, material

from environment_maps.light import coded, ways
from environment_maps.places import EYE, TRIPOD, UP, Place, before, met

METRE = 10                                      # of a scene's own units. Under a few of those across, a sun's shadows are ragged


class View(NamedTuple):
    """Where a picture is seen from, in metres, and how much it has in it from its top to its foot."""

    position: tuple
    target: tuple
    high: float                                 # radians

    def camera(self):
        def scaled(place):
            return tuple(METRE * part for part in place)
        return camera(scaled(self.position), scaled(self.target), fov=self.high, near=0.02 * METRE, far=1500 * METRE)

    @property
    def axes(self) -> np.ndarray:
        """To its right, up in it, and into it."""
        into = np.subtract(self.target, self.position)
        into = into / np.linalg.norm(into)
        right = np.cross(into, UP)
        right /= np.linalg.norm(right)
        return np.array([right, np.cross(right, into), into], np.float32)

    def ways(self, across, down, shape: float) -> np.ndarray:
        """The way through each place of a picture so many times as wide as it is high, both counted from 0 to 1."""
        half = tan(self.high / 2)
        x, y = np.broadcast_arrays(np.asarray((2 * across - 1) * half * shape, np.float32), np.asarray((1 - 2 * down) * half, np.float32))
        sees = np.stack([x, y, np.ones_like(x)], -1) @ self.axes
        return sees / np.linalg.norm(sees, axis=-1, keepdims=True)


def about(turn: float) -> np.ndarray:
    """What turns a row that is a way by so many radians to the left."""
    return np.array([[cos(turn), 0, -sin(turn)], [0, 1, 0], [sin(turn), 0, cos(turn)]], np.float32)


# How a ground is made.

def dull(drawing):
    """A ground that waits for light. One that is fully rough is not evenly dull: it is lighter to who looks along it, and this is nearly even."""
    return material(color_texture=drawing, roughness=0.42, specular=0, double_sided=True)


def wet(drawing, water):
    """The same with water on it, a clear coat as thick as is drawn, which mirrors whatever is round it from any height."""
    return replace(dull(drawing), clearcoat_texture=water, clearcoat_roughness=0.06)


def glowing(drawing, white: float):
    """What was seen, and so is lit already: as light of its own, of which ``white`` is the most."""
    return material("black", roughness=1, specular=0, emissive="white", emissive_texture=drawing, emissive_strength=white, double_sided=True)


def surface(through: Callable, columns: int, rows: int, facing=None) -> Mesh:
    """A surface through a place for each part of a drawing, all of them asked for at once: across it and down it, from 0 to 1."""
    across, down = np.meshgrid(np.linspace(0, 1, columns + 1), np.linspace(0, 1, rows + 1))
    points = np.stack(np.broadcast_arrays(*through(across, down)), -1)
    return Mesh.grid(points.tolist(), None if facing is None else [[facing] * (columns + 1)] * (rows + 1))


# From a sheet.

def laid(across, down):
    """Where the way to a place of the sheet's lower half meets the ground, for a tripod as high as the middle of the sheet was."""
    steep = pi / 2 * (0.0006 + 0.9994 * down)
    away = TRIPOD / np.tan(steep)
    return away * np.sin(2 * pi * (across - 0.5)), 0, -away * np.cos(2 * pi * (across - 0.5))


GROUND = surface(laid, 128, 128, facing=UP)


def stood_up(walls, thing=None) -> Mesh:
    """A whole sheet on the inside of a box, and on a thing that stands in it: each way as far off as what it meets.

    A line of the mesh goes along every edge of the box, so that no face of it is cut across a corner.
    """
    (left, _, front), (right, high, rear) = walls
    round_ = np.unique(np.concatenate([np.linspace(-pi, pi, 257), np.arctan2([left, right, right, left], [-front, -front, -rear, -rear])]))
    x, z = np.sin(round_), -np.cos(round_)
    away = np.minimum(np.where(x > 0, right, -left) / np.maximum(np.abs(x), 1e-6), np.where(z > 0, rear, -front) / np.maximum(np.abs(z), 1e-6))
    top, foot = np.arctan2(away, high - TRIPOD), pi - np.arctan2(away, TRIPOD)
    part = np.linspace(0, 1, 48, endpoint=False)[:, None]
    down = np.concatenate([part * top, top + part * (foot - top), foot + part * (pi - foot), np.full((1, len(round_)), pi)])
    sees = ways(round_, down)
    with np.errstate(all="ignore"):
        point, facing = met(sees, EYE, *walls)
        if thing:
            point, *_ = before(sees, EYE, *thing, point, facing)
    rows, columns = down.shape
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1)
    on_it = np.stack([np.broadcast_to(round_ / (2 * pi) + 0.5, down.shape), down / pi], -1)
    return Mesh.triangles(point.reshape(-1, 3).tolist(), faces.ravel().tolist(), uvs=on_it.reshape(-1, 2).tolist())


# From the place itself, for one camera that stays where it is.

def drawn_close(place: Place, turn: float, view: View, wide: int, high: int) -> list:
    """All that a picture has of a place behind the set, drawn as finely as the picture is, and its ground, which waits for light.

    Each is a form and what it is made of, for a ``model`` in whichever scene has that picture.
    """
    shape, back = wide / high, about(-turn)
    eye = np.array(view.position, np.float32) @ back
    grain = np.random.default_rng(1).random((high, wide, 1), np.float32)

    def looks(across, down):
        return view.ways(across, down, shape) @ back

    across, down = (np.arange(wide) + 0.5) / wide, ((np.arange(high) + 0.5) / high)[:, None]
    sees = looks(across, down)
    # A floor seen along itself has whole boards in the height of a pixel, so each is the mean of three.
    light = sum(place.seen(looks(across, down + part / 3 / high), eye) for part in (-1, 0, 1)) / 3 * place.level
    white, away = float(light.max()), 1200
    right, up, into = view.axes
    corner = np.array(view.position) + away * into
    half = away * tan(view.high / 2)

    def far_off(across, down):
        return np.moveaxis(corner + half * ((2 * across - 1)[..., None] * shape * right + (1 - 2 * down)[..., None] * up), -1, 0)
    behind = surface(far_off, 1, 1), glowing(io.image(coded(light, white, grain)), white)

    level = float(np.interp(0, -sees[:, 0, 1], down[:, 0]))         # where the horizon is in the picture, which lies level
    if place.ground is None or level > 0.98:
        return [behind]
    top = level + 0.004
    row = int(top * high)

    def on_it(sees):
        far = np.minimum(eye[1] / np.maximum(-sees[..., 1], 1e-4), 900)
        if place.walls:                         # it ends where they stand
            with np.errstate(all="ignore"):
                far = np.minimum(far, np.linalg.norm(met(sees, eye, *place.walls)[0] - eye, axis=-1))
        return eye[0] + sees[..., 0] * far, eye[2] + sees[..., 2] * far, far
    paint, water = (sum(each) / 3 for each in zip(*(place.ground(*on_it(looks(across, down[row:] + part / 3 / high))) for part in (-1, 0, 1))))
    top = row / high

    def through(across, down):
        x, z, _ = on_it(looks(across, top + (1 - top) * down))
        point = np.stack([x, np.zeros_like(x), z], -1) @ about(turn)
        return np.moveaxis(point, -1, 0)
    drawing = io.image(coded(paint, 1, grain[row:]))
    made = wet(drawing, io.image(np.repeat(np.round(255 * water[..., None]), 3, -1).astype(np.uint8))) if water.any() else dull(drawing)
    return [behind, (surface(through, 48, 128, facing=UP), made)]
