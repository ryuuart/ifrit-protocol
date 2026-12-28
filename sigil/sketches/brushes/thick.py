"""Paint that stands up: every stroke laid twice, once in its colour and once in how thick it is, and the sheet lit from the window."""

from dataclasses import replace

import numpy as np

from sigil import Graphics, brush, kit, shapes
from sigil.elements import Element, box, image
from sigil.surface import relief
from sigil.world import fit_camera, plane, texture

from brushes.head import STILL
from brushes.paper import FINE, baked, picture

WIDE, HIGH, UNIT = 950, 560, 200                # the canvas, and how many units of it to a unit of the scene
HOG = replace(brush.dry_brush, size_by=(), flow=0.95, density=1)

#: What a painter mixes for a thing, from its dark to its light.
MIXED = {
    "jug": ("#1b2a3a", "#29465c", "#3f6b80", "#7ea3a6", "#d8dcc4", "#f8f0da"),
    "pear": ("#4a2b1c", "#7e4a22", "#b0702a", "#cf9a35", "#e6c25a", "#f6e6a0"),
    "table": ("#4d2a26", "#7d3f31", "#a9573d", "#c27451", "#d08c66", "#dca27c"),
    "wall": ("#6f7f76", "#8f9c8d", "#a3ad9a", "#b7bca4", "#c9c9b2"),
}
MIXED["handle"] = MIXED["neck"] = MIXED["jug"]
SEEN = 899, 450                                 # how much of it is seen, from its left
STEPS = 0.10, 0.24, 0.40, 0.58, 0.76            # how light a place is where one of the six gives way to the next


def strokes() -> list[tuple]:
    """Every stroke of the picture in its order: its path, its paint, how broad it is, and how thick the paint is on it."""
    chance, made = np.random.default_rng(8), []

    def add(path, paint: str, size: float):
        made.append((path, paint, size * chance.uniform(0.8, 1.2), chance.uniform(0.45, 1), int(chance.integers(1 << 30))))

    def lay(name: str, lines, size: float, lightest: float = 2):
        # A stroke has one colour, so a line that goes from light to shade is cut where the paint changes.
        for line in lines:
            line = line.moved(0, -44)
            step = np.searchsorted(STEPS, line.light + chance.normal(0, 0.035))
            for level, paint in enumerate(MIXED[name]):
                for part in line.where((step == level) & (line.light < lightest), 3):
                    add(part.path(), paint, size)

    for y in range(-60, 420, 13):
        for x in np.arange(-90, WIDE, 150) + chance.uniform(-60, 60):
            tone = int(np.clip(3.4 - 3 * x / WIDE + chance.normal(0, 0.7), 0, 4))
            add(shapes.curve([(x + 60 * step, y + chance.uniform(-9, 9) + 18 * step) for step in range(4)]), MIXED["wall"][tone], 26)
    for y in range(372, HIGH + 20, 11):         # the table, from either side: a loaded brush runs dry before it is across
        add(shapes.curve([(-20, y), (WIDE / 3, y + chance.uniform(-5, 5)), (0.6 * WIDE, y)]), MIXED["table"][4 if chance.random() < 0.6 else 3], 20)
        add(shapes.curve([(WIDE + 40, y + 5), (0.7 * WIDE, y + chance.uniform(-4, 9)), (0.5 * WIDE, y + 5)]), MIXED["table"][4 if chance.random() < 0.4 else 3], 20)
    lay("table", STILL.lengths("table", 34), 20, lightest=0.55)    # only the shade on it
    lay("neck", STILL.rounds("neck", 8), 11)
    lay("handle", STILL.rounds("handle", 60), 11)
    lay("jug", STILL.rounds("jug", 40), 17)
    lay("pear", STILL.rounds("pear", 34), 14)
    return made


def part(_) -> Element:
    laid = strokes()

    def colors(pen: Graphics):
        pen.clear(MIXED["wall"][2])
        for path, paint, size, _, seed in laid:
            brush.paint(pen, path, HOG, color=paint, size=size, pressure=(1, 0.8), seed=seed)

    def heights(pen: Graphics):
        pen.clear("black")
        for path, _, size, thick, seed in laid:
            brush.paint(pen, path, HOG, color=(thick, thick, thick), size=size, pressure=(1, 0.8), seed=seed)
    color, height = baked(colors, WIDE, HIGH), baked(heights, WIDE, HIGH)
    # workaround: a relief stands as high as its own drawing is opaque or light, and here how high a stroke stands is not its colour.
    paint = replace(relief(texture(color, WIDE, HIGH)), relief=relief(texture(height, WIDE, HIGH), depth=5, mode="luminance").relief,
                    relief_depth=5, relief_shoulder=1.5, roughness=0.42)
    panels = {"Window": kit.LightPanel("-66deg", "22deg", 3.2, 1.6, 2.4, "#fff6e8", 3300, shadows=True),
              "Room": kit.LightPanel("30deg", "30deg", 4, 4, 4, "#e8f0ff", 900)}

    def seen(tall: float, target, **size) -> Element:
        return box(kit.studio(plane(WIDE / UNIT, HIGH / UNIT, material=paint), fit_camera(tall / UNIT, target=target), reach=2.6, panels=panels, width="100%", height="100%"), **size)

    return kit.columns(
        kit.figure(seen(SEEN[1], ((SEEN[0] - WIDE) / 2 / UNIT, -0.1, 0), height=SEEN[1]), label=f"{len(laid):,} strokes of a hog brush", code="replace(relief(texture(colours)), relief=heights)",
                   caption="No stroke here is two colours, so each is cut where the paint on the palette changes. The light falls along the canvas and catches their edges."),
        box(kit.figure(image(picture(np.frombuffer(height.rgba8(), np.uint8).reshape(height.height, height.width, 4)[:, :FINE * SEEN[0]]), width="100%"), label="The same strokes, as how thick they are", caption="Lighter is thicker, by chance and stroke by stroke."),
            kit.figure(seen(96, (-1.15, 0.62, 0), height=128), label="Close to"), gap=18), spans=(8, 4))
