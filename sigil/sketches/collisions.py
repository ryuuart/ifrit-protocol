"""Discs that react to each other: each counts its collisions, and its colour follows what has happened to it.

The page is described once. Every disc is an element whose place, count and
classes are live values, so `update` only moves the discs and writes what
changed, and the tree states again no more than what read it. A disc warms
as its count rises, flashes for a moment when it is struck, shows a ring
while another is close, and wears a gold ring while no other has been
struck as often.

EDIT THESE FIRST
  COUNT — how many discs there are.
  WARM_AT, HOT_AT — the counts at which a disc turns warm, and hot.
  NEAR — how close another must come for the ring, in times the distance at which two touch.
  STYLESHEET — what each condition looks like.
"""

import random
from itertools import combinations
from math import hypot

from sigil import sketch
from sigil.elements import box, rule, text
from sigil.signals import computed, signal

WIDTH, HEIGHT = 960, 540
COUNT = 14
WARM_AT, HOT_AT = 3, 8
NEAR = 1.5
FLASH = 0.18

STYLESHEET = [
    rule(":root", font_family="system-ui", color="#e9edf2"),
    rule(".stage", position="relative", width="100%", height="100%", background="#0b0f16", padding=24),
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


class Disc:
    """One disc: where it is and how fast it moves, and the values its element reads."""

    def __init__(self, x, y, radius, speed_x, speed_y):
        self.x, self.y, self.radius = x, y, radius
        self.speed_x, self.speed_y = speed_x, speed_y
        self.lit_until = 0.0
        self.left, self.top = signal(x - radius), signal(y - radius)
        self.hits, self.near, self.struck = signal(0), signal(False), signal(False)


def disc(one, leader):
    heat = computed(lambda: "hot" if one.hits() >= HOT_AT else "warm" if one.hits() >= WARM_AT else "cold")
    return box(
        text(computed(lambda: str(one.hits()))),
        width=2 * one.radius, height=2 * one.radius, border_radius=one.radius,
        translate_x=one.left, translate_y=one.top,
        classes=["disc", heat,
                 computed(lambda: "near" if one.near() else None),
                 computed(lambda: "leader" if leader() is one else None),
                 computed(lambda: "struck" if one.struck() else None)])


def bounce(first, second, across, down, distance):
    """Two discs that touch part along the line between them, the heavier giving way less."""
    across, down = across / distance, down / distance
    closing = (first.speed_x - second.speed_x) * across + (first.speed_y - second.speed_y) * down
    weight_first, weight_second = first.radius ** 2, second.radius ** 2
    push = 2 * closing / (weight_first + weight_second)
    first.speed_x -= push * weight_second * across
    first.speed_y -= push * weight_second * down
    second.speed_x += push * weight_first * across
    second.speed_y += push * weight_first * down
    overlap = (first.radius + second.radius - distance) / 2
    first.x, first.y = first.x - across * overlap, first.y - down * overlap
    second.x, second.y = second.x + across * overlap, second.y + down * overlap


@sketch(size=(WIDTH, HEIGHT), capture_at=9.0, time_step=1 / 120)
class Collisions:
    def setup(self):
        chance = random.Random(11)
        self.discs = []
        for index in range(COUNT):
            column, line = index % 7, index // 7
            self.discs.append(Disc(110 + column * 124, 170 + line * 220, chance.uniform(24, 44),
                                   chance.uniform(-170, 170), chance.uniform(-170, 170)))
        self.total = signal(0)
        leader = computed(lambda: max(self.discs, key=lambda one: one.hits()) if self.total() else None)
        return box(
            text(computed(lambda: f"{self.total()} collisions"), font_size=22, font_weight=600),
            text("blue under 3  ·  amber from 3  ·  red from 8  ·  gold ring: struck most  ·  green ring: another is close",
                 font_size=12, color="#8fa3bd"),
            *(disc(one, leader) for one in self.discs),
            classes="stage", gap=6, stylesheet=STYLESHEET)

    def update(self):
        delta, now = self.context.clock.delta, self.context.clock.time
        for one in self.discs:
            one.x, one.y = one.x + one.speed_x * delta, one.y + one.speed_y * delta
            if not one.radius <= one.x <= WIDTH - one.radius:
                one.x = min(max(one.x, one.radius), WIDTH - one.radius)
                one.speed_x = -one.speed_x
            if not one.radius <= one.y <= HEIGHT - one.radius:
                one.y = min(max(one.y, one.radius), HEIGHT - one.radius)
                one.speed_y = -one.speed_y
        close = set()
        for first, second in combinations(self.discs, 2):
            across, down = second.x - first.x, second.y - first.y
            distance, touch = hypot(across, down) or 1e-6, first.radius + second.radius
            if distance < touch * NEAR:
                close.update((first, second))
            if distance < touch:
                bounce(first, second, across, down, distance)
                for one in (first, second):
                    one.hits.set(one.hits() + 1)
                    one.lit_until = now + FLASH
                self.total.set(self.total() + 1)
        for one in self.discs:
            one.left.set(one.x - one.radius)
            one.top.set(one.y - one.radius)
            one.near.set(one in close)
            one.struck.set(now < one.lit_until)
