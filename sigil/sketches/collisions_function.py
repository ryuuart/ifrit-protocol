"""Discs that react to each other, in a sketch that is a function: plain numbers move, and each disc's element is moved by hand.

The discs are plain data. One function steps them, 120 times a second
whatever the pictures come to, so a run is the same at any frame rate. What
shows a disc is made once by `face`, which keeps the element it made and
puts it where its disc is, by assigning to it in every frame. Only what a
disc's look depends on is a signal: how often it was struck. A disc warms as
that rises, flashes for a moment when it is struck, shows a ring while
another is close, and a gold one while no other was struck as often.

EDIT THESE FIRST
  COUNT — how many discs there are.
  WARM_AT, HOT_AT — the counts at which a disc turns warm, and hot.
  NEAR — how close another must come for the ring, in times the distance at which two touch.
  STYLESHEET — what each condition looks like.
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import combinations
from math import hypot

from sigil import Frame, sketch, use_frame
from sigil.elements import box, rule, text
from sigil.signals import Readable, Signal, computed, signal

WIDTH, HEIGHT = 960, 540
COUNT = 14
WARM_AT, HOT_AT = 3, 8
NEAR = 1.5
FLASH = 0.18

STYLESHEET = [
    rule(":root", background="#0b0f16", color="#e9edf2", padding=24, gap=6),
    rule(".title", font_size=22, font_weight=600),
    rule(".key", font_size=12, color="#8fa3bd"),
    rule(".disc", position="absolute", left=0, top=0, align_items="center", justify_content="center",
         font_size=18, font_weight=700, border=(3, "solid", "#0000"),
         transition="background 500ms, color 500ms, border_color 200ms"),
    rule(".cold", background="#1f3350", color="#8fb3e8"),
    rule(".warm", background="#7a4a1e", color="#f1bb7b"),
    rule(".hot", background="#b3362b", color="#ffe9d6"),
    rule(".near", border_color="#8bd0bd"),
    rule(".leader", border_color="#f5d76e"),
    rule(".struck", background="#f4f6f8", color="#101418", transition="none"),
]


@dataclass(eq=False)
class Disc:
    """Where a disc is and how fast it moves, in units and units a second, when it was last struck, and how often."""

    x: float
    y: float
    radius: float
    speed_x: float
    speed_y: float
    struck_at: float = -1.0
    near: bool = False
    hits: Signal[int] = field(default_factory=lambda: signal(0))

    def move(self, delta: float):
        self.x, self.y = self.x + self.speed_x * delta, self.y + self.speed_y * delta
        if not self.radius <= self.x <= WIDTH - self.radius:
            self.x, self.speed_x = min(max(self.x, self.radius), WIDTH - self.radius), -self.speed_x
        if not self.radius <= self.y <= HEIGHT - self.radius:
            self.y, self.speed_y = min(max(self.y, self.radius), HEIGHT - self.radius), -self.speed_y


def meet(one: Disc, other: Disc, time: float):
    """Two discs that touch part along the line between them, the heavier giving way less."""
    across, down = other.x - one.x, other.y - one.y
    distance, touch = hypot(across, down) or 1e-6, one.radius + other.radius
    if distance < touch * NEAR:
        one.near = other.near = True
    if distance >= touch:
        return
    across, down = across / distance, down / distance
    closing = (one.speed_x - other.speed_x) * across + (one.speed_y - other.speed_y) * down
    weight = one.radius ** 2 + other.radius ** 2
    for disc, way, share in (one, -1, other.radius ** 2 / weight), (other, 1, one.radius ** 2 / weight):
        disc.speed_x += way * 2 * closing * share * across
        disc.speed_y += way * 2 * closing * share * down
        disc.x += way * across * (touch - distance) / 2
        disc.y += way * down * (touch - distance) / 2
        disc.struck_at = time
        disc.hits.set(disc.hits() + 1)


def face(disc: Disc, most: Readable[int]):
    """What shows one disc, moved by hand to where that is."""
    heat = computed(lambda: "hot" if disc.hits() >= HOT_AT else "warm" if disc.hits() >= WARM_AT else "cold")
    near, struck = signal(False), signal(False)
    circle = box(text(disc.hits), width=2 * disc.radius, height=2 * disc.radius, border_radius=disc.radius,
                 classes=["disc", heat, {"near": near, "leader": computed(lambda: disc.hits() == most() > 0),
                                         "struck": struck}])

    @use_frame
    def follow(frame: Frame):
        circle.translate_x, circle.translate_y = disc.x - disc.radius, disc.y - disc.radius
        near.set(disc.near)
        struck.set(frame.time - disc.struck_at < FLASH)

    return circle


def scattered(count: int) -> Sequence[Disc]:
    """Discs in rows of seven, each of a size and on a way of its own."""
    chance = random.Random(11)
    return [Disc(110 + index % 7 * 124, 170 + index // 7 * 220, chance.uniform(24, 44), chance.uniform(-170, 170),
                 chance.uniform(-170, 170)) for index in range(count)]


@sketch(size=(WIDTH, HEIGHT), capture_at=9.0)
def collisions():
    discs = scattered(COUNT)
    most = computed(lambda: max(disc.hits() for disc in discs))
    total = computed(lambda: sum(disc.hits() for disc in discs) // 2)

    @use_frame(time_step=1 / 120)
    def move(frame: Frame):
        for disc in discs:
            disc.move(frame.delta)
            disc.near = False
        for one, other in combinations(discs, 2):
            meet(one, other, frame.time)

    return box(
        text(total, " collisions", classes="title"),
        text(f"blue under {WARM_AT}  ·  amber from {WARM_AT}  ·  red from {HOT_AT}  ·  "
             "gold ring: struck most  ·  green ring: another is close", classes="key"),
        (face(disc, most) for disc in discs),
        stylesheet=STYLESHEET,
    )
