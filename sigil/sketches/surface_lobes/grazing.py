"""One card tipped farther and farther away: any surface comes to be a mirror when it is seen along itself, matt board too."""

from dataclasses import replace
from math import cos, degrees, radians, sin, tau

import numpy as np

from sigil import Graphics, Image, io, kit
from sigil.elements import box, canvas, row, text
from sigil.world import Material, camera, environment, group, material, model, plane, scene

from surface_lobes.dial import dashed, field, filled, ray
from surface_lobes.optics import ANGLES, AWAY, LUMINANCE, facets, in_plane, linear, lobe, screen, slopes, unit
from surface_lobes.things import skin

TIPPED = (20, 45, 65, 78, 85)                   # how far each card is tipped from facing the eye, in degrees
GLOSSY = material("#0d0d0d", roughness=0.1)
MATT = replace(GLOSSY, roughness=0.4)
WIDE, HIGH, UNIT = 1360, 304, 118
BENT, HALF = 2.1, 0.75 / 2.1                    # how wide a circle a card is bowed to, and how far it turns to either side
LIGHT, DARK = "#fbfaf6", "#0b0b0b"              # what is mirrored: all is light on the right and dark on the left
GLOSSY_AT, MATT_AT, STRIP = 0.68, -0.44, 16     # how high the cards stand, and how high the strip under the matt ones is


def halves() -> Graphics:
    """The surroundings: one hard edge, which runs over the head from behind the eye to behind the cards."""
    pen = Graphics(1024, 512)
    pen.clear(DARK)
    pen.no_stroke()
    pen.fill(LIGHT)
    pen.rect(512, 0, 512, 512)
    return pen


def bowed(made: Material, tipped: float):
    """A card with a slight bow, so that it mirrors some way to each side."""
    def at(u, v):
        turn = (2 * np.asarray(u, float) - 1) * HALF
        return BENT * np.sin(turn), 0.5 - np.asarray(v, float), BENT * (np.cos(turn) - 1)
    return group(model(skin(at, 48, 2), material=made), rotation=(-tipped, 0, 0))


def seen_in(made: Material, tipped: float, places: int = 188) -> Image:
    """What a tipped card mirrors of the halves from its left to its right, summed over its facets by the formulas."""
    rough = slopes(made)
    share, turn = (each.ravel() for each in np.meshgrid((np.arange(90) + 0.5) / 90, (np.arange(48) + 0.5) / 48 * tau, indexing="ij"))
    # The facets are taken by even shares of how many there are of each tilt, so a smooth surface is looked at as closely as a rough one.
    tilt = np.arctan(rough[0] * np.sqrt(share / (1 - share)))
    of_each = np.gradient(tilt.reshape(90, 48), axis=0).ravel() * tau / 48 * np.sin(tilt)
    facet = np.stack([np.sin(tilt) * np.cos(turn), np.sin(tilt) * np.sin(turn), np.cos(tilt)], axis=-1)
    head_on = ((made.ior - 1) / (made.ior + 1)) ** 2
    bright, dark = linear(LIGHT), linear(DARK)
    line = []
    for x in (np.arange(places) + 0.5) / places * 2 - 1:
        bow = np.arcsin(x * sin(HALF))
        out = np.array([sin(bow), cos(bow) * sin(tipped), cos(bow) * cos(tipped)])
        across = unit(np.array([1, 0, 0]) - out[0] * out)
        frame = np.stack([across, np.cross(out, across), out])
        eye = frame[:, 2]
        met = facet @ eye
        came = 2 * met[:, None] * facet - eye
        lit = (met > 0) & (came[:, 2] > 0)
        met, came = met[lit], came[lit]
        sends = facets(rough, eye, came) * (head_on + (1 - head_on) * (1 - met) ** 5) * came[:, 2] * 4 * met * of_each[lit]
        light = np.where((came @ frame)[:, :1] > 0, bright, dark)
        line.append((sends[:, None] * light).sum(axis=0) + linear(made.color) * (bright + dark) / 2)
    return io.image(np.concatenate([screen(np.array(line)) / 255, np.ones((places, 1))], axis=-1)[None].repeat(2, axis=0))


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
        bodies += [group(bowed(made, radians(tipped)), position=(x, y, 0)) for made, y in ((GLOSSY, GLOSSY_AT), (MATT, MATT_AT))]
    # An eye without perspective looks at every card level and straight on, so each is seen at the very angle it is tipped by.
    picture = scene(
        *bodies, plane(14, 6, position=(0, 0, -1.4), material=material("#76736c", unlit=True)), camera((0, 0, 20), orthographic=HIGH / UNIT),
        environment=environment(halves(), intensity=1000), exposure=1, tonemap="none", position="absolute", inset=0, width=WIDE, height=HIGH)
    strips = [seen_in(MATT, radians(tipped)) for tipped in TIPPED]
    reach = 92

    def framed(pen: Graphics):
        """Under each matt card what it ought to show, at its own width."""
        wide = 2 * BENT * sin(HALF) * UNIT
        for place, (tipped, strip) in enumerate(zip(TIPPED, strips)):
            left = WIDE / len(TIPPED) * (place + 0.5) - wide / 2
            down = HIGH / 2 - UNIT * (MATT_AT - 0.5 * cos(radians(TIPPED[0]))) + 12
            pen.image(strip, left, down, wide, STRIP)
            pen.no_fill()
            pen.stroke(kit.DARK.foreground)
            pen.stroke_width(1)
            pen.rect(left - 0.5, down - 0.5, wide + 1, STRIP + 1)

    def under(tipped: float):
        slant = radians(tipped)
        glossy, matt = (lobe(made, in_plane(-slant)) for made in (GLOSSY, MATT))
        leans = ANGLES[int(np.argmax(matt @ LUMINANCE))]

        def draw(pen: Graphics):
            pen.translate(pen.width / 2, reach + 8)
            field(pen, reach)
            filled(pen, glossy, AWAY, reach)
            dashed(pen, matt, reach)
            ray(pen, -slant, reach)
            pen.no_fill()
            pen.stroke(kit.DARK.foreground)
            pen.stroke_width(1)
            pen.circle(reach * sin(slant), -reach * cos(slant), 4)
            pen.stroke_width(2)
            pen.line(*((reach + far) * way for far in (3, 12) for way in (sin(leans), -cos(leans))))

        return box(canvas(draw, height=reach + 14),
                   row(text(f"{tipped}°", font_size=20, font_weight=700),
                       text(f"smooth varnish mirrors {mirrored(slant):.0%}\nmatt board, most at {degrees(leans):.0f}°", font_size=11.5,
                            line_height=1.3, text_align="right"),
                       justify_content="space-between", align_items="flex-end", padding=(0, 34), font_variant_numeric="tabular-nums"),
                   width=WIDE / len(TIPPED), gap=6)

    return box(box(picture, canvas(framed, position="absolute", inset=0), position="relative", width=WIDE, height=HIGH, flex_shrink=0),
               row(*map(under, TIPPED)), background=kit.DARK.background, color=kit.DARK.foreground, padding_bottom=14, gap=14)
