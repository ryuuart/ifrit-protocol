"""What surrounds a scene, as a picture of it that lights the scene and is mirrored in it."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from sigil import _angle as angles
from sigil._checked import number
from sigil.compositor import Drawing
from sigil.elements import following
from sigil.signals import computed
from sigil.signals import owner as owners
from .materials import Texture, texture
from .thing import Amount, is_following

__all__ = ["Environment", "environment"]


@dataclass(frozen=True, eq=False)
class Environment:
    """The surroundings of a scene as a panorama, which lights every surface and is what a smooth one mirrors."""

    #: Everything round a point on one sheet twice as wide as it is high.
    texture: Texture
    #: What white in the panorama stands for, in candela per square metre.
    intensity: float = 1000.0
    #: How far the surroundings are turned about the y axis, in radians,
    #: anticlockwise seen from above.
    rotation: float = 0.0
    #: How many times as much of it a surface scatters, and how many times as much one mirrors.
    diffuse: float = 1.0
    specular: float = 1.0

    def _weighed(self) -> tuple[float, ...]:
        return self.intensity, self.rotation, self.diffuse, self.specular

    def _is(self, other: "Environment") -> bool:
        """Whether two are one panorama, as bright, turned as far and weighed alike."""
        return self.texture._identity() == other.texture._identity() and self._weighed() == other._weighed()

    def describe(self) -> str:
        return (f"environment {self.texture.describe()}"
                + ("" if self.intensity == 1000.0 else f" at {self.intensity:g} candela per square metre")
                + ("" if self.rotation == 0.0 else f" turned {math.degrees(self.rotation):.6g}deg")
                + ("" if self.diffuse == 1.0 else f" scattered {self.diffuse:g} times")
                + ("" if self.specular == 1.0 else f" mirrored {self.specular:g} times"))


def environment(source: Texture | Drawing, *, intensity: Amount = 1000.0, rotation: Amount | str = 0.0,
                diffuse: Amount = 1.0, specular: Amount = 1.0) -> Environment:
    """The surroundings of a scene, as ``scene(..., environment=...)`` takes them.

    ``source`` is a panorama, given as whatever :func:`texture` takes: a
    maker, a composition, an image, or ``texture(picture, width, height)``.
    It is an equirectangular one, everything round a point on one sheet
    twice as wide as it is high. The way round runs across it and the way
    up along it: its middle is what is seen looking along -z, as a camera
    in front of the scene does, and its top is what is straight above.

    ``intensity`` is what white in the panorama stands for, in candela
    per square metre. At an exposure of 1 about 1000 shows a white matte
    surface under a white panorama as white. Nothing in the panorama is
    brighter than its white, so a sun painted in it lights no more than a
    white wall would and casts no shadows: give the scene a light as well.
    ``rotation`` turns the surroundings about the y axis, anticlockwise
    seen from above, in radians or as CSS text, such as ``"45deg"``.

    ``diffuse`` is how many times as much of that light a surface
    scatters, which is what lights a matte one, and ``specular`` how many
    times as much one mirrors, in its clear coat and its sheen too. What
    a rough metal mirrors more than once before it leaves goes by
    ``diffuse``, so such a one is black only with both at 0.
    ``intensity`` is of both. A panorama that is seen as the background
    is as bright whatever they are.

    In the body of a component each of the four may be a signal or a
    computed. What it answers is then a computed of the surroundings, which
    ``scene(environment=...)`` and ``background`` follow.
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
    weighed = {"intensity": intensity, "rotation": rotation, "diffuse": diffuse, "specular": specular}
    if owners._place is owners.BODY and is_following((*weighed.values(),)):
        followed = [*following.sources((*weighed.values(),))]
        return computed(lambda: _weighed(  # type: ignore[return-value]
            panorama, **following.bound(weighed, {each: each() for each in followed})))
    return _weighed(panorama, **weighed)


def _weighed(panorama: Texture, *, intensity: Any, rotation: Any, diffuse: Any, specular: Any) -> Environment:
    """A panorama as the surroundings, with numbers for how bright it is and how far it is turned."""
    times = "how many times as much of the surroundings is {}, 0 or more"
    return Environment(panorama, number("intensity", intensity, "candela per square metre, 0 or more", least=0.0),
                       angles.read("rotation", rotation),
                       number("diffuse", diffuse, times.format("scattered"), least=0.0),
                       number("specular", specular, times.format("mirrored"), least=0.0))
