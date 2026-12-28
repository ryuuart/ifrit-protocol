"""The sea at the wall: a swell that heaps up, runs up the face and breaks, and the spray it throws, of which every drop is a point."""

import numpy as np

from sigil import Gradient, Graphics, physics
from sigil.motion import random

from .air import GRAVITY, METRE, air, smooth
from .pen import WHITE, filled, puffs, stroked, through
from .washing import STONE

EVERY, LONG, FIRST = 5.2, 0.6, 0.7              # the seconds from wave to wave, how long one throws, and when the first is there
RATE, JETS = 10000, 6                           # drops a second while it does, and how many fingers it breaks into
WALL = 180.0, 206.0                             # where the foot of the wall is, far down, and where its edge is
TONGUE = 197.0                                  # where the water that runs up the wall is highest
LEVEL = 604.0                                   # how far down the page the water is
DRYING = 9.0                                    # the seconds that wet stone takes to dry
DEEP, CASE, LAYERS = "#2b2a26", "rgb(84 79 68 / 0.6)", 7    # the water, the edge of a drop, and how many times drops are laid over drops


def since(time: float) -> float:
    """The seconds since the last wave struck."""
    return (time - FIRST) % EVERY


def swell(across: np.ndarray, time: float, is_torn: bool = True) -> np.ndarray:
    """How high the water stands: it runs in, heaps up as the wave comes, runs up the wall as it strikes unless that is left out, and falls back."""
    late = since(time)
    heap = 62 * smooth(EVERY - 1.3, EVERY, late) + 62 * (1 - smooth(0.0, 1.9, late))
    up = is_torn * 96 * smooth(EVERY - 0.12, EVERY + 0.1, late if late > 1 else late + EVERY) * (1 - smooth(0.25, 1.0, late if late < 2 else 0.0))
    return (LEVEL + 7 * np.sin(across / 25 - 2.2 * time) + 4 * np.sin(across / 11 - 3.1 * time + 1)
            - heap * np.exp(-((WALL[1] - across) / 74) ** 2) - up * np.exp(-((across - TONGUE) / np.where(across < TONGUE, 24, 8)) ** 2))


class Spray:
    """The drops that are in the air, and how wet the stone is that they came down on."""

    BIN = 6.0

    def __init__(self):
        self.body = physics.Points()
        self.body.add((), size=(), layer=())    # a body has a number by name only once a point has brought it, and the forces read this one before
        self.wet = np.zeros(120)

    def mouths(self, time: float) -> list[physics.Emitter]:
        """Where drops are born while a wave is at the wall: along the face, from its crest up to the edge, in fingers that each have a way and a speed.

        What is thrown first goes fastest, so a finger is drawn out as it goes. Under the fingers the crest is torn off low and every way.
        """
        late = since(time)
        if late > LONG:
            return []
        wave, left = int((time - FIRST) // EVERY), (1 - late / LONG) ** 0.8
        crest = float(swell(np.array([TONGUE]), time)[0])
        foot = min(crest + 26, LEVEL)
        drops = {"size": (0.45, 3.2), "layer": (0, LAYERS)}
        made = []
        for jet in range(JETS):
            share = (jet + 0.5 * float(random(jet, seed=f"at {wave}"))) / JETS
            way = -1.74 + 0.86 * share ** 1.3
            fast = (170 + 880 * left) * (0.42 + 0.58 * float(random(jet, seed=f"fast {wave}")))
            x = WALL[1] - 22 + 26 * share
            made.append(physics.Emitter(position=((x - 4, x + 4), (crest, foot)), rate=0.125 * RATE, angle=(way - 0.035, way + 0.035), speed=(0.6 * fast, fast),
                                        lifetime=(1.2, 2.8), values=drops, seed=f"{wave} {jet}"))
        made.append(physics.Emitter(position=((WALL[1] - 34, WALL[1] + 4), (crest, foot)), rate=0.25 * RATE, angle=(-2.35, -0.85), speed=(60, 150 + 250 * left),
                                    lifetime=(0.7, 1.8), values=drops, seed=f"{wave} foot"))
        return made

    def taken(self, places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        """The air on every drop, on a small one more than on a large one."""
        return (2.2 / self.body.values["size"])[:, None] * (METRE * air(places / METRE, self.body.time) - speeds)

    def step(self, delta: float, *forces: physics.Force) -> None:
        body = self.body
        body.step(delta, physics.gravity(GRAVITY), self.taken, *forces, emitters=self.mouths(body.time))
        x, y = body.positions.T
        on_stone = (y > STONE) & (x > WALL[1]) & (body.velocities[:, 1] > 0)
        np.add.at(self.wet, ((x[on_stone] - WALL[1]) / self.BIN).astype(int).clip(0, len(self.wet) - 1), body.values["size"][on_stone] ** 2)
        # What stands over the edge at the strike runs over the first of the stone.
        self.wet[:5] = np.maximum(self.wet[:5], 90 if swell(np.array([TONGUE]), body.time)[0] < STONE else 0)
        self.wet *= np.exp(-delta / DRYING)
        body.keep(~on_stone & (y < LEVEL + 20))

    def draw_water(self, pen: Graphics, time: float, foot: float) -> None:
        """The sea cut through, dark where it is whole and white where it is torn."""
        across = np.arange(0, WALL[1] + 14, 2.0)
        high = swell(across, time)
        top, whole = float(high.min()), swell(across, time, is_torn=False)
        body = np.concatenate([np.column_stack([across, high]), [(across[-1], foot), (0, foot)]])
        filled(pen, DEEP)
        pen.polygon(body)
        # Lines of the same water lower down, where it moves less.
        for deep in range(1, 9):
            stroked(pen, "#6e6a5f", 1.1 - 0.07 * deep)
            through(pen, np.column_stack([across, LEVEL + 21 * deep + (whole - LEVEL) * np.exp(-deep / 3.2)]))
        torn = max(LEVEL - 50 - top, 0) / 100
        if torn > 0:
            filled(pen, Gradient.linear(0, top, 0, STONE + 22, [("rgb(251 250 246 / 0.92)", 0), ("rgb(214 209 197 / 0.6)", 0.4), ("rgb(150 144 130 / 0)", 1)]))
            near = across > WALL[1] - 80
            pen.polygon(np.concatenate([np.column_stack([across[near], high[near]]), [(across[-1], LEVEL), (WALL[1] - 80, LEVEL)]]))
        stroked(pen, WHITE, 2.2, cap="round")
        through(pen, np.column_stack([across, high])[across > (WALL[1] - (110 if torn > 0 else 60))])

    def draw(self, pen: Graphics) -> None:
        """The drops, each a line as long as it goes in an instant, with a dark edge: layer over layer, so that where they lie close they are still told apart."""
        body = self.body
        if not len(body):
            return
        size, faded, ages = body.values["size"], 1 - body.progress, body.ages
        # What is too fine to be seen as drops is a mist round the finest of them, once they are off the wall.
        fine = (size < 1.5) & (ages > 0.12)
        puffs(pen, body.positions[fine], 0.9 + 2.6 * body.progress[fine], 0.085 * np.minimum(1.5 * faded[fine], 1))
        # Fresh from the water they hang together as threads of it.
        long = 1 / 70 + 0.03 * np.clip(1 - ages / 0.3, 0, 1)
        ends = np.concatenate([body.positions, body.positions - body.velocities * np.minimum(long, ages + 0.004)[:, None]], axis=1)
        layer, seen = body.values["layer"].astype(int), faded > 0.08
        for each in range(LAYERS):
            here = seen & (layer == each)
            for color, more in ((CASE, 0.9), (WHITE, 0.0)):
                for low, high, wide in ((0, 1.2, 0.6), (1.2, 2.3, 1.1), (2.3, 9, 1.8)):
                    stroked(pen, color, wide + more, cap="round")
                    pen.lines(ends[here & (size >= low) & (size < high)])

    def draw_wet(self, pen: Graphics) -> None:
        """The dark of the stone where drops came down, as long as it is wet."""
        soaked = np.convolve(np.minimum(self.wet / 90, 1), np.ones(7) / 7, mode="same")
        soaked[:4] = max(soaked[4], min(self.wet[0] / 90, 1))
        reach = self.BIN * len(soaked)
        filled(pen, Gradient.linear(WALL[1], 0, WALL[1] + reach, 0, [(f"rgb(23 22 18 / {0.62 * share:.3f})", place / (len(soaked) - 1)) for place, share in enumerate(soaked)]))
        pen.rect(WALL[1], STONE, reach, 9)
