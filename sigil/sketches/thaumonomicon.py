"""A research book open at Alchemy: a web of plates over a nebula in a wooden frame, one of them under the cursor.

It is the research browser of the game Thaumcraft 4. A plate is one
research, and a wire runs to it from each research it needs, turning once
and ending in an arrow: light where what it needs is done, dark where it is
not. A blue line without an arrow joins two that belong together; the only
one here shows faintly through the tooltip. The plates that may be unlocked
now dim and light again together, over and over; a locked one stays dark,
its icon a grey shape. A violet glow is the warp a research brings, and a
gold star or a page at a corner says that something there is new. The
categories are tabs down the left side, and the tooltip tells what the
research under the cursor still lacks.

Nothing but that pulse moves. The interface has pixels of its own, two units
each: what is placed by `at` is placed in them.

Beside this file, `research.json` holds every research with its column and
row, its state and what it needs, and `icons.json` the icons as rows of
characters.

EDIT THESE FIRST
  thaumonomicon/research.json: the web. `hovered` is the research the tooltip is of.
  CELL: how far apart the columns and the rows of the web stand.
  CLOUDS: the nebula, each cloud by where it is, how far it reaches and its colour.
  PULSE: how long a plate that may be unlocked takes to dim and light again.
"""

import json
from functools import partial
from math import ceil
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

from sigil import fills, io, motion, route, shapes, sketch
from sigil.color import rgba
from sigil.compositor import layer, stack
from sigil.elements import box, canvas, image, linear_gradient, radial_gradient, rule
from sigil.signals import signal

DATA = Path(__file__).with_suffix("")
ICONS = json.loads((DATA / "icons.json").read_text(encoding="utf-8"))
BOOK = json.loads((DATA / "research.json").read_text(encoding="utf-8"))
WEB = {research["key"]: research for research in BOOK["research"]}

PIXEL = 2  # units to a pixel of the interface
WIDTH, HEIGHT = 640, 400  # and the rest of these are in such pixels
CELL, PLATE, FRAME, POST, TAB = 24, 26, 16, 20, 22
TIP = PLATE + 2  # from the middle of a plate to the tip of an arrow, in units
PULSE = 0.6  # seconds

CLOUDS = [
    ("18% 30%", 260, "#6a1e788c"),
    ("46% 62%", 300, "#8c2a3a66"),
    ("74% 28%", 240, "#2a3c8c73"),
    ("88% 74%", 220, "#5a6a1e4d"),
    ("30% 86%", 200, "#1e6a6a4d"),
    ("60% 18%", 180, "#7a2a8c59"),
    ("8% 70%", 200, "#3a1e6a66"),
    ("96% 10%", 160, "#8c4a2a4d"),
]
TABS = "fundamentals", "auromancy", "alchemy", "artifice", "infusion", "golemancy", "eldritch"
OPEN = "alchemy"
FACES = "Menlo.ttc", "Monaco.ttf", "Courier New.ttf", "DejaVuSansMono.ttf"
LIGHT, DARK, BLUE = "#999999", "#333333", "#4d4d66"  # the wires
GOLD, RED, YELLOW = "#ffaa00", "#ff5555", "#ffff55"

GRAIN = partial(fills.turbulence, ("black", 0.2), ("#a87450", 0.8), type="fractalNoise", num_octaves=2)
LEVEL, UPRIGHT = GRAIN(base_frequency=(0.005, 0.12), seed=13), GRAIN(base_frequency=(0.12, 0.005), seed=5)

# Wood and plates are edged twice: by a dark line along the outline, and by a lighter one a little inside it.
STYLESHEET = [
    rule("*", position="absolute"),
    rule(":root", position="relative", image_rendering="pixelated"),
    rule(".wood", stroke="#1a100a", stroke_width=2, outline=(2, "solid", "#e0b0802e"), outline_offset=-5),
    rule(".tab", border_radius=6, opacity=0.8, outline=(2, "solid", "#e0b08040"), outline_offset=-3),
    rule(".open", opacity=1, outline=(2, "solid", "#9fffffcc")),
    rule(".face", inset=0, border_radius=6, background=linear_gradient("#e6e0e8", "#9c96a2"),
         stroke="#1c1a20", stroke_width=3, outline=(2, "solid", "#ffffff80"), outline_offset=-5),
    rule(".hidden", background=linear_gradient("#c6c1c8", "#86818b")),
    rule(".dark", inset=0, border_radius=6, background="black"),
    rule(".round", border_radius=PLATE),
    rule(".spikes", background="#7d7882", border_shape=shapes.star(8, inner_radius=0.74, waist=0.15)),
    rule(".wire", inset=0, stroke_width=5),
    rule(".arrow", border_shape=shapes.polygon([(0, 0), (16, 9), (0, 18)]), transform_origin="right center"),
    rule(".tooltip", background="#100010f0", outline=(2, "solid", "#5000ff4f"), outline_offset=-3),
]


def at(x, y, width, height, *shown, **declared):
    """A box by its corner and its size in pixels of the interface."""
    return box(*shown, left=x * PIXEL, top=y * PIXEL, width=width * PIXEL, height=height * PIXEL, **declared)


def icon(name, x, y, greyed=False):
    """An icon with its corner at a pixel, in its own colours or in one grey."""
    drawing = ICONS[name]
    colors = {".": (0, 0, 0, 0)} | {character: rgba(color) for character, color in drawing["palette"].items()}
    if greyed:
        colors = {character: (0.18, 0.18, 0.18, alpha) for character, (*_, alpha) in colors.items()}
    pixels = np.array([[colors[character] for character in row] for row in drawing["rows"]])
    height, width, _ = pixels.shape
    return image(io.image(pixels), left=x * PIXEL, top=y * PIXEL, width=width * PIXEL, height=height * PIXEL)


def nebula():
    noise = fills.turbulence(type="fractalNoise", base_frequency=0.004, num_octaves=4, seed=3)
    clouds = [radial_gradient(color, ("transparent", f"{reach}px"), at=place, shape="circle")
              for place, reach, color in CLOUDS]
    return at(FRAME, FRAME, WIDTH - 2 * FRAME, HEIGHT - 2 * FRAME, canvas(stars, inset=0),
              background=[stack(layer(noise, opacity=0.3)), *clouds, radial_gradient("#1a1030", "#05030a")],
              background_blend_mode=["overlay", *["screen"] * len(CLOUDS), "normal"])


def stars(graphics):
    x, y, magnitude = np.random.default_rng(7).random((3, 240))
    places = np.column_stack([x * (WIDTH - 2 * FRAME), y * (HEIGHT - 2 * FRAME)]) * PIXEL
    light = np.column_stack([np.tile(rgba("#f2e8ff")[:3], (240, 1)), 0.25 + 0.7 * magnitude ** 2])
    graphics.no_stroke()
    graphics.instances(shapes.circle(), places, scale=np.where(magnitude > 0.9, 1.8, 1), fill=light)


def middle(research):
    """Where a plate has its middle, in units, with the middle of the whole web in the middle of the page."""
    def along(axis, extent):
        lines = [each[axis] for each in WEB.values()]
        return PIXEL * (extent / 2 + CELL * (research[axis] - (min(lines) + max(lines)) / 2))

    return along("column", WIDTH), along("row", HEIGHT)


def line(research, other):
    """From the middle of a plate to the middle of another with one turn, up or down first unless it says `reverse`."""
    (x, y), (end_x, end_y) = middle(research), middle(other)
    corner = (end_x, y) if research.get("reverse") else (x, end_y)
    return route.through([(x, y), corner, (end_x, end_y)], corner_radius=CELL)


def wire(path, color, start=0):
    """A wire along a path. The plates lie over it, so its ends are hidden where it has no arrow."""
    return box(classes="wire", border_shape=lambda width, height: path, stroke=color, stroke_start=start)


def arrow(research, needed):
    """The wire to a research from one it needs, and its arrow, whose tip is just clear of the plate."""
    path = line(research, needed)
    color = LIGHT if needed["state"] == "complete" else DARK
    return [wire(path, color, start=(TIP + 14) / path.length()),
            box(classes="arrow", width=16, height=18, background=color,
                offset_path=path, offset_distance=TIP, offset_rotate="reverse")]


def wires():
    """Those between siblings, then the dark, then the light. Of two siblings neither is shown to need the other."""
    siblings = [(research, WEB[key]) for research in WEB.values() for key in research.get("siblings", [])]
    needs = [(research, WEB[key]) for research in WEB.values() for key in research.get("parents", [])
             if research["key"] not in WEB[key].get("siblings", [])]
    needs.sort(key=lambda ends: ends[1]["state"] == "complete")
    return [wire(line(*ends), BLUE) for ends in siblings], [arrow(*ends) for ends in needs]


def plate(research, veil):
    x, y = middle(research)
    state, warp, shape = research["state"], research.get("warp", 0), research.get("plate")
    outline = "round" if shape == "round" else ""
    dark = {"locked": 0.7, "unlockable": veil}.get(state)
    return at(x / PIXEL - PLATE / 2, y / PIXEL - PLATE / 2, PLATE, PLATE,
              warp > 0 and at(-17, -17, 60, 60, mix_blend_mode="screen", background=radial_gradient(
                  (0.69, 0.25, 1, 0.28 * warp), (0.47, 0.13, 0.71, 0.14 * warp), "transparent",
                  shape="circle", size="closest-side")),
              shape == "spiky" and at(-8, -8, 42, 42, classes="spikes"),
              box(classes=f"face {outline} {'hidden' if research.get('hidden') else ''}"),
              dark is not None and box(classes=f"dark {outline}", opacity=dark),
              icon(research["icon"], 5, 5, greyed=state == "locked"),
              (icon(f"badge-{badge}", -4, 15 if badge == "page" else -4) for badge in research.get("badges", [])))


def plank(x, y, width, height, background=None):
    return at(x, y, width, height, classes="wood", background=background or (LEVEL if width > height else UPRIGHT))


def frame():
    right, bottom = WIDTH - FRAME, HEIGHT - FRAME
    return [plank(0, 0, WIDTH, FRAME), plank(0, bottom, WIDTH, FRAME),
            plank(0, 0, FRAME, HEIGHT), plank(right, 0, FRAME, HEIGHT),
            (plank(x, y, POST, POST, "#4a3020") for x in (-2, right - 2) for y in (-2, bottom - 2))]


def tabs():
    return [at(3 if name == OPEN else 1, 28 + 26 * index, TAB, TAB, icon(f"tab-{name}", 3, 3), background=LEVEL,
               classes="wood tab open" if name == OPEN else "wood tab") for index, name in enumerate(TABS)]


def first_face(names, size):
    """The first of the faces this machine has, at a size in pixels."""
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def tooltip(research):
    """What a research is called and still lacks, in letters of whole pixels, each over a darker one.

    Pillow draws the letters, by the instructions the face carries for few pixels: every stroke is one pixel wide.
    """
    lacking = [WEB[key] for key in research["parents"] if WEB[key]["state"] != "complete"]
    lines = [(research["title"], GOLD), ("Missing required research:", RED),
             *((f" - {needed['title']}", YELLOW) for needed in lacking)]
    face = first_face(FACES, 10)
    # A face rounds its advances at a small size, so how far the words reach is read at a large one.
    widest = ceil(max(face.font_variant(size=1000).getlength(words) for words, _ in lines) / 100)
    width, height = widest + 8, 10 * len(lines) + 9
    letters = Image.new("RGBA", (width, height))
    pen = ImageDraw.Draw(letters)
    pen.fontmode = "1"
    for index, (words, color) in enumerate(lines):
        baseline = 13 + 10 * index + (2 if index else 0)  # the title stands clear of the lines under it
        darker = tuple(channel // 4 for channel in ImageColor.getrgb(color))
        pen.text((5, baseline + 1), words, darker, face, anchor="ls")
        pen.text((4, baseline), words, color, face, anchor="ls")

    # The cursor is a little right of the plate's middle and below it, and the tooltip on its left where the page ends.
    x, y = (place / PIXEL for place in middle(research))
    left = x + 1 if x + widest + 9 <= WIDTH else x - widest - 14
    return at(left, y - 3, width, height, image(io.image(letters), inset=0), classes="tooltip")


@sketch(size=(WIDTH * PIXEL, HEIGHT * PIXEL), capture_at=0.3, tags=("Interfaces/Game", "Geometry/Diagrams"))
class Thaumonomicon:
    def setup(self):
        self.veil = signal(0.25)  # how dark a plate that may be unlocked is
        return box(nebula(), wires(), (plate(research, self.veil) for research in WEB.values()), frame(), tabs(),
                   icon("search", 1, 383), tooltip(WEB[BOOK["hovered"]]), stylesheet=STYLESHEET)

    def update(self):
        self.veil.set(motion.sine(self.context.clock.time, 0.5, 0, period=PULSE))
