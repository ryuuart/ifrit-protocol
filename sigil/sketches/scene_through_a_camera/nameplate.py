"""The plaque by the door: a drawing worn by a plane, before the camera that shows it at the size it was drawn."""

from dataclasses import replace
from math import cos, pi, radians, sin, tan

import numpy as np

from sigil import Graphics, Image, Session, kit, sketch
from sigil.elements import Element, box, column, image, row
from sigil.world import Object, directional_light, fit_camera, lumens, material, point_light, texture

from scene_through_a_camera.drawings import STREET, cloud, laid, picture, plaque, rained, rgb
from scene_through_a_camera.masonry import along_x, block, joined, pierced, rod, sheets, turned
from scene_through_a_camera.page import framed
from scene_through_a_camera.square import lemon
from scene_through_a_camera.stills import photographed, pixels

WIDE, HIGH = 300, 160                           # the plaque in units of the page, and the same in the scene
FRAME = (336, 392)
DOWN, LANTERN, DEEP = -62.0, 90, 96             # how far under the middle the plaque hangs, how far before it the lantern does, and how deep the niche is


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

    # The same plaque as a thing on a wall, a little under the middle: a lantern hangs out before it, and over it a niche goes back into the brick.
    lantern, niche = (-62.0, LANTERN), ((-22.0, 138.0), (44.0, 164.0))
    (left, right), (sill, head) = niche
    stucco, wet = rained(5.2, 5.2, "#d99b78", [(left / 100 + 2.6, right / 100 + 2.6, sill / 100 + 2.6), (0.9, 4.3, 1.1)], 17, 150)
    wall = pierced(520, 0, 520, [(left + 260, right + 260, sill + 260, head + 260)], DEEP - 6).drawn(along_x, 0, 520, 0, 520).moved(-260, -260, -6)
    back = sheets([(left - 40, sill - 40, -DEEP), (right + 40, sill - 40, -DEEP), (right + 40, head + 40, -DEEP), (left - 40, head + 40, -DEEP)])
    fruit = replace(lemon(), points=lemon().points[:, [1, 0, 2]] * 500, normals=lemon().normals[:, [1, 0, 2]], triangles=lemon().triangles[:, ::-1])
    x, out = lantern
    hexagon = lambda profile, up: replace(turned(profile, 6), points=turned(profile, 6).points + (x, up, out))
    ironwork = joined(block(x, 104, -4, 26, 44, 5), rod((x, 134, -4), (x, 134, out + 10), 2.6, 10), rod((x, 108, -4), (x, 134, out * 0.62), 1.8, 10), rod((x, 134, out), (x, 118, out), 1.4, 8),
                      hexagon([(0, 122), (4, 118), (30, 101), (31, 97), (0, 97)], 0), hexagon([(0, 46), (17, 46), (17, 42), (6, 36), (0, 34)], 0), *(rod((x + 27 * cos(turn), 98, out + 27 * sin(turn)), (x + 17 * cos(turn), 45, out + 17 * sin(turn)), 1.3) for turn in np.arange(6) * pi / 3))
    enamel = material(color_texture=texture(pen, density=2), roughness=0.4, specular=0.6, alpha_mode="mask")
    lit = material("#ffd08a", unlit=True)
    things = [Object(wall.mesh(), material(color_texture=stucco, roughness_texture=wet)), Object(back.mesh(), material(color_texture=bricks(), roughness=0.95)), Object(sheets([(left - 9, sill - 9, -1), (right + 9, sill - 9, -1), (right + 9, sill, -1), (left - 9, sill, -1)]).mesh(), material("#ddd3c0", roughness=0.9)),
              Object(face, enamel, (0, DOWN, 0)), Object(block(0, DOWN - 77, -4, 294, 154, 5).mesh(), material("#26241f", roughness=0.6)), Object(ironwork.mesh(), material("#1f1d1c", roughness=0.5, metallic=0.5), (0, -14, 0)),
              Object(hexagon([(0, 96), (25, 96), (16, 47), (0, 47)], 0).mesh(), material("#fff0cf55", roughness=0.1, alpha_mode="blend"), (0, -14, 0), cast_shadow=False), Object(hexagon([(0, 82), (5, 74), (6, 64), (3, 56), (0, 54)], 0).mesh(), lit, (0, -14, 0), cast_shadow=False),
              Object(fruit.mesh(), material("#f4c22b", roughness=0.45), (96, sill + 23, -44)), Object(fruit.mesh(), material("#eebb2a", roughness=0.45), (52, sill + 23, -62))]
    lights = [directional_light((0.55, -0.62, -0.62), color="#ffe6c6", intensity=5600, shadows=True, angular_size="1.5deg"), point_light((x, 54, out), color="#ffb765", intensity=lumens(900, 80), range=420, radius=6, shadows=False)]
    shots = []
    for angle in (10, 35, 80):
        away = FRAME[1] / 2 / tan(radians(angle) / 2)
        shots.append(kit.figure(framed(before(fit_camera(FRAME[1], fov=f"{angle}deg", far=5000), *FRAME, things, lit=lights, ambient_intensity=330.0, exposure=0.9), *FRAME), code=f'fit_camera({FRAME[1]}, fov="{angle}deg")', width=FRAME[0], flex_shrink=0,
                                caption=f"{away:,.0f} units off. The lantern, {LANTERN} before the plaque, is {away / (away - LANTERN):.2f} times its size, and the brick {DEEP} behind it {away / (away + DEEP):.2f}. The plaque is 300 by 160."))
    return row(
        column(kit.figure(framed(image(pen, width=WIDE, height=HIGH), WIDE, HIGH), code="image(plaque)", caption="A drawing 300 units by 160, as the page has it.", width=WIDE, flex_shrink=0),
        kit.figure(framed(in_a_scene, WIDE, HIGH), code=f"fit_camera({HIGH})", width=WIDE, flex_shrink=0,
                   caption=(f"Worn unlit by a plane 300 by 160. No pixel of it differs from the page's by more than {off.max():.0f} of 255." if off.max() < 20 else
                   f"Worn unlit by a plane 300 by 160. {(off > 8).mean():.1%} of its pixels differ from the page's by more than 8 of 255.") + " At the right it hangs in the light, which changes its colours, and the tone curve does too. Its size it keeps."), gap=14, justify_content="space-between"),
        *shots, gap=16, align_items="stretch")


def bricks() -> Image:
    """What the niche is cut into: six courses of brick with their joints raked out."""
    stands, lot, _ = laid(384, 480, 6, 2, 9, 77, 2.2)
    soot = cloud(384, 480, 5, 6, 78)
    color = rgb("#b06f52") + (lot - 0.5)[..., None] * (52, 38, 26) + (soot * 12)[..., None]
    return picture(color * stands[..., None] + rgb("#8d7a68") * (1 - stands[..., None]))
