"""The dial a lobe is drawn on: rings of light, the lamp's ray, and the surface cut through under them."""

from dataclasses import dataclass, replace
from math import cos, degrees, pi, radians, sin, tau

import numpy as np

from sigil import Gradient, Graphics, kit
from sigil.world import Material

from surface_lobes.optics import AWAY, LUMINANCE, lobe, shown, slope_in_plane

ROOM = kit.DARK
DECADES = (-3, 3)       # the middle and the outermost ring, as powers of ten: each ring is ten times the light
EVEN = 0.04             # on the other kind of dial, how much light the outermost ring stands for, and the middle none
RINGS = 5               # how many rings that kind has


@dataclass(frozen=True, eq=False)
class Finish:
    """A material with a name, and the one beside it from which it differs by a layer."""

    name: str
    given: dict                                 # what is said of it, and of the one beside it only where they differ
    made: Material
    beside: "Finish | None" = None
    even: bool = False                          # whether its dial's rings are even steps of light: for what hardly shines

    def with_layer(self, name: str, **layer) -> "Finish":
        return Finish(name, layer, replace(self.made, **layer), self, self.even)


def far_out(sent: np.ndarray, reach: float, even: bool = False) -> np.ndarray:
    """How far from the middle so much light is drawn."""
    strength = sent @ LUMINANCE
    if even:
        return reach * np.clip(strength / EVEN, 0, 1)
    return reach * np.clip((np.log10(np.maximum(strength, 1e-9)) - DECADES[0]) / (DECADES[1] - DECADES[0]), 0, 1)


def rings(reach: float, even: bool = False) -> np.ndarray:
    return np.linspace(0, reach, (RINGS if even else DECADES[1] - DECADES[0]) + 1)[1:]


def dial(pen: Graphics, finish: Finish, lamp: float, reach: float, reader: float | None = None):
    """A lobe over the surface that sends it back. With a ``reader``, an eye that goes round it, what it has passed is bright."""
    pen.translate(reach, reach + 8)
    pen.no_fill()
    pen.stroke(ROOM.rule)
    pen.stroke_width(0.75)
    for ring in rings(reach, finish.even):
        pen.arc(0, 0, ring, ring, pi, tau)
    pen.line(0, 0, 0, -reach)

    def outline(sent: np.ndarray) -> np.ndarray:
        far = far_out(sent, reach, finish.even)
        return np.stack([far * np.sin(AWAY), -far * np.cos(AWAY)], axis=1)

    sent = lobe(finish.made, lamp)
    edge, colors = outline(sent), shown(sent)
    pen.no_stroke()
    pen.fill(Gradient.conic(0, 0, -pi, 0, [(color, at / 60) for at, color in enumerate(colors[::len(AWAY) // 60])]))
    if reader is None:
        pen.polygon([(0, 0), *edge.tolist()])
    else:
        with pen.layer(opacity=0.35):
            pen.polygon([(0, 0), *edge.tolist()])
        pen.polygon([(0, 0), *edge[AWAY <= reader].tolist(), (0, 0)])
    pen.no_fill()
    pen.stroke(ROOM.ash)                                # a dark lobe would be lost on a dark ground without it
    pen.stroke_width(0.75)
    pen.polygon(edge, closed=False)
    if finish.beside:
        pen.stroke([(ROOM.foreground, 1), (ROOM.background, 2.4)])
        pen.stroke_dasharray((3, 2.5))
        pen.polygon(outline(lobe(finish.beside.made, lamp)), closed=False)
        pen.stroke_dasharray(None)
    pen.stroke(ROOM.warm)
    pen.stroke_width(1.25)
    pen.line(reach * sin(lamp), -reach * cos(lamp), 0, 0)
    pen.no_stroke()
    pen.fill(ROOM.warm)
    pen.circle(reach * sin(lamp), -reach * cos(lamp), 3.5)
    cut_through(pen, finish.made, reach)


def cut_through(pen: Graphics, made: Material, reach: float, deep: float = 18):
    """The surface cut along the way the lamp goes. Its slopes are as steep as the facets the lobe is worked out from."""
    chance = np.random.default_rng(2)
    film = made.iridescence and made.iridescence_thickness / 50           # fifty nanometres to a unit
    fibres = 0 if made.sheen_color == "black" else 8
    coat = 6 if made.clearcoat else 0
    along = np.arange(-reach, reach + 1, 2.0)
    height = np.cumsum(chance.normal(0, 2 * slope_in_plane(made), len(along)))
    height -= np.convolve(np.pad(height, 6, mode="edge"), np.ones(13) / 13, mode="valid")    # rough, but level on the whole
    top = np.maximum(film + fibres + coat + height - height.min(), 0)

    pen.no_stroke()
    pen.fill(made.color)
    pen.polygon([*zip(along.tolist(), np.minimum(top, deep).tolist()), (reach, deep), (-reach, deep)])
    if fibres:
        pen.stroke(made.sheen_color)
        pen.stroke_width(0.8)
        roots = np.stack([along, top], axis=1)
        lean = chance.normal(0, made.sheen_roughness, len(along))
        pen.lines(np.hstack([roots, roots + fibres * np.stack([np.sin(lean), -np.cos(lean)], axis=1)]))
    if film or coat:
        pen.fill("rgb(255 255 255 / 0.22)")
        pen.polygon([(-reach, 0), (reach, 0), *zip(along[::-1].tolist(), top[::-1].tolist())])
        pen.stroke(ROOM.foreground)
        pen.stroke_width(0.8)
        pen.line(-reach, 0, reach, 0)


def explained(pen: Graphics, coated: Finish, lamp: float, reader: float):
    """A coated finish's lobe, large, with a name to each part and an eye that goes round it and reads."""
    reach = 164
    pen.translate(18, 14)
    dial(pen, coated, lamp, reach, reader)
    sent = lobe(coated.made, lamp)
    far = far_out(sent, reach)

    def tip(away: float) -> tuple[float, float]:
        long = float(np.interp(away, AWAY, far))
        return long * sin(away), -long * cos(away)

    # The eye on the outermost ring, and what it reads from there.
    pen.stroke(ROOM.foreground)
    pen.stroke_width(1)
    pen.line(*tip(reader), reach * sin(reader), -reach * cos(reader))
    pen.fill(ROOM.background)
    pen.circle(reach * sin(reader), -reach * cos(reader), 5)
    pen.no_stroke()
    pen.fill(ROOM.foreground)
    pen.circle(reach * sin(reader), -reach * cos(reader), 2)

    read = float(np.interp(reader, AWAY, sent @ LUMINANCE))
    ring = rings(reach)[-2]
    pen.text_style(font_family=kit.SANS, font_size=12)
    for down, part, says in (
        (-158, tip(-lamp), ("The coat mirrors the lamp:", "narrow, and white")),
        (-108, (ring * sin(1.05), -ring * cos(1.05)), ("Each ring is ten times", "the light of the one within")),
        (-58, tip(radians(60)), ("The paint scatters red;", "dashed, it has no coat")),
        (4, (reach, 4), ("Cut through: a level coat", "over rough paint")),
    ):
        pen.no_fill()
        pen.stroke(ROOM.ash)
        pen.stroke_width(0.75)
        pen.polygon([part, (188, down - 4), (196, down - 4)], closed=False)
        pen.no_stroke()
        pen.fill(ROOM.foreground)
        for line, words in enumerate(says):
            pen.text(words, 201, down + 15 * line)
    pen.text_style(font_family=kit.MONO, font_size=11)
    pen.fill(ROOM.ash)
    pen.text(f"at {round(degrees(reader))}°", -reach, -reach + 2)
    pen.text(f"{read:.3f}", -reach, -reach + 17)
