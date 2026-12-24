"""A point walks over nine shapes joined by arcs, and the tree that drew them is asked what the point is on.

The shapes and the eight wires between them are described once, in
``setup``, and stand still from then on. A white probe crosses them, drawn
anew in every frame. What it is on is ringed in orange with the wires that
touch it, and named at the foot: the shape whose outline holds the point,
its rectangle, and its wires. A bay of a blob and the notch of a star are
nothing. Every place is asked of the tree and none is worked out twice. The
answers are a tree of their own, described again only when one of them
changes, and the right corner counts what each of the two trees did, the
answers' own up to the description before the one shown.

EDIT THESE FIRST
  walk: where the probe goes, and so how often the answer changes.
  TARGETS, STATIONS: how many shapes there are, and when the probe stands in the middle of each.
  BLOBS: the seeds of the blobs, which are every other shape. They were picked for their outlines.
  BEND: how far a wire bows, as a share of its length; neighbours bow opposite ways.
  GAP: how far along itself a wire stops short of the two middles it runs between.
"""

from math import sin

from sigil import Path, arrange, kit, route, shapes, sketch
from sigil.compositor import stack
from sigil.elements import Tree, box, grid, rule, text

WIDTH, HEIGHT = 900, 600
TARGETS = 9
STATIONS = [0.8 + 1.05 * index for index in range(TARGETS)]  # seconds
BLOBS = [118822, 30768, 40489, 174860, 37900]
BEND = 0.22
GAP = 6

WIRE, LIT = "rgb(107 117 158 / 55%)", "#ffb56b"
RIM = "rgb(217 242 255 / 45%)"
STYLESHEET = [
    rule(":root", color=kit.PALETTE.ash, font_family="SF Pro Text, system-ui", font_size=11),
    rule(".ring", position="absolute", border_radius=16, stroke=LIT, stroke_width=2.5),
    rule(".wire", position="absolute", inset=0, stroke=WIRE, stroke_width=1.6),
    rule(".touching", stroke=LIT, stroke_width=2.6),
    rule(".readings", position="absolute", bottom=14, column_gap=10, row_gap=5),
    rule(".value", color=kit.PALETTE.figure, letter_spacing=0.5),
    rule(".lit", color=kit.PALETTE.foreground),
]


def walk(time):
    """Where the probe is: two sines whose rates never fall into step."""
    return WIDTH * (0.5 + 0.36 * sin(0.9 * time)), HEIGHT * (0.46 + 0.3 * sin(0.53 * time + 1))


def target(index):
    """A star or a blob in the middle of which the probe stands at its station."""
    x, y = walk(STATIONS[index])
    width, height = 108 + index % 3 * 24, 100 + index % 4 * 20
    hue = index / TARGETS
    if index % 2:
        outline = shapes.star(5 + index % 3)
    else:
        outline = shapes.blob(BLOBS[index // 2 % len(BLOBS)], lobes=6, amplitude=0.32)
    return box(key=f"target-{index}", position="absolute", left=x - width / 2, top=y - height / 2,
               width=width, height=height, border_shape=shapes.inscribed(outline, object_fit="fill"),
               background=(0.22 + 0.45 * hue, 0.30 + 0.22 * hue, 0.62, 0.85), stroke=RIM, stroke_width=1.6)


def readings(rows, measure, lit=None, **place):
    """Each name in a column ``measure`` wide, and beside it what was read; the row called ``lit`` stands out."""
    return grid(((text(name, classes="lit" if name == lit else ""),
                  text(value, classes="value lit" if name == lit else "value")) for name, value in rows.items()),
                classes="readings", grid_template_columns=f"{measure}px auto", **place)


@sketch(size=(WIDTH, HEIGHT), capture_at=STATIONS[4])
class ComposerQueries:
    def setup(self):
        self.answers = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)
        self.shown = None
        return box(map(target, range(TARGETS)), map(self.wire, range(TARGETS - 1)),
                   stylesheet=STYLESHEET, background=kit.PALETTE.background)

    def bounds(self, index):
        """The rectangle the tree gave a target."""
        return arrange.Rectangle(*self.context.tree.bounds(f"target-{index}"))

    def wire(self, index, classes="wire"):
        """The arc from the middle of a target to the middle of the next, by where the tree has them."""
        def arc(width, height):
            here, there = (self.bounds(end).center for end in (index, index + 1))
            whole = route.wire((here.x, here.y, 0, 0), (there.x, there.y, 0, 0), kind="arc",
                               bend=BEND if index % 2 else -BEND)
            # A gap of the wire's own is measured across and down from each end, not along the arc.
            places = arrange.along(whole, 24, start=GAP, end=whole.length() - GAP)
            return shapes.curve((place.x, place.y) for place in places)

        return box(classes=classes, border_shape=arc)

    def hit_test(self, x, y):
        """The index of the topmost target whose outline holds a point.

        The tree's own `hit_test` goes by an element's box, by which a bay and a notch would be hits.
        """
        for index in reversed(range(TARGETS)):
            bounds = self.bounds(index)
            if self.context.tree.find(f"target-{index}").outline.contains(x - bounds.x, y - bounds.y):
                return index

    def answer(self, index, world):
        """What the probe is on, ringed, with its wires lit, over what was asked and what it cost."""
        name, bounds, touching = "—", None, []
        if index is not None:
            name, bounds = f"target-{index}", self.bounds(index)
            touching = [wire for wire in (index - 1, index) if 0 <= wire < TARGETS - 1]
        return box(
            bounds and box(classes="ring", left=bounds.x - 10, top=bounds.y - 10,
                           width=bounds.width + 20, height=bounds.height + 20),
            (self.wire(index, "wire touching") for index in touching),
            readings({
                "hit_test(probe)": name,
                f'bounds("{name}")': "{}, {}, {} × {}".format(*map(int, bounds)) if bounds else "—",
                f'wires at "{name}"': ", ".join(f"target-{wire}->target-{wire + 1}" for wire in touching) or "—",
            }, 196, lit="hit_test(probe)", left=20),
            readings({
                "world · stated": str(world.stated),
                "world · recorded": str(world.recorded),
                "answers · stated": str(self.answers.counts.stated),
                "answers · recorded": str(self.answers.counts.recorded),
            }, 170, right=20),
        )

    def draw(self):
        x, y = walk(self.context.clock.time)
        world = self.context.tree.counts
        hit = self.hit_test(x, y)
        if (hit, world.stated, world.recorded) != self.shown:
            self.shown = hit, world.stated, world.recorded
            self.answers.render(self.answer(hit, world))

        probe = self.context.canvas
        probe.no_stroke()
        probe.fill("white")
        probe.path(Path.circle(x, y, 5))
        probe.no_fill()
        probe.stroke("white")
        probe.stroke_weight(1.5)
        probe.path(Path.circle(x, y, 10))
        return stack(self.context.tree, self.answers, probe)
