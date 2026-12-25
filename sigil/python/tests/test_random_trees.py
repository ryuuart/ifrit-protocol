"""A tree driven through random changes shows what a tree made afresh shows, on the CPU and drawn live on the device."""

import random
from dataclasses import dataclass, field

import numpy

from sigil import _native, glyphs, sketch
from sigil.elements import (BoxLayout, Layout, Place, Shadow, Tree, box, canvas, image, linear_gradient,
                            radial_gradient, row, rule, span, text, var)
from sigil.painter import Painter
from sigil.session import ComposedFrame, Session

WIDTH, HEIGHT = 320, 240

IMAGE = _native.Image.from_rgba8(4, 4, bytes(index * 37 % 256 for index in range(64)))
FILLS = ["#203040", "#80202099", "#2080201a", "#c0c0f033", "#ffcc0080", linear_gradient("#ff0000", "#0000ff80"),
         radial_gradient("#ffffff33", "#000000"), "currentcolor",
         [linear_gradient("#ff000080", "#0000ff00"), "#40a060"],
         ["#ffffff20", "currentcolor", radial_gradient("#ffffff", "#00000000")], var("accent"),
         var("accent", "#808080"),
         [linear_gradient("#00000080", "#ffffff00"), var("accent", "currentcolor")],
         linear_gradient("currentcolor", "#00000000")]
INKS = ["#e0e0e0", "#10101080", "#ff8800", "currentcolor", var("accent"), var("word", "#ff00ff")]
VARIABLES = [{"accent": "#40c0a0"}, {"accent": "#c04080", "gutter": 6}, {"accent": None, "gutter": "0.5em"},
             {"accent": var("word", "#2060c0"), "word": "#f0e060"}, {"word": var("accent"), "faded": 0.6}, {}]
STYLESHEETS = [[rule(".lit", background="#405060", border_color="#c0d0e0"), rule("text", color="#e0e0e0")],
          [rule(".lit", background="#a0506080", font_size="1.2em"), rule(".dim", opacity=0.5)],
          [rule(".lit", background=None, border_color=None), rule(".dim.lit", background=var("accent"), color=None)],
          [rule(".dim", variables={"accent": "#e0c040"}, background="currentcolor"), rule("text", color=None),
           rule("text.lit", color="currentcolor")]]
MOVES = [None, None, lambda piece: glyphs.Move((0, 3 * piece.index % 5), opacity=0.8 if piece.index == 2 else 1.0),
         lambda piece: dict(move=glyphs.Move(rotate="9deg"), tint="#80ff80") if piece.index % 2 else None]
WORDS = ["signal steady", "a b c", "hello wide world", span("spanned", color="#00ff00", font_size="1.3em"),
         "WWW iiii x"]


class Stacked(Layout):
    """Each element under the one before it, and what it holds in steps across it."""

    @dataclass(frozen=True)
    class Settings:
        tall: float = 40.0
        display: str | None = None
        overflow: str | None = None
        z_index: float | None = None

    def arrange(self, root, width, height):
        root.place = Place(0, 0, width, height)
        self._inside(root)

    def _inside(self, placed):
        top = 0.0
        for index, child in enumerate(placed.children):
            settings = child.settings
            child.place = Place(4 * index, top, placed.place.width * 0.75, settings.tall, padding=(1, 1, 1, 1),
                                z_index=settings.z_index or 0.0)
            top += settings.tall * 0.8
            self._inside(child)


@dataclass
class Node:
    """An element as the test describes it, changed in place."""

    kind: str
    key: str
    declared: dict = field(default_factory=dict)
    shows: object = None
    held: list = field(default_factory=list)
    move: object = None


class Description:
    """A tree of nodes changed at random, and what was done to the mounted elements since it was last described."""

    #: The settings a node may state under each layout, with the values each takes.
    SETTINGS = {
        BoxLayout: {"width": [30, 64, 90, 120.5, "50%", 200], "height": [16, 48, 64, 80.25, "4em"],
                    "padding": [0, 3, (1, 5), "0.2em", var("gutter"), (var("gutter", 2), 4)],
                    "padding_left": [0, 7, "0.4em", var("gutter")], "padding_top": [0, 5], "margin": [0, 2, (3, -4)],
                    "margin_left": [-30, -6, 3], "margin_bottom": [-3, 5], "gap": [2, 4.5, var("gutter")],
                    "row_gap": [0, 6], "column_gap": [0, 8], "inset": [4, (0, 10)], "bottom": [0, 9], "flex_grow": [1],
                    "flex_shrink": [0], "align_items": ["start", "center", "baseline"], "position": ["absolute"],
                    "float": ["left", "right"],
                    "clear": ["both"], "wrap_flow": ["both", "start"], "border_width": [1, 2, (1, 2, 3, 0)],
                    "border_left_width": [0, 4], "border_bottom_width": [3, "0.3em"],
                    "border_left_style": ["none", "double"],
                    "overflow_x": ["hidden", "clip", "visible"], "display": ["none", "block", "grid"]},
        Stacked: {"tall": [12, 40, 60, 90.5], "border_left_style": ["none", "dotted", "double"],
                  "display": ["none"]},
    }
    PAINT = {"overflow": ["hidden"], "z_index": [1, -1, 2], "background": FILLS,
             "background_blend_mode": ["multiply", ["screen", "normal"], "difference, multiply"],
             "variables": VARIABLES,
             "border_color": ["#808080", "#ffff0080", "currentcolor", ("#ff0000", "#00ff00"), var("accent")],
             "border_left_color": ["#00ffff", var("word")], "border_style": ["solid", "dashed solid"],
             "border_radius": [3, "0.5em", (2, 4)],
             "box_shadow": [Shadow(2, 2, 3, color="#000000aa"), Shadow(0, 4, 12, color="#00000066"),
                            Shadow(0, 0, 2, 1, "#ff0000", inset=True)],
             "opacity": [0, 0.5, 0.77, 1, var("faded")], "mix_blend_mode": ["multiply", "screen", "destination-out"],
             "blur": [1.5, 3, 6], "rotate": ["90deg", "15deg"], "scale": [0.5, 1.5],
             "translate_x": [3, -40, 12, 0.5, "10px"], "translate_y": [2, -20, 0.37], "color": INKS,
             "font_size": [8, 14, "1.5em", "0.8rem"],
             "text_shadow": [Shadow(1, 1, color="#0000ff"), Shadow(0, 1, 4, color="#ff000080")],
             "text_stroke": ["1px #00ffff", ("0.1em", var("accent"))], "paint_order": ["stroke"],
             "classes": ["lit", "dim", "lit dim"], "stylesheet": STYLESHEETS}
    #: The declarations most nodes state none of, since a few would leave little to see or to keep.
    RARE = {"display", "mix_blend_mode", "rotate", "scale", "translate_y", "width", "height", "stylesheet",
            "opacity", "blur",
            "overflow", "overflow_x", "text_shadow", "text_stroke", "position", "float", "clear", "wrap_flow"}

    #: Box settings that state one side, or one gap, of another among them.
    OVERLAPPING = ["padding", "padding_left", "padding_top", "margin", "margin_left", "margin_bottom", "gap", "row_gap",
                   "column_gap", "inset", "bottom", "border_width", "border_left_width", "border_bottom_width"]

    #: The declarations of :attr:`RARE` that say what text runs round.
    FLOWING = {"float", "clear", "wrap_flow"}

    def __init__(self, seed, layout, often=frozenset()):
        self.random, self.layout, self.named = random.Random(seed), layout, 0
        self.rare = self.RARE - often
        self.choices = {**self.SETTINGS[layout], **self.PAINT}
        self.size = (WIDTH, HEIGHT)
        self.shade = "#ff0000"
        self.nodes = [self.node(0) for _ in range(6)]
        self.done = []
        self.restless = self.key()

    def key(self):
        """The key of one of the nodes."""
        return self.random.choice([node.key for listed in self.lists() for node in listed])

    def node(self, depth):
        pick = self.random
        kind = pick.choice(["box", "box", "box", "row", "text", "text", "canvas", "image"] if depth < 3 else ["text"])
        self.named += 1
        found = Node(kind, f"node {self.named}")
        for name, values in self.choices.items():
            if pick.random() < (0.03 if name in self.rare else 0.25):
                found.declared[name] = pick.choice(values)
        if kind == "text":
            found.shows, found.move = pick.choice(WORDS), pick.choice(MOVES)
        elif kind in ("box", "row"):
            found.declared.setdefault("background", pick.choice(FILLS))
            found.held = [self.node(depth + 1) for _ in range(pick.randrange(0, 4))]
        return found

    def element(self, node):
        def draw(graphics):
            graphics.clear(self.shade)

        declared = {"key": node.key, **node.declared}
        if node.kind == "text":
            return text(node.shows, move=node.move, **declared)
        if node.kind == "canvas":
            return canvas(draw, **declared)
        if node.kind == "image":
            return image(IMAGE, **declared)
        return (box if node.kind == "box" else row)(*map(self.element, node.held), **declared)

    def describe(self, tree):
        tree.render([self.element(node) for node in self.nodes])

    def lists(self):
        """Every list of nodes, the outermost first."""
        found, left = [], [self.nodes]
        while left:
            found.append(left.pop())
            left += [node.held for node in found[-1] if node.kind in ("box", "row")]
        return found

    def redescribed(self):
        """Changes one thing of the description."""
        pick, listed = self.random, pick_list(self.random, self.lists())
        chance = pick.random()
        if chance < 0.12 and len(listed) < 5:
            listed.insert(pick.randrange(len(listed) + 1), self.node(1))
        elif chance < 0.2 and len(listed) > 1:
            del listed[pick.randrange(len(listed))]
        elif chance < 0.27:
            pick.shuffle(listed)
        elif listed:
            node = pick.choice(listed)
            name = pick.choice(list(self.choices))
            if node.kind == "text" and chance < 0.5:
                node.shows, node.move = pick.choice(WORDS), pick.choice(MOVES)
            elif name in node.declared and (chance < 0.6 or name in self.rare):
                del node.declared[name]
            else:
                node.declared[name] = pick.choice(self.choices[name])

    def step(self, tree):
        """Changes the tree one way or another, or not at all."""
        pick = self.random
        chance = pick.random()
        if chance < 0.15:
            self.redescribed()
            self.restless = self.key()
            self.done.clear()
            self.describe(tree)
        elif chance < 0.2:
            self.done.clear()
            self.describe(tree)
        elif chance < 0.9:
            # Most changes are to one element for a while, beside which the others stand still.
            key = self.restless if chance < 0.7 else self.key()
            if chance < 0.8:
                stated = self.restated(["background", "color", "opacity", "border_color", "border_left_color",
                                        "background_blend_mode", "variables", "translate_x"], None)
                if self.layout is BoxLayout and pick.random() < 0.3:
                    stated = self.restated(self.OVERLAPPING, None)
                action = lambda tree: tree.find(key).set(**stated)
            else:
                moved = pick.choice([(3, 2), (0, 0), (-20, 8), (0.5, 0)])
                action = lambda tree: setattr(tree.find(key), "offset", moved)
            action(tree)
            self.done.append(action)
        elif chance < 0.92:
            self.size = pick.choice([(WIDTH, HEIGHT), (WIDTH - 20, HEIGHT), (WIDTH - 0.5, HEIGHT - 10)])
            tree.resize(*self.size)
        elif chance < 0.95:
            self.shade = pick.choice(["#ff0000", "#0000ff"])

    def restated(self, names, *others):
        """One of some settings with one of its values, or of ``others``."""
        name = self.random.choice(names)
        return {name: self.random.choice([*self.choices[name], *others])}

    def tree(self, family):
        """A new tree, given the description and everything done since."""
        made = Tree(*self.size, layout=self.layout(), font_family=family, font_size=10, background="#101820",
                    stylesheet=STYLESHEETS[0])
        self.describe(made)
        for action in self.done:
            action(made)
        return made


def pick_list(pick, listed):
    """One of some lists, the outermost as likely as all the others."""
    return listed[0] if pick.random() < 0.3 else pick.choice(listed)


def pixels(tree):
    """A tree's picture as the reference rasteriser draws it."""
    return bytes(_native.render_cpu(tree.paint(), WIDTH, HEIGHT, 1.0, None, True).rgba8())


def test_a_tree_after_any_run_of_changes_paints_the_very_pixels_of_a_tree_made_afresh(instrument):
    for layout, often in ((BoxLayout, set()), (BoxLayout, Description.FLOWING), (Stacked, set())):
        for seed in range(6):
            described = Description(seed, layout, often)
            live = described.tree(instrument)
            for number in range(60):
                described.step(live)
                if described.random.random() < 0.5:
                    assert pixels(live) == pixels(described.tree(instrument)), (layout.__name__, seed, number)
            assert live.counts.kept > 0, (layout.__name__, seed)


def premultiplied(image):
    """An image's channels each multiplied by its alpha, in levels of 255."""
    channels = numpy.frombuffer(bytes(image.rgba8()), dtype=numpy.uint8).reshape(-1, 4).astype(float)
    channels[:, :3] *= channels[:, 3:] / 255.0
    return channels


def live_frames(seed, layout, scale, frames, family):
    """Draws a tree live through random changes, and answers how many parts it showed from textures and the most
    levels a frame differed by from a tree made afresh drawn from its recordings, with that frame's number."""
    described = Description(seed, layout)

    @sketch(size=(WIDTH, HEIGHT))
    class Shown:
        def setup(self):
            self.tree = described.tree(family)

        def draw(self):
            described.step(self.tree)
            return self.tree

    session, worst, textured = Session(Shown), (0.0, 0), 0
    for number in range(frames):
        live = session.frame(number / 60).draw("live", scale)
        before, textured = textured, session.instance.tree.counts.textured
        if textured == before:
            continue  # Painted from its recordings alone, as a still is.
        painter = Painter(pixel_ratio=scale)
        composed = painter.composition(described.tree(family))
        afresh = ComposedFrame(WIDTH, HEIGHT, 0.0, 0, painter.surfaces, composed, scale).render("device", scale)
        worst = max(worst, (float(numpy.abs(premultiplied(live.image()) - premultiplied(afresh)).max()), number))
    return textured, worst


def test_a_tree_drawn_live_through_any_run_of_changes_is_within_four_levels_of_one_made_afresh(needs_device,
                                                                                              instrument):
    for layout in (BoxLayout, Stacked):
        for scale in (1.0, 1.5, 2.0):
            shown = 0
            for seed in range(4):
                textured, (difference, number) = live_frames(seed, layout, scale, 40, instrument)
                assert difference <= 4.0, (layout.__name__, scale, seed, number, difference)
                shown += textured
            # Frames in which nothing is shown from a texture would prove nothing.
            assert shown > 30, (layout.__name__, scale, shown)
