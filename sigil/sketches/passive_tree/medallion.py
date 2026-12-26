"""What the six roads come out of: a painting in a ring of plaited metal, with a floored gate for each beginning.

The painting is painted. A scene is a rule for the colour of every place of it, and it is laid on in strokes, broad ones
first and then finer, each with the colour of the scene where it lies and turned along the edge that is nearest.
"""

from functools import cache
from math import cos, pi, radians, sin, sqrt, tau

import numpy as np
from sigil.color import mix, with_alpha
from sigil.motion import noise, smoothstep

from sigil import Gradient, Graphics, Path, paths, shapes

from .metal import bar, height
from .tree import GATES, JOINED

PAINTED, INNER, OUTER = 1508, 1542, 1902  # the edge of the painting, and the two bars of the ring round it
BRONZE, GILT, FLOOR = "#4a4130", "#846a3c", "#15130f"
LAMP = np.array([0.40, -0.36])  # where the light of the scene is, from the middle of it to its edge
SEA = 0.27


def clouded(x, y, seed, octaves=5):
    """Values from 0 to 1 by chance, smooth over the plane, spread out from the middle so that there is as much light as dark."""
    return np.clip(0.5 + 1.75 * noise((x, y), -0.5, 0.5, seed=seed, num_octaves=octaves), 0, 1)


def night_sea(x, y):
    """The colour of the scene at places from -1 to 1: a lighthouse on its rock, whose lamp is all the light there is."""
    colors = lambda *channels: np.array(channels)
    over = lambda under, color, share: under + (color - under) * np.clip(share, 0, 1)[..., None]
    from_lamp = np.hypot(x - LAMP[0], (y - LAMP[1]) * 1.05)
    # The sky: slate above, a little paler low down, and cloud that is warm where the lamp reaches it.
    sky = colors(0.022, 0.042, 0.066) + colors(0.050, 0.082, 0.098) * smoothstep(-0.9, SEA, y)[..., None]
    bank = smoothstep(0.42, 0.68, clouded(x * 1.5 + y * 0.6 + 4, y * 3.4 + 9, 11))
    under = smoothstep(0.42, 0.68, clouded(x * 1.5 + y * 0.6 + 4, y * 3.4 + 9.35, 11))
    glow = np.exp(-from_lamp * 2.3)
    color = over(sky, colors(0.060, 0.092, 0.118), bank * 0.9)
    color = color + (colors(0.62, 0.36, 0.17) * (0.07 + 0.95 * np.clip(under - bank, 0, 1) + 0.16 * bank)[..., None]) * glow[..., None]
    # Two beams, the near side of a turning light, which the mist in the air gives a body to.
    for bearing, wide, strong in ((radians(188), 0.085, 0.62), (radians(-14), 0.10, 0.45)):
        along = (x - LAMP[0]) * cos(bearing) + (y - LAMP[1]) * sin(bearing)
        across = -(x - LAMP[0]) * sin(bearing) + (y - LAMP[1]) * cos(bearing)
        cone = np.exp(-(across / (0.012 + wide * np.clip(along, 0.001, 2))) ** 2) * smoothstep(0.0, 0.05, along) * np.exp(-along * 1.35)
        mist = 0.45 + 0.85 * clouded(x * 2.6 - 3, y * 6.5, 23, 4)
        color = color + colors(1.0, 0.70, 0.36) * (cone * mist * strong)[..., None]
    # Land a long way off, two backs of it, cold and hardly there.
    for back, (level, rough, seed, land) in enumerate(((0.10, 0.34, 31, colors(0.052, 0.080, 0.100)), (0.21, 0.22, 37, colors(0.026, 0.044, 0.060)))):
        edge = level - rough * (clouded(x * (1.3 + back) + 2, x * 0 + back, seed, 6) - 0.38)
        lit = np.clip(clouded(x * 5 + y * 3, y * 7, seed + 9, 3) - 0.5, 0, 1) * glow * 1.3
        color = np.where((y > edge)[..., None], over(land + colors(0.5, 0.32, 0.18) * lit[..., None], colors(0.075, 0.105, 0.120), smoothstep(0.0, 0.16, y - edge) * 0.7), color)
    # The sea, in long swells that darken toward the frame, and the lamp's own light broken on them.
    deep = np.clip(y - SEA, 0, 1)
    swell = clouded(x * (3.4 - 2.4 * deep), y * (30 - 22 * deep), 41, 3)
    sea = colors(0.020, 0.044, 0.058) * (0.55 + 1.15 * swell)[..., None] + colors(0.055, 0.080, 0.088) * (smoothstep(0.10, 0.0, deep) * 0.8)[..., None]
    broken = smoothstep(0.52, 0.70, clouded(x * (5 - 2 * deep), y * (62 - 34 * deep), 43, 2))
    path = np.exp(-((x - LAMP[0] + 0.03 * np.sin(y * 21)) / (0.045 + 0.26 * deep)) ** 2) * (1.05 - 0.75 * deep)
    sea = sea + colors(1.0, 0.62, 0.27) * (path * (0.07 + 0.95 * broken))[..., None]
    # Foam where the swell turns over, colder than the lamp.
    sea = sea + colors(0.16, 0.22, 0.23) * (smoothstep(0.72, 0.92, swell) * (0.25 + 0.6 * glow))[..., None]
    color = np.where((y > SEA)[..., None], sea, color)
    # The rock, its faces toward the lamp warm and the rest of it black, and surf about its foot.
    side = x - LAMP[0]
    crown = 0.235 + 0.95 * np.abs(side) ** 1.45 + 0.10 * (clouded(x * 9, x * 0, 51, 4) - 0.5) + 0.02 * np.sign(side)
    foot = 0.43 + 0.05 * (clouded(x * 5 + 3, x * 0, 53, 3) - 0.5) - 0.55 * side ** 2
    rock = (y > crown) & (y < foot)
    facets = clouded(x * 13 + y * 5, y * 15 - x * 6, 57, 3)
    stone = colors(0.020, 0.024, 0.028) + colors(0.42, 0.25, 0.13) * (smoothstep(0.52, 0.72, facets) * smoothstep(0.12, 0.0, y - crown) * 0.75)[..., None]
    surf = np.exp(-((y - foot) / 0.016) ** 2) * smoothstep(0.42, 0.6, clouded(x * 12, y * 24, 59, 3)) * smoothstep(0.34, 0.28, np.abs(side))
    color = np.where(rock[..., None], stone, color) + colors(0.34, 0.36, 0.34) * surf[..., None]
    # The tower: round, so it is lit from the near side of the lamp's own halo down one edge and dark along the other.
    up = LAMP[1] - y
    wide = 0.040 + 0.030 * np.clip((y - LAMP[1]) / 0.62, 0, 1) ** 1.3
    across = side / wide
    body = (np.abs(across) < 1) & (y > LAMP[1] + 0.045) & (y < 0.30)
    courses = 0.86 + 0.28 * (clouded(x * 22, y * 40, 61, 2) - 0.3)
    round_ = np.sqrt(np.clip(1 - across ** 2, 0, 1))
    shaft = colors(0.120, 0.128, 0.132) * (courses * (0.25 + 0.75 * np.clip(-across * 0.75 + round_ * 0.45, 0, 1)))[..., None]
    shaft = shaft + colors(0.80, 0.42, 0.18) * (np.exp(-(y - LAMP[1] - 0.05) * 6.5) * round_ * 0.75)[..., None]
    # One broad band painted round it, and a door's height of windows.
    band = (y > -0.10) & (y < 0.03)
    shaft = np.where(band[..., None], shaft * colors(0.70, 0.27, 0.20), shaft)
    window = (np.abs(side + 0.008) < 0.008) & ((np.abs(y + 0.20) < 0.016) | (np.abs(y - 0.10) < 0.016))
    color = np.where(body[..., None], np.where(window[..., None], colors(1.0, 0.66, 0.30), shaft), color)
    # The gallery, the lantern and its cap.
    gallery = (np.abs(side) < 0.062) & (np.abs(y - LAMP[1] - 0.050) < 0.010)
    cap = (up > 0.040) & (up < 0.105) & (np.abs(side) < 0.052 * np.sqrt(np.clip(1 - ((up - 0.040) / 0.066) ** 2, 0, 1)))
    finial = (up > 0.10) & (up < 0.145) & (np.abs(side) < 0.005)
    color = np.where((gallery | cap | finial)[..., None], colors(0.030, 0.026, 0.026) + colors(0.35, 0.18, 0.07) * smoothstep(0.02, 0.06, np.abs(up))[..., None] * 0.12, color)
    lantern = (np.abs(side) < 0.036) & (np.abs(y - LAMP[1]) < 0.040)
    bars_ = np.abs(np.abs(side) - 0.018) < 0.0035
    color = np.where(lantern[..., None], np.where(bars_[..., None], colors(0.70, 0.36, 0.12), colors(1.0, 0.90, 0.62)), color)
    halo = 0.62 * np.exp(-((from_lamp / 0.075) ** 1.4)) + 0.20 * np.exp(-((from_lamp / 0.24) ** 1.6))
    color = color + colors(1.0, 0.66, 0.32) * (halo * np.where(lantern | cap | gallery, 0.25, 1.0))[..., None]
    return np.clip(1.22 * color ** 0.88, 0, 1)


# How large the strokes of each pass are, as a share of half the painting, how many are tried, and how strong they are.
BRUSHES = (0.120, 1500, 0.95), (0.060, 5000, 0.78), (0.030, 15000, 0.68), (0.014, 42000, 0.74), (0.0075, 60000, 0.85)


@cache
def laid(passes):
    """The scene after so many passes of the brush, and how many strokes were laid by then. Fine ones go only where there is
    something to draw."""
    pen, chance, count_laid = Graphics(4000, 4000), np.random.default_rng(7), 0
    bristles = Path.from_svg("M-1-.17C-.6-.36.5-.34 .94-.15L.84 .0L1 .13C.5 .34-.6 .36-1 .17L-.86 0Z")
    pen.no_stroke()
    pen.fill("#0b151d")
    pen.circle(0, 0, PAINTED + 6)
    for size, count, strength in BRUSHES[:passes]:
        reach, turn = np.sqrt(chance.random(count)), chance.random(count) * tau
        if size < 0.02:
            # Half of the fine ones are laid about the tower, its rock and its light on the water.
            near = np.arange(count) % 2 == 0
            across, down = LAMP[0] + chance.normal(0, 0.11, count), chance.uniform(LAMP[1] - 0.17, 0.80, count)
        at = np.column_stack([reach * np.cos(turn), reach * np.sin(turn)])
        if size < 0.02:
            at[near] = np.column_stack([across, down])[near]
        at = at[np.hypot(*at.T) < 1 - size * 0.4]
        color = night_sea(at[:, 0], at[:, 1])
        step = size * 0.5
        steep = [(np.sqrt(night_sea(at[:, 0] + dx, at[:, 1] + dy)) - np.sqrt(night_sea(at[:, 0] - dx, at[:, 1] - dy))).sum(1) for dx, dy in ((step, 0), (0, step))]
        edge = np.hypot(*steep)
        along = np.where(edge > 0.10, np.arctan2(steep[1], steep[0]) + pi / 2, 0) + chance.normal(0, 0.16, len(at))
        keep = edge > (0.05 if size < 0.01 else 0.035) if size < 0.02 else np.ones(len(at), bool)
        count_laid += int(keep.sum())
        color = np.clip(color * chance.normal(1, 0.16 if size > 0.02 else 0.11, (len(at), 1)) + chance.normal(0, 0.006, color.shape), 0, 1)
        pen.instances(bristles, at[keep] * PAINTED, rotate=along[keep], scale=size * PAINTED * 0.62,
                      fill=np.column_stack([color, np.full(len(at), strength)])[keep])
    # The dark that a picture has under its frame.
    pen.fill(Gradient.radial(0, 0, PAINTED + 6, [(with_alpha("#04060a", 0), 0.66), (with_alpha("#04060a", 0.42), 0.88), (with_alpha("#04060a", 0.92), 1)]))
    pen.circle(0, 0, PAINTED + 6)
    return pen, count_laid


def painting():
    return laid(len(BRUSHES))[0]


def polar(reach, degrees):
    return reach * sin(radians(degrees)), -reach * cos(radians(degrees))


def gate(hour):
    """The opening in the ring where a road begins: narrow at the painting, and wide where its two ways go out."""
    rise = np.linspace(0, 1, 24)
    turns, reaches = 8.5 + 9.5 * smoothstep(0.0, 1.0, rise), INNER + 26 + (OUTER - INNER - 58) * rise
    side = np.column_stack([reaches, turns])
    top = np.column_stack([np.full(30, reaches[-1]), np.linspace(18, -18, 30)])
    foot = np.column_stack([np.full(16, reaches[0]), np.linspace(-8.5, 8.5, 16)])
    outline = np.vstack([foot, side[1:], top[1:], (side * (1, -1))[::-1][1:-1]])
    return shapes.rounded(Path.polygon([polar(reach, 60 * hour + turn) for reach, turn in outline]), 14)


def near_gate(turn):
    """How many degrees a bearing is off the nearest gate."""
    return abs((turn + 30) % 60 - 30)


def band(pen, hour, dull, bright, inner, outer):
    """The metal of the ring in its colours: gilt about the gate the build begins at, and dull bronze all the rest of the way."""
    pen.no_stroke()
    for at in range(180):
        away = abs((2 * at + 1 - 60 * hour + 180) % 360 - 180)
        pen.fill(mix(dull, bright, float(smoothstep(34.0, 15.0, away))))
        pen.path(shapes.sector(start=radians(2 * at - 90.1), end=radians(2 * at - 87.9), inner_radius=inner / outer, radius=outer))


# What of a way through a gate is seen: all but what passes under the two bars.
UNDER = [(INNER - 34, INNER + 46), (OUTER - 60, OUTER + 34)]
SEEN = Path.circle(0, 0, 9000)
for near, far in UNDER:
    SEEN = paths.subtract(SEEN, paths.subtract(Path.circle(0, 0, far), Path.circle(0, 0, near)))
THROUGH = {line for gate_at in GATES for small, line in JOINED[gate_at].items()} | \
    {line for gate_at in GATES for small in JOINED[gate_at] for line in JOINED[small].values()}


# The plait: three strands that swing to either side of the middle of the ring, a third of a swing behind one another.
STRANDS, SWING, REPEAT, ENDS, STRAND = 3, 66, 9.6, 14.5, 41  # how many, how far to a side, degrees to a swing, how far off the gates, how wide


def plait(between):
    """The strands between one gate and the next."""
    turns, middle = np.linspace(60 * between + ENDS, 60 * between + 60 - ENDS, 110), (INNER + OUTER) / 2
    return [shapes.curve([polar(middle + away, turn) for away, turn in
                          zip(SWING * np.sin(np.radians((turns - 60 * between) * 360 / REPEAT + 360 / STRANDS * strand)), turns)]) for strand in range(STRANDS)]


def thorns():
    """The thorns outside the ring. They lean the way the slots go round, longest half way between two gates and gone before
    they come to one."""
    for turn in range(0, 360, 4):
        long = float(smoothstep(17.0, 30.0, near_gate(turn)))
        if long >= 0.05:
            yield Path.polygon([polar(OUTER + 12, turn - 1.2), polar(OUTER + 30 + (62 if turn % 8 else 44) * long, turn + 0.8), polar(OUTER + 12, turn + 1.2)])


FLUTES = 288
# The bosses of a gate, by how far out each stands, its bearing from the middle of the gate and its size: one on the inner bar
# for the beginning to stand on, and one at each corner of the opening.
BOSSES = (INNER - 74, 0, 104), (OUTER, -18.6, 40), (OUTER, 18.6, 40), (INNER + 6, -9.4, 34), (INNER + 6, 9.4, 34)


def medallion(cold, stands, hour, line_of, painted=True):
    """The painting and the ring round it into a drawing of colours and one of heights. ``line_of`` draws the ways through the
    gates, which run over the floors and under the bars."""
    if painted:
        cold.draw(painting())
    band(cold, hour, mix(BRONZE, "#000000", 0.35), mix(GILT, "#000000", 0.35), INNER - 20, OUTER + 20)
    stands.no_fill()
    stands.stroke(height(0.06))
    stands.stroke_width(OUTER - INNER)
    stands.circle(0, 0, (INNER + OUTER) / 2)
    for thorn in thorns():
        cold.fill(mix(BRONZE, "#000000", 0.2))
        cold.path(thorn)
        stands.no_stroke()
        for inset in (0, 9, 18):
            stands.fill(height(0.2 + inset / 60))
            stands.path(paths.offset(thorn, -inset) if inset else thorn)
    strands = [strand for between in range(6) for strand in plait(between)]
    shares = [0.12, 0.35, 0.55, 0.72, 0.87, 1.0]
    paths.weave(stands, strands, [(height(0.12 + 0.36 * sqrt(1.02 - share * share)), STRAND * share) for share in shares] + [(height(0.03), STRAND + 15)])
    # The margins on either side of the plait are fluted, a flute to a slot of the finest orbit.
    around = np.arange(FLUTES) * tau / FLUTES
    for reach, long in ((INNER + 62, 34), (OUTER - 66, 38)):
        ends = np.column_stack([np.sin(around) * (reach - long / 2), -np.cos(around) * (reach - long / 2),
                                np.sin(around) * (reach + long / 2), -np.cos(around) * (reach + long / 2)])
        for wide, high in ((17, 0.10), (11, 0.19), (5, 0.25)):
            stands.no_fill()
            stands.stroke(height(high))
            stands.stroke_width(wide)
            stands.lines(ends)
    # The gates: a sunk floor in flags that run toward the painting, dark along the edge that the light comes over.
    for at in range(6):
        opening = gate(at)
        with cold.layer(clip=opening), stands.layer(clip=opening):
            band(cold, hour, FLOOR, "#2a2317", INNER, OUTER + 20)
            stands.no_stroke()
            stands.fill("#000000")
            stands.path(opening)
            stands.no_fill()
            for row, (near, far) in enumerate(((INNER, INNER + 92), (INNER + 100, INNER + 200), (INNER + 208, OUTER))):
                turns = [60 * at + (flag + 0.5 * (row % 2)) * (4.2 - 0.5 * row) for flag in range(-6, 7)]
                for one in turns:
                    flag = shapes.sector(start=radians(one - 90 + 0.15), end=radians(one - 90 + 4.05 - 0.5 * row), inner_radius=near / far, radius=far)
                    stands.no_stroke()
                    stands.fill((0.10 + 0.05 * ((row * 5 + int(one) * 7) % 3), 1.0, 0.0))
                    stands.path(flag)
            cold.no_fill()
            for wide, alpha in ((150, 0.30), (90, 0.35), (40, 0.4)):
                cold.stroke(with_alpha("#000000", alpha))
                cold.stroke_width(wide)
                cold.path(opening)
    for line in THROUGH:
        line_of(line)
    # The bars go on last, over the ways, and round each gate a frame that both of them run into.
    for reach, wide in ((INNER, 50), (OUTER, 54)):
        band(cold, hour, BRONZE, GILT, reach - wide / 2, reach + wide / 2)
        bar(stands, Path.circle(0, 0, reach), wide, 0.12, 0.72, 16)
        for groove in (-0.27, 0.27):
            stands.stroke(height(0.34))
            stands.stroke_width(3)
            stands.circle(0, 0, reach + wide * groove)
    for at in range(6):
        opening, mine = gate(at), at == hour
        cold.no_fill()
        cold.stroke(GILT if mine else BRONZE)
        cold.stroke_width(34)
        cold.path(opening)
        bar(stands, opening, 34, 0.12, 0.74, 8)
        for reach, turn, size in BOSSES:
            x, y = polar(reach, 60 * at + turn)
            cold.no_stroke()
            cold.fill(GILT if mine else BRONZE)
            cold.circle(x, y, size)
            stands.no_stroke()
            for share in (1, 0.86, 0.7, 0.5, 0.25):
                stands.fill(height(0.16 + 0.62 * sqrt(1.02 - share * share)))
                stands.circle(x, y, size * share)
