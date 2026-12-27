"""One card tipped farther and farther away: any surface comes to be a mirror when it is seen along itself."""

from math import cos, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, io, kit
from sigil.elements import box, canvas, row, text
from sigil.world import Material, camera, cylinder, directional_light, environment, group, material, model, plane, scene

from surface_lobes.dial import dashed, field, filled, ray
from surface_lobes.optics import AWAY, in_plane, lobe
from surface_lobes.things import BLACKENED, skin

TIPPED = (20, 45, 60, 70, 78)                   # how far each card is tipped from facing the eye, in degrees
BOARD = material("#0d0d0d", roughness=0.1)
SHEET = material("#a9a294", roughness=0.5)
WIDE, HIGH, UNIT = 1360, 316, 128


def windows():
    """What the cards mirror: a flat roof of glass whose bars run away from the eye, over a dark floor."""
    up, round_it = np.meshgrid(pi * (0.5 - (np.arange(1024) + 0.5) / 1024), tau * ((np.arange(2048) + 0.5) / 2048 - 0.5), indexing="ij")
    across = np.cos(up) * np.sin(round_it) / np.maximum(np.sin(up), 1e-3)          # where on the roof each direction meets it
    glass = (up > radians(4)) * (np.abs((across / 0.42) % 1 - 0.5) < 0.36)
    light = np.where(glass, 1, 0.09)[..., None] * (0.955, 0.965, 1, 0) + (0, 0, 0, 1)
    return io.image(light)


def bowed(made: Material, tipped: float):
    """A card with a slight bow, so that it mirrors some way to each side, on an arm that tips it."""
    bend = 2.1

    def at(u, v):
        turn = (np.asarray(u, float) - 0.5) * 1.5 / bend
        return bend * np.sin(turn), 0.5 - np.asarray(v, float), bend * (np.cos(turn) - 1)
    return group(model(skin(at, 48, 2), material=made), model(skin(lambda u, v: at(1 - np.asarray(u), v), 48, 2), position=(0, 0, -0.01),
                                                              material=BLACKENED), rotation=(-tipped, 0, 0))


def mirrored(slant: float, ior: float = 1.5) -> float:
    """What share of the light a level face of glass or varnish mirrors, of all that comes at this slant."""
    inside = (1 - (sin(slant) / ior) ** 2) ** 0.5
    level = (cos(slant) - ior * inside) / (cos(slant) + ior * inside)
    upright = (ior * cos(slant) - inside) / (ior * cos(slant) + inside)
    return (level ** 2 + upright ** 2) / 2


def grazing():
    apart = WIDE / len(TIPPED) / UNIT
    bodies = []
    for place, tipped in enumerate(TIPPED):
        x = apart * (place - (len(TIPPED) - 1) / 2)
        for made, y in ((BOARD, 0.62), (SHEET, -0.58)):
            bodies += [group(bowed(made, radians(tipped)), position=(x, y, 0)),
                       cylinder(0.02, 0.9, position=(x, y, -0.62), rotation=(pi / 2, 0, 0), material=BLACKENED)]
    # An eye without perspective looks at every card level and straight on, so each is seen at the very angle it is tipped by.
    picture = scene(
        *bodies, plane(14, 6, position=(0, 0, -1.05), material=material("#7d7b74", roughness=0.95, specular=0)),
        directional_light((0.25, -0.7, -0.75), intensity=1500, angular_size="4deg", shadows=True), camera((0, 0, 20), orthographic=HIGH / UNIT),
        environment=environment(windows(), intensity=2600, diffuse=0.3), tonemap="neutral", width=WIDE, height=HIGH, flex_shrink=0)
    reach = 92

    def under(tipped: float):
        slant = radians(tipped)
        board, sheet = (lobe(made, in_plane(-slant)) for made in (BOARD, SHEET))

        def draw(pen: Graphics):
            pen.translate(pen.width / 2, reach + 8)
            field(pen, reach)
            filled(pen, board, AWAY, reach)
            dashed(pen, sheet, reach)
            ray(pen, -slant, reach)
            pen.no_fill()
            pen.stroke(kit.DARK.foreground)
            pen.stroke_width(1)
            pen.circle(reach * sin(slant), -reach * cos(slant), 4)

        return box(canvas(draw, height=reach + 14),
                   row(text(f"{tipped}°", font_size=20, font_weight=700), text(f"{mirrored(slant):.0%} mirrored", font_size=12),
                       justify_content="space-between", align_items="baseline", padding=(0, 40), font_variant_numeric="tabular-nums"),
                   width=WIDE / len(TIPPED), gap=6)

    return box(picture, row(*map(under, TIPPED)), background=kit.DARK.background, color=kit.DARK.foreground, padding_bottom=14, gap=14)
