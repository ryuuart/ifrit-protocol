"""What lies before the panel: a hog flat with blue in its hairs, a knife with white on its blade, two heaps on a slab of glass, half
drawn into each other, and a framer's corner sample in leaf over red clay. Each made a mark on the panel or shows what one did.

Lengths are the panel's units, half a millimetre each. Every body lies or stands on the level through the origin.
"""

from math import cos, pi, sin, sqrt, tau

import numpy as np

from sigil import Image
from sigil.world import Mesh, cuboid, group, lathe, material, model, plane, texture

from painted_fields.ageing import gild
from painted_fields.laying import Mark, Paint, Sheet, Tool, bowed, encoded, lay, linear, noise, smoothstep
from painted_fields.wearing import body, maps, picture, worn

STEEL = {"metallic": 1, "roughness": 0.24}


def sheet_of_points(points: np.ndarray) -> Mesh:
    """A surface through rows of points, its picture from edge to edge."""
    return Mesh.grid(points.tolist())


def paint_on(sheet: Sheet, rotation=(-pi / 2, 0, 0), **said):
    """What was laid on a clean sheet, by itself, lying on the level with its top away from the viewer."""
    return model(body(sheet, 1.5, over=0.35), rotation=rotation, material=worn(maps(sheet)), **said)


def hog(paint: Paint, **said):
    """A hog flat, its tip toward +x."""
    handle = turned([(0, -250), (4, -249), (6, -236), (7, -160), (9, -40), (15, 90), (16, 130), (12.5, 176), (12, 180)],
                    material=material("#2b1a10", roughness=0.3, clearcoat=1, clearcoat_roughness=0.06))
    around, along = np.meshgrid(np.linspace(0, tau, 49), np.linspace(0, 1, 24))
    flat = smoothstep(0, 1, along)
    ferrule = np.stack([(13 + 13 * flat) * np.cos(around), 160 + 74 * along + 0.7 * np.sin(along * 40) * (np.abs(along - 0.3) < 0.12),
                        (13 - 6.5 * flat) * np.sin(around)], -1)
    return group(
        group(handle, model(sheet_of_points(ferrule[::-1]), material=material("#c9c6bd", **STEEL)),
              model(tuft(), material=material(color_texture=texture(dipped(paint)), roughness=0.55, double_sided=True)),
              rotation=(0, 0, -pi / 2)), **said)


def turned(profile, **said):
    """A handle off the lathe, its corners rounded by the sandpaper."""
    points = np.array(profile, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    fine = np.linspace(0, run[-1], 121)
    round_, up = (np.interp(fine, run, points[:, axis]) for axis in (0, 1))
    kernel = np.hanning(13) / np.hanning(13).sum()
    round_[6:-6], up[6:-6] = np.convolve(round_, kernel, "valid"), np.convolve(up, kernel, "valid")
    return lathe(np.stack([round_, up], -1).tolist(), segments=96, **said)


def tuft(count: int = 900) -> Mesh:
    """Hairs, each a blade of its own that comes to a point, closed by the paint in them into a few locks."""
    chance, steps = np.random.default_rng(21), 9
    along = np.linspace(0, 1, steps)
    points, faces, normals, places = [], [], [], []
    for each in range(count):
        out, around = sqrt(chance.random()), chance.uniform(0, tau)
        aside, deep = out * cos(around), out * sin(around)
        lock = (np.round(aside * 5.5 + 0.4 * sin(9 * aside)) / 5.5 - aside) * 0.4
        long = 80 - 9 * aside ** 2 + chance.normal(0, 2.2)
        x = 24.5 * (aside + lock * along ** 2) * (1 + 0.1 * np.sin(pi * along) - 0.06 * along) + chance.normal(0, 0.5) * along ** 2
        z = 6.2 * deep * (1 - 0.72 * along ** 1.5)
        half = 0.62 * (1 - along ** 5)
        turn = chance.uniform(-0.9, 0.9)
        first, tone = len(points), chance.random()
        for at in range(steps):
            y = 231 + long * along[at]
            for side in (-1, 1):
                points.append((x[at] + side * half[at] * cos(turn), y, z[at] + side * half[at] * sin(turn)))
                normals.append((0.55 * aside - 0.5 * sin(turn), 0.1, 0.8 if deep > -0.2 else -0.8))
                places.append((tone, along[at]))
        for at in range(steps - 1):
            corner = first + 2 * at
            faces += [corner, corner + 1, corner + 2, corner + 2, corner + 1, corner + 3]
    return Mesh.triangles(points, faces, normals, places)


def dipped(paint: Paint) -> Image:
    """The colours of the hairs from root to tip, each column a hair, and how far up the paint has crept in each."""
    tone, along = np.meshgrid(np.linspace(0, 1, 64), np.linspace(0, 1, 96))
    crept = smoothstep(0.42, 0.6, along + 0.13 * noise(tone, along, 0.03, 9, 22))
    shade = 0.62 + 0.75 * tone
    return picture(encoded(linear("#cfb183") * shade[..., None] * (1 - crept[..., None]) + linear(paint.color) * (0.6 + 0.8 * tone[..., None]) * crept[..., None]))


def knife(white: Paint, **said):
    """A trowel-shaped palette knife resting on its tip and its handle, with white lead on a blade that is sprung a little, and so mirrors the room in a run."""
    long, half = np.linspace(0, 1, 60), np.linspace(-1, 1, 25)
    broad = np.interp(long, (0, 0.24, 0.5, 0.75, 0.93, 0.985, 1), (6, 20, 24, 19, 9, 4, 0.4))
    along, across = np.meshgrid(long, half)

    def sprung(share):
        return 24 * (1 - share) ** 2 + 1.2

    blade = np.stack([170 * along, sprung(along) + 1.6 * (1 - across ** 2) * broad / 24, across * broad], -1)
    handle = turned([(0, -150), (8, -149), (13, -138), (15, -100), (11, -40), (13, -12), (9, 0), (0, 0.1)],
                    material=material("#6b3b1c", roughness=0.35, clearcoat=0.8, clearcoat_roughness=0.1))
    load = Sheet(0, 0, 110, 40, 5)
    lay(load, [Mark(bowed(55, 20, 0.02, 80, 0.02), 31, load=1.2), Mark(bowed(66, 18, -0.08, 58, 0.05), 32), Mark(bowed(72, 22, 0.1, 40, -0.06), 33)],
        Tool(21, hair=2, lip=1.6, furrow=0.25, pick=0, ragged=0.25), [white])
    steel = material("#e6e6e3", metallic=1, roughness=0.1, double_sided=True)
    return group(
        model(sheet_of_points(blade), material=steel),
        paint_on(load, position=(98, 6.8, 0), rotation=(-pi / 2, 0.11, 0)),
        lathe([(0, 0), (4, 0), (3.2, 30), (3.4, 74), (0, 75)], segments=32, material=material("#c4c5c3", **STEEL), rotation=(0, 0, -pi / 2 + 0.12), position=(-70, 16, 0)),
        group(handle, rotation=(0, 0, -pi / 2), position=(-70, 15.4, 0)), **said)


def heaps(blue: Paint, yellow: Paint, **said):
    """A slab of glass over a sheet of white paper, with two colours on it that a knife has begun to draw together."""
    laid = Sheet(0, 0, 360, 200, 3)
    chance = np.random.default_rng(40)
    for x, paint in ((96, blue), (262, yellow)):
        heap = [Mark(bowed(x + 20 * cos(turn), 92 + 15 * sin(turn), turn + 1.4, 74, 0.2), int(chance.integers(1e6)), size=1.5, load=1.5)
                for turn in np.linspace(0, 1.7 * tau, 11)]
        lay(laid, heap, Tool(30, hair=1.6, lip=0.8, furrow=0.5, pick=0, runs=900), [paint])
    lay(laid, [Mark(bowed(180, y, angle, 210, bend), 400 + at, load=0.7) for at, (y, angle, bend) in
               enumerate(((78, 0.06, -0.08), (100, 3.2, 0.05), (118, 0.04, 0.08)))], Tool(27, hair=1.6, lip=1.4, furrow=0.35, pick=0.03, ragged=0.14), [yellow])
    wide, thick, long = 470, 8, 290
    # Light goes through the face of the slab by its thickness, and in at an edge by its length, which is why the edges are green.
    face = material(transmission=1, roughness=0.02, attenuation_color="#5fae93", thickness=1, attenuation_distance=22)
    edge = material("#8fc9b4", roughness=0.12, clearcoat=1, clearcoat_roughness=0.03)
    return group(
        cuboid(wide + 80, 1, long + 70, position=(6, 0.5, 4), rotation=(0, 0.05, 0), material=material("#f3f0e8", roughness=0.9)),
        # A body throws a whole shadow however much light it lets through, so the face is told to throw none.
        plane(wide, long, position=(0, thick + 1, 0), rotation=(-pi / 2, 0, 0), material=face, cast_shadow=False),
        *(cuboid(wide if side else 1.4, thick, 1.4 if side else long, position=(0, thick / 2 + 1, end * long / 2) if side else (end * wide / 2, thick / 2 + 1, 0), material=edge,
                 cast_shadow=False)
          for side in (0, 1) for end in (-1, 1)),
        paint_on(laid, position=(0, thick + 1.2, 0)), **said)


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
