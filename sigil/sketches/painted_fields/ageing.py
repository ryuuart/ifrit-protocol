"""What is done to a panel besides painting it, and what is done to it by time.

Leaf is laid in squares over red clay, and where squares lap or the ground
stands high it is rubbed through. A brittle film cracks as the wood under it
moves: most where white lead lies thick, hardly where the paint is lean, and
the edges of each piece curl up. Old varnish is a clear layer that has gone
yellow, and milky where it was damp, and which sinks into lean paint. A piece
that falls away shows every coat it was built of, and a hole that is mended shows
only under the right lamp.
"""

import numpy as np

from painted_fields.laying import Paint, Sheet, blurred, glaze, linear, noise, optics, over, smoothstep


OAK = "#96734a"


def planed(sheet: Sheet, color: str = OAK) -> None:
    """Bare oak, its grain along its length: pores, and the pale flecks across them."""
    warped = sheet.y + 9 * noise(sheet.x, sheet.y, 420, 160, 3) + 1.2 * noise(sheet.x, sheet.y, 90, 40, 4)
    rings = 0.5 + 0.5 * np.sin(warped / 5.5 + 2.5 * noise(sheet.x, warped, 900, 60, 5))
    pores = smoothstep(0.55, 1.3, noise(sheet.x, warped, 46, 1.3, 6) + 0.7 * rings - 0.2)
    fleck = smoothstep(1.2, 1.7, noise(sheet.x, sheet.y, 16, 5, 7))
    tone = 0.78 + 0.3 * rings + 0.14 * noise(sheet.x, warped, 260, 14, 8) + 0.22 * fleck
    sheet.color[:] = np.clip(linear(color) * (tone * (1 - 0.5 * pores))[..., None], 0.003, 1)
    sheet.height[:] = 0.12 * rings - 0.5 * pores
    sheet.rough[:] = 0.72
    sheet.grain[:] = rings - 0.8 * pores
    sheet.carbon[:] = 0.12


def disc(sheet: Sheet, x: float, y: float, radius: float) -> np.ndarray:
    """How far each cell is inside a circle."""
    return radius - np.hypot(sheet.x - x, sheet.y - y)


def gild(sheet: Sheet, inside: np.ndarray, middle: tuple[float, float], punched: float | None, bole: Paint, leaf: Paint,
         raised: float = 6.0, square: float = 46.0) -> None:
    """Gesso raised where a cell is ``inside``, red clay over it, and leaf in squares over that, burnished and punched."""
    x, y = sheet.x - middle[0], sheet.y - middle[1]
    lies = smoothstep(-0.4, 0.6, inside)
    deep = np.clip(inside / max(float(inside.max()), 1), 0, 1)
    dome = raised * (0.5 * smoothstep(0, 5, inside) + 0.5 * deep * (2 - deep))
    # No burnisher leaves a face quite level, and a mirror shows it.
    bed = blurred(sheet.height, 5 * sheet.fine) + dome + 0.05 * noise(sheet.x, sheet.y, 13, 9, 31) + 0.35 * noise(sheet.x, sheet.y, 27, 21, 37)

    # Squares of leaf, each a little askew, and lapped. A lap stands up, so it is rubbed first.
    turned_x, turned_y = x * 0.985 - y * 0.17 + 0.4 * noise(x, y, 9, 9, 32), x * 0.17 + y * 0.985 + 0.4 * noise(x, y, 9, 9, 33)
    lap = np.exp(-(((turned_x + 11) % square - 2.2) / 1.5) ** 2) + np.exp(-(((turned_y + 7) % square - 2.2) / 1.5) ** 2)
    worn = 0.55 * noise(x, y, 17, 17, 34) + 0.4 * noise(x, y, 3.4, 3.4, 35) + 0.75 * lap + 0.9 * smoothstep(7, 1, inside)
    gone = smoothstep(1.25, 1.5, worn)
    bed += 0.16 * lap * (1 - gone) - 0.2 * gone
    if punched:
        turn = (np.arctan2(y, x) / np.pi * 24) % 1 - 0.5
        ring = np.hypot(turn * np.pi * punched / 24, np.hypot(x, y) - punched)
        bed -= 1.5 * np.exp(-(ring / 2.1) ** 4)
        for line in (punched - 6.5, punched + 6.5):
            bed -= 0.8 * np.exp(-((np.hypot(x, y) - line) / 0.9) ** 2)
    sheet.height += (bed - sheet.height) * lies
    shade = np.clip(1 + 0.05 * np.sin(np.floor((turned_x + 11) / square) * 5.1 + np.floor((turned_y + 7) / square) * 3.3), 0, 1.1)
    told = linear(leaf.color) * shade[..., None] * (1 - gone)[..., None] + linear(bole.color) * gone[..., None]
    sheet.color += (told - sheet.color) * lies[..., None]
    sheet.metal += ((1 - gone) - sheet.metal) * lies
    sheet.rough += (0.24 + 0.45 * gone + 0.03 * noise(x, y, 5, 5, 36) - sheet.rough) * lies
    sheet.wet *= 1 - lies
    sheet.coat *= 1 - lies
    sheet.film *= 1 - lies
    sheet.lead *= 1 - lies
    sheet.glow *= (1 - lies)[..., None]


def net(x: np.ndarray, y: np.ndarray, apart: float, seed: int, longer: float = 1.35) -> np.ndarray:
    """How far each cell is from the nearest border between scattered places, in units."""
    across, down = x / (apart * longer), y / apart
    column, line = np.floor(across).astype(int), np.floor(down).astype(int)
    chance = np.random.default_rng(seed).random((2, 256, 256)).astype(np.float32)
    first = np.full(x.shape, 9, np.float32)
    second = first.copy()
    for left in (-1, 0, 1):
        for up in (-1, 0, 1):
            at = (line + up) & 255, (column + left) & 255
            away = np.hypot(column + left + 0.1 + 0.8 * chance[0][at] - across, line + up + 0.1 + 0.8 * chance[1][at] - down)
            second = np.where(away < first, first, np.minimum(second, away))
            first = np.minimum(first, away)
    return (second - first) * apart / 1.6


def crack(sheet: Sheet, how: float = 1.0) -> None:
    """A net of cracks, as open as white lead lies thick there, with dirt in it and its edges curled up."""
    if how <= 0:
        return
    x = sheet.x + 2.2 * noise(sheet.x, sheet.y, 9, 9, 41) + 0.8 * noise(sheet.x, sheet.y, 2.6, 2.6, 42)
    y = sheet.y + 2.2 * noise(sheet.x, sheet.y, 9, 9, 43) + 0.8 * noise(sheet.x, sheet.y, 2.6, 2.6, 44)
    thick = blurred(sheet.lead, 5 * sheet.fine)
    pull = smoothstep(1.2, 5.5, thick) * how * (1 - sheet.metal)
    pull *= 0.55 + 0.45 * smoothstep(-0.8, 0.5, noise(sheet.x, sheet.y, 130, 90, 45))
    wide, fine = net(x, y, 34, 46), net(x, y, 15, 47)
    finer = smoothstep(0.35, 0.75, pull)
    broken = smoothstep(-0.5, 0.5, noise(sheet.x, sheet.y, 21, 21, 48))
    open_ = np.maximum(pull * np.exp(-(wide / (0.3 + 0.3 * pull)) ** 2), 0.7 * finer * broken * np.exp(-(fine / 0.36) ** 2))
    curled = 0.4 * pull * np.exp(-wide / 5) + 0.15 * finer * np.exp(-fine / 3)
    sheet.height += curled - 1.3 * open_
    sheet.color += (linear("#1f140c") - sheet.color) * (0.85 * open_)[..., None]
    sheet.rough += (0.9 - sheet.rough) * open_


def varnish(sheet: Sheet, resin: Paint, where: np.ndarray, deep: float = 0.05, old: float = 0, damp: np.ndarray | None = None) -> None:
    """A clear layer over all that is dry, which fills what is fine and leaves what is broad. An ``old`` one is dull, it sinks into
    what was laid with little oil and leaves that matt, and it is milky where it is ``damp``."""
    before = sheet.coat.copy()
    sheet.old += (old - sheet.old) * where
    glaze(sheet, where, resin, deep, across=1.6, hollow=0.4)
    sinks = smoothstep(0.68, 0.8, sheet.rough)
    sheet.coat = np.maximum(before * (1 - where), sheet.coat * (1 - 0.92 * sinks))
    sheet.haze += (np.maximum(0.1 + 0.32 * old, 0.8 * sinks) - sheet.haze) * where
    if damp is not None:
        milk = damp * where * np.clip(0.75 + 0.35 * noise(sheet.x, sheet.y, 26, 26, 51) + 0.2 * noise(sheet.x, sheet.y, 6, 6, 52), 0, 1)
        absorbs, scatters = optics(Paint("#dfe3e4", 1, hides=0.55))
        sheet.color = over(sheet.color, absorbs.astype(np.float32), np.full(sheet.shape, scatters, np.float32), 0.7 * milk).astype(np.float32)
        sheet.haze = np.maximum(sheet.haze, milk)


def lost(sheet: Sheet, inside: np.ndarray) -> None:
    """Paint fallen away where a cell is ``inside``: a broken edge, then each of the first coats a step lower and further in, down to the wood."""
    ragged = inside + 3.6 * noise(sheet.x, sheet.y, 13, 9, 61) + 1.6 * noise(sheet.x, sheet.y, 3.2, 3.2, 62)
    gone = smoothstep(-0.25, 0.25, ragged)
    sheet.height += 0.6 * np.exp(-np.maximum(-ragged, 0) / 2.2) * (1 - gone)
    steps = (0, 5, 9.5, 23)
    for (height, color), step, seed in zip(reversed(sheet.strata), steps, (63, 64, 65, 66)):
        bare = smoothstep(-0.25, 0.25, ragged - step - (0.1 + 0.32 * step) * noise(sheet.x, sheet.y, 21, 14, seed)) * gone
        sheet.height += (height - sheet.height) * bare
        sheet.color += (color - sheet.color) * bare[..., None]
    for field, value in ((sheet.rough, 0.9), (sheet.coat, 0), (sheet.film, 0), (sheet.metal, 0), (sheet.lead, 0), (sheet.haze, 0), (sheet.carbon, 0)):
        field += (value - field) * gone
    sheet.glow += (linear("#3b4a66") - sheet.glow) * gone[..., None]


def retouched(sheet: Sheet, inside: np.ndarray, glow: str = "#0a0a12") -> None:
    """A hole filled level with chalk where a cell is ``inside``, and matched to what is round it by the light of day. It has none of
    the old paint's lead, and gives nothing back under ultraviolet."""
    lies = smoothstep(-0.3, 0.5, inside + 0.9 * noise(sheet.x, sheet.y, 3, 3, 71))
    near = blurred(1 - lies, 7 * sheet.fine) + 1e-3
    match = np.stack([blurred(sheet.color[..., each] * (1 - lies), 7 * sheet.fine) / near for each in range(3)], -1)
    dabs = 1 + 0.09 * noise(sheet.x, sheet.y, 5, 2.2, 72)
    sheet.color += (match * (0.97, 1, 1.05) * dabs[..., None] - sheet.color) * lies[..., None]
    sheet.height += (blurred(sheet.height, 3 * sheet.fine) + 0.15 * noise(sheet.x, sheet.y, 5, 2.2, 73) - sheet.height) * lies * 0.8
    sheet.glow += (linear(glow) - sheet.glow) * lies[..., None]
    sheet.lead *= 1 - lies
