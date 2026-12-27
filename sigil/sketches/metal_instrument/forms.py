"""The bodies of an instrument, in millimetres: plates with their openings, turned parts, a knurl, a screw, letters as a cutter leaves them.

A plate lies in the plane z = 0 with its front toward the viewer and its
thickness behind. What is turned stands on z = 0 and comes toward the viewer. x is to the right and, in what is drawn, y is down,
as on a page.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from math import pi, tau

import numpy as np

from sigil import Graphics, Path, kit, paths, shapes, solids
from sigil.text import layout
from sigil.world import Mesh, group, material, model, plane
from .finishes import BORE, CUT, EDGE, FACE, WALL, Done, Skin, paint, worn

FACING = (pi / 2, 0, 0)                         # turns the axis of a lathe toward the viewer
CUTTER, FINE = 0.3, 0.16                        # how wide the tools are that letters are engraved with, large ones and those under 2.2


def block(wide: float, high: float, corner_radius: float = 0, x: float = 0, y: float = 0) -> Path:
    """A rectangle about a place."""
    return shapes.xywh(x - wide / 2, y - high / 2, wide, high, corner_radius=corner_radius)


_EXTRUDED: dict[tuple, Mesh] = {}


def extruded(outline: Path, thick: float, *, parts: str | tuple[str, ...] = ("front", "sides", "back"), bevel_size: float = 0,
             bevel_segments: int = 1) -> Mesh:
    """An extrusion, made once for each outline and each way it was asked for, until this module is read again. A plate of many openings
    takes a while, and the sheet has several of the same one."""
    asked = (outline.to_svg(), thick, parts, bevel_size, bevel_segments)
    if asked not in _EXTRUDED:
        bevel = {"bevel_size": bevel_size, "bevel_segments": bevel_segments} if bevel_size else {}
        _EXTRUDED[asked] = solids.extrude(outline, thick, parts=parts, **bevel)
    return _EXTRUDED[asked]


def parted(outline: Path) -> tuple[Path, Path | None]:
    """What goes round an outline, and what is opened in it, if anything is."""
    largest, *others = sorted(outline.subpaths(), key=lambda part: -abs(part.area()))
    if not others:
        return outline, None
    opened = Path()
    for each in others:
        opened.extend(each)
    return largest, opened


def bored(opening: Path, deep: float, skin: Skin, z: float = 0.0, *, fine: float = 0, marks: float = 1):
    """The wall of a hole that goes down from ``z``. An outline by itself is extruded as a solid whichever way it runs, so this is the wall
    of a plug as it is seen from within."""
    return model(extruded(opening, deep, parts="sides"), position=(0, 0, z - deep / 2),
                 material=worn(skin, opening.length(), deep, fine=fine, deep=marks, inside=True))


def round_hole(x: float, y: float, radius: float) -> Path:
    return shapes.circle(x=x, y=y, radius=radius)


# Letters.

def words(said: str, x: float, y: float, size: float, *, anchor: str = "middle", weight: int = 500, spacing: float = 0.04) -> Path:
    """Words as an outline, ``size`` high in their capitals, on the line ``y`` and ranged by ``anchor`` about ``x``."""
    type_size = size / 0.714
    drawn = layout(said, font_family=kit.SANS, font_weight=weight, font_size=100, letter_spacing=100 * spacing)
    share, wide = type_size / 100, drawn.width - 100 * spacing
    left = {"start": 0, "middle": wide / 2, "end": wide}[anchor]
    # The box of a line begins over its letters, and what stands on the line is the foot of an H.
    foot = layout("H", font_family=kit.SANS, font_weight=weight, font_size=100).outline().bounds()
    return drawn.outline().transformed((share, 0, 0, share, x - left * share, y - (foot[1] + foot[3]) * share))


def reached(drawn: Path, cutter: float = CUTTER) -> Path:
    """What a round tool so wide leaves of an outline: no stroke that it cannot enter and no corner sharper than itself."""
    if not cutter:
        return drawn
    return paths.offset(paths.offset(drawn, -cutter / 2, linejoin="round"), cutter / 2, linejoin="round")


# Plates.

def plate(outline: Path, thick: float, made: Done, *, edge: float = 0.5, rounded: bool = False, engraved: Path | None = None,
          filled: str = "#0e0e0f", deep: float = 0.3, wiped: float = 0.06, fine: float = 5, marks: float = 1, back: bool = False):
    """A plate with whatever openings its outline has, each surface in the skin that its operations left on it.

    An extrusion has its bevel in one piece with its walls, so a plate whose edge was cut after it was dyed is several bodies: a face
    that stands in from the edge, a slice that is all edge, and the walls behind. The bevel of an extrusion is as wide at every
    outline too, so what is engraved is a thinner plate of its own, ``deep`` down, with its paint ``wiped`` so far under the face.
    """
    skins, (left, top, wide, high) = made.skins, outline.bounds()
    edge = edge if EDGE in skins else 0
    face = worn(skins[FACE], wide, high, fine=fine, deep=marks)
    segments = 6 if rounded else 1
    said = []
    if engraved is not None and "engrave" in made:
        inner = paths.offset(outline, -edge, linejoin="round") if edge else outline
        cut, bevel = paths.subtract(inner, engraved), 0.06
        opened = paths.offset(engraved, bevel, linejoin="round")
        said += [model(extruded(paths.subtract(inner, opened), 0.1, parts="front"), position=(0, 0, -0.05), material=face),
                 model(extruded(cut, deep + 0.1, parts="sides", bevel_size=bevel, bevel_segments=1), position=(0, 0, -deep / 2 - 0.05),
                       material=worn(skins[CUT])),
                 # What lies in the cut: paint, or its own floor.
                 model(extruded(inner, 0.02, parts="front"), position=(0, 0, -wiped if "fill" in made else -deep),
                       material=paint(filled) if "fill" in made else worn(skins[CUT]))]
    else:
        said.append(model(extruded(outline, thick, parts="front", bevel_size=edge, bevel_segments=segments),
                          position=(0, 0, -thick / 2), material=face))
    if edge:
        said.append(model(extruded(outline, 2 * edge + 0.02, parts="sides", bevel_size=edge, bevel_segments=segments),
                          position=(0, 0, -edge - 0.01), material=worn(skins[EDGE])))
    if thick - edge > 0.05:
        around, opened = parted(outline)
        said.append(model(extruded(around, thick - edge, parts="sides"), position=(0, 0, -(thick + edge) / 2),
                          material=worn(skins[WALL], around.length(), thick - edge, fine=fine, deep=marks)))
        if opened is not None:
            said.append(bored(opened, thick - edge, skins[BORE], -edge, fine=fine, marks=marks))
        if back:
            said.append(model(extruded(outline, 0.1, parts="back"), position=(0, 0, 0.05 - thick), material=worn(skins[WALL])))
    return group(*said)


# Turned parts.

def turned(profile: Sequence[tuple[float, float]], skin: Skin, *, fine: float = 5, segments: int = 200, crease: str = "14deg", **said):
    """A profile of radii and heights turned about the way to the viewer, brushed round as a lathe leaves it."""
    line = np.array(profile)
    along = np.hypot(*np.diff(line, axis=0).T).sum()
    # Marks other than the lathe's own would be drawn together at the middle of a face, so a turned part is told those by its roughness.
    skin = skin if skin.marks == "turned" else skin._replace(marks="")
    return model(solids.lathe(profile, segments=segments, crease_angle=crease), rotation=FACING,
                 material=worn(skin, tau * line[:, 0].max(), along, fine=fine), **said)


def dished(radius: float, top: float, deep: float, steps: int = 10) -> list[tuple[float, float]]:
    """A spun face that is ``deep`` lower at its middle than at its rim, from the middle out, and a little of the wall under the rim.

    A lathe takes the side of a profile that is away from its axis for the outside, which a hollow face by itself has turned round.
    """
    return [*((radius * at / steps, top - deep * (1 - (at / steps) ** 2)) for at in range(steps + 1)), (radius, top - 2 * deep - 0.2)]


@lru_cache(maxsize=16)
def knurl(radius: float, tall: float, pitch: float, deep: float, flat: float = 0.22, lead: float = 1, straight: bool = False) -> Mesh:
    """What two rollers of opposite hand leave round a drum: pyramids of one pitch, their crests pressed ``flat``.

    ``lead`` is how steep the two run, 1 for a square pyramid. ``straight`` is one roller, whose ridges go up the drum.
    Each side of a pyramid is flat and is lit so.
    """
    count = round(tau * radius / pitch)
    step = tau / count
    inner = radius - deep
    if straight:
        turns = np.arange(count)[:, None] * step
        rims = np.array([(-0.5, inner), (-flat / 2, radius), (flat / 2, radius), (0.5, inner)])
        quads = [np.stack([np.stack([rims[a][1] * np.sin(turns[:, 0] + rims[a][0] * step), np.full(count, up), rims[a][1] * np.cos(turns[:, 0] + rims[a][0] * step)], 1)
                           for a, up in ((side, 0.0), (side + 1, 0.0), (side + 1, tall), (side, tall))], 1) for side in range(3)]
        corners = np.concatenate(quads)
    else:
        rows = max(1, round(tall / (pitch * lead)))
        high = tall / rows
        j, k = np.meshgrid(np.arange(2 * rows - 1), np.arange(count), indexing="ij")
        turns, ups = ((k + 0.5 * (j % 2)) * step).ravel(), ((0.5 * j + 0.5) * high).ravel()
        way = np.array([(0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0)])

        def ring(share: float, out: float) -> np.ndarray:
            around, up = turns[:, None] + share * way[:, 0] * step, ups[:, None] + share * way[:, 1] * high
            return np.stack([out * np.sin(around), up, out * np.cos(around)], 2)
        low, top = ring(1, inner), ring(flat, radius)
        corners = np.concatenate([top, *(np.stack([low[:, a], low[:, (a + 1) % 4], top[:, (a + 1) % 4], top[:, a]], 1) for a in range(4))])
    facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    facing /= np.linalg.norm(facing, axis=1, keepdims=True)
    first = 4 * np.arange(len(corners))[:, None]
    return Mesh.triangles(corners.reshape(-1, 3).tolist(), (first + np.array([0, 1, 2, 0, 2, 3])).ravel().tolist(),
                          np.repeat(facing, 4, axis=0).tolist())


def knurled(radius: float, low: float, tall: float, skin: Skin, *, pitch: float = 1.0, deep: float = 0.36, **said):
    """A band of knurl on its drum, from ``low`` up."""
    return group(model(knurl(radius, tall, pitch, deep, **said), rotation=FACING, position=(0, 0, low),
                       material=worn(skin._replace(brush=0, marks="", roughness=max(0.2, skin.roughness - 0.05)))),
                 turned([(0, low), (radius - deep, low), (radius - deep, low + tall), (0, low + tall)], skin._replace(brush=0, marks="")))


# Fasteners.

def screw(skin: Skin, *, radius: float = 2.92, turn: float = 0.0, proud: float = 0.0, long: float = 0.0):
    """A countersunk head whose rim is ``proud`` of z = 0, a cone of 90 degrees, with a socket for a hexagon key, and as much of its thread as is
    ``long``."""
    across, deep, core, rim = 1.3, 1.1, 1.22, 0.1
    key, neck = shapes.regular_polygon(6, radius=across), -rim - (radius - core)
    parts = [
        # The face is turned, a little lower at the middle, but for a narrow ring about the socket, which has six sides.
        turned([(core, neck), (radius, -rim), (radius, -0.08), (radius - 0.08, 0), (across + 0.08, -0.05)], skin),
        model(extruded(paths.subtract(shapes.circle(radius=across + 0.09), key), 0.02, parts="front"), position=(0, 0, -0.06), material=worn(skin._replace(brush=0))),
        bored(key, deep, skin._replace(brush=0)),
        bottom(across, -deep),
    ]
    if long:
        pitch, crest = 0.5, 1.5
        rings = int((long + neck) / pitch)
        line = [(core if side == 0 else crest, neck - pitch * (at + side / 2)) for at in range(rings) for side in (0, 1)]
        parts.append(turned([*line, (core, -long), (0, -long)][::-1], skin._replace(brush=0, marks=""), segments=60, crease="5deg"))
    return group(*parts, position=(0, 0, proud), rotation=(0, 0, turn))


def bottom(radius: float, z: float):
    """The dark at the end of a round hole."""
    return model(extruded(shapes.circle(radius=radius), 0.02, parts="front"), position=(0, 0, z), material=dark())


def countersink(skin: Skin, radius: float = 2.95, hole: float = 1.6):
    """The cone a head sits in, of 90 degrees, and the dark below."""
    return group(model(solids.lathe([(radius + 0.02, 0), (hole, hole - radius)], segments=96), rotation=FACING, material=worn(skin)),
                 bottom(hole + 0.05, hole - radius - 0.02))


def foot(radius: float, tall: float):
    """A turned foot, which stands on y = 0 and holds what is over it."""
    return model(solids.lathe([(0, 0), (radius - 0.6, 0), (radius, 0.6), (radius, tall - 0.8), (radius - 1.4, tall - 0.8), (radius - 1.4, tall), (0, tall)],
                              segments=96), material=material("#1a1a1c", metallic=0.5, roughness=0.6))


def dark():
    """The bottom of what light does not reach. What surrounds a scene lights a bottom as it does a face, so it is told that it is black."""
    return material("#040405", roughness=1, specular=0)


def shade(wide: float, deep: float, soft: float = 4, strong: float = 0.8, *, square: bool = False):
    """The dark under what stands on the ground, which fades out over ``soft`` millimetres round it. Nothing here takes the light from
    all round away under a body, so it is laid by hand."""
    across, down = wide + 4 * soft, deep + 4 * soft
    pen = Graphics(across, down)
    with pen.layer(blur=0.8 * soft):
        pen.no_stroke()
        pen.fill(f"rgb(10 9 8 / {strong})")
        pen.path(block(wide, deep, 1, across / 2, down / 2) if square else shapes.ellipse(radius_x=wide / 2, radius_y=deep / 2, x=across / 2, y=down / 2))
    return plane(across, down, rotation=(-pi / 2, 0, 0), position=(0, 0.05, 0), cast_shadow=False,
                 material=material(color_texture=pen, unlit=True, alpha_mode="blend"))
