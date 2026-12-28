"""What the square wears: brick, stone, stucco and tile, each worked out from what has happened to it, and the evening sky.

A cause is drawn once and reaches several words of a material: where rain runs down a wall it is darker, and it is smoother there too.
"""

from math import atan2, degrees, pi

import numpy as np

from sigil import Graphics, Image

Array = np.ndarray

SUN_WAY = np.array([0.84, -0.285, -0.335]) / np.linalg.norm([0.84, -0.285, -0.335])     # the way the light goes
STREET = (1200, 640)


def rgb(color: str) -> Array:
    return np.array([int(color[at:at + 2], 16) for at in (1, 3, 5)], float)


def picture(color: Array, alpha: Array | None = None) -> Image:
    """Rows of colour from 0 to 255, as an image."""
    rows, columns = color.shape[:2]
    if color.ndim == 2:
        color = np.repeat(color[..., None], 3, axis=2)
    cover = np.full((rows, columns), 255.0) if alpha is None else alpha
    return Image.from_rgba8(columns, rows, np.dstack([color, cover]).clip(0, 255).astype(np.uint8).tobytes())


def cloud(rows: int, columns: int, down: float, across: float, seed: int, octaves: int = 4) -> Array:
    """Chance that is smooth, about 0 and mostly within 1, with so many swells down a drawing and across it."""
    chance, total = np.random.default_rng(seed), np.zeros((rows, columns))
    for octave in range(octaves):
        high, wide = (max(2, round(count * 2**octave) + 2) for count in (down, across))
        grid = chance.normal(size=(high, wide))
        y, x = np.linspace(0, high - 1.001, rows), np.linspace(0, wide - 1.001, columns)
        i, j = y.astype(int), x.astype(int)
        v, u = (y - i)[:, None], (x - j)[None]
        v, u = v * v * (3 - 2 * v), u * u * (3 - 2 * u)
        upper = grid[i][:, j] * (1 - u) + grid[i][:, j + 1] * u
        lower = grid[i + 1][:, j] * (1 - u) + grid[i + 1][:, j + 1] * u
        total += (upper * (1 - v) + lower * v) * 0.55**octave
    return total / 1.25


def raised(height: Array, depth: float) -> Image:
    """A drawing of heights as which way its surface faces, ``depth`` pixels from its lowest to its highest."""
    down, across = np.gradient(height * depth)
    ways = np.dstack([-across, down, np.ones_like(height)])
    return picture((ways / np.linalg.norm(ways, axis=2)[..., None] * 0.5 + 0.5) * 255)


def laid(rows: int, columns: int, courses: int, bricks: int, joint: float, seed: int, wander: float) -> tuple[Array, Array, Array]:
    """Courses of brick, every other one begun half a brick along: how high each point stands, each brick's own chance, and which are odd."""
    chance = np.random.default_rng(seed)
    y, x = np.mgrid[0:rows, 0:columns]
    down = y / rows * courses
    course = down.astype(int)
    along = x / columns * bricks + (course % 2) * 0.5
    brick = along.astype(int) % bricks
    lot = chance.random((courses, bricks))
    high, wide = rows / courses, columns / bricks
    edge = np.minimum(np.minimum(down % 1, 1 - down % 1) * high, np.minimum(along % 1, 1 - along % 1) * wide)
    edge = edge + wander * cloud(rows, columns, courses / 2, bricks, seed + 1, 3)
    return np.clip((edge - joint / 2) / 3, 0, 1), lot[course, brick], (lot[course, brick] * 7919) % 1


def paving() -> tuple[Image, Image, Image]:
    """Four metres of the ground, whose bands of white stone are therefore four metres apart: its colour, its roughness and its relief."""
    side = 2048
    stands, lot, other = laid(side, side, 64, 16, 7, 3, 1.6)
    worn, soot = cloud(side, side, 5, 5, 8), cloud(side, side, 40, 40, 9)
    brick = rgb("#deb296") + (lot - 0.5)[..., None] * (40, 36, 30) + (other > 0.86)[..., None] * np.array([-34, -30, -20]) + (soot * 9)[..., None]
    color = brick * stands[..., None] + rgb("#957d69") * (1 - stands[..., None])
    rough = 0.94 - 0.16 * np.clip(worn, 0, 1) * stands
    # The bands: slabs half a metre long and a sixth of one wide, walked on until they shine a little.
    y, x = np.mgrid[0:side, 0:side] / side * 4
    for across, along in ((y, x), (x, y)):
        inside = np.clip((0.17 - across) * side / 4 / 3, 0, 1) * np.clip(np.minimum(along % 0.5, 0.5 - along % 0.5) * side / 4 / 3, 0.35, 1)
        stone = rgb("#ece5d6") + (cloud(side, side, 30, 30, 11) * 9)[..., None] + (np.floor(along / 0.5) * 37 % 7 - 3)[..., None] * 3
        covered = (across < 0.17)[..., None]
        color = np.where(covered, stone * inside[..., None] + rgb("#957d69") * (1 - inside[..., None]), color)
        rough = np.where(covered[..., 0], 0.62 + 0.14 * np.clip(worn, -1, 1), rough)
        stands = np.where(covered[..., 0], 0.4 + 0.75 * inside, stands)
    return picture(color), picture(rough * 255), raised(stands + 0.18 * lot + 0.05 * soot, 5)


def rained(width: float, height: float, color: str, sills: list[tuple[float, float, float]], seed: int, scale: float = 64) -> tuple[Image, Image]:
    """A wall of stucco, so many metres each way: its colour and its roughness, both from where water has gone.

    It comes up from the ground, down from the cornice and off the two ends of every sill, each ``(left, right, height)``.
    """
    rows, columns = round(height * scale), round(width * scale)
    up, along = np.mgrid[0:rows, 0:columns] / scale
    up = height - up
    drift = cloud(rows, columns, height, width, seed, 5)
    thread = cloud(rows, columns, height / 5, width * 5, seed + 1, 3)
    damp = np.clip(1.15 - up / (0.75 + 0.35 * drift), 0, 1)
    streaks = np.clip(1 - (height - up) / (1.0 + 0.7 * thread), 0, 1) * np.clip(0.4 + 0.8 * thread, 0, 1)
    for left, right, sill in sills:
        for end in (left, right):
            fall = (sill - up) / 1.7
            streaks += np.exp(-((along - end) / (0.07 + 0.05 * np.clip(fall, 0, 1)))**2) * np.clip(1 - fall, 0, 1) * (fall > 0) * (0.65 + 0.4 * thread)
    wet = np.clip(0.75 * damp + 0.8 * streaks, 0, 1)
    base = rgb(color)
    paler = np.clip(drift * 0.9 - 0.25, 0, 1)
    shown = base * (1 + 0.075 * drift + 0.03 * cloud(rows, columns, height * 9, width * 9, seed + 2, 2))[..., None]
    shown = shown * (1 - 0.16 * paler[..., None]) + rgb("#ead9bb") * 0.16 * paler[..., None]
    shown = shown * (1 - wet[..., None] * (0.36, 0.40, 0.42))
    return picture(shown), picture(255 * (0.96 - 0.38 * wet))


def tower_brick() -> tuple[Image, Image]:
    """One side of the tower, 4.4 m by 19: its brick, darker by the fire of each and where the rain comes off the stone bands."""
    rows, columns = 3040, 704
    stands, lot, other = laid(rows, columns, 238, 17, 2.6, 21, 0.8)
    drift, thread = cloud(rows, columns, 12, 3, 22), cloud(rows, columns, 4, 30, 23, 3)
    up = (1 - np.arange(rows) / rows)[:, None] * 19
    wet = np.clip(sum(np.clip(1 - (band - up) / (1.4 + thread), 0, 1) * (up < band) for band in (6.6, 12.8, 19)) * (0.5 + 0.5 * thread), 0, 1)
    color = rgb("#c07e60") + (lot - 0.5)[..., None] * (38, 30, 22) - (other > 0.9)[..., None] * np.array([36, 26, 14]) + (drift * 10)[..., None]
    color = (color * stands[..., None] + rgb("#a08b78") * (1 - stands[..., None])) * (1 - 0.4 * wet[..., None])
    return picture(color), picture(255 * (0.95 - 0.3 * wet))


def recess(columns: int = 1536, rows: int = 224) -> Image:
    """The wall at the back of the loggia with its doors, painted as dark as the depth of the loggia makes it.

    Surroundings light a scene through its walls, so what stands in the way of the sky is painted here.
    """
    y, x = np.mgrid[0:rows, 0:columns]
    up, along = (1 - y / rows) * 5.1, x / columns * 36
    lit = 0.24 + 0.55 * np.exp(-((up - 0.4) / 1.7)**2) * (0.72 + 0.28 * np.cos((along / 3.6 - 0.5) * 2 * pi))
    color = rgb("#d39a5e") * (1 + 0.06 * cloud(rows, columns, 3, 24, 31))[..., None]
    middle = np.abs(along % 3.6 - 1.8)
    for place, (wide, high, paint) in enumerate([(0.62, 2.5, "#4f6e60"), (0.5, 2.3, "#6e4630"), (0, 0, "#000000"), (0.62, 2.5, "#4f6e60"), (0.5, 2.3, "#6e4630")]):
        bay = (along / 3.6).astype(int) % 5 == place
        frame, leaf = bay & (middle < wide + 0.14) & (up < high + 0.14), bay & (middle < wide) & (up < high)
        color[frame] = rgb("#cfc2aa")
        color[leaf] = rgb(paint) * (0.8 + 0.2 * (np.minimum(middle[leaf] % 0.5, 0.06) > 0.03))[:, None]
    return picture(color * lit[..., None]**0.62)


def slats() -> Image:
    """A leaf of a shutter: its frame, its middle rail and thirty slats."""
    y, x = np.mgrid[0:256, 0:80]
    slat = 0.62 + 0.5 * ((y % 9) / 9)
    frame = (x < 9) | (x > 70) | (y < 11) | (y > 244) | (np.abs(y - 128) < 7)
    return picture(rgb("#5d8573") * np.where(frame, 1.02, slat)[..., None])


def greens() -> Image:
    """A strip that a leaf takes its colour from, from the dark ones within to a few that are new."""
    along = np.linspace(0, 1, 256)[:, None]
    dark, usual, new = rgb("#477a38"), rgb("#9ccb58"), rgb("#e6ec7c")
    row = np.where(along < 0.8, dark + (usual - dark) * along / 0.8, usual + (new - usual) * (along - 0.8) / 0.2)
    return picture(np.repeat(row[None], 4, axis=0))


def shade_on_the_ground(side: float, round_things: list[tuple[float, float, float, float]], south: float = 16.3, pixels: int = 1536) -> Image:
    """What keeps the sky from the ground: a dark ring under what stands on it, each ``(x, z, radius, how dark)``, and along the walls, the southern at ``south``."""
    z, x = (np.mgrid[0:pixels, 0:pixels] / pixels - 0.5) * side
    dark = np.zeros((pixels, pixels))
    for at_x, at_z, radius, most in round_things:
        away = np.hypot(x - at_x, z - at_z)
        dark = np.maximum(dark, most * np.exp(-(np.maximum(away - radius * 0.35, 0) / (radius * 0.75))**2))
    inside = np.minimum.reduce([x + 18, 18 - x, z + 16, south - z])
    dark = np.maximum(dark, 0.5 * np.exp(-np.abs(inside) / 0.5))
    dark = np.maximum(dark, np.where((z < -16) & (np.abs(x) < 18), np.clip(0.35 - (z + 16) * 0.11, 0, 0.8), 0))
    stain = np.clip(cloud(pixels, pixels, 13, 13, 41) - 0.15, 0, 1) * 0.2
    return picture(np.zeros((pixels, pixels)) + rgb("#241a1c").mean(), 255 * np.clip(np.maximum(dark, stain), 0, 1))


def sky() -> Image:
    """The evening all round: blue overhead, apricot at the edge, brighter to the side where the sun stands, and bars of cloud lit from below."""
    rows, columns = 1024, 2048
    up = (0.5 - (np.arange(rows) + 0.5) / rows)[:, None] * 180
    round_ = ((np.arange(columns) + 0.5) / columns - 0.5)[None] * 360
    stops = [(-90, "#3a3634"), (-20, "#4a4340"), (-3, "#7d6a5a"), (-0.5, "#b99a7c"), (0.4, "#f6cf9f"), (5, "#f4cf9d"), (13, "#e4cfae"), (26, "#b4c8cb"), (45, "#6fa3cc"), (90, "#3d74b4")]
    heights, colors = [at for at, _ in stops], np.array([rgb(color) for _, color in stops])
    color = np.stack([np.interp(up[:, 0], heights, colors[:, channel]) for channel in range(3)], axis=1)[:, None].repeat(columns, axis=1)
    sun = degrees(atan2(-SUN_WAY[0], SUN_WAY[2]))
    aside = np.abs((round_ - sun + 180) % 360 - 180)
    glow = np.exp(-(aside / 60)**2) * np.exp(-(np.maximum(up, 0) / 24)**2) * (up > 0)
    color += glow[..., None] * (np.array([255, 226, 168]) - color) * 0.75
    bars = cloud(rows, columns, 70, 9, 51, 4) + 0.5 * cloud(rows, columns, 24, 6, 52, 3)
    cover = np.clip(bars * 1.1 - 0.42, 0, 1) * np.exp(-((up - 17) / 13)**2) * (up > 1)
    color += cover[..., None] * (np.array([255, 214, 186]) - color) * 0.55
    return picture(color)


def clock() -> Graphics:
    """The clock on the tower, at a quarter to eight."""
    pen = Graphics(512, 512)
    pen.translate(256, 256)
    pen.no_stroke()
    pen.fill("#e9dfc8")
    pen.circle(0, 0, 250)
    pen.no_fill()
    pen.stroke("#2a2622")
    pen.stroke_width(9)
    pen.circle(0, 0, 238)
    pen.circle(0, 0, 176)
    for hour in range(12):
        pen.push()
        pen.rotate(hour * pi / 6)
        pen.stroke_width(20 if hour % 3 == 0 else 11)
        pen.line(0, -186, 0, -226)
        pen.pop()
    for turn, length, wide in ((7.75 * pi / 6, 128, 21), (1.5 * pi, 206, 13)):
        pen.push()
        pen.rotate(turn)
        pen.stroke_width(wide)
        pen.line(0, 34, 0, -length)
        pen.pop()
    return pen


def plaque() -> Graphics:
    """The name of the square as it hangs by the door: white enamel on blue, chipped at a screw."""
    wide, high = STREET
    pen = Graphics(wide, high)
    pen.no_stroke()
    pen.fill("#f0ece0")
    pen.rect(0, 0, wide, high, 44)
    pen.fill("#1f4a86")
    pen.rect(26, 26, wide - 52, high - 52, 30)
    pen.no_fill()
    pen.stroke("#f0ece0")
    pen.stroke_width(7)
    pen.rect(54, 54, wide - 108, high - 108, 18)
    pen.no_stroke()
    pen.fill("#f0ece0")
    pen.text_style("Helvetica Neue", font_weight=700, letter_spacing=3)
    pen.text_align("center")
    for words, size, foot in (("PIAZZA", 176, 268), ("DELL’OROLOGIO", 122, 424), ("GIÀ DEI LIMONI", 50, 520)):
        pen.text_style("Helvetica Neue", font_size=size)
        pen.text(words, wide / 2, foot)
    # At each corner the screw that holds it, and where one was turned too far the enamel has sprung from the iron.
    for x in (92, wide - 92):
        for y in (92, high - 92):
            if (x, y) == (wide - 92, 92):
                for turn, reach in enumerate((44, 31, 52, 28, 40, 34, 58)):
                    angle = turn * 2 * pi / 7 + 0.3
                    pen.fill("#4a2f22")
                    pen.triangle(x, y, x + reach * np.cos(angle), y + reach * np.sin(angle), x + reach * 0.8 * np.cos(angle + 0.9), y + reach * 0.8 * np.sin(angle + 0.9))
            pen.fill("#b9b4a6")
            pen.circle(x, y, 17)
            pen.stroke("#4b463c")
            pen.stroke_width(5)
            pen.line(x - 11, y - 7, x + 11, y + 7)
            pen.no_stroke()
    return pen


def halo() -> Image:
    """A lamp's light as a lens spreads it: a soft round, white, that covers less and less."""
    y, x = np.mgrid[0:128, 0:128] / 63.5 - 1
    away = np.hypot(x, y)
    return picture(np.full((128, 128), 255.0), 255 * np.clip(0.62 * np.exp(-(away / 0.3)**2) + 0.3 * np.exp(-(away / 0.62)**2) - 0.02, 0, 1) * (away < 1))
