"""A camera in a photographer's words: a lens in millimetres on a film 24 high and 36 wide, and what follows from where it stands."""

from __future__ import annotations

from math import asin, atan, atan2, tan

import numpy as np

from sigil.world import camera

FILM_HIGH, FILM_WIDE = 24.0, 36.0


def fov(millimetres: float, share: float = 1.0) -> float:
    """The angle that a lens sees from the bottom of the film to its top, or of a sheet ``share`` times as high."""
    return 2 * atan(FILM_HIGH * share / 2 / millimetres)


def shot(eye, toward, millimetres: float = 50, **said):
    """A camera at a place, looking at another, through a lens."""
    return camera(tuple(eye), tuple(toward), fov=fov(millimetres), **said)


def axes(eye, toward, up=(0, 1, 0)) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The ways ahead, to the right and to the head of a camera, each one unit long."""
    ahead = np.subtract(toward, eye).astype(float)
    ahead /= np.linalg.norm(ahead)
    right = np.cross(ahead, up)
    right /= np.linalg.norm(right)
    return ahead, right, np.cross(right, ahead)


class Seen:
    """Where points of a scene fall in the picture that a camera takes, many at once, as numbers.

    A scene says it of one point at a time and only once it is on the page, and a curve in space says it of itself. The brackets, the
    rings and the horizon of this sheet are asked of pictures that were taken before there was a page.
    """

    def __init__(self, view, width: float, height: float):
        self.eye, self.width, self.height = np.array(tuple(view.position), float), width, height
        self.ahead, self.right, self.up = axes(tuple(view.position), tuple(view.target), tuple(view.up))
        self.flat = view.orthographic is not None
        self.zoom = height / (view.orthographic if self.flat else 2 * tan(view.fov / 2))

    def depth(self, points) -> np.ndarray:
        """How far each lies before the camera, along the way it looks."""
        return (np.asarray(points, float) - self.eye) @ self.ahead

    def __call__(self, points) -> np.ndarray:
        """x and y in the picture, a row for each point."""
        away = np.asarray(points, float) - self.eye
        far = 1.0 if self.flat else away @ self.ahead
        return np.stack([self.width / 2 + self.zoom * (away @ self.right) / far, self.height / 2 - self.zoom * (away @ self.up) / far], axis=-1)

    def ways(self, places) -> np.ndarray:
        """The way from the eye through each place of the picture, one unit long as it is counted along the look."""
        places = np.asarray(places, float)
        return (self.ahead + (places[..., :1] - self.width / 2) / self.zoom * self.right - (places[..., 1:] - self.height / 2) / self.zoom * self.up)


def turns(eye, toward, up=(0, 1, 0)) -> tuple[float, float, float]:
    """The three turns of a body whose front is -z, so that it stands as a camera there is turned."""
    ahead, right, head = axes(eye, toward, up)
    return atan2(head[2], -ahead[2]), -asin(max(-1.0, min(1.0, right[2]))), atan2(right[1], right[0])
