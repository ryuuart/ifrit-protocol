"""A scene in three dimensions, as values, and the world that renders one.

A :class:`Scene` is a camera, lights and objects, each object a shape and
what it is made of. What an object is made of is where the rest of a
sketch comes in. A material's ``color_texture`` is another maker (a
:class:`~sigil.Graphics`, a :class:`~sigil.page.Page`, another
:class:`World`), an image, or a picture with a size, so a page that was
laid out and typeset is the face of a lit surface.

What surrounds the scene can be a drawing as well: an
:func:`environment` is a panorama that lights every surface, is mirrored
in the smooth ones and may be seen behind them all.

A :class:`World` is the maker: a sketch holds one, hands it a scene with
:meth:`World.render`, and shows it like any other maker. It is rendered
on the graphics device when what shows it is painted.

In a sketch that is a function there is no world to hand anything to. There
:func:`scene` is an element of the page, and each call of a shape, a
light, a camera, a group or a material answers a thing that is there from
then on: it is assigned to, as in ``ball.position.x = 2``, and takes a signal
or a computed wherever it takes a value.

Lengths are in the scene's own units, with x to the right, y up and z
toward the viewer. An angle is a number of radians or text such as
``"40deg"``. Light is in the units a
physically based renderer expects: lux for a directional light, lumens
for a point light, a spot light, a rectangle and a disc, candela per
square metre for what surrounds them. An object keeps its identity from one frame to the next by its ``key``,
or by its place among the scene's objects when it has none.
"""

from sigil._mesh import Mesh
from .lights import directional_light, disk_light, lumens, point_light, rect_light, spot_light
from .materials import Material, material, texture
from .measuring import Intersection, Projected, Ray
from .objects import (
    Body, Group, Object, cuboid, curved_plane, cylinder, dodecahedron, group, heightfield, instances, lathe, model,
    parametric, plane, polyhedron, sphere, torus,
)
from .scenes import Scene, World, scene
from .surroundings import environment
from .thing import Box3, Vector3
from .values import quaternion
from .view import camera, fit_camera

__all__ = [
    "Body", "Box3", "Group", "Intersection", "Material", "Mesh", "Object", "Projected", "Ray", "Scene", "Vector3", "World", "camera", "cuboid", "curved_plane",
    "cylinder", "directional_light", "disk_light", "dodecahedron", "environment", "fit_camera", "group", "heightfield", "instances",
    "lathe", "lumens", "material", "model", "parametric", "plane", "point_light", "polyhedron", "quaternion",
    "rect_light", "scene", "sphere", "spot_light", "texture", "torus",
]
