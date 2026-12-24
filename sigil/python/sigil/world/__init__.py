"""A scene in three dimensions, as values, and the world that renders one.

A :class:`Scene` is a camera, lights and objects, each object a shape and
what it is made of. What an object is made of is where the rest of a
sketch comes in. A material's ``texture`` is another maker (a
:class:`~sigil.Graphics`, a :class:`~sigil.page.Page`, another
:class:`World`), an image, or a picture with a size, so a page that was
laid out and typeset is the face of a lit surface.

What surrounds the scene can be a drawing as well: an
:func:`environment` is a panorama that lights every surface, is mirrored
in the smooth ones and may be seen behind them all.

A :class:`World` is the maker: a sketch holds one, hands it a scene with
:meth:`World.render`, and shows it like any other maker. It is rendered
on the graphics device when what shows it is painted.

Lengths are in the scene's own units, with x to the right, y up and z
toward the viewer. Angles are in radians. Light is in the units a
physically based renderer expects: lux for a sun, lumens for a lamp, a
spot and a rectangle, candela per square metre for what surrounds them.
An object keeps its identity from one frame to the next by its ``key``,
or by its place among the scene's objects when it has none.
"""

from .lights import lamp, lumens, rect_light, spot, sun
from .materials import Material, material, texture
from .objects import (
    Mesh, Object, bent, box, cylinder, dodecahedron, group, instances, lathe, parametric, polyhedron, relief, shape,
    sheet, sphere, torus,
)
from .scenes import Scene, World, scene
from .surroundings import environment
from .values import turn
from .view import camera, facing

__all__ = [
    "Material", "Mesh", "Object", "Scene", "bent", "box", "camera", "cylinder", "dodecahedron", "environment", "facing",
    "group", "instances", "lamp", "lathe", "lumens", "material", "parametric", "polyhedron", "rect_light", "relief",
    "scene", "shape", "sheet", "sphere", "spot", "sun", "texture", "torus", "turn", "World",
]
