"""What lies before the panel: a hog flat with blue in its hairs, a knife with white on its blade, two heaps on a glass slab half
drawn into each other, and a framer's corner sample in leaf over red clay. Each made a mark on the panel or shows what one did.

Lengths are the panel's units, half a millimetre each. Every body lies or stands on the level through the origin.
"""

from math import cos, pi, sin, tau

import numpy as np

from sigil import shapes, solids
from sigil.world import Mesh, cuboid, group, lathe, material, model, texture

from painted_fields.ageing import gild
from painted_fields.laying import Mark, Paint, Sheet, Tool, bowed, lay, linear, noise, smoothstep
from painted_fields.wearing import body, maps, picture, worn

STEEL = {"metallic": 1, "roughness": 0.24}


def sheet_of_points(points: np.ndarray) -> Mesh:
    """A surface through rows of points, its picture from edge to edge."""
    return Mesh.grid(points.tolist())


def paint_on(sheet: Sheet, **said):
    """What was laid on a clean sheet, by itself, lying on the level with its top away from the viewer."""
    return model(body(sheet, 1.5, over=0.35), rotation=(-pi / 2, 0, 0), material=worn(maps(sheet)), **said)


def hog(paint: Paint, **said):
    """A hog flat, its tip toward +x."""
    handle = lathe([(0, -250), (4, -249), (6, -236), (7, -160), (9, -40), (15, 90), (16, 130), (12.5, 176), (12, 180)], segments=40,
                   material=material("#2b1a10", roughness=0.3, clearcoat=1, clearcoat_roughness=0.06))
    around, along = np.meshgrid(np.linspace(0, tau, 49), np.linspace(0, 1, 24))
    flat = smoothstep(0, 1, along)
    ferrule = np.stack([(13 + 13 * flat) * np.cos(around), 160 + 74 * along + 0.7 * np.sin(along * 40) * (np.abs(along - 0.3) < 0.12),
                        (13 - 6.5 * flat) * np.sin(around)], -1)
    chance = np.random.default_rng(21)
    hairs = np.repeat(chance.uniform(-1, 1, 98)[None, ::1], 40, 0)[:, :97]
    around, along = np.meshgrid(np.linspace(0, tau, 97), np.linspace(0, 1, 40))
    wide = 1 + 0.12 * np.sin(pi * along * 0.8) - 0.1 * along
    thick = np.where(along < 0.94, 1, 0.35) * (1 - 0.55 * along) + 0.12 * hairs
    tuft = np.stack([25.5 * wide * np.cos(around), 232 + 76 * along + 3.5 * hairs * along, 6.4 * thick * np.sin(around)], -1)
    dipped = smoothstep(0.42, 0.62, along + 0.09 * hairs)
    hair, blue = np.array([0.80, 0.70, 0.52]), np.array([0.07, 0.15, 0.55])
    told = (hair * (0.8 + 0.25 * hairs[..., None])) * (1 - dipped[..., None]) + blue * (0.9 + 0.5 * hairs[..., None]) * dipped[..., None]
    return group(
        group(handle, model(sheet_of_points(ferrule[::-1]), material=material("#c9c6bd", **STEEL)),
              model(sheet_of_points(tuft[::-1]), material=material(color_texture=texture(picture(told[::-1])), roughness=0.6)),
              rotation=(0, 0, -pi / 2)), **said)


def knife(white: Paint, **said):
    """A trowel-shaped palette knife, its tip toward +x, with white lead on the blade."""
    blade = shapes.curve([(0, -7), (40, -21), (100, -23), (158, -9), (170, 0), (158, 9), (100, 23), (40, 21), (0, 7)], closed=True)
    handle = lathe([(0, -150), (8, -149), (13, -138), (15, -100), (11, -40), (13, -12), (9, 0), (0, 0.1)], segments=40,
                   material=material("#6b3b1c", roughness=0.35, clearcoat=0.8, clearcoat_roughness=0.1))
    neck = [(0, 0), (4, 0), (3.4, 30), (3.4, 74), (0, 75)]
    load = Sheet(0, 0, 130, 50, 4)
    lay(load, [Mark(bowed(70, 25, 0.02, 104, 0.02), 31, load=1.2), Mark(bowed(82, 21, -0.1, 74, 0.05), 32), Mark(bowed(92, 29, 0.14, 56, -0.06), 33)],
        Tool(30, hair=2, lip=1.6, furrow=0.25, pick=0, ragged=0.25), [white])
    return group(
        group(model(solids.extrude(blade, 1.2, bevel_size=0.4), rotation=(-pi / 2, 0, 0), material=material("#dfe0de", metallic=1, roughness=0.2)),
              paint_on(load, position=(92, 0.9, 0)), position=(0, 12, 0), rotation=(0, 0, -0.03)),
        lathe(neck, segments=20, material=material("#c4c5c3", **STEEL), rotation=(0, 0, -pi / 2 - 0.2), position=(-70, 26, 0)),
        group(handle, rotation=(0, 0, -pi / 2), position=(-70, 26, 0)), **said)


def heaps(blue: Paint, yellow: Paint, **said):
    """A slab of glass, white below, with two colours on it that a knife has begun to draw together."""
    laid = Sheet(0, 0, 360, 200, 3)
    chance = np.random.default_rng(40)
    for x, paint in ((96, blue), (262, yellow)):
        heap = [Mark(bowed(x + 20 * cos(turn), 92 + 15 * sin(turn), turn + 1.4, 74, 0.2), int(chance.integers(1e6)), size=1.5, load=1.5)
                for turn in np.linspace(0, 1.7 * tau, 11)]
        lay(laid, heap, Tool(30, hair=1.6, lip=0.8, furrow=0.5, pick=0, runs=900), [paint])
    lay(laid, [Mark(bowed(180, y, angle, 210, bend), 400 + at, load=0.7) for at, (y, angle, bend) in
               enumerate(((78, 0.06, -0.08), (100, 3.2, 0.05), (118, 0.04, 0.08)))], Tool(27, hair=1.6, lip=1.4, furrow=0.35, pick=0.03, ragged=0.14), [yellow])
    slab = material("#e9efe9", roughness=0.05, clearcoat=1, clearcoat_roughness=0.02)
    return group(cuboid(470, 12, 290, position=(0, 6, 0), material=slab), paint_on(laid, position=(0, 12.2, 0)), **said)


MOULDING = [(0, 0), (0, 26), (3, 31), (9, 34), (16, 33), (21, 28), (24, 21), (29, 16), (38, 14.5), (48, 16.5), (56, 21), (60, 27), (65, 30), (70, 28.5),
            (73, 23), (73, 17), (77, 16), (81, 18.5), (85, 17), (86, 12), (86, 0)]


def corner(bole: Paint, leaf: Paint, long: float = 250, **said):
    """A mitred corner of a frame, standing, its outer corner at the lower left: leaf laid across the moulding and rubbed through on its ridges."""
    profile = np.array(MOULDING, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))])
    fine = np.linspace(0, run[-1], 170)
    across, high = np.interp(fine, run, profile[:, 0]), np.interp(fine, run, profile[:, 1])
    kernel = np.hanning(9) / np.hanning(9).sum()
    high = np.convolve(np.pad(high, 4, mode="edge"), kernel, "valid")
    arms = []
    for arm in (0, 1):
        laid = Sheet(400 * arm, 0, long, run[-1], 4)
        gild(laid, np.full(laid.shape, 50.0), (laid.left + 60, 30), None, bole, leaf, raised=0, square=62)
        stands = np.interp(laid.y[:, 0], fine, high - np.convolve(np.pad(high, 18, mode="edge"), np.ones(37) / 37, "valid"))[:, None]
        rubbed = smoothstep(3.2, 5.6, stands + 1.7 * noise(laid.x, laid.y, 13, 3, 91 + arm) + 0.8 * noise(laid.x, laid.y, 3, 3, 93 + arm)) * laid.metal
        laid.color += (linear(bole.color) - laid.color) * rubbed[..., None]
        laid.metal *= 1 - rubbed
        laid.rough += 0.4 * rubbed
        along = np.linspace(0, 1, 60)[None]
        far = across[:, None] + (long - across[:, None]) * along
        near = np.broadcast_to(across[:, None], far.shape)
        points = np.stack([far, near, np.broadcast_to(high[:, None], far.shape)] if arm == 0 else [near, far, np.broadcast_to(high[:, None], far.shape)], -1)
        arms.append(model(sheet_of_points(points if arm else points[::-1]), material=worn(maps(laid) if arm else maps_upturned(laid))))
    return group(*arms, **said)


def maps_upturned(sheet: Sheet):
    """The maps of a sheet whose rows run the other way."""
    turned = sheet.copy()
    for name in ("height", "color", "rough", "metal", "coat", "haze", "level"):
        setattr(turned, name, getattr(sheet, name)[::-1].copy())
    return maps(turned)
