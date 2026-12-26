"""Burns a fire in a box of air and keeps it as a sheet of 64 cells: `python bake.py`, and a long wait.

A fire of coals is a flame where gas and air meet. The box holds, for every little cube of it, which way the air moves,
how much of what is there is gas, and how long ago that left the coals. Where gas and air are mixed as they burn best it
is hottest, and hot air rises; that is all that drives it. What glows is soot, on the gas's side of that surface. Each
frame looks through the box from the front and adds up the glow and what the soot in front takes away.

The length of the loop is fixed, so of a longer take the 64 frames are kept that end most as they begin, and the first
few are mixed with those that come after the last. `flame.png` has the heat of every point in red and how much it covers
in green; `moved.png` how far it is carried in one frame. That is less than the gas moves, since the edge that is seen is
one the gas goes through: how much less is found by guessing each cell from the two beside it. `cut.json` keeps where the
loop was cut and what was measured.

EDIT THESE FIRST
  BED, MIXTURE: how wide the coals are, and how much gas burns best; more of it is a shorter flame.
  GUST, SEED: how hard the night air leans on the fire, and by which gusts.
  SHAPE: how many cubes the box has up, across and in depth. Half of each is a quick trial.
"""

import json
from math import pi, tau
from pathlib import Path

import numpy as np

SEED = 12
SHAPE = 176, 132, 104
TALL = 1.1667                                   # metres; the picture is the lower three quarters
CUBE = TALL / SHAPE[0]
FRAMES_PER_SECOND, STEPS = 32, 3
KINDLING, TAKE = 40, 132                        # frames burnt before the take, and frames in it

BED, JETS = 0.17, 16                            # the radius of the coals, and how many places gas comes out between them
MIXTURE = 0.68                                  # the share of gas that burns best
LIFT, GROWTH = 13.5, 13.0                       # how hard the hottest air rises, and how fast what burns swells
SPREAD, CURL = 4e-4, 0.3                        # how fast gas and air mix, and how much of the small whirls is given back
GUST = 3.5
THICK, COOLING = 9.0, 1.1                       # how dense the soot is, and how fast it cools as it rises

COLUMNS, ROWS, CELL = 8, 8, (144, 192)
CELLS = COLUMNS * ROWS
WELD = 12                                       # how many cells at the head of the loop are mixed
REACH = 0.1                                     # the most a point is carried in a frame, as a share of its cell

chance = np.random.default_rng(SEED)
UP, ACROSS, DEEP = range(3)
places = np.stack(np.meshgrid(*map(np.arange, SHAPE), indexing="ij"), -1).astype(np.float32)
height, x, z = ((places[..., axis] + 0.5 - offset) * CUBE for axis, offset in
                ((UP, 0), (ACROSS, SHAPE[ACROSS] / 2), (DEEP, SHAPE[DEEP] / 2)))
places = places.reshape(-1, 3)
waves = np.stack(np.meshgrid(*(np.fft.fftfreq(size, 1 / size) * tau / size for size in SHAPE[:2]),
                             np.fft.rfftfreq(SHAPE[2], 1 / SHAPE[2]) * tau / SHAPE[2], indexing="ij")).astype(np.float32) / CUBE
squared = (waves ** 2).sum(0)
squared[0, 0, 0] = 1
fine = np.exp(-3 * (np.sqrt(squared) * CUBE / pi) ** 4)


def look_up(fields, at):
    """What the fields hold at places between the cubes."""
    at = np.clip(at, 0, np.array(SHAPE) - 1.001).astype(np.float32)
    corner = at.astype(np.int32)
    part = at - corner
    first = (corner[:, 0] * SHAPE[1] + corner[:, 1]) * SHAPE[2] + corner[:, 2]
    shares = [(1 - part[:, axis], part[:, axis]) for axis in range(3)]
    found = np.zeros((len(at), fields.shape[1]), np.float32)
    for up in (0, 1):
        for across in (0, 1):
            for deep in (0, 1):
                near = np.take(fields, first + (up * SHAPE[1] + across) * SHAPE[2] + deep, axis=0)
                near *= (shares[0][up] * shares[1][across] * shares[2][deep])[:, None]
                found += near
    return found


def slope(field, axis):
    return (np.roll(field, -1, axis) - np.roll(field, 1, axis)) / (2 * CUBE)


def burning(gas):
    """How hot a mixture is: hottest at the best one, and less with more air as with more gas."""
    return np.clip(np.where(gas < MIXTURE, gas / MIXTURE, (1 - gas) / (1 - MIXTURE)), 0, 1)


def without_pressure(air, swelling):
    """The same wind with nothing piled up anywhere but where it burns, and swells."""
    wind = [np.fft.rfftn(part) for part in air]
    piled = (sum(wave * part for wave, part in zip(waves, wind)) + 1j * np.fft.rfftn(swelling)) / squared
    return [np.fft.irfftn((part - wave * piled) * fine, s=SHAPE, axes=(0, 1, 2)).astype(np.float32)
            for wave, part in zip(waves, wind)]


def bed():
    """Where gas comes out between the coals, each place breathing at a pace of its own."""
    turn, far = chance.uniform(0, tau, JETS), BED * 0.92 * np.sqrt(chance.random(JETS))
    wide, pace, start = chance.uniform(0.028, 0.055, JETS), chance.uniform(0.7, 2.6, JETS), chance.uniform(0, tau, JETS)
    low = np.clip(1 - height / 0.05, 0, 1)
    jets = [np.exp(-((x - r * np.cos(a)) ** 2 + (z - r * np.sin(a)) ** 2) / w ** 2) * low for r, a, w in zip(far, turn, wide)]
    return lambda time: np.clip(1.3 * sum(jet * (0.62 + 0.38 * np.sin(tau * often * time + phase))
                                          for jet, often, phase in zip(jets, pace, start)), 0, 1).astype(np.float32)


def gusts():
    """A few slow waves of air from the side and from behind, stronger further up."""
    several = [(axis, chance.uniform(-14, 14, 3), chance.uniform(0.4, 3), chance.uniform(0, tau))
               for axis in (ACROSS, DEEP) for _ in range(5)]
    higher = np.clip(height / 0.2, 0.15, 1)

    def blow(time):
        air = np.zeros((3, *SHAPE), np.float32)
        for axis, way, pace, phase in several:
            air[axis] += np.sin(way[0] * x + way[1] * height + way[2] * z + tau * pace * time + phase) * higher
        return GUST * air
    return blow


def seen(gas, age, across, up):
    """The box from the front: the heat and the cover of every point, and how fast what glows there moves."""
    tall = SHAPE[0] * 3 // 4

    def finer(slab):
        slab = np.stack([slab, 0.5 * (slab + np.roll(slab, -1, 0))], 1).reshape(-1, slab.shape[1])[:2 * tall]
        return np.stack([slab, 0.5 * (slab + np.roll(slab, -1, 1))], 2).reshape(2 * tall, -1)

    before = glow = speed = 0
    weight = 1e-6
    for deep in range(8, SHAPE[2] - 8):
        near, far = ([finer(field[:tall + 1, :, at]) for field in (gas, age)] for at in (deep, deep + 1))
        ways = np.stack([finer(across[:tall + 1, :, deep]), finer(up[:tall + 1, :, deep])])
        for part in (0, 0.25, 0.5, 0.75):
            mixed, old = (a * (1 - part) + b * part for a, b in zip(near, far))
            soot = np.clip((mixed / MIXTURE - 0.55) / 0.6, 0, 1) * np.exp(-2.2 * np.clip(mixed - MIXTURE, 0, 1))
            heat = np.sqrt(burning(mixed)) * (1 - 0.55 * np.clip(COOLING * old, 0, 0.6))
            added = THICK * soot * np.clip((heat - 0.5) / 0.25, 0, 1) * CUBE / 4
            shown = added * np.exp(-before)
            before, glow = before + added, glow + shown * heat ** 5
            weight, speed = weight + shown, speed + shown * ways
    edge = (glow.shape[1] - 2 * tall * 3 // 4) // 2
    heat, cover, speed = (glow / weight) ** 0.2, 1 - np.exp(-before), speed / weight
    return [field[..., ::-1, edge:glow.shape[1] - edge] for field in (heat, cover, speed)]


def burn():
    """The take: the heat, the cover and the motion of every frame of it."""
    step = 1 / FRAMES_PER_SECOND / STEPS
    fields = np.zeros((len(places), 5), np.float32)                    # the wind up, across and deep, the gas, its age
    margin = np.minimum(*(np.minimum(places[:, axis], SHAPE[axis] - 1 - places[:, axis]) for axis in (ACROSS, DEEP)))
    held = np.clip(margin / 6, 0, 1) * np.clip((SHAPE[0] - 1 - places[:, UP]) / 12, 0, 1)
    top = np.where(places[:, UP] > SHAPE[0] - 8, 0.8, 1)
    gas_of, air_of, frames, time = bed(), gusts(), [], 0
    for frame in range(KINDLING + TAKE):
        for _ in range(STEPS):
            time += step
            # Everything is carried along the wind, and what that blurs is put back.
            wind = look_up(fields[:, :3], places - 0.5 * step / CUBE * fields[:, :3]) * (step / CUBE)
            carried = look_up(fields, places - wind)
            blurred = 0.5 * (fields[:, :4] - look_up(carried[:, :4], places + wind))
            carried[:, :4] += 0.9 * np.clip(blurred, (-0.6, -0.6, -0.6, -0.25), (0.6, 0.6, 0.6, 0.25))
            air, gas, age = carried[:, :3].T.reshape(3, *SHAPE).copy(), *carried[:, 3:].T.reshape(2, *SHAPE)

            gas = np.clip(gas, 0, 1)
            around = sum(np.roll(gas, way, axis) for axis in range(3) for way in (-1, 1))
            gas = gas + SPREAD * step / CUBE ** 2 * (around - 6 * gas)
            fresh = gas_of(time)
            gas, age = np.maximum(gas, fresh), (age + step) * (1 - fresh)
            air[UP] = np.maximum(air[UP], 0.25 * fresh) + step * LIFT * burning(gas)

            whirl = np.stack([slope(air[ACROSS], DEEP) - slope(air[DEEP], ACROSS), slope(air[DEEP], UP) - slope(air[UP], DEEP),
                              slope(air[UP], ACROSS) - slope(air[ACROSS], UP)])
            strength = np.sqrt((whirl ** 2).sum(0))
            toward = np.stack([slope(strength, axis) for axis in range(3)])
            toward /= np.sqrt((toward ** 2).sum(0)) + 1e-3
            air += CURL * CUBE * step * np.cross(whirl, toward, axis=0)
            air = (air + step * air_of(time)) * held.reshape(SHAPE)

            lit = np.clip(2 * burning(gas) - 1, 0, 1) * (age < 0.12)
            fields = np.stack([*without_pressure(air, GROWTH * lit), gas * top.reshape(SHAPE), age], -1)
            fields = fields.reshape(-1, 5).astype(np.float32)
        if frame >= KINDLING:
            frames.append(seen(fields[:, 3].reshape(SHAPE), fields[:, 4].reshape(SHAPE),
                               fields[:, ACROSS].reshape(SHAPE), fields[:, UP].reshape(SHAPE)))
        print(f"frame {frame + 1} of {KINDLING + TAKE}", flush=True)
    return [np.array(part, np.float32) for part in zip(*frames)]


def smooth(share):
    share = np.clip(share, 0, 1)
    return share * share * (3 - 2 * share)


def spread(pictures, wide):
    """Each picture blurred, so that what has an edge goes on past it."""
    bell = np.exp(-0.5 * (np.arange(-3 * wide, 3 * wide + 1) / wide) ** 2)

    def along(line):
        return np.convolve(np.pad(line, 3 * wide, "edge"), bell / bell.sum(), "valid")
    return np.apply_along_axis(along, -1, np.apply_along_axis(along, -2, pictures))


def slid(cell, right, down):
    """A cell with every point of it carried so much of its width and its height."""
    high, wide = cell.shape
    row, column = np.mgrid[:high, :wide]
    row, column = np.clip(row - down * high, 0, high - 1.01), np.clip(column - right * wide, 0, wide - 1.01)
    top, left = row.astype(int), column.astype(int)
    row, column = row - top, column - left
    return ((cell[top, left] * (1 - column) + cell[top, left + 1] * column) * (1 - row)
            + (cell[top + 1, left] * (1 - column) + cell[top + 1, left + 1] * column) * row)


def carried_best(bright, moving):
    """The share of the gas's motion by which a cell is best guessed from its neighbours, and what that saves."""
    def missed(share):
        way = share * moving
        return sum(np.abs((slid(bright[cell - 1], *way[cell - 1]) + slid(bright[cell + 1], *-way[cell + 1])) / 2
                          - bright[cell]).mean() for cell in range(WELD + 2, CELLS - 1, 3))
    shares = [tenth / 10 for tenth in range(11)]
    misses = [missed(share) for share in shares]
    best = int(np.argmin(misses))
    return shares[best], 1 - misses[best] / misses[0]


def puffs(cover):
    """How often a second the flame swells, from how wide it is halfway up through the whole take."""
    wide = cover[:, cover.shape[1] // 2].mean(1)
    strength = np.abs(np.fft.rfft((wide - wide.mean()) * np.hanning(len(wide)), 512))
    often = np.fft.rfftfreq(512, 1 / FRAMES_PER_SECOND)
    return float(often[np.argmax(np.where(often > 0.6, strength, 0))])


def cut(heat, cover, speed):
    """The loop, out of a take that is longer than it: its cells, where each point goes, and what was measured."""
    often = puffs(cover)
    down, right = ((np.arange(size) + 0.5) / size for size in cover.shape[1:])
    cover = cover * (smooth((1 - down) / 0.05) * smooth(down / 0.18))[:, None] * smooth(np.minimum(right, 1 - right) / 0.07)
    apart = [np.abs(cover[start:start + WELD] - cover[start + CELLS:start + CELLS + WELD]).mean()
             for start in range(len(cover) - CELLS - WELD + 1)]
    start = int(np.argmin(apart))

    def welded(frames):
        loop = frames[start:start + CELLS].copy()
        for cell in range(WELD):
            share = (cell + 0.5) / WELD
            loop[cell] = share * frames[start + cell] + (1 - share) * frames[start + CELLS + cell]
        return loop

    loop, glowing, moving = welded(cover), welded(heat * cover), welded(speed * cover[:, None])
    # Past the edge of the flame its heat and its motion go on as they were at the edge, so that no dark rim is mixed in.
    beyond = spread(loop, 2)
    heat = np.where(loop > 0.02, glowing / np.maximum(loop, 1e-6), spread(glowing, 2) / (beyond + 1e-5)) * (beyond > 0.002)
    around = spread(loop, 3) + 2e-4
    moving = np.stack([spread(moving[:, axis], 3) / around for axis in (0, 1)], 1)
    moving *= np.array([1 / (0.75 * TALL * 0.75), -1 / (0.75 * TALL)])[:, None, None] / FRAMES_PER_SECOND
    share, saved = carried_best(heat ** 5 * loop, moving)
    found = {"start": start, "take": len(cover), "weld": WELD, "width": 2 * BED, "puffs": often, "share": share, "saved": saved}
    return [heat, loop], [0.5 + 0.5 * share * moving[:, axis] / REACH for axis in (0, 1)], found


def sheet(channels, size):
    from PIL import Image
    cells = [np.stack([np.asarray(Image.fromarray(channel[cell].astype(np.float32)).resize(size, Image.Resampling.BICUBIC))
                       for channel in channels], -1) for cell in range(CELLS)]
    laid = np.array(cells).reshape(ROWS, COLUMNS, size[1], size[0], 2).swapaxes(1, 2)
    laid = laid.reshape(ROWS * size[1], COLUMNS * size[0], 2)
    return Image.fromarray(np.dstack([np.clip(laid * 255 + 0.5, 0, 255), np.zeros(laid.shape[:2])]).astype(np.uint8))


if __name__ == "__main__":
    folder = Path(__file__).parent
    flame, motion, found = cut(*burn())
    sheet(flame, CELL).save(folder / "flame.png", optimize=True)
    sheet(motion, (CELL[0] // 4, CELL[1] // 4)).save(folder / "moved.png", optimize=True)
    (folder / "cut.json").write_text(json.dumps(found) + "\n", encoding="utf-8")
