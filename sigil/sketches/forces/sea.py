"""The sea at the wall: a swell that heaps up, and the spray it throws over, of which every drop is a point."""

import numpy as np

from sigil import Graphics, Path, physics

from .air import GRAVITY, METRE, air, smooth
from .pen import INK, WHITE, filled, puffs, stroked
from .washing import STONE

EVERY, LONG, FIRST = 5.2, 0.75, 0.6             # the seconds from wave to wave, how long one throws, and when the first is there
RATE = 4600                                     # drops a second while it does
WALL = 214.0, 250.0                             # where the wall stands in the water, and where its edge is
LEVEL = 604.0                                   # how far down the page the water is
DRYING = 9.0                                    # the seconds that wet stone takes to dry


def since(time: float) -> float:
    """The seconds since the last wave struck."""
    return (time - FIRST) % EVERY


def swell(across: np.ndarray, time: float) -> np.ndarray:
    """How high the water stands: it runs in, heaps up at the wall as the wave comes, and falls back."""
    late = since(time)
    heap = 58 * smooth(EVERY - 1.3, EVERY, late) + 74 * (1 - smooth(0.0, 1.7, late))
    return (LEVEL + 7 * np.sin(across / 25 - 2.2 * time) + 4 * np.sin(across / 11 - 3.1 * time + 1)
            - heap * np.exp(-((WALL[0] - across) / 62) ** 2))


class Spray:
    """The drops that are in the air, and how wet the stone is that they came down on."""

    BIN = 6.0

    def __init__(self):
        self.body = physics.Points()
        self.body.add((), size=())              # a body has a number by name only once a point has brought it, and the forces read this one before
        self.wet = np.zeros(120)

    def mouth(self, time: float) -> list[physics.Emitter]:
        """Where drops are born while a wave is at the wall: fast at first and slower as it is spent, fine and heavy ones at once."""
        late = since(time)
        if late > LONG:
            return []
        left = 1 - late / LONG
        return [physics.Emitter(position=((WALL[0] - 6, WALL[1] + 6), (STONE - 34, STONE - 8)), rate=RATE, angle=(-1.72, -1.16),
                                speed=(120, 330 + 690 * left), lifetime=(0.8, 2.6), values={"size": (0.5, 3)},
                                seed=str(int((time - FIRST) // EVERY)))]

    def taken(self, places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        """The air on every drop, on a small one more than on a large one."""
        return (2.2 / self.body.values["size"])[:, None] * (METRE * air(places / METRE, self.body.time) - speeds)

    def step(self, delta: float, *forces: physics.Force) -> None:
        body = self.body
        body.step(delta, physics.gravity(GRAVITY), self.taken, *forces, emitters=self.mouth(body.time))
        x, y = body.positions.T
        on_stone = (y > STONE) & (x > WALL[1])
        np.add.at(self.wet, ((x[on_stone] - WALL[1]) / self.BIN).astype(int).clip(0, len(self.wet) - 1), body.values["size"][on_stone] ** 2)
        self.wet *= np.exp(-delta / DRYING)
        body.keep(~on_stone & (y < LEVEL + 20))

    def draw(self, pen: Graphics) -> None:
        body = self.body
        if not len(body):
            return
        size, faded = body.values["size"], 1 - body.progress
        # What is too fine to be seen as drops is a mist round the finest of them.
        fine = size < 1.6
        puffs(pen, body.positions[fine], 1.0 + 2.6 * body.progress[fine], 0.2 * np.minimum(1.5 * faded[fine], 1))
        ends = np.concatenate([body.positions, body.positions - body.velocities / 80], axis=1)
        for low, high, wide in ((0, 1.2, 0.8), (1.2, 2.3, 1.3), (2.3, 9, 2.0)):
            which = (size >= low) & (size < high) & (faded > 0.08)
            stroked(pen, WHITE, wide, cap="round")
            pen.lines(ends[which])

    def draw_wet(self, pen: Graphics) -> None:
        """The dark of the stone where drops came down, as long as it is wet."""
        soaked = np.minimum(self.wet / 90, 1)
        which = soaked > 0.03
        at = WALL[1] + self.BIN * np.arange(len(soaked))[which]
        filled(pen, INK)
        shades = np.zeros((which.sum(), 4))
        shades[:, 3] = 0.42 * soaked[which]
        pen.instances(Path.rect(0, 0, self.BIN + 0.4, 5), np.column_stack([at, np.full(len(at), STONE)]), fill=shades)
