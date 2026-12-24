"""What surrounds a scene, as a picture of it that lights the scene and is mirrored in it."""

from __future__ import annotations

import math
from dataclasses import dataclass

from sigil import _angle as angles
from sigil._checked import number
from sigil._drawn import Drawing
from .materials import Texture, texture

__all__ = ["Environment", "environment"]


@dataclass(frozen=True, eq=False)
class Environment:
    """The surroundings of a scene as a panorama, which lights every surface and is what a smooth one mirrors."""

    #: Everything round a point on one sheet twice as wide as it is high.
    texture: Texture
    #: What white in the panorama stands for, in candela per square metre.
    brightness: float = 1000.0
    #: How far the surroundings are turned about the y axis, in radians,
    #: anticlockwise seen from above.
    rotation: float = 0.0

    def _is(self, other: "Environment") -> bool:
        """Whether two are one panorama, as bright and turned as far."""
        return (self.texture._identity() == other.texture._identity()
                and (self.brightness, self.rotation) == (other.brightness, other.rotation))

    def describe(self) -> str:
        return (f"environment {self.texture.describe()}"
                + ("" if self.brightness == 1000.0 else f" at {self.brightness:g} candela per square metre")
                + ("" if self.rotation == 0.0 else f" turned {math.degrees(self.rotation):.6g}deg"))


def environment(source: Texture | Drawing, *, brightness: float = 1000.0, rotation: float | str = 0.0) -> Environment:
    """The surroundings of a scene, as ``scene(..., environment=...)`` takes them.

    ``source`` is a panorama, given as whatever :func:`texture` takes: a
    maker, a composition, an image, or ``texture(picture, width, height)``.
    It is an equirectangular one, everything round a point on one sheet
    twice as wide as it is high. The way round runs across it and the way
    up along it: its middle is what is seen looking along -z, as a camera
    in front of the scene does, and its top is what is straight above.

    ``brightness`` is what white in the panorama stands for, in candela
    per square metre. At an exposure of 1 about 1000 shows a white matte
    surface under a white panorama as white. Nothing in the panorama is
    brighter than its white, so a sun painted in it lights no more than a
    white wall would and casts no shadows: give the scene a light as well.
    ``rotation`` turns the
    surroundings about the y axis, anticlockwise seen from above, in
    radians or as CSS text, such as ``"45deg"``.
    """
    if isinstance(source, str):
        raise TypeError(f"an environment is a picture of the surroundings, not the name '{source}': "
                        "pass a drawing of them, or the image read from that file")
    if isinstance(source, Environment):
        raise TypeError("this is an environment already, and one is made from its drawing: "
                        "pass it to scene(environment=...) as it is, or its texture here")
    panorama = texture(source)
    width, height = panorama._size()
    if not 0.99 <= width / (2.0 * height) <= 1.01:
        raise ValueError("an environment is a panorama of everything round a point, twice as wide as it is high, "
                         f"not {panorama.describe()}: draw it {2 * height:g} by {height:g}")
    return Environment(panorama, number("brightness", brightness, "candela per square metre, 0 or more", least=0.0),
                       angles.read("rotation", rotation))
