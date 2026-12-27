"""The colour of a film by how thick it is and by the angle it is seen at, worked out, and the same read off the renderer."""

from dataclasses import replace
from math import radians

import numpy as np

from sigil import Graphics, Image, io, kit
from sigil.elements import canvas
from sigil.world import Material, camera, environment, plane, scene

from surface_lobes.optics import film_color, linear, screen
from surface_lobes.reading import pictured
from surface_lobes.things import HOTTEST, OXIDE, SOAP, THICKEST

TILTS = (15, 45, 65)                            # the angles at which a flat sheet was pictured, in degrees
STEEPEST = 85
ACROSS = 640                                    # how many thicknesses a chart has a colour for


def levels(light: np.ndarray) -> Image:
    """Amounts of light as a picture."""
    return io.image(np.concatenate([screen(light) / 255, np.ones((*light.shape[:2], 1))], axis=-1))


def seen_at(tilt: float, made: Material, thickest: float) -> np.ndarray:
    """A flat sheet whose film thickens from left to right, in an evenly bright room, seen that far from facing: how much it mirrors."""
    room = Graphics(512, 256)
    room.clear("white")
    around = environment(room, intensity=1000)
    grades = np.linspace(0, 1, ACROSS)[None, :, None] * np.array([1, 1, 1, 0]) + np.array([0, 0, 0, 1])
    sheet = replace(made, iridescence_thickness=float(thickest), iridescence_thickness_texture=io.image(np.repeat(grades, 4, axis=0)))
    return pictured(lambda: scene(
        plane(2, 4, rotation=(-radians(tilt), 0, 0), material=sheet), camera((0, 0, 5), orthographic=2 * 8 / ACROSS), environment=around,
        background="black", exposure=1, tonemap="none", samples=1, width=ACROSS, height=8), ACROSS, 8)[4]


def chart(made: Material, thickest: float, body: str, name: str, start: float, end: float):
    """Thickness across and slant down. The three strips across it are the renderer's own sheet, laid where they were seen.

    Under it is what the thing of that ``name`` on the stage covers of it, from ``start`` to ``end``.
    """
    thick = np.linspace(0, thickest, ACROSS)
    slants = np.radians(np.linspace(0, STEEPEST, 172))
    under = linear(made.color) * made.metallic
    light = film_color(under, made.iridescence_ior, thick[None, :], np.cos(slants)[:, None])

    def most(slant):
        """The two faces of a film over nothing mirror at most four times what one does, and its colours are shown as shares of that."""
        if made.metallic:
            return 1.0
        c, inside = np.cos(slant), np.sqrt(1 - (np.sin(slant) / made.iridescence_ior) ** 2)
        n = made.iridescence_ior
        return np.minimum(2 * (((c - n * inside) / (c + n * inside)) ** 2 + ((n * c - inside) / (n * c + inside)) ** 2), 1)

    drawn = levels(light / np.broadcast_to(most(slants), slants.shape)[:, None, None])
    strips = [levels(np.repeat((seen_at(tilt, made, thickest) / most(radians(tilt)))[None], 2, axis=0)) for tilt in TILTS]
    high = 210

    def draw(pen: Graphics):
        left, wide = 34, pen.width - 34
        pen.image(drawn, left, 0, wide, high)
        pen.text_style(font_family=kit.SANS, font_size=10.5)
        for tilt, strip in zip(TILTS, strips):
            y = high * tilt / STEEPEST
            pen.image(strip, left, y - 7, wide, 14)
            pen.no_fill()
            pen.stroke("white")
            pen.stroke_width(1)
            pen.rect(left - 1, y - 7.5, wide + 1, 15)
        pen.no_stroke()
        pen.fill(kit.PALETTE.ash)
        pen.text_align("right")
        for slant in (0, *TILTS, STEEPEST):
            pen.text(f"{slant}°", left - 6, min(max(high * slant / STEEPEST + 4, 9), high))
        pen.text_align("center")
        step = 100 if thickest > 300 else 25
        for at in range(0, round(thickest) + 1, step):
            x = left + wide * at / thickest
            pen.fill(kit.PALETTE.ash)
            pen.text_align("left" if at == 0 else "right" if at == thickest else "center")
            pen.text(f"{at}" + (" nm" if at + step > thickest else ""), x, high + 15)
        y, x, to = high + 27, left + wide * start / thickest, left + wide * end / thickest
        pen.stroke(kit.PALETTE.foreground)
        pen.stroke_width(1.5)
        pen.line(x, y, to, y)
        pen.line(x, y - 4, x, y + 4)
        pen.line(to, y - 4, to, y + 4)
        pen.no_stroke()
        pen.fill(kit.PALETTE.foreground)
        beside = to < pen.width - 200                       # else there is no room for the words but under it
        pen.text_align("left" if beside else "right")
        pen.text(name, to + 8 if beside else to, y + 4 if beside else y + 15)

    return kit.figure(canvas(draw, height=high + 50), label=body)


def films():
    return kit.comparison(
        chart(SOAP, THICKEST, "Water over nothing, iridescence_ior=1.33", "the bubble, from its crown to its foot", 25, THICKEST),
        chart(OXIDE, 180, "Oxide over steel, iridescence_ior=2.2", "the pipe, from bare steel to the weld", 0, HOTTEST))
