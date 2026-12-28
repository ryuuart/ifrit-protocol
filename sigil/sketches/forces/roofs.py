"""The far shore and what is over it: a town, starlings, the smoke of a chimney and a vane, all in the same air as the quay, seen from farther off."""

from math import atan2, inf

import numpy as np

from sigil import Gradient, Graphics, physics

from .air import FAR, METRE, air
from .pen import INK, birds, filled, puffs, stroked

HOME = 1130.0, 156.0                            # the place the starlings keep to
STARLINGS = 460
HOUSES = [(1000, 74, 66), (1070, 96, 104), (1164, 60, 78), (1222, 92, 128), (1310, 70, 88)]     # left, width and height to the eaves
SHEDS = [(706, 34, 14), (764, 52, 22), (846, 40, 30), (890, 58, 24), (956, 40, 40)]             # and what stands along the shore before them
SHORE, GROUND = 446.0, 440.0                    # how far down the page the far water ends, and the land over it
CHIMNEY = 1132.0, GROUND - 104 - 38
VANE = 1268.0, GROUND - 128 - 66
WALLS, ROOFS = "#a39d8e", "#878172"


class Roofs:
    def __init__(self):
        self.birds = physics.Points(time_step=1 / 60)
        self.birds.emit(physics.Emitter(position=((1000, 1250), (90, 200)), speed=120, angle=(-0.6, 0.6), lifetime=inf), STARLINGS)
        self.smoke = physics.Points(time_step=1 / 60)
        self.steering = physics.flock(separation=1.6, alignment=0.9, cohesion=0.9, radius=34, separation_radius=13, max_speed=125, max_force=420)

    def fly(self, places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        """The flock in moving air: a bird steers by how it goes through the air, and not over the ground."""
        return self.steering(places, speeds - self.over(places, self.birds.time))

    def over(self, places: np.ndarray, time: float) -> np.ndarray:
        """The air over the roofs, in units of the page. It is read where the quay would be, so the gusts come here last."""
        return FAR * air(places / METRE, time)

    def stay(self, places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        """A pull home that begins some way out, so that the flock has to turn."""
        back = HOME - places
        far = np.hypot(back[:, 0] / 1.7, back[:, 1] * 1.3)[:, None]
        return 3.2 * np.maximum(far - 84, 0) * back / np.maximum(far, 1)

    def step(self, delta: float, *forces: physics.Force) -> None:
        self.birds.step(delta, self.fly, self.stay, *forces)
        x, y = CHIMNEY
        # Smoke has next to no weight and the air holds it fast, so it goes as the wind goes.
        self.smoke.step(delta, physics.gravity(-170), physics.drag(6), lambda places, speeds: 6 * self.over(places, self.smoke.time),
                        emitters=[physics.Emitter(position=((x - 4, x + 4), (y - 4, y)), rate=60, angle=(-2, -1), speed=(8, 24), lifetime=(2, 5))])

    def lean(self) -> tuple[float, float, float]:
        """Where the middle of the flock is held, and how far down the wind of that it is."""
        out = float(self.birds.positions[:, 0].mean()) - HOME[0]
        return HOME[0], out, 0.0

    def draw_town(self, pen: Graphics) -> None:
        # The land runs out to the left in a mole, and all of it stands on its own light in the water.
        filled(pen, Gradient.linear(0, SHORE, 0, SHORE + 58, [("rgb(112 106 93 / 0.4)", 0), ("rgb(112 106 93 / 0)", 1)]))
        pen.polygon([(620, SHORE), (1400, SHORE), (1400, SHORE + 58), (940, SHORE + 58), (700, SHORE + 12)])
        filled(pen, WALLS)
        pen.polygon([(620, SHORE), (640, GROUND + 1), (1000, GROUND), (1400, GROUND - 4), (1400, SHORE)])
        pen.rect(628, GROUND - 26, 4, 28)
        for left, wide, high in (*SHEDS, *HOUSES):
            eaves = GROUND - high
            filled(pen, WALLS)
            pen.rect(left, eaves, wide - 3, high + 1)
            filled(pen, ROOFS)
            pen.polygon([(left - 3, eaves), (left + wide / 2 - 1.5, eaves - 0.42 * wide), (left + wide, eaves)])
            if high < 60:
                continue
            filled(pen, "#c9c3b4")
            for row in range(int((high - 14) // 22)):
                for column in range(int((wide - 14) // 15)):
                    pen.rect(left + 9 + 15 * column, eaves + 11 + 22 * row, 5, 9)
        filled(pen, ROOFS)
        x, y = CHIMNEY
        pen.rect(x - 5, y, 10, 26)
        pen.rect(1014, GROUND - 66 - 32, 8, 22)

    def draw_air(self, pen: Graphics, time: float) -> None:
        smoke = self.smoke
        if len(smoke):
            puffs(pen, smoke.positions, 0.35 + 2.1 * smoke.progress, 0.1 * np.minimum(smoke.progress / 0.1, 1) * (1 - smoke.progress) ** 1.3, level=0.42)
        x, y = VANE
        across, down = self.over(np.array([VANE]), time)[0]
        stroked(pen, INK, 1.6)
        pen.line(x, y, x, y + 34)
        with pen.state():
            pen.translate(x, y)
            pen.rotate(atan2(down, across) + np.pi)
            filled(pen, INK)
            pen.polygon([(17, 0), (8, -4), (8, -1.2), (-9, -1.2), (-15, -5.5), (-15, 5.5), (-9, 1.2), (8, 1.2), (8, 4)])
        birds(pen, self.birds.positions, self.birds.velocities)
