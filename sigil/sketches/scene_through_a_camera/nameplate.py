"""The plaque by the door: a drawing worn by a plane, before the camera that shows it at the size it was drawn."""

from dataclasses import replace
from math import radians, tan

import numpy as np

from sigil import Graphics, Session, kit, sketch
from sigil.elements import Element, box, column, image, row
from sigil.world import Object, camera, directional_light, fit_camera, material, texture

from scene_through_a_camera.drawings import STREET, plaque
from scene_through_a_camera.masonry import block, sheets, turned
from scene_through_a_camera.page import framed
from scene_through_a_camera.stills import photographed, pixels

WIDE, HIGH = 300, 160                           # the plaque in units of the page, and the same in the scene
FRAME = (336, 392)


def drawn() -> Graphics:
    """The plaque at the size the page has it."""
    pen = Graphics(WIDE, HIGH)
    pen.scale(WIDE / STREET[0])
    pen.draw(plaque())
    return pen


def before(view, wide: float, high: float, things, **said):
    given = dict(environment=None, background="#cdb89c", ambient_intensity=420.0, exposure=1.0, tonemap="neutral", moved=False, lit=[]) | said
    return photographed(view, wide, high, things, **given)


def on_the_page(pen: Graphics) -> np.ndarray:
    """The pixels of the drawing as an element of a page shows it, at two to a unit."""
    @sketch(size=(WIDE, HIGH), pixel_ratio=2)
    def alone():
        return box(image(pen, width=WIDE, height=HIGH), background=kit.PALETTE.background)

    return pixels(Session(alone).frame(0).draw("device", pixel_ratio=2).image())


def nameplate() -> Element:
    pen = drawn()
    face = sheets([(-WIDE / 2, -HIGH / 2, 0), (WIDE / 2, -HIGH / 2, 0), (WIDE / 2, HIGH / 2, 0), (-WIDE / 2, HIGH / 2, 0)]).mesh()
    worn = Object(face, material(color_texture=texture(pen, density=2), unlit=True, alpha_mode="blend"))
    in_a_scene = before(fit_camera(HIGH), WIDE, HIGH, [worn], background=kit.PALETTE.background, samples=1)
    off = np.abs(on_the_page(pen) - pixels(in_a_scene)).max(axis=2) * 255

    # The same plaque as a thing: enamel on iron, held off the wall by four long nails.
    wall = Object(block(0, -500, -70, 2000, 1000, 40).mesh(), material("#d99f7d", roughness=1))
    plate = Object(face, material(color_texture=texture(pen, density=2), roughness=0.35, alpha_mode="mask"))
    nail = turned([(0, 40), (5, 40), (5, 37), (1.6, 37), (1.6, -50), (0, -50)], 20)
    lying = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    stands = [Object(replace(nail, points=nail.points @ lying.T + (x, y, 0), normals=nail.normals @ lying.T).mesh(), material("#b9b4a6", metallic=1, roughness=0.35)) for x in (-127, 127) for y in (-57, 57)]
    light = directional_light((0.5, -0.8, -0.75), color="#ffe4c0", intensity=5200, shadows=True, angular_size="2deg")
    shots = []
    for angle in (10, 35, 80):
        away = FRAME[1] / 2 / tan(radians(angle) / 2)
        shots.append(kit.figure(framed(before(fit_camera(FRAME[1], fov=f"{angle}deg", far=5000), *FRAME, [wall, plate, *stands], lit=[light], exposure=1.35, tonemap="reinhard-luminance"), *FRAME), code=f'fit_camera({FRAME[1]}, fov="{angle}deg")', width=FRAME[0], flex_shrink=0,
                                caption=f"{away:,.0f} units off. The heads of the nails, 40 before the plaque, are {away / (away - 40):.2f} times their size, and the wall 50 behind it {away / (away + 50):.2f}."))
    return row(
        column(kit.figure(framed(image(pen, width=WIDE, height=HIGH), WIDE, HIGH), code="image(plaque)", caption="A drawing 300 units by 160, as the page has it.", width=WIDE, flex_shrink=0),
        kit.figure(framed(in_a_scene, WIDE, HIGH), code=f"fit_camera({HIGH})", width=WIDE, flex_shrink=0,
                   caption=f"Worn by a plane 300 by 160 in a scene. No pixel of it differs from the page's by more than {off.max():.0f} of 255." if off.max() < 20 else
                   f"Worn by a plane 300 by 160 in a scene. {(off > 8).mean():.1%} of its pixels differ from the page's by more than 8 of 255."), justify_content="space-between"),
        *shots, gap=16, align_items="stretch")
