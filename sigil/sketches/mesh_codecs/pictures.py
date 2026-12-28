"""One small picture of the sheet: a thing under its lamps, as large as the page asks, with the leaf stood in it as every section stands it."""

from sigil import use_frame
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed, signal
from sigil.world import camera, group, material, model, quaternion

from mesh_codecs.drawing import CREAM, stroked
from mesh_codecs.room import lit, measure

BARE = material("#e9e5dc", roughness=0.62)          # what a shape is given that came with nothing
UPRIGHT = quaternion("-90deg", 0, 0)                # a file with z up, stood up


def leaf_view(near: float = 1.0, target=(0.0, 0.100, 0.02), across: float = 0.30):
    """How the leaf is looked at everywhere on the sheet: from the right and a little above."""
    return camera((across, 0.235, 1.30), target, fov=f"{11.4 / near}deg")


def picture(*things, height: float, view=None, target=(0.0, 0.10, 0.02), reach: float = 0.17, floor: float | None = 0.0, words: str = "", **said) -> Element:
    """Things in the light of the sheet, in a frame of the page."""
    return box(lit(*things, view=view or leaf_view(), target=target, reach=reach, floor=floor, turned=0.2, **said),
               text(words, classes="in_picture", left=10, top=8) if words else None, classes="picture", height=height)


def stood(thing):
    """A thing on the ground: as far up as it reaches below nothing. How deep it reaches is known once it stands in a scene."""
    up = signal(0.0)

    @use_frame
    def stand(frame) -> None:
        up.set(-thing.bounds.min[1])

    return group(thing, position=computed(lambda: (0, up(), 0)))


def bar():
    """Ten centimetres before the leaf."""
    return measure(-0.05, 0.0, 0.10)


def plain(mesh, **placed):
    """A shape with nothing but its shape."""
    return model(mesh, **{"material": BARE} | placed)


def found(space, point, radius: float = 7) -> Element:
    """A ring over a picture round a place in its space, for what is too small to be seen, with a line from it to the picture's upper right."""
    place = signal(None)

    @use_frame
    def follow(frame) -> None:
        place.set(space.to_local(*space.project(point)[:2]))

    def ring(pen) -> None:
        if place() is None:
            return
        x, y = place()
        stroked(pen, CREAM, 1)
        pen.circle(x, y, radius)
        pen.line(x + 0.7 * radius, y - 0.7 * radius, pen.width - 96, 128)

    return canvas(ring, position="absolute", inset=0)
