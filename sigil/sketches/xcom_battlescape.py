"""The battlescape of X-COM: UFO Defense at dusk: a crash site in tiles, a walk being weighed, and the panel below.

The game drew on a screen of 320 by 200 pixels, each the number of one of
256 colours, and so does this: every drawing is stamped into an array of
such numbers, which is shown at four units to the pixel. The colours lie in
sixteen ramps of sixteen, from light to dark, so a tile is darkened by
adding to its numbers, and an arrow turned from green to red by moving them
to another ramp. The dusk is even; each soldier carries a light that loses
one step a tile.

The arrows are a walk the first soldier might take, each with the time
units it would leave: green while a snap shot is still affordable, yellow
once it is not, red where none are left. Ten times a second the marker over
the soldier moves by a pixel and the red of the three alarms by a step or
two of its ramp, and nothing else moves.

Beside this file, `palette.json` holds the ramps; `sprites.json` every
drawing as rows of characters, the ramp and step each stands for, and where
the drawing sits in its cell; `font.json` two faces of whole pixels;
`scene.json` the map, who stands on it and the walk.

EDIT THESE FIRST
  DUSK — how dark the ground is away from the soldiers, from 0, day, to 15, black.
  RESERVE — the time units a snap shot takes: below them the arrows turn yellow.
  STATS — what the soldier has left, and of how much.
  xcom_battlescape/scene.json — the map, a character a tile, and the walk with what each step leaves.
"""

import json
from itertools import product
from math import dist
from pathlib import Path

import numpy as np

from sigil import io, sketch
from sigil.elements import image
from sigil.signals import computed, signal

WIDTH, HEIGHT, PIXEL = 320, 200, 4
TICKS = 10  # a second

DUSK = 8
RESERVE = 15

# Ramps of the palette, by the colour each runs through, and the black at the end of the greys.
GREY, ORANGE, RED, GREEN, LIME, STONE, BLUE, YELLOW, VIOLET, LAVENDER = 0, 1, 2, 3, 4, 5, 8, 9, 12, 14
BLACK = 15

# What is left and of how much, the ramp it is shown in, where its number stands, the row its
# gauge begins at, and the ramp and step at the top of the recess behind the number.
STATS = [
    (58, 60, LIME, (136, 186), 185, (GREEN, 7)),
    (56, 65, ORANGE, (154, 186), 189, (ORANGE, 5)),
    (36, 36, RED, (136, 194), 193, (RED, 5)),
    (100, 100, VIOLET, (154, 194), 197, (VIOLET, 5)),
]
BUTTONS = [
    ("unit-up", "map-up", "show-map", "inventory", "next-unit", "layers", "end-turn"),
    ("unit-down", "map-down", "kneel", "centre", "next-stop", "options", "abort"),
]
SWITCHES = [("none", 49, 177, LIME), ("snap", 78, 177, RED), ("aimed", 49, 189, RED), ("auto", 78, 189, RED)]
FLOORS = {"g": "grass", "d": "dirt", "h": "hull"}
OBJECTS = {"b": "bush", "T": "tree", "W": "hull-wall"}

BOB = [0, 1, 2, 1]  # how many pixels the marker has sunk, tick by tick
ALARM = [*range(13), *range(10, 1, -2)]  # steps of the red ramp: down by one, back up by two


def read(name):
    return json.loads((Path(__file__).with_suffix("") / f"{name}.json").read_text(encoding="utf-8"))


def entry(ramp, step):
    return 16 * ramp + step


def drawing(sprite):
    """A drawing as entries of the palette, 0 where nothing is drawn, and its place in its cell."""
    key = {character: entry(*map(int, named.split(":"))) for character, named in sprite["key"].items()}
    return np.array([[key.get(character, 0) for character in row] for row in sprite["rows"]]), sprite["origin"]


PALETTE = np.array([[*bytes.fromhex(color[1:])] for ramp in read("palette") for color in ramp], np.uint8)
DRAWINGS = {name: drawing(sprite) for name, sprite in read("sprites").items()}
FONT = read("font")
SCENE = read("scene")


class Screen:
    """Rows of pixels, each the number of a colour, stamped over from the back to the front."""

    def __init__(self, pixels=None):
        self.pixels = np.zeros((HEIGHT, WIDTH), int) if pixels is None else pixels.copy()

    def rect(self, x, y, width, height, ramp, step):
        self.pixels[y:y + height, x:x + width] = entry(ramp, step)

    def stamp(self, entries, x, y):
        """Entries of the palette with their first at a pixel, cut at the edges of the screen."""
        rows, columns = np.nonzero(entries)
        inside = (rows + y >= 0) & (rows + y < HEIGHT) & (columns + x >= 0) & (columns + x < WIDTH)
        rows, columns = rows[inside], columns[inside]
        self.pixels[rows + y, columns + x] = entries[rows, columns]

    def draw(self, name, x, y, shade=0, ramp=None):
        """A drawing in its cell, some steps darker, black past the end of a ramp, in its own ramp or the one given."""
        entries, (left, top) = DRAWINGS[name]
        own, steps = np.divmod(entries, 16)
        shaded = np.where(steps + shade > 15, BLACK, entry(own if ramp is None else ramp, steps + shade))
        self.stamp(np.where(entries == 0, 0, shaded), x + left, y + top)

    def write(self, words, x, y, ramp, step, face="digits"):
        """Words in letters of whole pixels, one pixel between them."""
        letters = [np.array([[mark == "#" for mark in row + "."] for row in FONT[face][letter]])
                   for letter in str(words)]
        self.stamp(np.hstack(letters) * entry(ramp, step), x, y)

    def image(self):
        return io.image(PALETTE[self.pixels])


def cell(x, y, level=0):
    """Where the cell of a tile begins: x runs down to the right, y down to the left."""
    return 144 + 16 * (x - y), -92 + 8 * (x + y) - 24 * level


def shade(x, y):
    """How dark a tile is, by the brightest of the dusk and the soldiers' lights."""
    return min(DUSK, *(round(dist((x, y), soldier)) for soldier in SCENE["soldiers"]))


def draw_battlefield(screen):
    tiles = [(x, y, floor) for y, row in enumerate(SCENE["floor"]) for x, floor in enumerate(row) if floor != " "]
    for x, y, floor in sorted(tiles):
        # The two drawings of a floor take turns, so that no pattern lines up across the tiles.
        screen.draw(f"{FLOORS[floor]}-{(x + y) % 2}", *cell(x, y), shade(x, y))
        if (standing := SCENE["objects"][y][x]) in OBJECTS:
            screen.draw(OBJECTS[standing], *cell(x, y), shade(x, y))
    for x, y, floor in sorted(tiles):
        if floor == "h":
            screen.draw("hull-deck", *cell(x, y, level=1), shade(x, y))
    for soldier in SCENE["soldiers"]:
        screen.draw("soldier", *cell(*soldier), shade(*soldier))
    screen.draw("alien", *cell(*SCENE["alien"]), shade(*SCENE["alien"]))


def draw_walk(screen):
    before, _ = SCENE["soldiers"][0]
    for x, y, left in SCENE["path"]:
        ramp = GREEN if left >= RESERVE else YELLOW if left >= 0 else RED
        column, row = cell(x, y)
        screen.draw("arrow-down-right" if x != before else "arrow-down-left", column, row, ramp=ramp)
        screen.write(max(0, left), column + (11 if left > 9 else 13), row + 29, ramp, 1)
        before = x
    screen.draw("cursor", column, row)


def draw_pillar(screen, x):
    """Stone that lightens toward a slot, whose frame is dark above and lit below, so that it looks sunk."""
    screen.rect(x, 144, 48, 56, STONE, 8)
    screen.rect(x + 2, 144, 44, 56, STONE, 5)
    screen.rect(x + 4, 145, 40, 54, STONE, 3)
    screen.rect(x + 6, 146, 36, 52, LAVENDER, 6)
    screen.rect(x + 6, 146, 34, 50, LAVENDER, 11)
    screen.rect(x + 8, 148, 32, 48, GREY, BLACK)


def draw_buttons(screen):
    screen.rect(48, 144, 224, 32, STONE, 13)
    for row, column in product(range(2), range(7)):
        x, y = 48 + 32 * column, 144 + 16 * row
        screen.draw("plate", x, y)
        screen.draw(f"button-{BUTTONS[row][column]}", x, y)
    screen.write(1, 232, 150, GREY, BLACK)  # the level that is shown


def draw_soldier(screen):
    screen.rect(48, 176, 224, 24, GREY, BLACK)
    for name, x, y, ramp in SWITCHES:
        screen.rect(x, y, 28, 11, ramp, 3)
        screen.rect(x + 1, y + 1, 27, 10, ramp, 8)
        screen.rect(x + 1, y + 1, 26, 9, ramp, 5)
        screen.draw(f"reserve-{name}", x, y)
    screen.draw("rank-squaddie", 107, 177)

    # The name is ringed by itself in dark blue, a pixel off each way.
    for x, y in product((134, 135, 136), (176, 177, 178)):
        screen.write("Anders Holmgren", x, y, BLUE, 11, face="small")
    screen.write("Anders Holmgren", 135, 177, BLUE, 2, face="small")

    for column in range(176, 272, 5):
        screen.rect(column, 185, 1, 15, BLUE, 10)
    for row in range(185, 200, 2):
        screen.rect(170, row, 102, 1, BLUE, 10)
    for value, most, ramp, (x, y), top, (behind, first) in STATS:
        for row in range(7):
            screen.rect(x - 2, y - 1 + row, 17, 1, behind, first + row)
        screen.write(value, x, y, ramp, 1)
        # A gauge is the outline of all there may be, a row of what is left inside it.
        screen.rect(170, top, most + 1, 1, ramp, 4)
        screen.rect(170, top + 2, most + 1, 1, ramp, 4)
        screen.rect(170 + most, top + 1, 1, 1, ramp, 4)
        screen.rect(170, top + 1, value, 1, ramp, 0)


@sketch(size=(WIDTH * PIXEL, HEIGHT * PIXEL), capture_at=4, tags=("Interfaces/Game",))
class XcomBattlescape:
    def setup(self):
        self.still = Screen()  # all that does not move
        draw_battlefield(self.still)
        draw_walk(self.still)
        draw_pillar(self.still, 0)
        draw_pillar(self.still, 272)
        draw_buttons(self.still)
        draw_soldier(self.still)
        self.still.draw("rifle", 280, 148)
        self.still.write(14, 280, 148, GREY, 3)  # the rounds in its clip

        self.tick = signal(0)
        return image(computed(self.shown), image_rendering="pixelated")

    def shown(self):
        tick = self.tick()
        screen = Screen(self.still.pixels)
        column, row = cell(*SCENE["soldiers"][0])
        screen.draw("selected", column, row - 4 + BOB[tick % len(BOB)])
        for number, top in enumerate((128, 115, 102), start=1):
            screen.rect(300, top, 15, 12, GREY, BLACK)
            screen.rect(301, top + 1, 13, 10, RED, ALARM[tick % len(ALARM)])
            screen.write(number, 306, top + 4, ORANGE, 1)
        return screen.image()

    def update(self):
        self.tick.set(int(TICKS * self.context.clock.time))
