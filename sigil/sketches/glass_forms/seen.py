"""What an eye sees through a body of glass, told to a material as three drawings of one cause.

The library's glass bends light once, where it goes in, and looks for what is behind so far on as ``thickness`` says. Real glass
bends it again at every surface that it comes to. So the light that reaches each point of the picture is followed to its end, and
the end is said in the library's own words:

- ``normal_texture`` faces each point the one way for which a single bend leads to where the whole way leads. The body goes on
  mirroring by the way it does face, since a coat has a facing of its own.
- ``color_texture`` is what is left of the light after its way through the glass and what is in it.
- ``emissive_texture`` is the room, for light that comes from past the edge of the picture. A frame has nothing there to look at.

It holds for the eye that it was followed for.
"""

from math import radians, tan
from typing import NamedTuple

import numpy as np

from sigil import Image
from sigil.world import Material, Mesh, material, texture

from .light import Cell, follow, moved

INDEX = 1.15                                    # of the one bend, whatever the glass is of: the less, the finer a turn is told
STEEPEST = 0.42                                 # how far to a side it can look, as a part of how far on


class View(NamedTuple):
    """An eye, what it looks at, and how much it takes in: an angle from the bottom to the top, or with no perspective a height."""

    eye: tuple[float, float, float]
    target: tuple[float, float, float] = (0, 0, 0)
    fov: float = 0                              # degrees
    height: float = 0
    aspect: float = 1

    def ways(self) -> np.ndarray:
        """To the right, up and ahead."""
        ahead = np.subtract(self.target, self.eye).astype(float)
        ahead /= np.linalg.norm(ahead)
        right = np.cross(ahead, (0, 1, 0))
        right /= np.linalg.norm(right)
        return np.stack([right, np.cross(right, ahead), ahead])

    def place(self, points) -> np.ndarray:
        """Where in the frame points are seen: across and up it, each from -1 to 1, and how far ahead they are."""
        across, up, ahead = ((np.asarray(points, float) - self.eye) @ self.ways().T).T
        half = tan(radians(self.fov) / 2) * ahead if self.fov else np.full(len(across), self.height / 2)
        return np.stack([across / half / self.aspect, up / half, ahead], 1)

    def rays(self, across, up):
        """The rays that end at places of the frame, each from its start and the way it goes."""
        right, above, ahead = self.ways()
        across, up = np.ravel(across)[:, None] * self.aspect, np.ravel(up)[:, None]
        if self.fov:
            opening = tan(radians(self.fov) / 2)
            way = ahead + opening * (across * right + up * above)
            return np.tile(np.asarray(self.eye, float), (len(way), 1)), way / np.linalg.norm(way, axis=1, keepdims=True)
        start = np.asarray(self.eye, float) + self.height / 2 * (across * right + up * above)
        return start, np.tile(ahead, (len(start), 1))


class Around(NamedTuple):
    """What light meets that has left the glass."""

    room: np.ndarray                            # a panorama, linear light, white at 1
    page: float                                 # how far back the page stands
    table: float | None = None                  # how high the table lies
    wood: tuple[float, float, float] = (0.5, 0.5, 0.5)      # how bright it is in the middle, where the frame does not show it

    def from_afar(self, way) -> np.ndarray:
        """The light of the room that comes from each way."""
        high, wide, _ = self.room.shape
        turn = 0.5 + np.arctan2(way[:, 0], -way[:, 2]) / (2 * np.pi)
        down = np.arccos(np.clip(way[:, 1], -1, 1)) / np.pi
        return self.room[np.minimum((down * high).astype(int), high - 1), (turn * wide).astype(int) % wide]


def encoded(light) -> np.ndarray:
    """Light as a display's numbers, from 0 to 1."""
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)


def pixels(colors) -> Image:
    """An array of colours, each part from 0 to 1, as an image."""
    high, wide, _ = colors.shape
    data = np.full((high, wide, 4), 255, np.uint8)
    data[..., :3] = np.round(np.clip(colors, 0, 1) * 255)
    return Image.from_rgba8(wide, high, data.tobytes())


def fitted(ways) -> np.ndarray:
    """Ways as the colours of a normal map, each as long as rounds to eight bits with the least turn.

    A map says a way by three numbers of which only the ratio counts, so of many lengths one comes out nearly true.
    """
    best, nearest = np.zeros_like(ways), np.full(len(ways), -1.0)
    ways = ways / np.maximum(np.abs(ways).max(1, keepdims=True), 1e-9)
    for length in np.linspace(0.45, 1, 48):
        rounded = np.round((ways * length * 0.5 + 0.5) * 255) / 255
        stands = rounded * 2 - 1
        turn = (stands * ways).sum(1) / np.maximum(np.sqrt((stands ** 2).sum(1) * (ways ** 2).sum(1)), 1e-9)
        better = turn > nearest
        best[better], nearest[better] = rounded[better], turn[better]
    return best


def spread(values, known):
    """What is not known taken from beside it, so that the edge of a body is not that of its drawing."""
    values, known = values.copy(), known.copy()
    for _ in range(4):
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            beside, there = np.roll(values, step, axis), np.roll(known, step, axis) & ~known
            values[there] = beside[there]
            known |= there
    return values


def seen_from(view: View, mesh: Mesh, place) -> tuple[Mesh, np.ndarray]:
    """The side of a mesh that an eye sees, wearing a drawing as the frame shows it, and the part of the frame that it takes up."""
    points, normals, _, corners = mesh.measures
    points, normals, corners = np.array(points), np.array(normals), np.reshape(corners, (-1, 3))
    stands = points + place
    a, b, c = (stands[corners[:, each]] for each in range(3))
    look = np.tile(view.ways()[2], (len(a), 1)) if not view.fov else (a + b + c) / 3 - view.eye
    kept = corners[(np.cross(b - a, c - a) * look).sum(1) < 0]
    used, corners = np.unique(kept, return_inverse=True)
    seen = view.place(stands[used])[:, :2]
    low, high = seen.min(0), seen.max(0)
    low, high = low - 0.01 * (high - low), high + 0.01 * (high - low)
    where = (seen - low) / (high - low)
    drawn = np.stack([where[:, 0], 1 - where[:, 1]], 1)
    return Mesh.triangles(points[used].tolist(), corners.ravel().tolist(), normals[used].tolist(), drawn.tolist()), np.stack([low, high])


class Seen(NamedTuple):
    """A body as one eye sees it, whatever its glass is coloured."""

    mesh: Mesh
    facing: Image
    left: np.ndarray                            # what is left of the light by its surfaces, and by what is not of the glass itself
    long: np.ndarray                            # how far each look went in the glass
    room: np.ndarray                            # what is seen past the edge of the picture, and where that is
    framed: np.ndarray
    known: np.ndarray
    ahead: float                                # how far on the one bend looks

    def worn(self, kept=(1, 1, 1), **said) -> Material:
        """The material that shows it, of a glass that leaves so much of red, green and blue after one unit."""
        light = self.left * np.asarray(kept, float) ** self.long[..., None]
        color, room = (texture(pixels(spread(encoded(each), self.known))) for each in (light * self.framed[..., None], light * self.room))
        return material(**{"transmission": 1, "roughness": 0, "ior": INDEX, "specular": 0, "thickness": self.ahead, "clearcoat": 1,
                           "clearcoat_roughness": 0, "normal_texture": texture(self.facing), "color_texture": color,
                           "emissive_texture": room, **said})


def look(view: View, around: Around, mesh: Mesh, cells: list[Cell], place=(0, 0, 0), dots: float = 760) -> Seen:
    """A body that stands at a place as an eye sees it, its light followed to the end.

    ``dots`` is how many points of a drawing go to the height of the frame.
    """
    place = np.asarray(place, float)
    shown, part = seen_from(view, mesh, place)
    (left, low), (right, high) = part
    wide = max(8, round((right - left) / 2 * dots * view.aspect))
    tall = max(8, round((high - low) / 2 * dots))
    across, up = np.meshgrid(left + (right - left) * (np.arange(wide) + 0.5) / wide, high - (high - low) * (np.arange(tall) + 0.5) / tall)
    start, ways = view.rays(across, up)
    found = follow(start, ways, moved(cells, place), coated=True)

    # Where each comes to an end: on something solid in the glass, on the page or on the table, or nowhere that is in the frame.
    reach = np.where(found.way[:, 2] < -1e-6, (around.page - found.at[:, 2]) / np.minimum(found.way[:, 2], -1e-6), np.inf)
    on_table = np.zeros(len(reach), bool)
    if around.table is not None:
        down = np.where(found.way[:, 1] < -1e-6, (around.table - found.at[:, 1]) / np.minimum(found.way[:, 1], -1e-6), np.inf)
        on_table, reach = down < reach, np.minimum(down, reach)
    reach = np.where(found.ended, 0, reach)
    ends = found.at + np.where(np.isfinite(reach), reach, 50)[:, None] * found.way
    where = view.place(ends)
    framed = np.isfinite(reach) & (np.abs(where[:, :2]) < 0.995).all(1) & (where[:, 2] > 0.1)
    wood = np.asarray(around.wood) * np.exp(-(ends[:, 0] ** 2 + ends[:, 2] ** 2) / 14)[:, None]
    room = np.where((on_table & np.isfinite(reach))[:, None], wood, around.from_afar(found.way)) * ~framed[:, None]

    # The one bend looks for a point on the line from the eye to that end, as far from the surface as it goes: no farther than has
    # nearly every end in reach, since eight bits say a turn only so finely and what is far off is moved more by it.
    toward = ends - start if view.fov else ways
    toward = toward / np.linalg.norm(toward, axis=1, keepdims=True)
    offset = ends - found.first
    along = (offset * toward).sum(1)
    beside = np.maximum((offset ** 2).sum(1) - along ** 2, 0)
    useful = beside[framed & found.met]
    ahead = max(0.2, float(np.sqrt(np.quantile(useful, 0.997))) / STEEPEST) if len(useful) else 1.0
    bent = offset + (np.sqrt(np.maximum(ahead ** 2 - beside, 0)) - along)[:, None] * toward
    bent /= np.maximum(np.linalg.norm(bent, axis=1, keepdims=True), 1e-9)
    wanted = ways / INDEX - np.where(framed[:, None], bent, ways)
    wanted /= np.linalg.norm(wanted, axis=1, keepdims=True)
    slant = -(wanted * ways).sum(1, keepdims=True)
    wanted = np.where(slant < 0.02, wanted + (slant - 0.02) * ways, wanted)

    # A normal map counts from the way the surface faces, along the drawing to the right of it and to its top.
    right_of = np.cross(found.facing, np.cross(ways, view.ways()[0]))
    right_of /= np.maximum(np.linalg.norm(right_of, axis=1, keepdims=True), 1e-9)
    right_of *= np.where(right_of @ view.ways()[0] < 0, -1, 1)[:, None]
    told = np.stack([(wanted * way).sum(1) for way in (right_of, np.cross(found.facing, right_of), found.facing)], 1)

    shape, known = (tall, wide), found.met.reshape(tall, wide)
    facing = pixels(spread(fitted(told).reshape(*shape, 3), known))
    return Seen(shown, facing, found.kept.reshape(*shape, 3), found.long.reshape(shape), room.reshape(*shape, 3), framed.reshape(shape), known, ahead)
