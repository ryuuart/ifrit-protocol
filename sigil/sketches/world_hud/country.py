"""The country: one height to a chunk, lifted and worn down by rain, and the ground at any point between."""

from math import hypot, tau

import numpy as np

from .amounts import ROUND, colour, eased, waves

SEED, STAND, STEEP = 7, 66, 3.4
CHUNK, COUNTRY = 32, 96  # blocks along a chunk, and chunks along the country
ROUNDS = 700  # of rain


def worn():
    """The height of every chunk once it is worn, how many chunks drain through it, and the one each drains to."""
    row, column = np.indices((COUNTRY, COUNTRY))
    place = np.arange(COUNTRY**2).reshape(COUNTRY, COUNTRY)
    across, north = column / (COUNTRY - 1) - 0.5 + 0.1 * np.sin(row * 7 / COUNTRY), 1 - row / (COUNTRY - 1)
    lift = 0.30 + 7 * across**2 * (0.5 + waves(row, column, 19, SEED)) + 0.9 * north**2 + 0.9 * waves(row, column, 11, SEED + 1)**2
    hard = 0.8 + 0.5 * waves(row, column, 7, SEED + 3)
    height, drained = 3 * waves(row, column, 3, SEED + 2), np.ones(COUNTRY**2)
    luck = np.random.default_rng(SEED)
    for time in range(ROUNDS):
        walled = np.pad(height, 1, constant_values=np.inf)
        falls = np.stack([(height - walled[1 + down:COUNTRY + 1 + down, 1 + right:COUNTRY + 1 + right]) / hypot(down, right) for down, right in ROUND])
        if time < ROUNDS - 50:
            falls *= 1 + 0.25 * luck.random(falls.shape)  # so that not every stream keeps to one of eight ways
        down, right = np.moveaxis(np.array(ROUND)[falls.argmax(0)], 2, 0)
        runs = falls.max(0) > 0
        to = np.where(runs, place[np.clip(row + down, 0, COUNTRY - 1), np.clip(column + right, 0, COUNTRY - 1)], place)
        drained = np.minimum(1 + np.bincount(to.ravel(), np.where(runs.ravel(), drained, 0), COUNTRY**2), COUNTRY**2)
        # What a stream takes off grows with the root of what has gathered in it, and it never cuts below where it runs to.
        cut = 0.055 * np.sqrt(drained.reshape(row.shape)) / hard / np.hypot(down, right) * runs
        height = (height + 0.24 * lift + cut * height.ravel()[to]) / (1 + cut)
        beside = np.pad(height, 1, mode="edge")
        height += 0.03 * (beside[2:, 1:-1] + beside[:-2, 1:-1] + beside[1:-1, 2:] + beside[1:-1, :-2] - 4 * height)
        height[-1, COUNTRY // 2 - 1:COUNTRY // 2 + 2] = 0  # the mouth of the valley, where all of it leaves
    return STEEP * height, drained.reshape(row.shape), to


def between(sheet, row, column):
    """A sheet read between its points, as smooth as a cubic spline."""
    def weights(part):
        return (1 - part)**3 / 6, (3 * part**3 - 6 * part**2 + 4) / 6, (-3 * part**3 + 3 * part**2 + 3 * part + 1) / 6, part**3 / 6

    first, left = np.floor(row).astype(int), np.floor(column).astype(int)
    down, across = weights(row - first), weights(column - left)
    last = len(sheet) - 1
    return sum(sheet[np.clip(first + a - 1, 0, last), np.clip(left + b - 1, 0, last)] * down[a] * across[b] for a in range(4) for b in range(4))


def smoothed(line, times):
    for _ in range(times):
        line[1:-1] = line[1:-1] / 2 + (line[:-2] + line[2:]) / 4
    return line


class Country:
    """The land of the valley at any point, in blocks east and south of where the hero's river passes ``STAND``."""

    def __init__(self):
        self.height, self.drained, self.to = worn()
        # The river, from its mouth up, always into the larger of the streams that meet.
        donors = {}
        for one, other in enumerate(self.to.ravel().tolist()):
            if one != other:
                donors.setdefault(other, []).append(one)
        amount = self.drained.ravel()
        here = COUNTRY * (COUNTRY - 1) + int(amount[-COUNTRY:].argmax())
        chunks = [here]
        while here in donors:
            here = max(donors[here], key=amount.__getitem__)
            chunks.append(here)
        way = smoothed(np.array([divmod(chunk, COUNTRY) for chunk in chunks], float), 6)
        level = smoothed(np.maximum.accumulate(between(self.height, *way.T)), 8)
        steps = np.arange(len(way))
        fine = np.linspace(0, steps[-1], 12 * len(way))
        way = smoothed(np.column_stack([np.interp(fine, steps, line) for line in way.T]), 60)
        level = np.interp(fine, steps, level)
        at = int(abs(way[:, 0] - STAND).argmin())
        self.origin, self.base = way[at], level[at]
        way = (way - self.origin) * CHUNK
        # A river winds, one bend to about eleven of its widths, which on a grid of chunks is lost.
        run = np.append(0, np.hypot(*np.diff(way, axis=0).T).cumsum())
        run -= run[at]
        along = np.gradient(way, axis=0)
        aside = along[:, ::-1] * (1, -1) / np.hypot(*along.T)[:, None]
        self.way = (way + aside * (24 * np.sin(tau * run / 165 + 0.3) + 7 * np.sin(tau * run / 61))[:, None])[::2]
        self.level = (level - self.base)[::2]

    def river(self, x, z):
        """How far the middle of the river is from each point, and how high its water stands there."""
        points = np.column_stack([np.ravel(z), np.ravel(x)])
        away, level = np.empty(len(points)), np.empty(len(points))
        for start in range(0, len(points), 20000):
            some = slice(start, start + 20000)
            apart = np.hypot(*np.moveaxis(points[some, None] - self.way[None], 2, 0))
            nearest = apart.argmin(1)
            away[some], level[some] = apart[np.arange(len(nearest)), nearest], self.level[nearest]
        return away.reshape(np.shape(x)), level.reshape(np.shape(x))

    def ground(self, x, z):
        """How high the ground is, how far the river, and how high its water."""
        away, level = self.river(x, z)
        hill = np.maximum(between(self.height, z / CHUNK + self.origin[0], x / CHUNK + self.origin[1]) - self.base, level + 1.5)
        rise = eased((away - 10) / 34)
        flat = level + 1.4 + 0.06 * np.clip(away - 8, 0, None)
        land = flat + (hill - flat) * rise + rise * (11 * (waves(x, z, 23, 5) - 0.5) + 3 * (waves(x, z, 9, 6) - 0.5))
        bank = 7.5 + 2.5 * waves(x, z, 13, 8)
        return np.where(away < bank, level - 1.5, np.maximum(land, level + 0.6)), away, level

    def tint(self, x, z, height, away, steep):
        """What grows or lies there: sand by the water, three grasses in patches, bare rock where it is steep, snow above."""
        damp, dry = waves(x, z, 37, 11), waves(x, z, 17, 12)
        color = np.empty((*np.shape(x), 3))
        color[:] = GROUND["meadow"]
        for name, share in (("moss", eased(damp * 2 - 0.6)), ("straw", 0.8 * np.clip(dry * 2.4 - 1.2, 0, 1)), ("rock", np.clip(steep * 1.1 - 2.2, 0, 1)),
                            ("sand", eased((1 - (away - 9) / 7 + (dry - 0.5) * 1.2) * (away < 24))),
                            ("snow", np.clip((height - 130 + 50 * (damp - 0.5)) / 30, 0, 1))):
            color += (GROUND[name] - color) * share[..., None]
        return color


GROUND = {name: colour(text) for name, text in dict(meadow="#4b8a2b", moss="#2b7048", straw="#94893a", rock="#77696a", sand="#c9aa6e", snow="#e2eaff",
                                                    water="#3d86a4", foam="#bfe3ea", bark="#5a3a24", fir="#1d6040", leaf="#4a8a24", amber="#a87a22").items()}
