"""Bouncing balls written as plain functions, with no class and no decorator.

Click anywhere to drop another ball. Each one falls, bounces off the floor
and the walls, and loses a little speed at every bounce.

EDIT THESE FIRST
  GRAVITY — how fast a ball falls, in units a second squared.
  BOUNCE — how much speed a ball keeps when it meets an edge.
  COLORS — the inks the balls take in turn.
"""

import random

from sigil import configure

GRAVITY = 900
BOUNCE = 0.82
COLORS = ["#f1bb7b", "#8bd0bd", "#e58f84", "#9fb6e8"]
STEP = 1 / 240
WIDTH, HEIGHT = 640, 360

configure(size=(WIDTH, HEIGHT), capture_at=2.0, background="#121720")

balls = []
simulated = 0.0


def add_ball(x, y):
    balls.append({
        "x": x,
        "y": y,
        "speed_x": random.uniform(-260, 260),
        "speed_y": random.uniform(-420, -120),
        "diameter": random.uniform(18, 46),
        "color": COLORS[len(balls) % len(COLORS)],
    })


def setup(ctx):
    random.seed(7)
    for index in range(6):
        add_ball(WIDTH * (index + 1) / 7, HEIGHT / 3)


def move(ball):
    radius = ball["diameter"] / 2
    ball["speed_y"] += GRAVITY * STEP
    ball["x"] += ball["speed_x"] * STEP
    ball["y"] += ball["speed_y"] * STEP
    if ball["y"] > HEIGHT - radius:
        ball["y"] = HEIGHT - radius
        ball["speed_y"] *= -BOUNCE
    if ball["x"] < radius or ball["x"] > WIDTH - radius:
        ball["x"] = min(max(ball["x"], radius), WIDTH - radius)
        ball["speed_x"] *= -BOUNCE


def update(ctx):
    # The simulation runs in steps of its own length, however far apart
    # frames are, so the same time always finds the balls in the same place.
    global simulated
    while simulated < ctx.time:
        for ball in balls:
            move(ball)
        simulated += STEP


def draw(pen):
    pen.no_stroke()
    for ball in balls:
        pen.fill(ball["color"])
        pen.circle(ball["x"], ball["y"], ball["diameter"])


def pointer(ctx):
    if ctx.pointer.pressed:
        add_ball(ctx.pointer.x, ctx.pointer.y)
