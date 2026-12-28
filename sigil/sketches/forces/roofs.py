"""What is over the town: starlings, the smoke of a chimney and a vane, all in the same air as the quay, seen from farther off."""

from math import atan2, inf

import numpy as np

from sigil import Graphics, physics

from .air import FAR, METRE, air
from .pen import INK, birds, filled, puffs, stroked

HOME = 1130.0, 156.0                            # the place the starlings keep to
STARLINGS = 460
HOUSES = [(1000, 74, 66), (1070, 96, 104), (1164, 60, 78), (1222, 92, 128), (1310, 70, 88)]     # left, width and height to the eaves
GROUND = 548.0
CHIMNEY = 1132.0, GROUND - 104 - 38
VANE = 1268.0, GROUND - 128 - 66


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
        self.smoke.step(delta, physics.gravity(-40), physics.drag(6), lambda places, speeds: 6 * self.over(places, self.smoke.time),
                        emitters=[physics.Emitter(position=((x - 3, x + 3), (y - 2, y)), rate=70, angle=(-2, -1), speed=(4, 16), lifetime=(2, 5))])

    def lean(self) -> tuple[float, float, float]:
        """Where the middle of the flock is held, and how far down the wind of that it is."""
        out = float(self.birds.positions[:, 0].mean()) - HOME[0]
        return HOME[0], out, 0.0

    def draw_town(self, pen: Graphics) -> None:
        for place, (left, wide, high) in enumerate(HOUSES):
            eaves = GROUND - high
            filled(pen, "#7f7a6d")
            pen.rect(left, eaves, wide - 3, high)
            filled(pen, "#57534a")
            pen.polygon([(left - 3, eaves), (left + wide / 2 - 1.5, eaves - 0.42 * wide), (left + wide, eaves)])
            filled(pen, "#a7a192")
            for row in range(int((high - 14) // 22)):
                for column in range(int((wide - 14) // 15)):
                    pen.rect(left + 9 + 15 * column, eaves + 11 + 22 * row, 5, 9)
        filled(pen, "#57534a")
        x, y = CHIMNEY
        pen.rect(x - 5, y, 10, 26)
        pen.rect(1014, GROUND - 66 - 32, 8, 22)

    def draw_air(self, pen: Graphics, time: float) -> None:
        smoke = self.smoke
        if len(smoke):
            puffs(pen, smoke.positions, 0.4 + 1.9 * smoke.progress, 0.22 * (1 - smoke.progress) ** 1.4)
        x, y = VANE
        across, down = self.over(np.array([VANE]), time)[0]
        stroked(pen, INK, 2)
        pen.line(x, y, x, y + 34)
        with pen.state():
            pen.translate(x, y)
            pen.rotate(atan2(down, across) + np.pi)
            filled(pen, INK)
            pen.polygon([(17, 0), (8, -4), (8, -1.2), (-9, -1.2), (-15, -5.5), (-15, 5.5), (-9, 1.2), (8, 1.2), (8, 4)])
        birds(pen, self.birds.positions, self.birds.velocities)
