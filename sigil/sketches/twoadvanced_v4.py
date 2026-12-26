"""The front page of a studio in 2003, a movie of 970 by 655 pixels that puts itself together and shows you how.

The page is maroon plate, hatched and bevelled pixel by pixel, with wells
let into it and three monitors of teal glass. Behind the widest window lies
a harbour at night: pods with red visors ride at anchor before a gate of
light, and the whole of it stands again in the water. The type is seven
pixels tall and drawn for the page, a pixel at a time.

Such a page is a movie of 31 frames a second. Everything on it is a symbol
with a layer of its own: it comes in on one frame, flies from the middle of
the stage as a bare outline that carries its own measures, stands as a box
that says it is loading, turns to plate, and then its words are typed. All
of this is said once, in SYMBOLS. The outlines are drawn from it, the
plates come in by it, and the panel along the foot is it: the timeline of
the movie you are watching, a row to a layer, dark where a layer is not yet
there, with a keyframe at each change and the playhead on the present frame.
How long a layer takes is worked out from how much it has to say. Beside the
timeline is the plan of the stage, to scale, moving as the stage does.

When it is all there the movie stops on its last frame and waits. Every few
seconds the navigator goes on to the next section: the stripes over its name
light up, six slats of plate close over the window from the left, the name
of the section stands across them, and they open from the right on the same
harbour from another place. The playhead runs through those frames too.

The four stills in the feature panel are one shot at four stages of its
making, drawn by the program that draws the harbour: the finished frame, the
boards, the bare model on its grid, and the empty plate.

EDIT THESE FIRST
  SYMBOLS — each layer: its name, where it stands, how large it is, the frame it comes in on and how fast it types.
  FLIGHT, BOX, PLATE — the frames an outline flies, the frame its box is up, and the frame it turns to plate.
  FIRST_TURN, TURN_EVERY, TURN — when the section first changes, how often, and the frames a change takes.
  VIEWS — for each section where the eye stands over the harbour, what it looks at and how wide it sees.
  MAROON, TEAL — the two metals of the page, from the dark of each to its light.
  twoadvanced_v4/hero.wgsl — the pods, the gate, the city and the water.
  twoadvanced_v4/cut_pixels.py — the letters, a row of pixels at a time.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from math import ceil, pi
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, io, motion, shapes, sketch, use_bounds, use_time
from sigil.color import mix, with_alpha
from sigil.compositor import shader
from sigil.elements import Element, Shadow, box, canvas, image, linear_gradient, radial_gradient, rule, text
from sigil.signals import Readable, computed
from sigil.text import register_font

DATA = File(__file__).with_suffix("")
WORDS = json.loads((DATA / "content.json").read_text())
HARBOUR = (DATA / "hero.wgsl").read_text()
register_font(DATA / "stage.ttf", family="Stage")
register_font(DATA / "stage-wide.ttf", family="Stage Wide")
register_font(DATA / "stage-small.ttf", family="Stage Small")

SCREEN = 1024, 768                                  # pixels, each two units across
STAGE = 970, 655                                    # of the movie; the footer stands under it, and a rail on each side
RAIL = (SCREEN[0] - STAGE[0]) // 2
MIDDLE = STAGE[0] / 2, STAGE[1] / 2
FPS = 31

FLIGHT, BOX, PLATE = 12, 10, 22                     # frames after the one a symbol comes in on
TYPING = 30                                         # and the one its words begin on
FIRST_TURN, TURN_EVERY = 8.0, 5.8                   # seconds
TURN, SHUT, OPENING = 48, 14, 34                    # frames: of a whole change, till the slats are shut, till they open
SLATS = 6
RESTING = 2                                         # the section the movie opens on

MAROON = "#0b0303", "#1b0707", "#2c0a0c", "#430f13", "#571119", "#6a1b21", "#7f2a2f", "#a34a4c", "#c98386"
TEAL = "#04181b", "#0d3338", "#1c5257", "#2c7b80", "#3c8b8d", "#579797", "#84b8b6", "#b9dcd9", "#e6f6f4"
CYAN, GLOW, PALE, BLOOD = "#7bdad6", "#01d0d5", "#f3f3f3", "#a80f0c"

# Over the harbour, one place to look from for each section: the eye, what it looks at, and how wide it sees.
VIEWS = [((-6.0, 1.5, -8.0), (-2.0, 3.0, 12.0), 0.80), ((0.0, 5.5, -12.0), (0.0, 3.4, 12.0), 0.72),
         ((0.0, 2.3, -17.0), (0.0, 3.35, 0.0), 0.80), ((10.5, 1.5, -4.0), (3.5, 2.3, 8.0), 0.78),
         ((1.8, 1.2, 4.0), (-0.6, 3.1, 17.0), 0.86), ((-11.5, 1.5, -5.0), (-5.6, 1.7, 2.0), 0.76),
         ((0.0, 0.6, 22.0), (0.0, 7.6, 60.0), 0.92)]
STILL = (-1.0, 1.7, -9.0), (-6.4, 1.45, 1.0), 0.37


# The movie.

@dataclass
class Symbol:
    """A layer of the movie: where it stands on the stage, when it comes in, and the letters it types in a frame."""

    name: str
    left: float
    top: float
    width: float
    height: float
    first: int
    letters: float = 4
    said: int = 0                                   # letters asked of it so far, which decide when it is done

    @property
    def last(self) -> int:
        return self.first + TYPING + ceil(self.said / self.letters)

    @property
    def measures(self) -> str:
        return f"{self.left:.0f},{self.top:.0f} {self.width:.0f}×{self.height:.0f}"

    def outline(self, frame: float) -> tuple[float, float, float, float]:
        """Where its outline is on a frame of its flight from the middle of the stage: left, top, width, height."""
        flown = motion.tween(frame - self.first, 0, 1, FLIGHT, easing="quint-out")
        across, down = MIDDLE[0] * (1 - flown), MIDDLE[1] * (1 - flown)
        return across + self.left * flown, down + self.top * flown, self.width * flown, self.height * flown


def symbols() -> dict[str, Symbol]:
    layers = [Symbol("FOOTER", 0, 655, 970, 113, 4), Symbol("STATUS", 0, 0, 970, 24, 20, 2),
              Symbol("AMBIENCE", 2, 24, 230, 95, 27, 5), Symbol("NAVIGATOR", 242, 24, 472, 95, 33, 3),
              Symbol("MASTHEAD", 724, 24, 246, 95, 39, 5), Symbol("MAINFRAME", 2, 127, 712, 223, 45, 4),
              Symbol("FEATURE", 724, 127, 246, 223, 52, 9), Symbol("AUXILIARY", 2, 353, 712, 214, 59, 14),
              Symbol("PRESS", 724, 353, 246, 212, 66, 13), Symbol("SUB SYSTEM", 2, 570, 712, 83, 74, 5),
              Symbol("LEGAL", 724, 567, 246, 86, 80, 6), Symbol("HARBOUR", 6, 151, 704, 195, 112)]
    return {layer.name: layer for layer in layers}


@dataclass
class Movie:
    """The clock of the page, in frames, and what each symbol does by it."""

    time: Readable[float]
    layers: dict[str, Symbol]

    def __post_init__(self):
        # A frame past the last word changes nothing, so what is built by this clock is at rest from then on.
        self.frame = computed(lambda: min(int(self.time() * FPS), int(FIRST_TURN * FPS)))
        self.turn = computed(self._turn)
        self.section = computed(lambda: (RESTING + self.turn()[0] + (self.turn()[1] >= SHUT)) % len(VIEWS))

    def _turn(self) -> tuple[int, int]:
        """Which change of section it is, or was, and the frame of it: -1 before the first, TURN once it is over."""
        since = self.time() - FIRST_TURN
        if since < 0:
            return 0, -1
        return int(since // TURN_EVERY), min(int(since % TURN_EVERY * FPS), TURN)

    @property
    def last(self) -> int:
        """The frame it stops on, when the last of its symbols has said everything."""
        return max(layer.last for layer in self.layers.values())

    def playhead(self) -> int:
        """The frame of the timeline shown now: those of a change of section stand after the last of the movie."""
        _, frame = self.turn()
        return self.last + 1 + frame if 0 <= frame < TURN else min(self.frame(), self.last)

    def plated(self, name: str, late: int = 0) -> Readable[float]:
        """How far a symbol has turned from outline to plate."""
        first = self.layers[name].first + PLATE + late
        return computed(lambda: motion.tween(self.frame() - first, 0, 1, 7))

    def typed(self, name: str, words: str) -> Readable[str]:
        """Words that are typed after all that the symbol was given before, with a block at the end while they are."""
        layer = self.layers[name]
        before, layer.said = layer.said, layer.said + len(words)

        def shown():
            count = int((self.frame() - layer.first - TYPING) * layer.letters) - before
            return words if count >= len(words) else words[:count] + "■" if count > 0 else ""

        return computed(shown)


# The plate, and what is let into it and laid on it.

def weave(*rows: str, ink: str = "#000000", alpha: float = 0.3):
    """A pattern of whole pixels, from its rows: `#` is inked, and anything else is left clear."""
    red, green, blue = (int(ink[at:at + 2], 16) for at in (1, 3, 5))
    lit = np.array([[pixel == "#" for pixel in row] for row in rows])
    tile = np.zeros((*lit.shape, 4), np.uint8)
    tile[lit] = red, green, blue, round(255 * alpha)
    return io.image(tile).pattern("repeat", image_rendering="pixelated")


HATCH = "...#", "..#.", ".#..", "#..."
TREAD = "#...", ".#..", "....", "...#", "..#.", "...."
LINES = "#", "."
GRID = "#...", "....", "....", "...."


def at(left, top, width=None, height=None) -> dict:
    """Where a piece stands in what holds it, and how large it is, each a number or a live value."""
    return {key: value for key, value in dict(left=left, top=top, width=width, height=height).items() if value is not None}


def bevel(light: str, dark: str, size: float = 1) -> list[Shadow]:
    """The two lit and the two dark edges of a piece that stands up; light and dark changed over, of one let in."""
    return [Shadow(size, size, 0, 0, color=light, inset=True), Shadow(-size, -size, 0, 0, color=dark, inset=True)]


STYLESHEET = [
    rule("*", position="absolute"),
    rule(".pixel", font_family="Stage", font_size=10, line_height=1, white_space="pre"),
    rule(".wrapped", white_space="pre-wrap"),
    rule(".label", font_family="Stage Wide", font_size=10, line_height=1, white_space="pre"),
    rule(".small", font_family="Stage Small", font_size=10, line_height=1, white_space="pre"),
    rule(".line", position="relative", display="flex", flex_direction="row", align_items="center"),
    rule(".plate", background=[weave(*HATCH, alpha=0.20), linear_gradient(MAROON[5], MAROON[4], MAROON[3])],
         box_shadow=bevel("#a3494c90", "#1b0707c0")),
    rule(".well", border_radius=5, background=[weave(*HATCH, alpha=0.35), linear_gradient(MAROON[1], MAROON[2])],
         box_shadow=[Shadow(1, 1, 3, 0, color="#000000", inset=True), Shadow(0, 1, 0, 0, color="#a3494c80"),
                     Shadow(0, 0, 0, 1, color=MAROON[1])]),
    rule(".glass", background=[weave(*LINES, ink="#e6f6f4", alpha=0.05),
                               linear_gradient("#6fa9a8", TEAL[5], "#4a8f8f", TEAL[4])],
         box_shadow=[*bevel("#b9dcd9d0", "#1c5257d0"), Shadow(0, 14, 16, -12, color="#b9dcd960", inset=True)]),
    rule(".slot", background=TEAL[1], border_radius=2,
         box_shadow=[Shadow(1, 1, 2, 0, color="#000000c0", inset=True), Shadow(0, 1, 0, 0, color="#b9dcd970")]),
    rule(".pink", background=linear_gradient("#c98386", "#8e3b3f", "#5c1a1f")),
    rule(".teal", background=linear_gradient("#84b8b6", TEAL[3], TEAL[2])),
    rule(".bold", font_family="Arial Black", line_height=1, white_space="pre"),
    rule(".light", font_family="Arial", line_height=1, white_space="pre"),
    rule(".pill", border_radius=7, box_shadow=[*bevel("#ff9a8a90", "#30000090"), Shadow(0, 0, 0, 1.5, color=MAROON[0]),
                                              Shadow(0, 0, 0, 2.5, color="#ffffff38")],
         background=[linear_gradient(("#ffffff90", 0), ("#ffffff18", 0.46), ("#ffffff00", 0.48)),
                     linear_gradient("#d0201a", "#7a0805", "#b3140f")]),
]


def ruled(pen: Graphics, ends, color, width: float = 1):
    """Lines of one colour, each from where it begins to where it ends."""
    with pen.state():
        pen.stroke(color)
        pen.stroke_width(width)
        pen.lines(ends)


def words(shown, left: float, top: float, color: str = CYAN, classes: str = "pixel", right: float | None = None,
          **style) -> Element:
    """Type of whole pixels, from `left`, or from the other side where a `right` is given."""
    return text(shown, classes=classes, top=top, color=color,
                **{**(dict(left=left) if right is None else dict(right=right)), **style})


def button(label: str, left: float, top: float, width: float, height: float = 14) -> Element:
    return box(text(label, classes="label", color=PALE, position="relative", top=-0.5), classes="pill",
               display="flex", justify_content="center", align_items="center", **at(left, top, width, height))


def header(movie: Movie, name: str, heavy: str, light: str, line: str) -> Element:
    """The bar over a panel: a rounded length of plate, its name in two weights, and three tabs."""
    layer = movie.layers[name]
    plated = movie.plated(name)
    lit = {"MAINFRAME": 0, "FEATURE": 1, "AUXILIARY": 2, "PRESS": 1, "SUB SYSTEM": 0}[name]
    return box(
        box(words("»", 3, 0, CYAN), classes="well", **at(5, 4, 13, 11)),
        box(text(heavy, classes="bold", position="relative", font_size=12.5, color=PALE),
            text(light, classes="light", position="relative", font_size=12.5, color="#e6c9ca", margin_left=2),
            words("™", 0, 0, MAROON[8], position="relative", margin_left=3, margin_top=2),
            classes="line", position="absolute", align_items="flex-start", left=23, top=3),
        words(movie.typed(name, line), 0, 5, MAROON[8], "label" if layer.width > 300 else "small", right=48),
        *(box(background=CYAN if at_tab == lit else MAROON[0], box_shadow=[Shadow(0, 1, 0, 0, color="#c9838680")],
              right=30 - 10 * at_tab, top=6, width=7, height=7) for at_tab in range(3)),
        classes="plate", **at(layer.left, layer.top, layer.width, 20), border_radius=(7, 7, 0, 0),
        background=[weave(*HATCH, alpha=0.16), linear_gradient(("#c98386", 0), ("#8c3338", 0.12), (MAROON[5], 0.45),
                                                               (MAROON[3], 0.8), (MAROON[2], 1))],
        opacity=plated, translate_x=computed(lambda: round(-24 * (1 - plated()))),
    )


def shell(movie: Movie, name: str, *children, **style) -> Element:
    """The room under a header, or the whole of a panel that has none, which turns to plate a little later."""
    layer = movie.layers[name]
    head = 20 if name in ("MAINFRAME", "FEATURE", "AUXILIARY", "PRESS", "SUB SYSTEM") else 0
    return box(*children, **{**at(layer.left, layer.top + head, layer.width, layer.height - head), "classes": "plate",
                             "opacity": movie.plated(name, 4), "overflow": "hidden", **style})


# The parts of the page.

def emblem(pen: Graphics, x: float, y: float, radius: float, metal, lit: str, dark: str):
    """A ring, a hexagon and a stepped figure 2, pressed out of the plate."""
    figure = Path.from_svg("M -.44 -.42 H .30 L .44 -.28 V 0 L .30 .11 H -.18 V .21 H .44 V .42 H -.44 V .08 "
                           "L -.30 -.10 H .18 V -.21 H -.44 Z")
    hexagon = Path.polygon([(0.80 * np.cos(each), 0.80 * np.sin(each)) for each in np.arange(6) * np.pi / 3])
    for shift, paint in ((-0.045, dark), (0.045, lit), (0, metal)):
        with pen.state():
            pen.translate(x + shift * radius, y + shift * radius)
            pen.scale(radius)
            pen.no_stroke()
            pen.fill(paint)
            for turn in (8, 128, 248):
                pen.path(shapes.sector(start=f"{turn}deg", end=f"{turn + 104}deg", inner_radius=0.86, radius=1))
            pen.path(figure)
            pen.no_fill()
            pen.stroke(paint)
            pen.stroke_width(0.075)
            pen.path(hexagon)
            pen.no_stroke()


def status(movie: Movie) -> Element:
    ticks = [(x + 0.5, 9 - 3 * (x % 20 == 0) - 2 * (x % 10 == 0), x + 0.5, 9) for x in range(0, 160, 5)]
    clouded = [weave(*LINES, ink="#04181b", alpha=0.12),
               radial_gradient(("#a9dfdc90", 0), ("#a9dfdc00", 1), size=(170, 26), at=(90, 8)),
               radial_gradient(("#04181ba0", 0), ("#04181b00", 1), size=(260, 30), at=(520, 12)),
               linear_gradient("#6fb0b0", TEAL[3], "#1f6266")]
    return shell(
        movie, "STATUS",
        box(**at(0, 0, 970, 20), background=clouded),
        box(words("»", 4, 1, PALE), **at(5, 3, 16, 13), border_radius=6, background=TEAL[2],
            box_shadow=bevel("#0d3338", "#b9dcd9")),
        words(movie.typed("STATUS", "INITREQ 2A"), 27, 5, PALE),
        words("STAGE 970×655   31 FPS", 96, 5, TEAL[7], "label"),
        canvas(lambda pen: ruled(pen, ticks, "#b9dcd9a0"), **at(330, 5, 162, 10)),
        text("V4.PROPHECY", font_family="Baskerville", font_weight=600, font_size=15, line_height=1, letter_spacing=2.6,
             color="white", right=8, top=2, white_space="pre",
             text_shadow=[Shadow(0, 0, 5, color="#e6f6f4"), Shadow(0, 0, 1, color="white")]),
        box(**at(0, 20, 970, 4), background=linear_gradient("#0b0303", "#3a0d11")),
        classes="", border_radius=(0, 0, 3, 3),
    )


def band(movie: Movie, name: str, label: str, *children) -> Element:
    """The two modules under the status bar: a name at the right, a pink rule, a deck, and a pink and a teal foot."""
    width = movie.layers[name].width
    return shell(
        movie, name,
        words(movie.typed(name, label), 0, 5, MAROON[8], right=6),
        box(**at(6, 9, width - 116, 3), background=weave("#.#.#...", ink="#c98386", alpha=0.5)),
        box(classes="pink", **at(0, 19, width, 5)),
        *children,
        box(classes="pink", **at(0, 85, width, 5)),
        box(classes="teal", **at(0, 91, width, 4)),
    )


def scope(movie: Movie, width: int, height: int) -> Element:
    """The spectrum of what plays, 32 bars that step ten times a second, each with a cap that is slow to fall."""
    step = computed(lambda: motion.step_index(movie.time(), frequency=10))

    def level(bar: int, when: int) -> float:
        beat = 1 if when % 5 == 0 else 0.35
        low, middle = np.exp(-(((bar - 5) / 6) ** 2)), np.exp(-(((bar - 17) / 7) ** 2))
        body = low * beat + 0.75 * middle * (0.6 + 0.4 * np.sin(when * 0.8))
        return float(np.clip(0.10 + 0.62 * body + 0.34 * motion.random((bar, when), seed="scope") - 0.006 * bar, 0.05, 1))

    def draw(pen: Graphics):
        now = step()
        pen.no_stroke()
        for bar in range(32):
            x, tall = 1 + 3 * bar, round(level(bar, now) * (height - 3))
            cap = max(round(level(bar, now - ago) * (height - 3)) - ago for ago in range(7))
            pen.fill(Gradient.linear(0, height, 0, 0, [(TEAL[3], 0), (GLOW, 0.6), (TEAL[8], 1)]))
            pen.rect(x, height - 1 - tall, 2, tall)
            pen.fill(TEAL[8])
            pen.rect(x, height - 2 - cap, 2, 1)

    return box(canvas(draw, inset=0), classes="well",
               background=[weave(*GRID, ink="#7bdad6", alpha=0.22), linear_gradient("#04181b", "#0d3338")], width=width,
               height=height)


def ambience(movie: Movie) -> Element:
    def key(left, *shapes_drawn, lit=False):
        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(PALE if lit else MAROON[8])
            for corners in shapes_drawn:
                pen.polygon(corners)
        return box(canvas(draw, inset=0), **at(left, 55, 23, 12), border_radius=3,
                   background=linear_gradient("#d0201a", "#6e0705") if lit else linear_gradient(MAROON[6], MAROON[3]),
                   box_shadow=[*bevel("#ffffff50", "#00000070"), Shadow(0, 0, 0, 1, color=MAROON[0])])

    def arrow(x, way=1):
        return [(x, 3), (x + 4 * way, 6), (x, 9)]

    playing = computed(lambda: motion.sawtooth(movie.time(), 0, 1, period=41, phase=0.5))
    level = computed(lambda: 4 * round(6 + 2 * motion.noise(motion.step_index(movie.time(), frequency=10) * 0.4)))
    tracks = [box(box(classes="", **at(2, 1, 107, 10), background="#a80f0c90") if index == 0 else None,
                  words("›" if index == 0 else "·", 5, 1, PALE if index == 0 else MAROON[7]),
                  words(movie.typed("AMBIENCE", track), 13, 1, PALE if index == 0 else MAROON[8]),
                  **at(0, 2 + 11 * index, 111, 11)) for index, track in enumerate(WORDS["tracks"])]
    view = scope(movie, 99, 20)
    return band(
        movie, "AMBIENCE", "› GLOBAL AMBIENCE",
        box(*tracks, classes="well", **at(6, 30, 111, 47)),
        box(view, **at(125, 30, 99, 20)),
        key(125, arrow(11, -1), arrow(16, -1)), key(150, [(9, 4), (14, 4), (14, 8), (9, 8)]), key(175, arrow(10), lit=True),
        key(200, arrow(8), arrow(13)),
        box(box(**at(1, 1, None, 2), width=computed(lambda: round(97 * playing())), background=CYAN), classes="slot",
            **at(125, 70, 99, 4)),
        words("AUDIO PREFERENCES", 125, 74, MAROON[8], "small"),
        words("VOL", 6, 76, MAROON[8], "small"),
        *(box(**at(24 + 4 * cell, 79, 3, 5),
              background=computed(lambda cell=cell: CYAN if 4 * cell < level() else MAROON[2])) for cell in range(8)),
        words("128K STEREO", 0, 76, MAROON[7], "small", right=230 - 117),
    )


def navigator(movie: Movie) -> Element:
    """Seven names, each under a length of hazard stripe that lights when its section is asked for."""
    names = WORDS["nav"]
    letters = np.array([len(name) + 3.2 for name in names])
    edges = np.round(472 * np.concatenate([[0], np.cumsum(letters)]) / letters.sum())      # a lot as wide as its name
    unrolled = computed(lambda: motion.tween(movie.frame() - movie.layers["NAVIGATOR"].first - PLATE, 0, 1, 16,
                                             easing="quint-out"))
    drift = computed(lambda: -20 + int(movie.time() * 10) % 20)
    stripes = [box(translate_x=drift, inset=0, right=-20,
                   background=f"repeating-linear-gradient(-45deg, {MAROON[1]} 0px 7.071px, {MAROON[7]} 7.071px 14.142px)")]
    parts = []
    for index, name in enumerate(names):
        left, wide = edges[index], edges[index + 1] - edges[index]

        def lit(index=index):
            change, frame = movie.turn()
            asked = (RESTING + change + 1) % len(VIEWS) == index and 0 <= frame < SHUT
            return "ask" if asked and frame % 4 < 3 else "here" if movie.section() == index and not 0 <= frame < SHUT else ""

        state = computed(lit)
        parts += [
            box(**at(left + 3, 42, wide - 6, 18),
                background=computed(lambda state=state: {"ask": "#ffffffd0", "here": "#7bdad670",
                                                         "": "#00000000"}[state()]),
                mix_blend_mode="plus-lighter"),
            text(name, font_family="DIN Condensed", font_weight=700, font_size=15, line_height=1, letter_spacing=0.3,
                 text_align="center", white_space="pre",
                 color=computed(lambda state=state: {"ask": "#ffffff", "here": CYAN, "": "#f0dcdc"}[state()]),
                 **at(left, 66, wide)),
        ]
        if index:
            parts.append(box(**at(left, 63, 1, 18), background=MAROON[1],
                             box_shadow=[Shadow(1, 0, 0, 0, color="#a3494c90")]))
    mark = computed(lambda: round((edges[movie.section()] + edges[movie.section() + 1]) / 2) - 12)
    return band(
        movie, "NAVIGATOR", "› GLOBAL NAVIGATOR",
        box(**at(0, 26, 472, 12), background=weave("#", ".", ".", ink="#1b0707", alpha=0.8)),
        box(*stripes, **at(3, 42, 466, 18), overflow="hidden", scale_x=unrolled,
            box_shadow=[Shadow(0, 0, 0, 1, color=MAROON[0]), Shadow(0, 2, 0, 0, color="#a3494c80")]),
        *parts,
        box(**at(mark, 81, 24, 2), background=CYAN, transition="left 320ms ease-in-out",
            box_shadow=[Shadow(0, 0, 4, color=GLOW)]),
    )


def masthead(movie: Movie) -> Element:
    def mark(pen: Graphics):
        emblem(pen, 34, 36, 26, Gradient.linear(0, 10, 0, 62, [(MAROON[7], 0), (MAROON[5], 1)]), "#e6b9ba", MAROON[0])

    return shell(
        movie, "MASTHEAD",
        box(classes="plate", **at(3, 2, 240, 90), border_radius=9, corner_shape="bevel",
            background=[weave(*HATCH, alpha=0.16), radial_gradient(("#a3494cd0", 0), ("#a3494c00", 1), size=(130, 60),
                                                                   at=(60, 24)), linear_gradient(MAROON[5], MAROON[3])]),
        box(**at(6, 8, 56, 57), border_radius="50%", background=radial_gradient(("#1b070700", 0.6), ("#1b0707a0", 1))),
        canvas(mark, **at(0, 0, 70, 70)),
        text("2ADVANCED", classes="bold", font_size=21, color="#f4e4e4", transform_origin="left bottom", scale_x=1.08,
             skew_x="-9deg", **at(68, 11),
             text_shadow=[Shadow(0, 1.5, 0, color=MAROON[1])]),
        text("STUDIOS", classes="light", font_size=9, letter_spacing=5, color=CYAN, **at(70, 35)),
        box(**at(146, 39, 88, 1), background=MAROON[7]),
        *(words(movie.typed("MASTHEAD", line), 70, 45 + 9 * row, MAROON[8])
          for row, line in enumerate(("BUILD 4.0.7 · FLASH 6 REQ.", "1024×768 MIN"))),
        box(words("PROGRESSIVE DESIGN TECHNOLOGY", 8, 0, CYAN, "label"), classes="well", **at(12, 69, 222, 11)),
        words("EST. 1999 · IRVINE CA", 84, 80, MAROON[8], "label"),
        *(box(**at(x, y, 3, 3), border_radius=2, background=MAROON[1],
              box_shadow=[Shadow(0.7, 0.7, 0, 0, color=MAROON[7])]) for x, y in ((12, 84), (231, 84), (231, 7))),
        classes="", background=MAROON[1],
    )


def harbour(movie: Movie, stage: int, view: Callable[[], tuple], width: float, height: float, **style) -> Element:
    """The harbour from a place, as far finished as is asked: the shot, its boards, its rig or its plate.

    It is drawn twice as large and shown at half, so that a pixel of the page has four of the picture.
    """
    glow = computed(lambda: motion.sine(movie.time(), 0.3, 1.0, period=4))

    def draw():
        eye, look, spread = view()
        return shader(HARBOUR, stage=float(stage), time=movie.time(), glow=glow(), eye=eye, look=look, spread=spread)

    return image(computed(draw), **at(0, 0, 2 * width, 2 * height), scale=0.5, transform_origin="left top", **style)


def slat(movie: Movie, index: int, width: float, height: float) -> Element:
    """One of the slats that close over the window: from the left one after another, and open again from the right."""
    opened = movie.layers["HARBOUR"].first

    def closed() -> float:
        change, frame = movie.turn()
        if frame < 0:
            return 1 - motion.tween(movie.frame() - opened - 3 * (SLATS - 1 - index), 0, 1, 14, easing="quint-out")
        shut = motion.tween(frame - 1.4 * index, 0, 1, 7, easing="cubic-in-out")
        return shut - motion.tween(frame - OPENING - 1.4 * (SLATS - 1 - index), 0, 1, 7, easing="cubic-in-out")

    cover = computed(closed)
    return box(
        box(words(f"{index + 1:02d}", 6, 6, MAROON[8], "label"),
            words(f"{width:.0f}×{height:.0f}", 6, height - 18, MAROON[7], "label"),
            box(**at(width - 16, 8, 6, height - 16), background=weave(*TREAD, ink="#0b0303", alpha=0.8)),
            classes="plate", inset=0, background=[weave(*HATCH, alpha=0.3),
                                                  linear_gradient("110deg", MAROON[5], MAROON[3], MAROON[2])]),
        box(**at(width - 2, 0, 2, height), background="white", box_shadow=[Shadow(0, 0, 8, 1, color=GLOW)],
            opacity=computed(lambda: 1.0 if cover() < 0.995 else 0.0)),
        box(**at(width - 1, 0, 1, height), background=MAROON[0]),
        **at(index * width, 0, width, height), overflow="hidden", transform_origin="left", scale_x=cover,
        display=computed(lambda: "block" if cover() > 0.001 else "none"),
    )


def mainframe(movie: Movie) -> Element:
    width, height = 704, 195
    view = computed(lambda: VIEWS[movie.section()])
    asked = computed(lambda: WORDS["nav"][(RESTING + movie.turn()[0] + 1) % len(VIEWS)])
    said = computed(lambda: SHUT - 4 <= movie.turn()[1] < OPENING + 4)
    fetched = computed(lambda: round(width * motion.clamp((movie.turn()[1] - SHUT) / (OPENING - SHUT))))
    ready = computed(lambda: "block" if movie.frame() > movie.layers["HARBOUR"].first - 6 else "none")
    ticks = [(x + 0.5, 6, x + 0.5, 3 - 3 * (x % 25 == 0)) for x in range(0, 101, 5)]
    readouts = [
        words("REND / MAXON C4D R8", 12, 10),
        words(computed(lambda: f"PASS 04 · FRM {int(movie.time() * FPS) % 10000:04d}"), 12, 20, TEAL[5]),
        words("38.2144 N", 0, 10, right=12), words("121.4944 W", 0, 20, TEAL[5], right=12),
        words("DEPTH 00.42", 12, height - 28), words("PRESS 1013 HPA", 12, height - 18, TEAL[5]),
        canvas(lambda pen: ruled(pen, ticks, CYAN), right=64, top=height - 17, width=101, height=6),
        words("SIG 88%", 0, height - 18, right=12),
    ]
    plate = box(
        box(classes="teal", **at(0, 0, width, 34)),
        box(**at(0, 4, width, 26), background=[weave(*HATCH, ink="#04181b", alpha=0.35), TEAL[1]]),
        box(words("ACCESSING ▸", 0, 0, CYAN, position="relative"),
            text(asked, classes="bold", position="relative", font_size=17, color="white", letter_spacing=2,
                 text_shadow=[Shadow(0, 0, 6, color=GLOW)]),
            words("RETRIEVING", 0, 0, TEAL[5], "label", position="relative"), classes="line", position="absolute",
            justify_content="center", gap=12, inset=0),
        box(**at(0, 31, fetched, 2), background="white"),
        **at(0, height / 2 - 17, width, 34), display=computed(lambda: "block" if said() else "none"),
        box_shadow=[Shadow(0, 0, 14, 2, color="#000000c0")],
    )
    return shell(
        movie, "MAINFRAME",
        box(harbour(movie, 0, view, width, height, display=ready),
            box(inset=0, background=weave(*LINES, alpha=0.13)),
            box(*readouts, inset=0, text_shadow=[Shadow(0, 0, 3, color="#04181b"), Shadow(0, 0, 3, color="#04181b")]),
            box(inset=7, stroke=CYAN, stroke_width=1, stroke_corners=12),
            *(slat(movie, index, width / SLATS, height) for index in range(SLATS)), plate,
            **at(4, 4, width, height), overflow="hidden", background="#04181b", border_radius=(0, 0, 6, 6)),
        box(inset=4, border_radius=(0, 0, 6, 6), box_shadow=[Shadow(1, 1, 4, 0, color="#000000", inset=True),
                                                             Shadow(0, 0, 0, 1, color=MAROON[0]),
                                                             Shadow(0, 0, 0, 2, color="#a3494c70")]),
        border_radius=(0, 0, 8, 8),
    )


def feature(movie: Movie) -> Element:
    said, deep, studied = WORDS["feature"], TEAL[0], movie.plated("FEATURE", 30)
    stage = computed(lambda: int(movie.time() / 3.1) % 4)
    shots = [box(harbour(movie, index, lambda: STILL, 112, 72), inset=0,
                 display=computed(lambda index=index: "block" if stage() == index else "none")) for index in range(4)]
    frame = box(
        box(*shots, inset=3, overflow="hidden", border_radius=2, background=TEAL[0]),
        **at(7, 26, 118, 78), border_radius=4, background=linear_gradient(TEAL[7], TEAL[2]),
        box_shadow=[*bevel("#e6f6f4", TEAL[1]), Shadow(1, 2, 3, color="#04181b80")])
    tabs = [box(words(name, 2, -1, computed(lambda index=index: PALE if stage() == index else TEAL[1]), "small"),
                border_radius=1,
                background=computed(lambda index=index: TEAL[2] if stage() == index else "#b9dcd940"),
                **at(left, 106, wide, 9))
            for index, (name, left, wide) in enumerate(zip(WORDS["stills"], (7, 41, 76, 111), (33, 34, 34, 25)))]
    specs = [part for row, spec in enumerate(said["specs"]) for part in (
        words(spec["name"], 131, 23 + 20 * row, TEAL[2], "small"),
        words(movie.typed("FEATURE", spec["value"]), 131, 32 + 20 * row, deep),
        box(**at(131, 42 + 20 * row, 102, 1), background="#b9dcd970"))]
    return shell(
        movie, "FEATURE",
        box(
            box(**at(5, 4, 230, 9), background=[weave(*TREAD, ink="#04181b", alpha=0.18), "#b9dcd960"]),
            words("▸ " + said["date"], 8, 4, deep), words("LATEST TRANSMISSION", 0, 2, TEAL[1], "label", right=9),
            text(said["headline"], classes="bold", font_size=9.5, color=deep, **at(8, 14)),
            frame, *tabs,
            box(words(movie.typed("FEATURE", said["body"]), 5, 4, "#a9d6d2", "pixel wrapped", width=219, line_height=0.92),
                classes="slot",
                background=[weave(*HATCH, alpha=0.3), "#0b2a2b"], overflow="hidden", **at(7, 118, 226, 50)),
            words("DIRECTION ERIC JORDAN", 142, 105, TEAL[2], "small"),
            *specs,
            words("› VIEW CASE STUDY", 8, 172, deep),
            box(box(**at(1, 1, None, 2), width=computed(lambda: round(0.74 * 40 * studied())),
                    background=CYAN), classes="slot", **at(106, 175, 42, 4)),
            words("74%", 152, 172, deep), button("LAUNCH", 180, 171, 52),
            classes="glass", **at(3, 2, 240, 188), border_radius=(2, 2, 8, 8),
        ),
        box(**at(3, 193, 240, 7), background=weave(*TREAD, ink="#0b0303", alpha=0.9)),
    )


def auxiliary(movie: Movie) -> Element:
    said, column = WORDS["aux"], 230

    def strip(left, label):
        return box(words("»", 4, 1, CYAN), text(label, classes="bold", font_size=8.5, color=CYAN, left=16, top=1.5),
                   **at(left, 6, column, 13),
                   border_radius=(3, 3, 0, 0), background=[weave(*HATCH, alpha=0.3), linear_gradient(MAROON[3], MAROON[1])],
                   box_shadow=[Shadow(0, 1, 0, 0, color=MAROON[7])])

    def view(left):
        rivets = (box(border_radius=2, **at(x, 4, 4, 4), background=TEAL[7],
                      box_shadow=[Shadow(0.6, 0.6, 0, 0, color=TEAL[1])]) for x in (6, column - 10))
        cut = Path.from_svg("M 66 0 H 164 L 156 13 H 74 Z")
        return box(canvas(lambda pen: (pen.no_stroke(), pen.fill(TEAL[0]), pen.path(cut)), inset=0), *rivets,
                   words("VIEW", 100, 1, CYAN, "label"), classes="teal", box_shadow=bevel(TEAL[7], TEAL[1]),
                   **at(left, 174, column, 13))

    def item(row, entry):
        top, wide = 25 + 50 * row, column - 38
        return [
            box(words(entry["glyph"], 0, 3, PALE, font_size=20, text_align="center", width=27), **at(7, top + 2, 25, 26),
                border_radius=4, background=linear_gradient("#c23a34", "#6e0705"),
                box_shadow=[*bevel("#ff9a8a80", "#00000080"), Shadow(0, 0, 0, 2, color=MAROON[1]),
                            Shadow(0, 0, 0, 3, color="#a3494c80")]),
            words(movie.typed("AUXILIARY", f"{entry['first']} {entry['second']}"), 40, top, "#8fd6d2", "pixel wrapped",
                  width=wide),
            words(entry["link"], 40, top + 32, PALE, "label"),
            box(**at(104, top + 37, column - 104, 1), background=MAROON[6]),
            box(**at(5, top + 45, column, 1), background=MAROON[1],
                box_shadow=[Shadow(0, 1, 0, 0, color=MAROON[6])]) if row < 2 else None]

    def cover(pen: Graphics):
        """The jacket of the book, set square by square."""
        pen.no_stroke()
        for column_at in range(8):
            for row_at in range(6):
                dark = motion.random((column_at, row_at), seed="jacket")
                pen.fill(with_alpha(mix("#2f5f9a", "#9cc0de", dark), 0.25 + 0.7 * (row_at / 6) * dark))
                pen.rect(8 + 9 * column_at, 48 + 9 * row_at, 8, 8)

    book, wire = said["book"], said["wire"]
    second, third = 5 + column + 6, 5 + 2 * (column + 6)
    jacket = box(canvas(cover, inset=0), text(book["title"], font_family="Helvetica", font_size=15, line_height=1,
                                              color="#1f3c78", **at(8, 9)),
                 text(book["subtitle"], font_family="Helvetica", font_size=7.5, line_height=1, color="#333333",
                      **at(8, 28)),
                 box(**at(0, 0, 4, 116), background="linear-gradient(90deg, #00000050, #00000000)"),
                 **at(second + 3, 26, 86, 116), background="#f2f0ea",
                 box_shadow=[Shadow(0, 0, 0, 2, color=MAROON[1]), Shadow(3, 4, 6, color="#000000a0")])

    def designers(pen: Graphics):
        """A tile for each of the twenty the book is about, one after another lit."""
        now = motion.step_index(movie.time(), frequency=2) % 20
        pen.no_stroke()
        for tile in range(20):
            x, y = 26 * (tile % 5), 17 * (tile // 5)
            pen.fill(TEAL[3] if tile == now else MAROON[2])
            pen.rect(x, y, 23, 14, 2)
            pen.fill(PALE if tile == now else MAROON[6])
            pen.circle(x + 7, y + 5.5, 2.5)
            pen.path(shapes.sector(start="180deg", end="360deg", radius=4.5, x=x + 7, y=y + 13))
            for line in range(3):
                pen.rect(x + 13, y + 4 + 3 * line, 4 + 4 * motion.random((tile, line), seed="names"), 1)

    plaque = box(
        canvas(lambda pen: (pen.no_stroke(), pen.fill(Gradient.linear(0, 6, 0, 30, [("#e8a83c", 0), ("#9a5e10", 1)])),
                            pen.polygon([(8, 14), (15, 7), (32, 7), (32, 21), (25, 28), (8, 28)])), inset=0),
        text(wire["name"], classes="bold", font_size=16, color=PALE, **at(40, 5)),
        words(wire["tagline"], 41, 22, MAROON[8], "small"),
        classes="well", **at(third + 2, 26, column - 4, 36))
    rack = canvas(lambda pen: rack_of(pen, movie.time), **at(third + 2, 108, column - 4, 58))
    return shell(
        movie, "AUXILIARY",
        strip(5, "SUPPLEMENTALS & ESSENTIALS"),
        *(part for row, entry in enumerate(said["items"]) for part in item(row, entry)),
        strip(second, book["bar"]), jacket, words(movie.typed("AUXILIARY", book["body"]), second + 98, 25, "#8fd6d2",
                                                  "pixel wrapped", width=column - 98),
        canvas(designers, **at(second + 99, 101, 128, 66)), view(second),
        box(**at(5, 175, column, 12), background=[weave(*TREAD, ink="#0b0303", alpha=0.9)]),
        strip(third, wire["bar"]), plaque, words(movie.typed("AUXILIARY", wire["body"]), third + 3, 67, "#8fd6d2",
                                                 "pixel wrapped", width=column - 6),
        rack, view(third),
        border_radius=(0, 0, 8, 8),
    )


def rack_of(pen: Graphics, time: Readable[float]):
    """The machines the plaque sells: four of them in a rack, with lamps that blink as they answer."""
    tick = motion.step_index(time(), frequency=6)
    pen.no_stroke()
    for unit in range(4):
        y = 1 + 14 * unit
        pen.fill(Gradient.linear(0, y, 0, y + 12, [(MAROON[4], 0), (MAROON[1], 1)]))
        pen.rect(0, y, 226, 12, 2)
        pen.fill(MAROON[7])
        pen.rect(2, y, 222, 0.5)
        for bay in range(6):
            pen.fill(MAROON[0])
            pen.rect(8 + 21 * bay, y + 3, 18, 6, 1)
            pen.fill(CYAN if motion.random((unit, bay, tick), seed="rack") > 0.45 else TEAL[2])
            pen.rect(10 + 21 * bay, y + 5, 3, 2)
        for hole in range(22):
            pen.fill(MAROON[0])
            pen.rect(140 + 3 * hole, y + 3 + 3 * (hole % 2), 1.5, 3)
        pen.fill("#e8a83c" if motion.random((unit, tick), seed="fault") > 0.8 else MAROON[2])
        pen.rect(214, y + 4, 4, 4)


def press(movie: Movie) -> Element:
    """The news, longer than its window, which goes up an entry at a time and then back to the first."""
    tall, deep = 160, TEAL[0]
    entries = [box(
        box(words(entry["date"], 0, 0, deep, position="relative"),
            box(position="relative", height=1, flex_grow=1, background=TEAL[2]),
            words("›", 0, 0, deep, position="relative"),
            classes="line", gap=5, height=10, padding=(0, 4), background="#b9dcd958"),
        text(movie.typed("PRESS", entry["headline"]), classes="bold", position="relative", font_size=8.5, min_height=10,
             margin_top=1, color=deep),
        text(movie.typed("PRESS", entry["body"]), classes="pixel wrapped", position="relative", color=TEAL[1],
             line_height=0.95, min_height=9.5),
        position="relative", padding_bottom=5) for entry in WORDS["press"]]
    listed = box(*entries, **at(4, 3, 212))
    places, whole = [use_bounds(entry) for entry in entries], use_bounds(listed)

    def moved() -> float:
        """How far the list stands up: the entry whose turn it is comes to the top, or the last line to the foot."""
        reach = max(whole().height / 2 - tall + 6, 0)
        stops = sorted({min((place().y - whole().y) / 2, reach) for place in places})
        since = max(movie.time() - FIRST_TURN + 2.0, 0)
        turn = int(since // 3.1)
        begin, end = (stops[(turn + later) % len(stops)] for later in (0, 1))
        return round(motion.tween(since % 3.1 - 2.6, begin, end, 0.5, easing="cubic-in-out"))

    up = computed(moved)
    thumb = computed(lambda: round((tall - 22) * min(tall / max(whole().height / 2, tall), 1)))
    travel = computed(lambda: round((tall - 22 - thumb()) * up() / max(whole().height / 2 - tall + 6, 1)))
    listed.translate_y = computed(lambda: -up())
    end = dict(width=9, height=10, border_radius=1, background=linear_gradient(TEAL[6], TEAL[3]),
               box_shadow=bevel(TEAL[7], TEAL[1]))
    bar = box(
        box(words("▴", 2, 0, deep), left=0, top=0, **end), box(words("▾", 2, 0, deep), left=0, top=tall - 10, **end),
        box(*(box(**at(2, 5 + 2 * line, 5, 1), background=TEAL[2]) for line in range(3)), left=0, top=11, width=9,
            height=thumb, translate_y=travel, border_radius=1,
            background="linear-gradient(90deg, #e6f6f4, #84b8b6, #3c8b8d)", box_shadow=bevel("#ffffff", TEAL[1])),
        classes="slot", **at(226, 4, 9, tall))
    return shell(
        movie, "PRESS",
        box(
            box(listed, **at(3, 4, 220, tall), overflow="hidden", border_radius=2,
                background=weave(*LINES, ink="#04181b", alpha=0.07), box_shadow=[*bevel(TEAL[2], TEAL[7])]),
            bar, words("06 ENTRIES · PAGE 1/4", 7, tall + 10, deep), button("ARCHIVES", 170, tall + 8, 62),
            classes="glass", **at(3, 2, 240, 187), border_radius=(2, 2, 8, 8)),
        border_radius=(0, 0, 8, 8),
    )


def subsystem(movie: Movie) -> Element:
    said = WORDS["subsystem"]

    def coin(letter, left):
        return box(text(letter, classes="bold", font_size=11, color=CYAN, position="relative"), display="flex",
                   align_items="center", justify_content="center", **at(left, 21, 24, 24), border_radius="50%",
                   background=linear_gradient(MAROON[6], MAROON[2]),
                   box_shadow=[*bevel("#c98386a0", "#00000090"), Shadow(0, 0, 0, 2, color=MAROON[1]),
                               Shadow(0, 0, 0, 3, color="#a3494c90")])

    def field(left, wide, name, value):
        thumb = canvas(lambda pen: (pen.no_stroke(),
                                    [(pen.fill(with_alpha(CYAN, 0.15 + 0.6 * motion.random((left, x, y)))),
                                      pen.rect(2 + 5 * x, 2 + 5 * y, 4, 4)) for x in range(6) for y in range(5)]), inset=0)
        return [box(thumb, classes="slot", **at(left, 19, 33, 28)), words(name, left + 39, 16, MAROON[8], "small"),
                box(words(movie.typed("SUB SYSTEM", value), 5, 2, PALE),
                    box(words("▾", 2, 0, deep), right=1, top=1, width=9, height=11,
                        background=linear_gradient(TEAL[6], TEAL[3]),
                        box_shadow=bevel(TEAL[7], TEAL[1])),
                    classes="well", border_radius=2, **at(left + 39, 27, wide, 13)),
                box(**at(left + 39, 43, wide, 2), background=weave("#.", ink="#c98386", alpha=0.5))]

    def keys(left, name, labels, chosen):
        parts, x = [words(name, left, 16, MAROON[8], "small")], left
        for label in labels:
            wide, on = 5 * len(label) + 6, label == chosen
            parts.append(box(words(label, 4, 0, TEAL[0] if on else MAROON[7], "small"), **at(x, 28, wide, 11),
                             border_radius=2,
                             background=linear_gradient("#a9e6e2", CYAN) if on else linear_gradient(MAROON[3], MAROON[1]),
                             box_shadow=bevel("#ffffff60", "#00000080")))
            x += wide + 3
        return parts

    deep, first, second = TEAL[0], *said["selectors"]
    lit = computed(lambda: 5 + (motion.random(motion.step_index(movie.time(), frequency=3), seed="line") > 0.6))
    seconds = 118 * 3600 + 24 * 60 + 7

    def uptime() -> str:
        now = seconds + int(movie.time())
        return f"UPTIME {now // 3600}:{now // 60 % 60:02d}:{now % 60:02d}"

    return shell(
        movie, "SUB SYSTEM",
        words("PARTNERS:", 10, 6, MAROON[8], "small"), coin("A", 10), coin("M", 40),
        *field(78, 82, first["name"], first["value"]), *field(207, 108, second["name"], second["value"]),
        *keys(362, "SOUND", ("ON", "OFF"), "ON"), *keys(416, "QUALITY", ("LOW", "MED", "HIGH"), "HIGH"),
        words("RESOLUTION", 512, 16, MAROON[8], "small"), words(said["resolution"], 512, 28, PALE),
        words("BANDWIDTH", 614, 16, MAROON[8], "small"),
        *(box(**at(614 + 9 * cell, 29, 7, 8), background=computed(lambda cell=cell: CYAN if cell < lit() else MAROON[1]),
              box_shadow=bevel("#ffffff50", "#00000060")) for cell in range(7)),
        words(computed(uptime), 614, 42, MAROON[8]),
        *(box(**at(x, 12, 1, 38), background=MAROON[1],
              box_shadow=[Shadow(1, 0, 0, 0, color="#a3494c80")]) for x in (72, 355, 410, 506, 608)),
        box(classes="teal", **at(0, 57, 712, 4)),
        border_radius=(0, 0, 8, 8),
    )


def legal(movie: Movie) -> Element:
    said = WORDS["legal"]
    links = " ".join(WORDS["footer"][:5]), "  ".join(WORDS["footer"][5:])
    return shell(
        movie, "LEGAL",
        words(said["requires"], 5, 2, MAROON[8], "small"),
        words(said["archived"], 5, 14, MAROON[8], "small"),
        box(words(said["version"], 5, 1, PALE), words("▾", 0, 1, CYAN, right=3), classes="well", border_radius=2,
            **at(126, 13, 112, 12)),
        box(**at(5, 29, 236, 1), background=MAROON[6]),
        *(words(movie.typed("LEGAL", line), 5, 33 + 10 * row, "#d8a5a7") for row, line in enumerate(links)),
        box(**at(5, 55, 236, 1), background=MAROON[6]),
        words(said["copyright"].replace("  ", "\n"), 5, 56, MAROON[8], "small", line_height=0.9),
        words("   ".join(said["links"]), 5, 75, CYAN, "small"),
        classes="", background=[weave(*HATCH, alpha=0.35), linear_gradient(MAROON[2], MAROON[1])],
    )


# The footer: the timeline, the plan of the stage, and three readouts.

NAMES, CELL, ROW, RULER = 66, 2.5, 7, 12            # the width of the names and of a frame, the height of a layer and of the ruler


def timeline(movie: Movie) -> Element:
    layers, last = list(movie.layers.values()), movie.last
    frames = last + 1 + TURN
    width, height = NAMES + CELL * frames, RULER + ROW * len(layers)
    turns = {"NAVIGATOR": [0, SHUT], "MAINFRAME": [1, SHUT, OPENING, TURN - 4], "HARBOUR": [SHUT]}

    def draw(pen: Graphics):
        def across(frame):
            return NAMES + CELL * frame

        pen.no_stroke()
        pen.fill(MAROON[1])
        pen.rect(0, 0, width, height)
        pen.fill(MAROON[4])
        pen.rect(0, 0, width, RULER - 1)
        pen.fill(MAROON[2])
        pen.rect(across(last + 1), RULER, CELL * TURN, height - RULER)
        pen.text_style("Stage", 10)
        ruled(pen, [(across(frame) + 0.25, RULER - 1 - (4 if frame % 20 == 0 else 2), across(frame) + 0.25,
                     RULER - 1) for frame in range(0, frames, 5)], MAROON[8])
        pen.fill(MAROON[8])
        for frame in range(0, last - 8, 20):
            pen.text(str(frame), across(frame) + 2, 8)
        for row, layer in enumerate(layers):
            y = RULER + ROW * row
            pen.fill(MAROON[3])
            pen.rect(0, y, NAMES - 2, ROW - 1)
            pen.rect(across(layer.first), y, CELL * (last + 1 - layer.first), ROW - 1)
            pen.fill(MAROON[5])
            pen.rect(across(layer.first), y, CELL * BOX, ROW - 1)
            pen.fill(MAROON[6])
            pen.rect(across(layer.first + PLATE), y, CELL * (layer.last - layer.first - PLATE), ROW - 1)
            if layer.said:                          # hatched while it types
                pen.fill(MAROON[7])
                for frame in range(layer.first + TYPING, layer.last, 2):
                    pen.rect(across(frame), y + 1, CELL * 0.6, ROW - 3)
            arrow, middle = across(layer.first + BOX), y + (ROW - 1) / 2
            ruled(pen, [(across(layer.first) + 3, middle, arrow - 1, middle), (arrow - 3, middle - 1.5, arrow - 1, middle),
                        (arrow - 3, middle + 1.5, arrow - 1, middle)], MAROON[8])
            keys = [layer.first, layer.first + BOX, layer.first + PLATE, layer.last,
                    *(last + 1 + frame for frame in turns.get(layer.name, ()))]
            if layer.name in turns:
                pen.fill(MAROON[4])
                pen.rect(across(last + 1 + turns[layer.name][0]), y, CELL * (TURN - turns[layer.name][0]), ROW - 1)
            pen.fill("#f0c9ca")
            for key in keys:
                pen.circle(across(key) + 1.5, middle, 1.5)
        ruled(pen, [(across(frame), RULER, across(frame), height) for frame in range(0, frames, 5)], "#0b030370")
        pen.fill(MAROON[8])
        pen.text_style("Stage Small")
        for row, layer in enumerate(layers):
            pen.text(layer.name, 2, RULER + ROW * row + 6)

    x = computed(lambda: NAMES + CELL * movie.playhead())
    numbered = computed(lambda: f"{movie.playhead():03d}")
    head = box(box(**at(1, 0, 1, height), background="#ff5a4a"),
               box(**at(-1, 0, 5, 9), background="#ff5a4a80", stroke="#ff8a7a", stroke_width=0.5), **at(0, 0, 3, height),
               translate_x=x)
    return box(canvas(draw, inset=0), head, words("LAYERS", 3, 0, CYAN, "small"),
               box(words(numbered, 3, 0, PALE), left=NAMES + CELL * (last + 1) + 4, top=1, width=24, height=9,
                   background=MAROON[1]),
               words("TURN", NAMES + CELL * (last + 1) + 34, 0, CYAN, "small"), **at(8, 5, width, height),
               box_shadow=[Shadow(0, 0, 0, 1, color=MAROON[0]), Shadow(0, 0, 0, 2, color=MAROON[5])])


def plan(movie: Movie, scale: float) -> Element:
    """The stage from above, each symbol where it is on this frame, and filled once it has turned to plate."""
    layers = [layer for layer in movie.layers.values() if layer.name != "FOOTER"]
    here = computed(lambda: movie.turn()[1] if 0 <= movie.turn()[1] < TURN else -1)

    def draw(pen: Graphics):
        frame, turning = movie.frame(), here()
        pen.stroke(with_alpha(MAROON[7], 0.35))
        pen.stroke_width(0.5)
        pen.lines([(0, MIDDLE[1] * scale, STAGE[0] * scale, MIDDLE[1] * scale),
                   (MIDDLE[0] * scale, 0, MIDDLE[0] * scale, STAGE[1] * scale)])
        for layer in layers:
            if frame < layer.first:
                continue
            lit = turning >= 0 and layer.name in ("NAVIGATOR", "HARBOUR")
            pen.stroke(CYAN if lit else MAROON[8])
            pen.fill(with_alpha(CYAN if lit else MAROON[6], 0.5 * motion.clamp((frame - layer.first - PLATE) / 7)))
            pen.rect(*(value * scale for value in layer.outline(frame)))

    return canvas(draw, width=STAGE[0] * scale, height=STAGE[1] * scale, background=MAROON[1],
                  box_shadow=[Shadow(0, 0, 0, 1, color=MAROON[0]), Shadow(0, 0, 0, 2, color=MAROON[5])])


def gauge(movie: Movie, index: int, size: float) -> Element:
    """A wedge that sweeps round a dial, each at a pace of its own."""
    def dial(pen: Graphics):
        half = size / 2
        pen.translate(half, half)
        pen.stroke(MAROON[7])
        pen.stroke_width(0.5)
        pen.no_fill()
        for radius in (0.94, 0.62, 0.3):
            pen.circle(0, 0, radius * half)
        turns = np.arange(24) * np.pi / 12
        pen.lines(np.column_stack([np.cos(turns) * 0.82, np.sin(turns) * 0.82, np.cos(turns) * 0.94,
                                   np.sin(turns) * 0.94]) * half)

    def wedge(pen: Graphics):
        pen.no_stroke()
        pen.fill(with_alpha("#d98a8c", 0.55))
        pen.path(shapes.sector(start="0deg", end=f"{50 + 24 * index}deg", inner_radius=0.3, radius=size * 0.46, x=size / 2,
                               y=size / 2))

    return box(canvas(dial, inset=0),
               canvas(wedge, inset=0, rotate=computed(lambda: f"{movie.time() * (40, -26, 64)[index] % 360:.2f}deg")),
               width=size, height=size, border_radius="50%", background=MAROON[1])


def footer(movie: Movie) -> Element:
    line = timeline(movie)
    scale = 0.139
    edge = 8 + NAMES + CELL * (movie.last + 1 + TURN) + 8
    beside = edge + STAGE[0] * scale + 8
    wide = STAGE[0] - 8 - beside
    windows = []
    for row, window in enumerate(WORDS["dock"]):
        top = 7 + 22 * row
        windows.append(box(
            words(window["title"], 4, -1, CYAN, "small"), words(window["first"], 4, 9, MAROON[8]),
            words(window["second"], 0, 9, MAROON[7], right=4),
            classes="well", border_radius=2, **at(beside, top, wide, 19), overflow="hidden"))
    foot = 7 + 22 * 3
    signal = computed(lambda: motion.step_index(movie.time(), frequency=8))

    def bars(pen: Graphics):
        pen.no_stroke()
        for bar in range(12):
            tall = 3 + 20 * motion.noise((bar * 0.4, signal() * 0.22), 0, 1)
            pen.fill(CYAN if bar == 11 else MAROON[7])
            pen.rect(4 * bar, 26 - tall, 3, tall)

    def counted() -> str:
        frame = movie.playhead()
        state = "STOP" if frame == movie.last else "PLAY"
        return f"FRAME {frame:03d} OF {movie.last + TURN:03d}    {FPS:.1f} FPS    {frame / FPS:.1f} S    {state}"

    dials = [box(gauge(movie, index, 30), **at(beside + 34 * index, foot + 2, 30, 30)) for index in range(3)]
    return shell(
        movie, "FOOTER",
        line, box(plan(movie, scale), **at(edge, 8, STAGE[0] * scale, STAGE[1] * scale)),
        words(f"STAGE {STAGE[0]}×{STAGE[1]}  1:{1 / scale:.1f}", edge, 98, MAROON[8], "small"),
        words(computed(counted), 8, 101, MAROON[8], "small"),
        *windows, *dials, canvas(bars, **at(beside + 104, foot + 5, 48, 26)),
        words("SIGNAL", beside + 158, foot + 1, MAROON[8], "small"), words("»»»", beside + 158, foot + 20, MAROON[7]),
        opacity=movie.plated("FOOTER", -14),
        background=[weave(*HATCH, alpha=0.35), linear_gradient(MAROON[3], MAROON[1], MAROON[0])],
        box_shadow=[Shadow(0, 1, 0, 0, color=MAROON[7], inset=True)],
    )


# What lies over the stage while it is put together, and on both sides of it.

def outlines(movie: Movie) -> Element:
    """The outlines in flight, each with the last places it was in behind it, and then the box that says it is loading."""
    across = sorted({edge for layer in movie.layers.values() for edge in (layer.left, layer.left + layer.width)})
    downward = sorted({edge for layer in movie.layers.values() for edge in (layer.top, layer.top + layer.height)})

    def guides(pen: Graphics, shown: float):
        """The setting-out: a line at every edge that a symbol stands on, with its place in pixels."""
        if not shown:
            return
        pen.text_style("Stage Small", 10)
        rows = [(0, y + 0.5, STAGE[0], y + 0.5) for y in downward if y < STAGE[1]]
        columns = [(x + 0.5, 0, x + 0.5, STAGE[1]) for x in across]
        ruled(pen, rows + columns, with_alpha(CYAN, 0.30 * shown))
        ruled(pen, [(0, 0, *STAGE), (0, STAGE[1], STAGE[0], 0)], with_alpha(CYAN, 0.12 * shown))
        pen.no_stroke()
        pen.fill(with_alpha(CYAN, 0.75 * shown))
        for index, x in enumerate(across):                  # in steps, for some stand too near one another to be read
            pen.text(f"{x:.0f}", min(x + 3, STAGE[0] - 16), 376 + 8 * (index % 3))
        for index, y in enumerate(downward):
            pen.text(f"{y:.0f}", 490 + 18 * (index % 4), y - 1)

    def draw(pen: Graphics):
        frame = movie.frame()
        guides(pen, 1 - motion.clamp((frame - movie.layers["HARBOUR"].first) / 10))
        pen.text_style("Stage", 10)
        for layer in movie.layers.values():
            since = frame - layer.first
            if not 0 <= since < TYPING:
                continue
            leaving = 1 - motion.clamp((since - PLATE) / 8)
            for ago in range(min(since, 5), -1, -1):
                left, top, width, height = layer.outline(frame - ago)
                pen.no_fill()
                pen.stroke(with_alpha("white", (0.95 if ago == 0 else 0.32 - 0.05 * ago) * leaving))
                pen.stroke_width(1)
                pen.rect(left + 0.5, top + 0.5, max(width - 1, 0), max(height - 1, 0))
            left, top, width, height = layer.outline(frame)
            pen.no_stroke()
            if since >= 4 and height > 12:
                label = f"{layer.name} {layer.measures}"
                pen.fill(with_alpha("white", 0.9 * leaving))
                pen.rect(left, top, 6 * len(label) + 4, 10)
                pen.fill(with_alpha(MAROON[1], leaving))
                pen.text(label, left + 3, top + 9)
            if since >= BOX and height > 30 and layer.name != "MAINFRAME":        # the count stands there
                x, y = round(left + width / 2) - 44, round(top + height / 2) - 9
                pen.fill(with_alpha(MAROON[1], 0.9 * leaving))
                pen.stroke(with_alpha("white", 0.8 * leaving))
                pen.rect(x + 0.5, y + 0.5, 88, 19, 6)
                pen.no_stroke()
                pen.fill(with_alpha(PALE, leaving))
                pen.text("LOADING DATA", x + 10, y + 10)
                pen.rect(x + 8, y + 13, round(72 * motion.clamp((since - BOX) / (PLATE - BOX))), 2)

    return canvas(draw, inset=0)


def preloader(movie: Movie) -> Element:
    """The first thing there is: a dot, a ring that closes as the frames come in, and how many of them have."""
    ends = movie.layers["HARBOUR"].first
    came = computed(lambda: motion.clamp(movie.frame() / ends))

    def draw(pen: Graphics):
        share = came()
        pen.translate(60, 60)
        pen.no_stroke()
        pen.fill(PALE)
        pen.circle(0, 0, 2)
        for segment in range(30):
            pen.fill(PALE if segment < 30 * share else with_alpha(MAROON[7], 0.6))
            pen.path(shapes.sector(start=f"{12 * segment - 88}deg", end=f"{12 * segment - 80}deg", inner_radius=0.86,
                                   radius=44))
        ruled(pen, [(-58, 0, -36, 0), (36, 0, 58, 0), (0, -58, 0, -36), (0, 36, 0, 58)], with_alpha("white", 0.7))
        pen.no_fill()
        pen.stroke(with_alpha(CYAN, 0.9))
        pen.path(shapes.sector(start=f"{movie.frame() * 7}deg", end=f"{movie.frame() * 7 + 70}deg", inner_radius=0.9,
                               radius=30))

    def coming() -> str:
        """The symbol that came in last."""
        return next((layer.name for layer in reversed(movie.layers.values()) if layer.first <= movie.frame()), "")

    return box(
        canvas(draw, **at(70, 0, 120, 120)), text(computed(lambda: f"{100 * came():03.0f}"), classes="bold", font_size=13,
                                                  color=PALE, text_align="center", **at(70, 66, 120)),
        words(f"LOADING PROPHECY INTERFACE · {STAGE[0]}×{STAGE[1]}", 0, 126, PALE, text_align="center", width=260),
        words(computed(coming), 0, 138, CYAN, "label", text_align="center", width=260),
        **at(6 + 704 / 2 - 130, 151 + 195 / 2 - 76, 260, 150),        # in the middle of where the harbour will be
        display=computed(lambda: "block" if movie.frame() < ends - 4 else "none"),
    )


def rail(side: int) -> Element:
    """A length of dark plate beside the stage, ruled in the pixels of the stage, with three clips that hold it."""
    def draw(pen: Graphics):
        if side:
            pen.translate(RAIL, 0)
            pen.scale(-1, 1)
        pen.no_stroke()
        for x, wide, color in ((0, 4, MAROON[1]), (4, 1, MAROON[5]), (12, 1, MAROON[0]), (13, 1, MAROON[4]),
                               (22, 5, MAROON[0]), (21, 1, MAROON[5])):
            pen.fill(color)
            pen.rect(x, 0, wide, SCREEN[1])
        ruled(pen, [(21 - (6 if y % 50 == 0 else 3), y + 0.5, 21, y + 0.5) for y in range(0, SCREEN[1], 10)], MAROON[7])
        for top in (96, 330, 560):
            for corners, color in (([(2, 0), (20, 14), (20, 86), (2, 100)], MAROON[3]),
                                   ([(2, 0), (20, 14), (20, 18), (2, 4)], MAROON[8]),
                                   ([(2, 100), (20, 86), (20, 82), (2, 96)], MAROON[0]),
                                   ([(7, 24), (12, 28), (12, 72), (7, 76)], MAROON[0])):
                pen.fill(color)
                pen.polygon([(x, top + y) for x, y in corners])
            pen.fill(CYAN)
            pen.rect(9, top + 46, 2, 8)

    def numbers(pen: Graphics):
        pen.text_style("Stage", 10)
        pen.fill(MAROON[8])
        for y in range(50, 700, 100):
            with pen.state():
                pen.translate(9 if not side else 18, y)
                pen.rotate(pi / 2 if side else -pi / 2)
                pen.text(str(y), -8, 0)

    return box(canvas(draw, inset=0), canvas(numbers, inset=0), **at(side * (SCREEN[0] - RAIL), 0, RAIL, SCREEN[1]),
               background=[weave(*HATCH, alpha=0.3), linear_gradient(MAROON[3], MAROON[2], MAROON[1])])


@sketch(size=(2 * SCREEN[0], 2 * SCREEN[1]), capture_at=6.9, tags=("Studies/Web", "Interfaces/Web"))
def twoadvanced_v4() -> Element:
    movie = Movie(use_time(), symbols())
    panels = [
        status(movie), ambience(movie), navigator(movie), masthead(movie),
        header(movie, "MAINFRAME", "MAIN", "FRAME", "SENT BACK IN TIME TO HELP SHAPE A NEW PATH"), mainframe(movie),
        header(movie, "FEATURE", "FEATURE", "SYSTEM", ""), feature(movie),
        header(movie, "AUXILIARY", "AUXILIARY", "PANEL", "SENT BACK IN TIME TO HELP SHAPE A NEW PATH"), auxiliary(movie),
        header(movie, "PRESS", "PRESS", "UPDATES", "STUDIO WIRE"), press(movie),
        header(movie, "SUB SYSTEM", "SUB", "SYSTEM", ""), subsystem(movie), legal(movie),
    ]
    # The timeline is drawn last, once every symbol has been given all it says.
    stage = box(*panels, footer(movie), preloader(movie), outlines(movie), **at(RAIL, 0, STAGE[0], SCREEN[1]))
    ground = box(inset=0, background=[weave("#...", "#...", ink="#0b0303", alpha=0.35),
                                      linear_gradient("#4a100f", "#1a0001", "#0a0000")])
    page = box(ground, rail(0), rail(1), stage, classes="stage", width=SCREEN[0], height=SCREEN[1], position="absolute",
               left=0, top=0, scale=2, transform_origin="left top")
    return box(page, stylesheet=STYLESHEET, width="100%", height="100%", overflow="hidden", background=MAROON[0])
