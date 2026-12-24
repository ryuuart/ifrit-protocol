"""Bouncing balls: data made in setup, moved a fixed step at a time in update, drawn in draw.

Click anywhere to drop another ball. Each one falls, bounces off the floor
and the walls, and loses a little speed at every bounce.

EDIT THESE FIRST
  GRAVITY — how fast a ball falls, in units a second squared.
  BOUNCE — how much speed a ball keeps when it meets an edge.
  COLORS — the inks the balls take in turn.
"""

import random

from sigil import sketch

GRAVITY = 900
BOUNCE = 0.82
COLORS = ["#f1bb7b", "#8bd0bd", "#e58f84", "#9fb6e8"]
WIDTH, HEIGHT = 640, 360


def move(ball, delta):
    radius = ball["diameter"] / 2
    ball["speed_y"] += GRAVITY * delta
    ball["x"] += ball["speed_x"] * delta
    ball["y"] += ball["speed_y"] * delta
    if ball["y"] > HEIGHT - radius:
        ball["y"] = HEIGHT - radius
        ball["speed_y"] *= -BOUNCE
    if ball["x"] < radius or ball["x"] > WIDTH - radius:
        ball["x"] = min(max(ball["x"], radius), WIDTH - radius)
        ball["speed_x"] *= -BOUNCE


# The session steps the clock 240 times a second, so the same time always
# finds the balls in the same place however far apart frames are.
@sketch(size=(WIDTH, HEIGHT), capture_at=2.0, time_step=1 / 240)
class Bounce:
    def setup(self):
        self.random = random.Random(7)
        self.balls = []
        for index in range(6):
            self.add_ball(WIDTH * (index + 1) / 7, HEIGHT / 3)

    def add_ball(self, x, y):
        self.balls.append({
            "x": x,
            "y": y,
            "speed_x": self.random.uniform(-260, 260),
            "speed_y": self.random.uniform(-420, -120),
            "diameter": self.random.uniform(18, 46),
            "color": COLORS[len(self.balls) % len(COLORS)],
        })

    def update(self):
        pointer = self.context.pointer
        if pointer.just_pressed:
            self.add_ball(pointer.x, pointer.y)
        for ball in self.balls:
            move(ball, self.context.clock.delta)

    def draw(self):
        canvas = self.context.canvas
        canvas.clear("#121720")
        canvas.no_stroke()
        for ball in self.balls:
            canvas.fill(ball["color"])
            canvas.circle(ball["x"], ball["y"], ball["diameter"])
